"""The opt-in `ac-ui-check` hook blocks clear duplication only, and never a missing component.

Each rule has planted cases that fail and the ordinary cases next to them that
must pass: a project's own layout CSS, `#id` selectors and `href="#..."` links,
tokens through var(), colours in the brand file, placing a component in a
grid, and local components (which are only listed).
"""

import importlib.util
import re
import sys
from pathlib import Path
from types import ModuleType

import pytest
from _ac_ui import SKILL_DIR

REPO = SKILL_DIR.parent


def _load() -> ModuleType:
    spec = importlib.util.spec_from_file_location("ui_check", SKILL_DIR / "rules" / "ui_check.py")
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["ui_check"] = module
    spec.loader.exec_module(module)
    return module


ui_check = _load()


def _run(tmp_path: Path, files: dict[str, str], *, brand: str = "") -> tuple[int, list[str], list[str]]:
    paths = []
    for name, text in files.items():
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        paths.append(str(path))
    brands = {str(tmp_path / brand)} if brand else set()
    findings, local, unreadable = ui_check.check_files(paths, brands)
    argv = [*(["--brand", str(tmp_path / brand)] if brand else []), *paths]
    code = ui_check.main(argv)
    assert unreadable == []
    return code, [f.message for f in findings], [f.message for f in local]


class TestComponentClasses:
    def test_they_come_from_the_package(self) -> None:
        owned = ui_check.component_classes()
        expected = {"btn", "btn-primary", "badge", "alert", "card", "modal", "modal-box", "table", "tabs", "tab"}
        expected |= {"menu", "dock", "stat", "steps", "join", "input", "select", "toast", "ac-deck", "ac-card"}
        assert expected <= owned

    def test_layout_utilities_and_tone_names_are_not_component_classes(self) -> None:
        owned = ui_check.component_classes()
        assert {"w-full", "sr-only", "ok", "danger", "primary", "ac-delta-"} & owned == set()


class TestColours:
    @pytest.mark.parametrize(
        "value",
        [
            "#c00",
            "#1a2b3c",
            "#1a2b3c80",
            "rgb(10 20 30)",
            "rgba(0,0,0,.5)",
            "hsl(200 50% 40%)",
            "oklch(60% .1 200)",
            "rebeccapurple",
            "Red",
        ],
    )
    def test_a_colour_in_a_project_stylesheet_fails(self, tmp_path: Path, value: str) -> None:
        code, found, _ = _run(tmp_path, {"app.css": f".price {{ color: {value}; }}\n"})
        assert code == 1
        assert found
        assert "colour" in found[0]

    @pytest.mark.parametrize(
        "css",
        [
            ".price { color: var(--ui-ink); background: transparent; border-color: currentcolor; }",
            ".price { color: inherit; outline: 2px solid var(--ui-focus); }",
            "#orders-panel { display: grid; gap: 1rem; }",
            ".hero { background: url(#gradient) no-repeat; content: '#fff'; }",
            "/* was #c00 */ .x { margin: 0 auto; }",
            ".label { font-family: var(--ui-font); width: var(--brand-red-width); }",
        ],
    )
    def test_tokens_ids_strings_and_comments_pass(self, tmp_path: Path, css: str) -> None:
        assert _run(tmp_path, {"app.css": css})[:2] == (0, [])

    def test_the_brand_file_may_hold_colours(self, tmp_path: Path) -> None:
        css = ":root { --ui-accent: light-dark(#7a5a12, #e0b25a); --ui-font: 'Project Sans', system-ui; }"
        assert _run(tmp_path, {"static/brand.css": css}, brand="static/brand.css")[:2] == (0, [])

    def test_the_same_colours_fail_in_another_file(self, tmp_path: Path) -> None:
        css = ":root { --ui-accent: #7a5a12; }"
        code, found, _ = _run(tmp_path, {"static/brand.css": "", "static/app.css": css}, brand="static/brand.css")
        assert code == 1
        assert "#7a5a12" in found[0]

    def test_inline_styles_and_style_blocks_in_templates_are_checked(self, tmp_path: Path) -> None:
        html = '<p style="color: #c00">x</p>\n<style>.x { background: navy; }</style>\n'
        code, found, _ = _run(tmp_path, {"page.html": html})
        assert code == 1
        assert len(found) == 2

    def test_links_ids_and_template_tags_in_templates_pass(self, tmp_path: Path) -> None:
        html = '<a href="#add">Add</a><div id="fade" style="{{ style }}; width: 50%">{% ac_badge "Red" %}</div>'
        assert _run(tmp_path, {"page.html": html})[:2] == (0, [])


