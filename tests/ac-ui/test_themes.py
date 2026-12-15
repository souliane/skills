"""The named colour themes: one home (build/tokens.css), the same names in Python, and readable text.

Every theme is checked in light and in dark: body text and muted text on the page and on surfaces,
text on the accent, link text, the band's text and the highlight's text at 4.5:1 (WCAG AA), and
the focus ring at 3:1 against the page. The default theme's markup is unchanged.
"""

import re

import pytest
from _ac_ui import BUILD_DIR
from ac_ui import assets
from ac_ui.registry import ComponentError

TOKENS = (BUILD_DIR / "tokens.css").read_text(encoding="utf-8")
BLOCK = re.compile(
    r':root\[data-ui-theme="(?P<name>[a-z]+)"\],\s*:root:has\(meta\[name="ui-theme"\]\[content="(?P=name)"\]\)\s*\{(?P<body>[^}]*)\}'
)
DECLARATION = re.compile(r"--ui-(?P<name>[a-z0-9-]+):\s*(?P<value>[^;]+);")
TEXT = 4.5
NON_TEXT = 3.0
# (foreground, background, minimum): what each theme must keep readable, in both modes.
PAIRS = [
    ("ink", "canvas", TEXT),
    ("ink", "surface", TEXT),
    ("ink", "surface-2", TEXT),
    ("ink-muted", "canvas", TEXT),
    ("ink-muted", "surface", TEXT),
    ("ink-muted", "surface-2", TEXT),
    ("on-accent", "accent", TEXT),
    ("link", "canvas", TEXT),
    ("link", "surface", TEXT),
    ("on-band", "band", TEXT),
    ("on-band-muted", "band", TEXT),
    ("on-highlight", "highlight", TEXT),
    ("band-line", "band", NON_TEXT),
    ("on-band-label", "band", TEXT),
    ("band-link", "band", TEXT),
    ("ok", "surface", TEXT),
    ("warn", "surface", TEXT),
    ("danger", "surface", TEXT),
    ("info", "surface", TEXT),
    ("on-status", "ok", TEXT),
    ("on-status", "danger", TEXT),
    ("on-status", "info", TEXT),
    ("focus", "canvas", NON_TEXT),
    ("focus", "surface", NON_TEXT),
]


def _declarations(body: str) -> dict[str, str]:
    return {m.group("name"): m.group("value").strip() for m in DECLARATION.finditer(body)}


def _palette(theme: str) -> dict[str, str]:
    root = TOKENS[TOKENS.index("/* tokens:start */") : TOKENS.index(" * Named themes")]
    values = _declarations(root)
    for match in BLOCK.finditer(TOKENS):
        if match.group("name") == theme:
            values.update(_declarations(match.group("body")))
    return values


def _colour(palette: dict[str, str], name: str, mode: str) -> str:
    value = palette[name]
    while (ref := re.fullmatch(r"var\(--ui-([a-z0-9-]+)\)", value)) is not None:
        value = palette[ref.group(1)]
    if (pair := re.fullmatch(r"light-dark\((#[0-9a-f]{6}),\s*(#[0-9a-f]{6})\)", value)) is not None:
        value = pair.group(1) if mode == "light" else pair.group(2)
    assert re.fullmatch(r"#[0-9a-f]{6}", value), f"{name} is not a plain colour: {value}"
    return value


def _luminance(hex_colour: str) -> float:
    channels = [int(hex_colour[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast(a: str, b: str) -> float:
    high, low = sorted((_luminance(a), _luminance(b)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def test_the_themes_in_the_stylesheet_are_the_ones_python_offers() -> None:
    assert ("ink", *(match.group("name") for match in BLOCK.finditer(TOKENS))) == assets.THEMES


@pytest.mark.parametrize("mode", ["light", "dark"])
@pytest.mark.parametrize("theme", assets.THEMES)
def test_every_theme_keeps_its_text_readable(theme: str, mode: str) -> None:
    palette = _palette(theme)
    low = [
        f"{fg} on {bg}: {ratio:.2f} < {need}"
        for fg, bg, need in PAIRS
        if (ratio := contrast(_colour(palette, fg, mode), _colour(palette, bg, mode))) < need
    ]
    assert low == []


def test_a_theme_is_picked_in_the_head_and_an_unknown_one_is_refused() -> None:
    head = assets.head("/s", theme="navy")
    assert head.startswith('<meta name="ui-theme" content="navy"><link rel="stylesheet"')
    with pytest.raises(ComponentError, match="no theme 'teal'"):
        assets.head("/s", theme="teal")


def test_without_a_theme_the_head_is_unchanged() -> None:
    assert assets.head("/s") == assets.head("/s", theme="")
    assert "ui-theme" not in assets.head("/s", htmx=True, charts=True)


@pytest.mark.parametrize("mode", ["light", "dark"])
@pytest.mark.parametrize("theme", assets.THEMES)
def test_secondary_text_never_takes_the_accent(theme: str, mode: str) -> None:
    palette = _palette(theme)
    accents = {_colour(palette, name, mode) for name in ("accent", "highlight", "on-band-label")} - {
        _colour(palette, "ink-muted", mode)
    }
    assert _colour(palette, "on-band-muted", mode) not in accents
    assert _colour(palette, "ink-muted", mode) != _colour(palette, "accent", mode)
