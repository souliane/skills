"""A project pins ac-ui by vendoring a stamped copy and checking it in CI.

The stamp is one header line: the kit's version and the SHA-256 of the body.
`check` has to tell apart a missing file, an unstamped one, a hand-edited one
and one on another version, each with its own exit code.
"""

import inspect
import re
import tomllib
from pathlib import Path

import pytest
from _ac_ui import SKILL_DIR, STATIC_DIR
from ac_ui import fragments
from typer.testing import CliRunner

runner = CliRunner()


@pytest.fixture
def vendored(cli, tmp_path: Path) -> Path:
    target = tmp_path / "static" / "ac-ui"
    result = runner.invoke(cli.app, ["vendor", str(target)])
    assert result.exit_code == 0, result.output
    return target


class TestVendor:
    def test_it_writes_the_core_files_into_a_new_folder(self, vendored: Path) -> None:
        assert sorted(p.name for p in vendored.iterdir()) == [
            "ac-ui-templates.html",
            "ac-ui-theme.js",
            "ac-ui.css",
            "ac-ui.js",
        ]

    def test_charts_adds_the_optional_files(self, cli, tmp_path: Path) -> None:
        assert runner.invoke(cli.app, ["vendor", str(tmp_path), "--charts"]).exit_code == 0
        assert sorted(p.name for p in tmp_path.iterdir()) == [
            "ac-ui-charts.js",
            "ac-ui-templates.html",
            "ac-ui-theme.js",
            "ac-ui.css",
            "ac-ui.js",
        ]

    def test_the_templates_are_the_generated_fragments_under_an_html_header(self, vendored: Path) -> None:
        header, _, body = (vendored / "ac-ui-templates.html").read_text(encoding="utf-8").partition("\n")
        assert header.startswith("<!-- ac-ui ")
        assert header.endswith(" -->")
        assert body == fragments.templates()

    def test_the_body_is_the_asset_byte_for_byte(self, vendored: Path) -> None:
        for name in ("ac-ui.css", "ac-ui.js"):
            header, _, body = (vendored / name).read_bytes().partition(b"\n")
            assert body == (STATIC_DIR / name).read_bytes()
            assert header.startswith(b"/* ac-ui ")

    def test_the_header_names_the_skill_version(self, cli, vendored: Path) -> None:
        header = (vendored / "ac-ui.css").read_text(encoding="utf-8").splitlines()[0]
        assert f"ac-ui {cli.skill_version()} sha256:" in header

    def test_vendoring_twice_gives_the_same_bytes(self, cli, vendored: Path) -> None:
        before = (vendored / "ac-ui.js").read_bytes()
        assert runner.invoke(cli.app, ["vendor", str(vendored)]).exit_code == 0
        assert (vendored / "ac-ui.js").read_bytes() == before


class TestCheck:
    def test_a_fresh_copy_passes(self, cli, vendored: Path) -> None:
        result = runner.invoke(cli.app, ["check", str(vendored)])
        assert result.exit_code == 0, result.output
        assert "unchanged" in result.output

    def test_the_pinned_version_passes(self, cli, vendored: Path) -> None:
        result = runner.invoke(cli.app, ["check", str(vendored), "--version", cli.skill_version()])
        assert result.exit_code == 0, result.output

    def test_a_hand_edit_fails_as_edited(self, cli, vendored: Path) -> None:
        css = vendored / "ac-ui.css"
        css.write_bytes(css.read_bytes() + b".mine { color: red; }\n")
        result = runner.invoke(cli.app, ["check", str(vendored)])
        assert result.exit_code == cli.Verdict.EDITED
        assert "ac-ui.css: differs from ac-ui" in result.output

    def test_another_version_fails_as_wrong_version(self, cli, vendored: Path) -> None:
        result = runner.invoke(cli.app, ["check", str(vendored), "--version", "9.9.9"])
        assert result.exit_code == cli.Verdict.WRONG_VERSION
        assert "expected 9.9.9" in result.output

    def test_a_missing_file_fails_as_missing(self, cli, vendored: Path) -> None:
        (vendored / "ac-ui.css").unlink()
        result = runner.invoke(cli.app, ["check", str(vendored)])
        assert result.exit_code == cli.Verdict.MISSING

    def test_charts_are_required_only_when_asked(self, cli, vendored: Path) -> None:
        assert runner.invoke(cli.app, ["check", str(vendored)]).exit_code == 0
        result = runner.invoke(cli.app, ["check", str(vendored), "--charts"])
        assert result.exit_code == cli.Verdict.MISSING
        assert "ac-ui-charts.js: missing" in result.output

    def test_present_chart_files_are_checked(self, cli, tmp_path: Path) -> None:
        assert runner.invoke(cli.app, ["vendor", str(tmp_path), "--charts"]).exit_code == 0
        js = tmp_path / "ac-ui-charts.js"
        js.write_bytes(js.read_bytes() + b"// local change\n")
        assert runner.invoke(cli.app, ["check", str(tmp_path)]).exit_code == cli.Verdict.EDITED

    def test_the_script_is_required_only_when_a_page_names_it(self, cli, vendored: Path, tmp_path: Path) -> None:
        (vendored / "ac-ui.js").unlink()
        (vendored / "ac-ui-theme.js").unlink()
        static = tmp_path / "static.html"
        static.write_text('<link rel="stylesheet" href="/static/ac-ui/ac-ui.css">', encoding="utf-8")
        assert runner.invoke(cli.app, ["check", str(vendored), str(static)]).exit_code == 0
        scripted = tmp_path / "scripted.html"
        scripted.write_text('<script type="module" src="/static/ac-ui/ac-ui.js"></script>', encoding="utf-8")
        result = runner.invoke(cli.app, ["check", str(vendored), str(scripted)])
        assert result.exit_code == cli.Verdict.MISSING
        assert "ac-ui.js: missing" in result.output

    def test_the_theme_line_is_required_only_when_a_page_names_it(self, cli, vendored: Path, tmp_path: Path) -> None:
        (vendored / "ac-ui-theme.js").unlink()
        assert runner.invoke(cli.app, ["check", str(vendored)]).exit_code == 0
        plain = tmp_path / "plain.html"
        plain.write_text('<link rel="stylesheet" href="/static/ac-ui/ac-ui.css">', encoding="utf-8")
        assert runner.invoke(cli.app, ["check", str(vendored), str(plain)]).exit_code == 0
        themed = tmp_path / "themed.html"
        themed.write_text('<script src="/static/ac-ui/ac-ui-theme.js"></script>', encoding="utf-8")
        result = runner.invoke(cli.app, ["check", str(vendored), str(plain), str(themed)])
        assert result.exit_code == cli.Verdict.MISSING
        assert "ac-ui-theme.js: missing" in result.output

    def test_an_edited_templates_file_fails_as_edited(self, cli, vendored: Path) -> None:
        page = vendored / "ac-ui-templates.html"
        page.write_text(page.read_text(encoding="utf-8").replace("card-title", "title"), encoding="utf-8")
        assert runner.invoke(cli.app, ["check", str(vendored)]).exit_code == cli.Verdict.EDITED

    def test_a_plain_copy_without_header_fails_as_unstamped(self, cli, vendored: Path) -> None:
        (vendored / "ac-ui.css").write_bytes((STATIC_DIR / "ac-ui.css").read_bytes())
        result = runner.invoke(cli.app, ["check", str(vendored)])
        assert result.exit_code == cli.Verdict.NO_HEADER


