"""Compile ac-ui.css and ac-ui-admin.css with the pinned Tailwind CLI and daisyUI files.

The tools are downloaded once into a cache outside the repo
(``$XDG_CACHE_HOME/ac-ui`` or ``~/.cache/ac-ui``) and checked against the
SHA-256 in ``build/pins.toml`` before every run. The sources in ``build/`` are
staged into a temporary folder with every relative path made absolute, so no
tool file ever lands in the repo and no machine path lands in the output.
"""

import hashlib
import os
import platform
import re
import shutil
import subprocess
import tempfile
import tomllib
import urllib.request
from dataclasses import dataclass
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1]
BUILD_DIR = SKILL_DIR / "build"
STATIC_DIR = SKILL_DIR / "package" / "src" / "ac_ui" / "static" / "ac_ui"
PINS = BUILD_DIR / "pins.toml"
PACKAGE_DIR = SKILL_DIR / "package"
WHEEL_CONSTRAINTS = BUILD_DIR / "wheel-constraints.txt"
# source in build/ -> bundle in the package's static folder
OUTPUTS = {"input.css": "ac-ui.css", "admin.css": "ac-ui-admin.css"}
# Bundles that carry daisyUI, so they carry its licence notice too.
WITH_DAISYUI = frozenset({"ac-ui.css"})
RELATIVE = re.compile(r'(@(?:import|source|plugin)\s+(?:not\s+)?")(\.{1,2}/[^"]+)(")')
DOWNLOAD_TIMEOUT = 120


class BuildError(Exception):
    """A pinned tool is missing, altered, or failed."""


@dataclass(frozen=True, slots=True)
class Tool:
    name: str
    url: str
    sha256: str
    executable: bool = False


def cache_dir() -> Path:
    base = os.environ.get("XDG_CACHE_HOME") or str(Path.home() / ".cache")
    return Path(base) / "ac-ui"


def current_platform() -> str:
    system = {"Darwin": "macos", "Linux": "linux"}.get(platform.system())
    machine = {"arm64": "arm64", "aarch64": "arm64", "x86_64": "x64", "AMD64": "x64"}.get(platform.machine())
    if system is None or machine is None:
        msg = f"no pinned Tailwind CLI for {platform.system()} {platform.machine()}"
        raise BuildError(msg)
    return f"{system}-{machine}"


def load_pins(path: Path = PINS) -> dict:
    return tomllib.loads(path.read_text(encoding="utf-8"))


def tools(pins: dict, plat: str) -> tuple[Tool, list[Tool]]:
    """The Tailwind CLI for this platform and the daisyUI plugin files, as pinned."""
    tw = pins["tailwind"]
    if plat not in tw["sha256"]:
        msg = f"pins.toml has no Tailwind CLI for {plat}"
        raise BuildError(msg)
    cli = Tool(
        f"tailwindcss-{tw['version']}-{plat}",
        tw["url"].format(version=tw["version"], platform=plat),
        tw["sha256"][plat],
        executable=True,
    )
    daisy = pins["daisyui"]
    plugins = [
        Tool(file, daisy["url"].format(version=daisy["version"], file=file), digest)
        for file, digest in sorted(daisy["sha256"].items())
    ]
    return cli, plugins


def axe_tool(pins: dict) -> Tool:
    """axe-core, as pinned, for the end-to-end accessibility check (never shipped)."""
    axe = pins["axe"]
    return Tool(f"axe-core-{axe['version']}.min.js", axe["url"].format(version=axe["version"]), axe["sha256"])


def mermaid_tool(pins: dict) -> Tool:
    """mermaid, as pinned, for the catalogue's diagrams page (never shipped in the package)."""
    mermaid = pins["mermaid"]
    return Tool(
        f"mermaid-{mermaid['version']}.min.js", mermaid["url"].format(version=mermaid["version"]), mermaid["sha256"]
    )


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def fetch(tool: Tool, folder: Path) -> Path:
    """The cached file, downloaded first when absent; refused when its digest differs."""
    path = folder / tool.name
    if not path.is_file():
        folder.mkdir(parents=True, exist_ok=True)
        partial = path.with_suffix(".part")
        if not tool.url.startswith("https://"):
            msg = f"refusing a non-https download: {tool.url}"
            raise BuildError(msg)
        with urllib.request.urlopen(tool.url, timeout=DOWNLOAD_TIMEOUT) as response:  # ruff: ignore[suspicious-url-open-usage] - https only, checked above
            partial.write_bytes(response.read())
        partial.replace(path)
    actual = sha256_of(path)
    if actual != tool.sha256:
        path.unlink()
        msg = f"{tool.name}: sha256 {actual} is not the pinned {tool.sha256}; the cached copy was removed"
        raise BuildError(msg)
    if tool.executable:
        path.chmod(0o755)
    return path


