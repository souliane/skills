"""The skill is written for one version of Pi Roam, says so everywhere, and can tell when it is out of date."""

import importlib.util
import json
import re
from pathlib import Path

import pytest
from typer.testing import CliRunner

SKILL = Path(__file__).resolve().parents[2] / "ac-pi-roam-plugins"
PAGES = sorted(SKILL.rglob("*.md"))

_spec = importlib.util.spec_from_file_location("pi_roam_plugins_cli", SKILL / "scripts" / "cli.py")
assert _spec is not None
assert _spec.loader is not None
cli = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cli)


def _version_in_head() -> str:
    _, head, _ = (SKILL / "SKILL.md").read_text(encoding="utf-8").split("---\n", 2)
    found = re.search(r"^compatibility: Checked against Pi Roam (\d+\.\d+\.\d+)\.", head, re.MULTILINE)
    assert found is not None
    return found[1]


class TestOneVersion:
    def test_the_text_opens_with_the_version_of_the_head(self) -> None:
        _, _, text = (SKILL / "SKILL.md").read_text(encoding="utf-8").split("---\n", 2)
        first = next(line for line in text.splitlines() if line and not line.startswith("#"))

        assert first.startswith(f"Checked against Pi Roam {_version_in_head()}.")

    @pytest.mark.parametrize("page", PAGES, ids=lambda page: page.name)
    def test_no_page_names_or_links_another_version(self, page: Path) -> None:
        text = page.read_text(encoding="utf-8")

        assert set(re.findall(r"\b\d+\.\d+\.\d+\b", text.split("---\n", 2)[-1])) <= {_version_in_head()}
        links = re.findall(r"https://github\.com/earendil-works/pi/(?:blob|tree)/([^/]+)/", text)
        assert set(links) <= {f"v{_version_in_head()}"}


DECLARED = "export declare const ThingsList: 1, Meter: 1, SessionControl: 1, until: 1;\nexport type Ctx = 1;\n"
EXPORTS = {
    "./v1": {"types": "./dist/index.d.ts"},
    "./v1/server": {"types": "./dist/index.d.ts"},
    "./v1/*": {"types": "./dist/plugins/*.d.ts"},
}


@pytest.fixture
def pi_roam(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """An installed Pi Roam that has all the skill names, and a skill of one page."""
    skill = tmp_path / "skill"
    (skill / "references").mkdir(parents=True)
    link = "https://github.com/earendil-works/pi/blob/v1.2.3/apps/roam/docs/data.md#a-table-evolvetable"
    page = (
        f"Checked against Pi Roam 1.2.3.\n\nTake `ThingsList` (`/v1`), see [there]({link}).\n"
        "Send with `SessionControl` (`/v1/sessions`), not with `Intl.RelativeTimeFormat`.\n"
        'Name it `"pi.mcp.files" as KindName`, and draw it with `Meter`.\n\n'
        '```ts\nimport { type Ctx, until } from "@earendil-works/pi-roam/v1/server";\n```\n'
    )
    (skill / "SKILL.md").write_text(page, encoding="utf-8")
    monkeypatch.setattr(cli, "SKILL", skill)
    root = tmp_path / "work" / "node_modules" / "@earendil-works" / "pi-roam"
    (root / "docs").mkdir(parents=True)
    (root / "dist").mkdir()
    (root / "package.json").write_text(json.dumps({"version": "1.2.3", "exports": EXPORTS}), encoding="utf-8")
    (root / "docs" / "data.md").write_text("# Data\n\n## A table: `evolveTable`\n", encoding="utf-8")
    (root / "dist" / "index.d.ts").write_text(DECLARED, encoding="utf-8")
    (root / "dist" / "plugins").mkdir()
    (root / "dist" / "plugins" / "sessions.d.ts").touch()
    (root / "plugins" / "mcp").mkdir(parents=True)
    (root / "plugins" / "mcp" / "README.md").write_text("The kind `pi.mcp.files`.\n", encoding="utf-8")
    monkeypatch.chdir(root.parents[2])
    return root


def _check(*args: str) -> tuple[int, str]:
    result = CliRunner().invoke(cli.app, ["check", *args])
    return result.exit_code, result.output


class TestCheck:
    def test_all_is_there(self, pi_roam: Path) -> None:
        code, said = _check("--package", str(pi_roam))

        assert code == 0
        assert "Pi Roam 1.2.3 is installed; this skill was checked against 1.2.3." in said

    def test_finds_the_package_from_a_folder_below(self, pi_roam: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        plugin = pi_roam.parents[2] / "plugins" / "polls"
        plugin.mkdir(parents=True)
        monkeypatch.chdir(plugin)

        assert _check()[0] == 0

    def test_says_which_version_is_installed(self, pi_roam: Path) -> None:
        (pi_roam / "package.json").write_text(json.dumps({"version": "1.3.0", "exports": EXPORTS}), encoding="utf-8")

        assert "Pi Roam 1.3.0 is installed; this skill was checked against 1.2.3." in _check()[1]

    @pytest.mark.parametrize("name", ["ThingsList", "Meter", "until", "Ctx"])
    def test_a_name_that_is_gone(self, pi_roam: Path, name: str) -> None:
        (pi_roam / "dist" / "index.d.ts").write_text(DECLARED.replace(name, "Other"), encoding="utf-8")

        code, said = _check()

        assert code == 1
        assert f"gone: `{name}` (SKILL.md)" in said

    def test_an_entry_point_that_is_gone(self, pi_roam: Path) -> None:
        about = {"version": "1.2.3", "exports": {key: EXPORTS[key] for key in ("./v1", "./v1/*")}}
        (pi_roam / "package.json").write_text(json.dumps(about), encoding="utf-8")

        code, said = _check()

        assert code == 1
        assert "gone: /v1/server (SKILL.md)" in said

    def test_a_plugins_entry_point_that_is_gone(self, pi_roam: Path) -> None:
        (pi_roam / "dist" / "plugins" / "sessions.d.ts").unlink()

        code, said = _check()

        assert code == 1
        assert "gone: /v1/sessions (SKILL.md)" in said

    def test_a_kind_that_is_gone(self, pi_roam: Path) -> None:
        (pi_roam / "plugins" / "mcp" / "README.md").write_text("The kind `pi.mcp.files-store`.\n", encoding="utf-8")

        code, said = _check()

        assert code == 1
        assert 'gone: "pi.mcp.files" (SKILL.md)' in said

    def test_a_heading_that_is_gone(self, pi_roam: Path) -> None:
        (pi_roam / "docs" / "data.md").write_text("# Data\n\n## Tables\n", encoding="utf-8")

        code, said = _check()

        assert code == 1
        assert "gone: docs/data.md#a-table-evolvetable (SKILL.md)" in said

    def test_a_document_that_is_gone(self, pi_roam: Path) -> None:
        (pi_roam / "docs" / "data.md").unlink()

        assert "gone: docs/data.md (SKILL.md)" in _check()[1]

    @pytest.mark.usefixtures("pi_roam")
    def test_no_pi_roam_is_no_success(self, tmp_path: Path) -> None:
        assert _check("--package", str(tmp_path))[0] == 2