class TestSkillVersion:
    def test_the_version_is_static_in_pyproject(self, cli) -> None:
        project = tomllib.loads((SKILL_DIR / "package" / "pyproject.toml").read_text(encoding="utf-8"))["project"]
        assert "version" not in project.get("dynamic", [])
        assert project["version"] == cli.skill_version()

    def test_the_frontmatter_states_the_same_version(self, cli) -> None:
        assert cli.frontmatter_version() == cli.skill_version()

    def test_a_skill_without_version_is_an_error(self, cli, tmp_path: Path) -> None:
        skill_md = tmp_path / "SKILL.md"
        skill_md.write_text("---\nname: x\n---\n", encoding="utf-8")
        with pytest.raises(ValueError, match=r"no metadata\.version"):
            cli.frontmatter_version(skill_md)


class TestCatalogue:
    def test_it_writes_the_pages_and_the_files_they_link(self, cli, tmp_path: Path) -> None:
        result = runner.invoke(cli.app, ["catalogue", str(tmp_path)])
        assert result.exit_code == 0, result.output
        index = (tmp_path / "index.html").read_text(encoding="utf-8")
        assert '<link rel="stylesheet" href="static/ac_ui/ac-ui.css">' in index
        assert (tmp_path / "static" / "ac_ui" / "ac-ui.css").is_file()
        assert "hx-get" in (tmp_path / "survival.html").read_text(encoding="utf-8")


class TestReference:
    def test_the_components_reference_is_current(self, cli) -> None:
        result = runner.invoke(cli.app, ["docs", "--check"])
        assert result.exit_code == 0, result.output

    def test_every_component_is_in_it_with_its_parameters(self) -> None:
        import uidocs  # ruff: ignore[import-outside-top-level] - the scripts folder is on the path
        from ac_ui.registry import REGISTRY  # ruff: ignore[import-outside-top-level]

        text = uidocs.render_reference()
        for component in REGISTRY.values():
            assert f"### `{component.name}` (" in text
            assert inspect.getdoc(component.build), f"{component.name} has no docstring"


def test_every_component_is_shown_in_the_catalogue() -> None:
    import uicatalogue  # ruff: ignore[import-outside-top-level] - the scripts folder is on the path
    from ac_ui.registry import REGISTRY  # ruff: ignore[import-outside-top-level]

    templates = " ".join(path.read_text(encoding="utf-8") for path in uicatalogue.CATALOGUE_DIR.glob("*.html"))
    python = (SKILL_DIR / "scripts" / "uicatalogue.py").read_text(encoding="utf-8")
    shown = {
        name
        for name in REGISTRY
        if re.search(rf"{{% ac_{name}\b", templates) or re.search(rf'render\(\s*"{name}"', python)
    }
    assert set(REGISTRY) - shown == set()


def test_the_changelog_has_an_entry_for_this_version_and_1_0_0_lists_every_rename(cli) -> None:
    result = runner.invoke(cli.app, ["changelog"])
    assert result.exit_code == 0, result.output
    assert result.output.strip()
    first_release = runner.invoke(cli.app, ["changelog", "--version", "1.0.0"]).output
    for renamed in ("numeric_columns", "primary_column", "code_columns", "height", "max_lines", "page_count",
                    "active", "submits", "bulk_action", "hidden_fields"):  # fmt: skip
        assert f"`{renamed}" in first_release
    assert runner.invoke(cli.app, ["changelog", "--version", "9.9.9"]).exit_code == cli.Verdict.MISSING
