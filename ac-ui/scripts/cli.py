#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.15"
# dependencies = ["typer>=0.12", "django>=5.2"]
# ///
"""Build ac-ui's stylesheet and catalogue, copy its assets into a project, and check a vendored copy.

`build` compiles ac-ui.css and ac-ui-admin.css with the pinned Tailwind CLI and
daisyUI files (build/pins.toml). `catalogue` renders every component from the
package into a folder you can open in a browser. `vendor` copies the files for a project that
does not install the `ac_ui` package, plus ac-ui-templates.html: every component's markup as a
`<template>` for `acUi.fill()`, generated from the package. Each copy starts with one header
line naming the ac-ui version and the SHA-256 of the body below it, so CI can fail when the
copy was edited by hand.

Usage:
    ./ac-ui/scripts/cli.py build [--check]
    ./ac-ui/scripts/cli.py catalogue <folder>
    ./ac-ui/scripts/cli.py vendor static/vendor/ac-ui [--charts]
    ./ac-ui/scripts/cli.py check static/vendor/ac-ui [<page> ...] [--version <version>] [--charts]
    ./ac-ui/scripts/cli.py wheel dist [--tag ac-ui-v<version>]
    ./ac-ui/scripts/cli.py docs [--check]
    ./ac-ui/scripts/cli.py changelog [--version <version>]
"""

import hashlib
import re
import tomllib
from enum import IntEnum
from pathlib import Path

import typer
import uibuild
import uicatalogue

SKILL_DIR = Path(__file__).resolve().parents[1]
ASSETS_DIR = uibuild.STATIC_DIR
HEADER_RE = re.compile(rb"\A(?:/\*|<!--) ac-ui (?P<version>\S+) sha256:(?P<digest>[0-9a-f]{64})\b[^\n]*(?:\*/|-->)\n")
VERSION_RE = re.compile(r"^---\n.*?^\s+version:\s*(?P<version>\S+)\s*$.*?^---$", re.DOTALL | re.MULTILINE)


class Verdict(IntEnum):
    """Exit codes of `check`, one per failure class."""

    OK = 0
    MISSING = 3
    NO_HEADER = 4
    EDITED = 5
    WRONG_VERSION = 6
    STALE_BUILD = 7
    BUILD_FAILED = 8


app = typer.Typer(help=__doc__, no_args_is_help=True, add_completion=False)


def skill_version(pyproject: Path = SKILL_DIR / "package" / "pyproject.toml") -> str:
    """The package version in pyproject.toml: the one home of the kit's version."""
    return tomllib.loads(pyproject.read_text(encoding="utf-8"))["project"]["version"]


def frontmatter_version(skill_md: Path = SKILL_DIR / "SKILL.md") -> str:
    """The version SKILL.md's frontmatter states; a test keeps it equal to ``skill_version()``."""
    match = VERSION_RE.search(skill_md.read_text(encoding="utf-8"))
    if match is None:
        msg = f"no metadata.version in {skill_md}"
        raise ValueError(msg)
    return match.group("version")


def stamp(body: bytes, version: str, *, html: bool = False) -> bytes:
    """The body with its header line in front, as a CSS/JS comment or an HTML one."""
    digest = hashlib.sha256(body).hexdigest()
    note = f"ac-ui {version} sha256:{digest} (vendored copy: update it with the ac-ui skill, do not edit)"
    header = f"<!-- {note} -->\n" if html else f"/* {note} */\n"
    return header.encode() + body


def asset_names() -> tuple[tuple[str, ...], tuple[str, ...], tuple[str, ...]]:
    """(always copied, copied with --charts, required by check), from ac_ui.assets: their one home."""
    uicatalogue.import_package()
    from ac_ui import assets

    core = tuple(Path(path).name for path in (assets.CSS, assets.JS, assets.THEME_JS))
    return core, (Path(assets.CHARTS_JS).name,), core[:1]  # only the stylesheet is always needed


def templates_file() -> tuple[str, bytes]:
    """The name and body of the generated <template> fragments."""
    uicatalogue.engine()  # puts the package on the path and sets Django up
    from ac_ui import assets, fragments

    return assets.TEMPLATES_FILE, fragments.templates().encode()


def inspect(path: Path, expected_version: str | None = None) -> tuple[Verdict, str]:
    """Judge one vendored file: present, stamped, unedited, and on the expected version."""
    if not path.is_file():
        return Verdict.MISSING, f"{path}: missing"
    data = path.read_bytes()
    match = HEADER_RE.match(data)
    if match is None:
        return Verdict.NO_HEADER, f"{path}: no ac-ui header line (vendor it with the cli)"
    version = match.group("version").decode()
    body = data[match.end() :]
    if hashlib.sha256(body).hexdigest() != match.group("digest").decode():
        return Verdict.EDITED, f"{path}: differs from ac-ui {version} (edited after vendoring)"
    if expected_version is not None and version != expected_version:
        return Verdict.WRONG_VERSION, f"{path}: ac-ui {version}, expected {expected_version}"
    return Verdict.OK, f"{path}: ac-ui {version}, unchanged"


@app.command()
def build(
    check_only: bool = typer.Option(False, "--check", help="Fail (exit 7) when the committed CSS is not a fresh build"),
) -> None:
    """Compile ac-ui.css and ac-ui-admin.css into the package's static folder."""
    try:
        names = uibuild.stale() if check_only else []
        written = [] if check_only else uibuild.build()
    except uibuild.BuildError as error:
        print(error)
        raise typer.Exit(Verdict.BUILD_FAILED) from error
    if names:
        print(f"stale, run ./ac-ui/scripts/cli.py build: {', '.join(names)}")
        raise typer.Exit(Verdict.STALE_BUILD)
    for path in written:
        print(f"wrote {path.relative_to(SKILL_DIR)} ({path.stat().st_size:,} bytes)")
    if check_only:
        print("the committed CSS is a fresh build")


