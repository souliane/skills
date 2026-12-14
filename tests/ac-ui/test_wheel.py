"""The release wheel is built reproducibly: adopters approve it by its SHA-256.

`cli.py wheel` builds it with the pinned, hash-checked build backend and the last commit's time
as every file date, so CI's release build and a local rebuild of the same commit match byte for
byte. These tests run `uv build`, which fetches the backend once into uv's cache.
"""

import re
import shutil
import subprocess
import tomllib
import zipfile
from pathlib import Path

import pytest
from _ac_ui import BUILD_DIR, SKILL_DIR
from typer.testing import CliRunner

runner = CliRunner()
pytestmark = pytest.mark.skipif(shutil.which("uv") is None, reason="needs uv")


def _build(cli, out: Path) -> Path:
    result = runner.invoke(cli.app, ["wheel", str(out)])
    assert result.exit_code == 0, result.output
    (wheel,) = out.glob("*.whl")
    return wheel


def test_two_builds_of_one_tree_are_the_same_bytes(cli, tmp_path: Path) -> None:
    first = _build(cli, tmp_path / "a")
    second = _build(cli, tmp_path / "b")
    assert first.name == f"ac_ui-{cli.skill_version()}-py3-none-any.whl"
    assert first.read_bytes() == second.read_bytes()


def test_the_sha256_file_names_the_wheel(cli, tmp_path: Path) -> None:
    wheel = _build(cli, tmp_path)
    digest, name = (tmp_path / f"{wheel.name}.sha256").read_text(encoding="utf-8").split()
    assert name == wheel.name
    assert digest == cli.uibuild.sha256_of(wheel)


def test_every_file_date_is_the_given_time(cli, tmp_path: Path) -> None:
    epoch = 1767225600  # 2026-01-01 00:00:00 UTC
    with zipfile.ZipFile(cli.uibuild.build_wheel(tmp_path, epoch=epoch)) as wheel:
        assert {entry.date_time for entry in wheel.infolist()} == {(2026, 1, 1, 0, 0, 0)}


def test_the_time_is_the_last_commits(cli) -> None:
    git = shutil.which("git") or "git"
    shown = subprocess.run(
        [git, "-C", str(SKILL_DIR), "log", "-1", "--format=%ct"], capture_output=True, text=True, check=True
    )
    assert cli.uibuild.commit_time() == int(shown.stdout)


def test_a_build_backend_with_another_hash_is_refused(cli, tmp_path: Path) -> None:
    pinned = (BUILD_DIR / "wheel-constraints.txt").read_text(encoding="utf-8")
    altered = tmp_path / "constraints.txt"
    split = re.match(r"(.*?^hatchling==.*?)(^\S.*)", pinned, re.DOTALL | re.MULTILINE)
    assert split is not None
    backend, rest = split.groups()
    altered.write_text(re.sub(r"sha256:[0-9a-f]{64}", "sha256:" + "0" * 64, backend) + rest, encoding="utf-8")
    with pytest.raises(cli.uibuild.BuildError, match=r"Hash mismatch for `hatchling=="):
        cli.uibuild.build_wheel(tmp_path / "out", constraints=altered)


def test_a_tag_for_another_version_is_refused(cli, tmp_path: Path) -> None:
    result = runner.invoke(cli.app, ["wheel", str(tmp_path), "--tag", "ac-ui-v9.9.9"])
    assert result.exit_code == cli.Verdict.WRONG_VERSION
    assert not list(tmp_path.glob("*.whl"))


def test_the_build_backend_is_pinned_with_hashes_to_one_version() -> None:
    constraints = (BUILD_DIR / "wheel-constraints.txt").read_text(encoding="utf-8")
    pinned = re.search(r"^hatchling==(\S+) \\$", constraints, re.MULTILINE)
    assert pinned is not None
    assert "--hash=sha256:" in constraints
    requires = tomllib.loads((SKILL_DIR / "package" / "pyproject.toml").read_text(encoding="utf-8"))["build-system"]
    assert requires["requires"] == [f"hatchling=={pinned.group(1)}"]


def test_every_documented_wheel_pin_names_the_package_version(cli) -> None:
    pins = [
        (path.name, match.groups())
        for path in sorted(SKILL_DIR.rglob("*.md"))
        for match in re.finditer(r"releases/download/ac-ui-v([^/]+)/ac_ui-([^-]+)-py3-none-any\.whl", path.read_text())
    ]
    assert len(pins) >= 3
    assert {versions for _, versions in pins} == {(cli.skill_version(), cli.skill_version())}


def test_the_release_build_runs_the_cli_from_its_current_lock() -> None:
    uv = shutil.which("uv") or "uv"
    cli_path = SKILL_DIR / "scripts" / "cli.py"
    result = subprocess.run(
        [uv, "lock", "--script", str(cli_path), "--check", "--offline"], capture_output=True, text=True, check=False
    )
    assert result.returncode == 0, result.stderr
    workflow = (SKILL_DIR.parent / ".github" / "workflows" / "ac-ui-release.yml").read_text(encoding="utf-8")
    assert "uv run --locked --script ac-ui/scripts/cli.py wheel dist" in workflow


def test_the_wheel_carries_the_licence_and_its_links(cli, tmp_path: Path) -> None:
    with zipfile.ZipFile(_build(cli, tmp_path)) as wheel:
        names = wheel.namelist()
        licence = next(name for name in names if name.endswith("licenses/LICENSE"))
        assert wheel.read(licence) == (SKILL_DIR.parent / "LICENSE").read_bytes()
        metadata = wheel.read(next(name for name in names if name.endswith(".dist-info/METADATA"))).decode()
    assert "License-Expression: MIT" in metadata
    assert "License-File: LICENSE" in metadata
    assert "Project-URL: Repository, https://github.com/souliane/skills" in metadata
    assert "Project-URL: Documentation, https://github.com/souliane/skills/blob/main/ac-ui/SKILL.md" in metadata
    assert "](../" not in metadata  # the README's links work on any page that shows the metadata


def test_the_package_licence_is_the_repositorys() -> None:
    licence = SKILL_DIR / "package" / "LICENSE"
    assert licence.is_symlink()  # one home: the repository's LICENSE
    assert licence.read_bytes() == (SKILL_DIR.parent / "LICENSE").read_bytes()