def stage(source: Path, plugin_files: dict[str, Path], into: Path) -> Path:
    """Copy one source stylesheet into ``into`` with every relative path made absolute."""

    def absolute(match: re.Match[str]) -> str:
        target = match.group(2)
        name = Path(target).name
        resolved = plugin_files.get(name) or (source.parent / target).resolve()
        return f"{match.group(1)}{resolved.as_posix()}{match.group(3)}"

    staged = into / source.name
    staged.write_text(RELATIVE.sub(absolute, source.read_text(encoding="utf-8")), encoding="utf-8")
    return staged


def compile_css(cli: Path, staged: Path, out: Path, notice: str = "") -> None:
    result = subprocess.run(
        [str(cli), "--input", str(staged), "--output", str(out), "--minify"],
        capture_output=True,
        text=True,
        check=False,
        timeout=300,
    )
    if result.returncode != 0:
        msg = f"tailwindcss failed on {staged.name}:\n{result.stderr.strip()}"
        raise BuildError(msg)
    text = out.read_text(encoding="utf-8").rstrip("\n") + "\n"  # exactly one final newline
    if notice:
        text = notice + "\n" + text
    out.write_text(text, encoding="utf-8")


def build(target: Path = STATIC_DIR, *, cache: Path | None = None, plat: str | None = None) -> list[Path]:
    """Compile every output into ``target``; returns the written paths."""
    folder = cache or cache_dir()
    pins = load_pins()
    cli_tool, plugin_tools = tools(pins, plat or current_platform())
    daisy_notice = pins["daisyui"].get("notice", "").format(version=pins["daisyui"]["version"])
    cli = fetch(cli_tool, folder)
    plugins = {tool.name: fetch(tool, folder) for tool in plugin_tools}
    target.mkdir(parents=True, exist_ok=True)
    written = []
    with tempfile.TemporaryDirectory(prefix="ac-ui-build-") as tmp:
        work = Path(tmp)
        # The plugins sit beside the staged input, as daisyUI's standalone install expects.
        local = {name: Path(shutil.copy2(path, work / name)) for name, path in plugins.items()}
        for source, bundle in OUTPUTS.items():
            out = work / bundle
            notice = daisy_notice if bundle in WITH_DAISYUI else ""
            compile_css(cli, stage(BUILD_DIR / source, local, work), out, notice)
            written.append(Path(shutil.copyfile(out, target / bundle)))
    return written


def stale(committed: Path = STATIC_DIR, *, cache: Path | None = None, plat: str | None = None) -> list[str]:
    """Names of committed bundles that differ from a fresh build (empty when current)."""
    with tempfile.TemporaryDirectory(prefix="ac-ui-check-") as tmp:
        fresh = build(Path(tmp), cache=cache, plat=plat)
        return [
            path.name
            for path in fresh
            if not (committed / path.name).is_file() or (committed / path.name).read_bytes() != path.read_bytes()
        ]


def commit_time(folder: Path = SKILL_DIR) -> int:
    """The last commit's time: the wheel's file dates, so a tag always gives the same bytes."""
    result = subprocess.run(
        ["git", "-C", str(folder), "log", "-1", "--format=%ct"], capture_output=True, text=True, check=False
    )
    if result.returncode != 0 or not result.stdout.strip().isdigit():
        msg = f"no git commit to date the wheel from:\n{result.stderr.strip()}"
        raise BuildError(msg)
    return int(result.stdout.strip())


def build_wheel(out: Path, *, epoch: int | None = None, constraints: Path = WHEEL_CONSTRAINTS) -> Path:
    """Build the ac-ui wheel into ``out``, reproducibly; returns its path.

    The build backend comes from ``build/wheel-constraints.txt`` (versions and hashes), and every
    file date is the last commit's (SOURCE_DATE_EPOCH), so one tree always gives the same bytes.
    """
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="ac-ui-wheel-") as tmp:
        env = {**os.environ, "SOURCE_DATE_EPOCH": str(commit_time() if epoch is None else epoch)}
        command = [
            "uv", "build", "--wheel", "--no-sources", "--out-dir", tmp,
            "--build-constraints", str(constraints), "--require-hashes", str(PACKAGE_DIR),
        ]  # fmt: skip
        result = subprocess.run(command, capture_output=True, text=True, check=False, env=env, timeout=600)
        if result.returncode != 0:
            msg = f"uv build failed:\n{result.stderr.strip()}"
            raise BuildError(msg)
        (built,) = Path(tmp).glob("*.whl")
        return Path(shutil.copyfile(built, out / built.name))