@app.command()
def catalogue(
    target: Path = typer.Argument(..., help="Folder that receives index.html, survival.html and the static files"),
) -> None:
    """Render the component catalogue (made-up Acme data) into TARGET."""
    for path in uicatalogue.render_catalogue(target):
        print(f"wrote {path}")


@app.command()
def vendor(
    target: Path = typer.Argument(..., help="Folder in the project that receives the assets"),
    charts: bool = typer.Option(False, "--charts", help="Also copy the optional chart files"),
) -> None:
    """Copy the ac-ui files into TARGET, each stamped with version and SHA-256."""
    version = skill_version()
    core, chart_files, _ = asset_names()
    target.mkdir(parents=True, exist_ok=True)
    for name in core + (chart_files if charts else ()):
        (target / name).write_bytes(stamp((ASSETS_DIR / name).read_bytes(), version))
        print(f"wrote {target / name} (ac-ui {version})")
    name, body = templates_file()
    (target / name).write_bytes(stamp(body, version, html=True))
    print(f"wrote {target / name} (ac-ui {version})")


@app.command()
def check(
    target: Path = typer.Argument(..., help="Folder holding the vendored assets"),
    pages: list[Path] = typer.Argument(None, help="Pages that load the files: a file they name is required"),
    version: str | None = typer.Option(None, "--version", help="Fail unless the copy is this ac-ui version"),
    charts: bool = typer.Option(False, "--charts", help="Require the optional chart files too"),
) -> None:
    """Fail when a vendored copy is missing, unstamped, edited, or on another version.

    ac-ui.css is required. Every other file (ac-ui.js, the theme line, the charts, the templates)
    is checked whenever it is present, and required when one of PAGES names it;
    --charts requires the chart files.
    """
    named = "\n".join(page.read_text(encoding="utf-8", errors="replace") for page in pages or [] if page.is_file())
    core, chart_files, required = asset_names()
    from ac_ui.assets import TEMPLATES_FILE

    optional = (*[name for name in core if name not in required], *chart_files, TEMPLATES_FILE)
    wanted = [n for n in optional if (target / n).exists() or n in named or (charts and n in chart_files)]
    names = (*required, *wanted)
    verdicts = [inspect(target / name, version) for name in names]
    for _, message in verdicts:
        print(message)
    failures = [verdict for verdict, _ in verdicts if verdict is not Verdict.OK]
    if failures:
        raise typer.Exit(int(failures[0]))


CHANGELOG = SKILL_DIR / "CHANGELOG.md"


def changelog_entry(version: str, path: Path = CHANGELOG) -> str:
    """The text under ``## <version>`` in CHANGELOG.md, up to the next version; empty when there is none."""
    text = path.read_text(encoding="utf-8")
    match = re.search(rf"^## {re.escape(version)}\n(?P<entry>.*?)(?=^## |\Z)", text, re.DOTALL | re.MULTILINE)
    return match.group("entry").strip() + "\n" if match else ""


@app.command()
def changelog(
    version: str | None = typer.Option(None, "--version", help="The version whose entry to print (default: this one)"),
) -> None:
    """Print a version's CHANGELOG entry (the release job puts it into the release notes)."""
    entry = changelog_entry(version or skill_version())
    if not entry:
        print(f"CHANGELOG.md has no entry for {version or skill_version()}")
        raise typer.Exit(Verdict.MISSING)
    print(entry, end="")


@app.command()
def docs(
    check_only: bool = typer.Option(False, "--check", help="Fail (exit 7) when references/components.md is stale"),
) -> None:
    """Write references/components.md from the component registry."""
    import uidocs

    if check_only:
        current = uidocs.REFERENCE.read_text(encoding="utf-8") if uidocs.REFERENCE.is_file() else ""
        if current != uidocs.render_reference():
            print("stale, run ./ac-ui/scripts/cli.py docs: references/components.md")
            raise typer.Exit(Verdict.STALE_BUILD)
        print("references/components.md is current")
        return
    print(f"{'wrote' if uidocs.write_reference() else 'unchanged'} {uidocs.REFERENCE.relative_to(SKILL_DIR)}")


@app.command()
def wheel(
    out: Path = typer.Argument(..., help="Folder that receives the wheel and its .sha256 file"),
    tag: str | None = typer.Option(None, "--tag", help="Fail unless this release tag names the package version"),
) -> None:
    """Build the release wheel: the same bytes from the same commit, here or in CI.

    Its SHA-256 goes into ``<wheel>.sha256`` (``sha256sum`` format) and onto the output.
    """
    version = skill_version()
    if tag is not None and tag != f"ac-ui-v{version}":
        print(f"tag {tag} does not name the package version {version} (ac-ui-v{version})")
        raise typer.Exit(Verdict.WRONG_VERSION)
    try:
        path = uibuild.build_wheel(out)
    except uibuild.BuildError as error:
        print(error)
        raise typer.Exit(Verdict.BUILD_FAILED) from error
    digest = uibuild.sha256_of(path)
    path.with_name(f"{path.name}.sha256").write_text(f"{digest}  {path.name}\n", encoding="utf-8")
    print(f"wrote {path} sha256:{digest}")


if __name__ == "__main__":
    app()
