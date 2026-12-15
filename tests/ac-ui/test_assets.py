"""Pins on the stylesheet sources, the built bundle and the scripts that a reviewer could miss in a diff.

Every theme value has one home: the block between `tokens:start` and
`tokens:end` in build/tokens.css. The daisyUI theme and the Django admin
mapping only point at those tokens. The built CSS keeps its licence notices,
names no machine path, stays under its size budget, and holds every class the
components use. The scripts never reach the network and never move anything
by themselves.
"""

import re

import pytest
from _ac_ui import BUILD_DIR, SKILL_DIR, STATIC_DIR

TOKENS = (BUILD_DIR / "tokens.css").read_text(encoding="utf-8")
INPUT = (BUILD_DIR / "input.css").read_text(encoding="utf-8")
SOURCES = {name: (BUILD_DIR / name).read_text(encoding="utf-8") for name in ("input.css", "extras.css", "admin.css")}
BUNDLE = (STATIC_DIR / "ac-ui.css").read_text(encoding="utf-8")
ADMIN_BUNDLE = (STATIC_DIR / "ac-ui-admin.css").read_text(encoding="utf-8")
JS = (STATIC_DIR / "ac-ui.js").read_text(encoding="utf-8")
CHARTS_JS = (STATIC_DIR / "ac-ui-charts.js").read_text(encoding="utf-8")
README = (SKILL_DIR / "README.md").read_text(encoding="utf-8")
COLOUR_LITERAL = re.compile(r"#[0-9a-fA-F]{3,8}\b|\b(?:rgba?|hsla?|oklch|oklab|lab|lch)\(")
SVG_NAMESPACE = "http://www.w3.org/2000/svg"
NOTICE = re.compile(r"/\*!.*?\*/", re.DOTALL)
# A ratchet: the bundle may shrink, never grow past this without a reason in the commit.
CSS_BUDGET = 150_000
ADMIN_BUDGET = 8_000
DAISY_COLOURS = [
    f"--color-{name}{suffix}"
    for name in ("primary", "secondary", "accent", "neutral", "info", "success", "warning", "error")
    for suffix in ("", "-content")
] + ["--color-base-100", "--color-base-200", "--color-base-300", "--color-base-content"]


def _outside_tokens(css: str) -> str:
    head, _, rest = css.partition("/* tokens:start */")
    _, _, tail = rest.partition("/* tokens:end */")
    assert rest, "the tokens:start marker is gone"
    assert tail, "the tokens:end marker is gone"
    return head + tail


class TestOneHomeForTheme:
    def test_no_colour_literal_outside_the_token_block(self) -> None:
        assert COLOUR_LITERAL.findall(_outside_tokens(TOKENS)) == []

    @pytest.mark.parametrize("name", sorted(SOURCES))
    def test_the_other_sources_carry_no_colour_and_define_no_token(self, name: str) -> None:
        assert COLOUR_LITERAL.findall(SOURCES[name]) == []
        assert re.findall(r"--ui-[\w-]+\s*:", SOURCES[name]) == []

    def test_the_checker_sees_a_stray_colour(self) -> None:
        assert COLOUR_LITERAL.findall(_outside_tokens(TOKENS + "\n.x { color: #ff0000; }\n")) == ["#ff0000"]

    @pytest.mark.parametrize("variable", DAISY_COLOURS)
    def test_every_daisyui_colour_points_at_a_token(self, variable: str) -> None:
        assert re.search(rf"{re.escape(variable)}:\s*var\(--ui-[\w-]+\);", INPUT), variable

    def test_the_theme_is_flat_and_square_enough(self) -> None:
        assert "--depth: 0;" in INPUT
        assert "--noise: 0;" in INPUT
        assert "themes: false;" in INPUT

    def test_both_bundles_carry_the_same_token_block(self) -> None:
        tokens = re.search(r":root\{color-scheme:light dark;--ui-canvas:[^}]*\}", BUNDLE)
        assert tokens
        assert tokens.group(0) in ADMIN_BUNDLE