class TestRestyledComponents:
    @pytest.mark.parametrize(
        "css",
        [
            ".btn { background: var(--brand); }",
            ".toolbar .btn-primary:hover { opacity: .8; }",
            ".ac-card { padding: 0; }",
            ".my-link, .badge { font-weight: 700; }",
            "@media (min-width: 40rem) { .modal-box { max-width: 50rem; } }",
            ".page { .tabs { border: 0; } }",
        ],
    )
    def test_restyling_an_ac_ui_class_fails(self, tmp_path: Path, css: str) -> None:
        code, found, _ = _run(tmp_path, {"app.css": css})
        assert code == 1
        assert "restyles ac-ui's" in found[0]

    @pytest.mark.parametrize(
        "css",
        [
            ".toolbar .btn { margin-inline-start: auto; }",
            ".layout > .ac-card { grid-column: span 2; align-self: start; }",
            ".btn .icon { width: 1rem; }",
            ".orders-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 1rem; }",
            ".page-intro { margin-block: 2rem; max-width: 60ch; }",
            "button.price-tag { padding: 0.25rem; }",
        ],
    )
    def test_placing_components_and_styling_the_projects_own_classes_pass(self, tmp_path: Path, css: str) -> None:
        assert _run(tmp_path, {"app.css": css})[:2] == (0, [])


class TestLocalComponents:
    def test_local_components_are_listed_and_never_fail(self, tmp_path: Path) -> None:
        files = {
            "page.html": '<div class="price-tag" data-ui-local="price-tag">12.00</div>',
            "app.css": "/* ac-ui-local: price-tag */\n.price-tag { display: inline-flex; gap: 0.25rem; }",
        }
        code, found, local = _run(tmp_path, files)
        assert code == 0
        assert found == []
        assert local == ["price-tag", "price-tag"]

    def test_the_report_says_they_are_candidates(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        page = tmp_path / "page.html"
        page.write_text('<div data-ui-local="price-tag"></div>', encoding="utf-8")
        assert ui_check.main([str(page)]) == 0
        assert "candidates to move into ac-ui (not an error)" in capsys.readouterr().out


class TestHookContract:
    def test_the_hook_is_published_and_points_at_the_script(self) -> None:
        text = (REPO / ".pre-commit-hooks.yaml").read_text(encoding="utf-8")
        block = text[text.index("- id: ac-ui-check") :]
        entry = re.search(r"^\s+entry: (\S+)$", block, re.MULTILINE)
        assert entry
        assert entry.group(1) == "ac-ui/rules/ui_check.py"
        assert re.search(r"^\s+language: script$", block, re.MULTILINE)
        assert (REPO / entry.group(1)).stat().st_mode & 0o111

    def test_a_file_that_is_not_text_exits_2(self, tmp_path: Path) -> None:
        blob = tmp_path / "logo.html"
        blob.write_bytes(b"\xff\xfe\x00")
        assert ui_check.main([str(blob)]) == 2

    def test_the_findings_name_the_line(self, tmp_path: Path) -> None:
        css = tmp_path / "app.css"
        css.write_text(".a { margin: 0; }\n\n.b {\n  color: #c00;\n}\n", encoding="utf-8")
        findings, _, _ = ui_check.check_files([str(css)], set())
        assert [f.line for f in findings] == [4]