class TestBundle:
    def test_the_licence_notices_are_kept(self) -> None:
        assert "tailwindcss v4.3.5 | MIT License" in BUNDLE
        assert "daisyUI 5.8.3" in BUNDLE

    @pytest.mark.parametrize("text", [BUNDLE, ADMIN_BUNDLE], ids=["ac-ui", "admin"])
    def test_no_machine_path_and_no_remote_url(self, text: str) -> None:
        body = NOTICE.sub("", text).replace(SVG_NAMESPACE, "")
        assert re.findall(r"/Users/|/home/|/tmp/|[A-Z]:\\\\", body) == []
        assert re.findall(r"https?://|@import|(?<!=')url\((?![\"']?data:)", body) == []

    def test_the_admin_bundle_has_no_preflight_and_no_daisyui(self) -> None:
        assert "daisyUI" not in ADMIN_BUNDLE
        assert ".btn" not in ADMIN_BUNDLE
        assert "--body-bg:var(--ui-canvas)" in ADMIN_BUNDLE

    @pytest.mark.parametrize(
        ("text", "budget"), [(BUNDLE, CSS_BUDGET), (ADMIN_BUNDLE, ADMIN_BUDGET)], ids=["ac-ui", "admin"]
    )
    def test_the_bundle_stays_under_its_budget(self, text: str, budget: int) -> None:
        assert len(text.encode()) <= budget

    def test_the_bundle_ends_with_one_newline(self) -> None:
        assert BUNDLE.endswith("}\n")
        assert not BUNDLE.endswith("\n\n")


# Classes that only name a part for tests and project selectors; they carry no style.
HOOK_CLASSES = frozenset(
    {
        "ac-field-check",
        "ac-health-main",
        "ac-join",
        "ac-log-info",
        "ac-negative",
        "ac-offline",
        "ac-page-head-text",
        "ac-upload",
        "ac-walker",
        "ac-deck-body",
        "ac-deck-doc",
        "ac-deck-end",
        "ac-poll",
        "ac-doc-pages",
        "ac-upload-form",
    }
)


class TestEveryClassIsBuilt:
    """A class the components or the catalogue use but the bundle lacks would fail silently."""

    def test_every_class_in_the_catalogue_exists_in_the_bundle(self, tmp_path) -> None:
        import uicatalogue  # ruff: ignore[import-outside-top-level] - needs the package on the path

        uicatalogue.render_catalogue(tmp_path)
        html = "".join((tmp_path / name).read_text(encoding="utf-8") for name in uicatalogue.PAGES)
        html += JS + CHARTS_JS
        used = {c for attr in re.findall(r'class="([^"]+)"', html) for c in attr.split()}
        used |= set(re.findall(r'class: "([\w-]+)"', JS + CHARTS_JS))
        selectors = NOTICE.sub("", BUNDLE).replace("\\:", ":").replace("\\/", "/")
        missing = sorted(c for c in used if "{" not in c and not re.search(rf"\.{re.escape(c)}(?![\w-])", selectors))
        assert sorted(set(missing) - HOOK_CLASSES) == []


class TestScripts:
    @pytest.mark.parametrize("text", [JS, CHARTS_JS.replace(SVG_NAMESPACE, "")], ids=["js", "charts-js"])
    def test_no_remote_url(self, text: str) -> None:
        assert re.findall(r"https?://|//[a-z0-9.-]+\.[a-z]{2,}/", text) == []

    @pytest.mark.parametrize("text", [JS, CHARTS_JS], ids=["js", "charts-js"])
    def test_the_scripts_load_nothing(self, text: str) -> None:
        assert re.findall(r"\bfetch\(|XMLHttpRequest|import\(|sendBeacon|WebSocket", text) == []

    @pytest.mark.parametrize("text", [JS, CHARTS_JS], ids=["js", "charts-js"])
    def test_no_repeating_timer_and_no_markup_from_strings(self, text: str) -> None:
        assert "setInterval" not in text
        assert re.findall(r"\.innerHTML\s*=|insertAdjacentHTML|outerHTML\s*=", text) == []

    def test_the_only_timer_removes_a_toast(self) -> None:
        assert re.findall(r"setTimeout\([^;]*;", JS + CHARTS_JS) == ["setTimeout(() => node.remove(), ms);"]

    def test_the_theme_uses_django_admins_key_and_values(self) -> None:
        assert 'const THEME_KEY = "theme";' in JS
        assert 'const THEMES = ["auto", "light", "dark"];' in JS

    @pytest.mark.parametrize(("text", "limit"), [(JS, 1100), (CHARTS_JS, 400)], ids=["js", "charts-js"])
    def test_files_stay_manageable(self, text: str, limit: int) -> None:
        assert text.count("\n") <= limit


class TestGallery:
    def test_the_readme_shows_exactly_the_catalogues_screenshots(self) -> None:
        import uicatalogue  # ruff: ignore[import-outside-top-level] - needs the package on the path

        linked = re.findall(r"\]\((https://[^)\s]+\.png)\)", README)
        expected = [uicatalogue.SCREENSHOT_URL.format(name=shot.name) for shot in uicatalogue.SCREENSHOTS]
        assert sorted(linked) == sorted(expected)

    def test_no_screenshot_is_kept_in_the_main_tree(self) -> None:
        assert "ac-ui/assets/screenshots/" in (SKILL_DIR.parent / ".gitignore").read_text(encoding="utf-8")
