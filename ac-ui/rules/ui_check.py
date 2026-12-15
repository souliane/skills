#!/usr/bin/env python3
"""prek hook for projects that adopted ac-ui: block clear duplication, report local components.

Opt-in: a project adds the ``ac-ui-check`` hook only once it uses ac-ui. It
fails (exit 1) on two kinds of duplication, and nothing else:

Colours: a colour written in the project's CSS or templates (hex, ``rgb()``,
``hsl()``, ``oklch()`` and the other colour functions, or a named colour)
outside its brand file(s), given with ``--brand``. Colours belong in the
``--ui-*`` tokens the brand file sets.

Restyled components: a project rule that restyles one of ac-ui's own component
classes (``btn``, ``badge``, ``alert``, ``card``, ``modal``, ``table``,
``tabs``, the ``ac-*`` extras ...). The list is read from the component
templates and class maps in the ac-ui package, so it has one home. Placing a
component is fine: a rule that only sets margins, grid or flex placement,
order or alignment on it passes.

It never fails on a missing component. A project may build its own, marked
``data-ui-local="<name>"`` in a template or ``/* ac-ui-local: <name> */`` in a
stylesheet; the hook lists those as candidates to move into ac-ui and exits 0.
Layout CSS for the project's own classes (grid, flex, margins) always passes.

Usage (wired from ``.pre-commit-hooks.yaml``)::

    ui_check.py [--brand static/app/brand.css ...] <file> [...]

Exit codes: 0 clean (candidates may be listed), 1 duplication found,
2 a file could not be read.
"""

import ast
import re
import sys
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path

PACKAGE = Path(__file__).resolve().parents[1] / "package" / "src" / "ac_ui"
TEMPLATES = PACKAGE / "templates" / "ac_ui"
COMPONENTS = PACKAGE / "components"
SCRIPTS = (PACKAGE / "static" / "ac_ui" / "ac-ui.js", PACKAGE / "static" / "ac_ui" / "ac-ui-charts.js")
CSS_SUFFIXES = frozenset({".css"})

# Layout utilities the components use; they are not component classes.
UTILITY = re.compile(
    r"^(?:w|h|min-w|max-w|m[trblxy]?|p[trblxy]?|gap(?:-[xy])?|grid-cols|col-span|text|items|justify)-"
    r"|^(?:flex|grid|block|inline|inline-flex|hidden|contents|sr-only|not-sr-only|grow|shrink-0)$"
)
# Properties that place a component in a page's layout without restyling it.
PLACEMENT = frozenset({
    "margin", "margin-top", "margin-right", "margin-bottom", "margin-left",
    "margin-block", "margin-block-start", "margin-block-end",
    "margin-inline", "margin-inline-start", "margin-inline-end",
    "grid-area", "grid-column", "grid-column-start", "grid-column-end",
    "grid-row", "grid-row-start", "grid-row-end",
    "order", "flex", "flex-grow", "flex-shrink", "flex-basis",
    "align-self", "justify-self", "place-self",
})  # fmt: skip
COLOUR_FUNCTION = re.compile(r"\b(?:rgba?|hsla?|hwb|lab|lch|oklab|oklch|color)\(", re.IGNORECASE)
HEX = re.compile(r"#[0-9a-fA-F]{3,8}\b")
IDENT = re.compile(r"-?[A-Za-z_][\w-]*")
STRINGS_AND_URLS = re.compile(r"\"[^\"]*\"|'[^']*'|url\([^)]*\)", re.IGNORECASE)
COMMENT = re.compile(r"/\*.*?\*/", re.DOTALL)
LOCAL_CSS = re.compile(r"/\*\s*ac-ui-local:\s*([\w-]+)\s*\*/")
LOCAL_HTML = re.compile(r"""data-ui-local\s*=\s*["']([\w-]+)["']""")
STYLE_BLOCK = re.compile(r"(<style\b[^>]*>)(.*?)</style>", re.DOTALL | re.IGNORECASE)
STYLE_ATTR = re.compile(r"""\sstyle\s*=\s*(["'])(.*?)\1""", re.DOTALL | re.IGNORECASE)
TEMPLATE_TAG = re.compile(r"\{%.*?%\}|\{\{.*?\}\}|\{#.*?#\}", re.DOTALL)
CLASS_ATTR = re.compile(r"""class\s*=\s*["']([^"']*)["']""")
CLASS_IN_SELECTOR = re.compile(r"\.(-?[_a-zA-Z][\w-]*)")
NAMED_COLOURS = frozenset(
    [
        "aliceblue",
        "antiquewhite",
        "aqua",
        "aquamarine",
        "azure",
        "beige",
        "bisque",
        "black",
        "blanchedalmond",
        "blue",
        "blueviolet",
        "brown",
        "burlywood",
        "cadetblue",
        "chartreuse",
        "chocolate",
        "coral",
        "cornflowerblue",
        "cornsilk",
        "crimson",
        "cyan",
        "darkblue",
        "darkcyan",
        "darkgoldenrod",
        "darkgray",
        "darkgreen",
        "darkgrey",
        "darkkhaki",
        "darkmagenta",
        "darkolivegreen",
        "darkorange",
        "darkorchid",
        "darkred",
        "darksalmon",
        "darkseagreen",
        "darkslateblue",
        "darkslategray",
        "darkslategrey",
        "darkturquoise",
        "darkviolet",
        "deeppink",
        "deepskyblue",
        "dimgray",
        "dimgrey",
        "dodgerblue",
        "firebrick",
        "floralwhite",
        "forestgreen",
        "fuchsia",
        "gainsboro",
        "ghostwhite",
        "gold",
        "goldenrod",
        "gray",
        "green",
        "greenyellow",
        "grey",
        "honeydew",
        "hotpink",
        "indianred",
        "indigo",
        "ivory",
        "khaki",
        "lavender",
        "lavenderblush",
        "lawngreen",
        "lemonchiffon",
        "lightblue",
        "lightcoral",
        "lightcyan",
        "lightgoldenrodyellow",
        "lightgray",
        "lightgreen",
        "lightgrey",
        "lightpink",
        "lightsalmon",
        "lightseagreen",
        "lightskyblue",
        "lightslategray",
        "lightslategrey",
        "lightsteelblue",
        "lightyellow",
        "lime",
        "limegreen",
        "linen",
        "magenta",
        "maroon",
        "mediumaquamarine",
        "mediumblue",
        "mediumorchid",
        "mediumpurple",
        "mediumseagreen",
        "mediumslateblue",
        "mediumspringgreen",
        "mediumturquoise",
        "mediumvioletred",
        "midnightblue",
        "mintcream",
        "mistyrose",
        "moccasin",
        "navajowhite",
        "navy",
        "oldlace",
        "olive",
        "olivedrab",
        "orange",
        "orangered",
        "orchid",
        "palegoldenrod",
        "palegreen",
        "paleturquoise",
        "palevioletred",
        "papayawhip",
        "peachpuff",
        "peru",
        "pink",
        "plum",
        "powderblue",
        "purple",
        "rebeccapurple",
        "red",
        "rosybrown",
        "royalblue",
        "saddlebrown",
        "salmon",
        "sandybrown",
        "seagreen",
        "seashell",
        "sienna",
        "silver",
        "skyblue",
        "slateblue",
        "slategray",
        "slategrey",
        "snow",
        "springgreen",
        "steelblue",
        "tan",
        "teal",
        "thistle",
        "tomato",
        "turquoise",
        "violet",
        "wheat",
        "white",
        "whitesmoke",
        "yellow",
        "yellowgreen",
    ]
)


@dataclass(frozen=True, slots=True)
class Finding:
    path: str
    line: int
    message: str

    def __str__(self) -> str:
        return f"{self.path}:{self.line}: {self.message}"


# ------------------------------------------------------- component classes


def _class_tokens(text: str) -> set[str]:
    return {token for attr in CLASS_ATTR.findall(TEMPLATE_TAG.sub(" ", text)) for token in attr.split()}


def _class_map_tokens(source: str) -> set[str]:
    """Every class in the ``*_CLASSES`` maps of the component modules."""
    tokens: set[str] = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id.endswith("_CLASSES") for t in node.targets
        ):
            values = node.value.values if isinstance(node.value, ast.Dict) else [node.value]
            for value in values:
                if isinstance(value, ast.Constant) and isinstance(value.value, str):
                    tokens.update(value.value.split())
    return tokens


def _script_tokens(source: str) -> set[str]:
    found = re.findall(r"""class(?:Name)?\s*[:=]\s*["'`]([^"'`$]+)["'`]""", source)
    return {token for value in found for token in value.split()}


def component_classes() -> frozenset[str]:
    """ac-ui's own component classes, read from its templates, class maps and scripts."""
    tokens = set()
    for template in TEMPLATES.rglob("*.html"):
        tokens |= _class_tokens(template.read_text(encoding="utf-8"))
    for module in sorted(COMPONENTS.glob("*.py")):
        tokens |= _class_map_tokens(module.read_text(encoding="utf-8"))
    for script in SCRIPTS:
        if script.is_file():
            tokens |= _script_tokens(script.read_text(encoding="utf-8"))
    bare = {token.rsplit(":", 1)[-1] for token in tokens}
    return frozenset(t for t in bare if re.fullmatch(r"[a-z][a-z0-9-]*[a-z0-9]", t) and not UTILITY.search(t))


# ------------------------------------------------------------------ colours


def _line_of(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


def colours_in_value(value: str) -> list[str]:
    """The colour literals in a CSS value; strings, url() and custom property names do not count."""
    plain = STRINGS_AND_URLS.sub(" ", value)
    found = HEX.findall(plain) + [m.group(0)[:-1] for m in COLOUR_FUNCTION.finditer(plain)]
    found += [ident for ident in IDENT.findall(plain) if ident.lower() in NAMED_COLOURS]
    return found


@dataclass(frozen=True, slots=True)
class Rule:
    selector: str
    declarations: list[tuple[str, str, int]]  # property, value, offset
    offset: int


def _blocks(css: str, start: int = 0, end: int | None = None) -> Iterator[tuple[str, int, int, int]]:
    """Top-level ``prelude { body }`` blocks: (prelude, prelude offset, body start, body end)."""
    stop = len(css) if end is None else end
    depth, prelude_at, i = 0, start, start
    body_at = 0
    while i < stop:
        char = css[i]
        if char == "{":
            if depth == 0:
                body_at = i + 1
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                yield css[prelude_at : body_at - 1], prelude_at, body_at, i
                prelude_at = i + 1
            depth = max(depth, 0)
        elif char == ";" and depth == 0:
            prelude_at = i + 1
        i += 1


def _declarations(css: str, start: int, end: int) -> list[tuple[str, str, int]]:
    out = []
    at = start
    for part in css[start:end].split(";"):
        if ":" in part and "{" not in part and "}" not in part:
            name, _, value = part.partition(":")
            out.append((name.strip().lower(), value.strip(), at + len(part) - len(part.lstrip())))
        at += len(part) + 1
    return out


def css_rules(css: str, start: int = 0, end: int | None = None, parent: str = "") -> Iterator[Rule]:
    """Style rules with their selectors, through @media, @supports, @layer and native nesting."""
    for prelude, at, body_start, body_end in _blocks(css, start, end):
        head = prelude.strip()
        if head.startswith("@"):
            if re.match(r"@(?:media|supports|layer|container|scope|document)\b", head):
                yield from css_rules(css, body_start, body_end, parent)
            continue
        selector = head if not parent else f"{parent} {head.replace('&', '').strip()}"
        nested = list(_blocks(css, body_start, body_end))
        declarations: list[tuple[str, str, int]] = []
        at_region = body_start
        for _, inner_at, _, inner_end in nested:
            declarations += _declarations(css, at_region, inner_at)
            at_region = inner_end + 1
        declarations += _declarations(css, at_region, body_end)
        if nested:
            yield from css_rules(css, body_start, body_end, selector)
        yield Rule(selector, declarations, at + len(prelude) - len(prelude.lstrip()))


def _subject_classes(selector: str) -> set[str]:
    """Classes on the element a selector styles: its last compound, pseudo-classes aside."""
    last = re.split(r"\s*[ >+~]\s*", re.sub(r"\([^)]*\)", "", selector.strip()))[-1]
    return set(CLASS_IN_SELECTOR.findall(last))


def check_css(
    css: str, path: str, owned: frozenset[str], *, brand: bool, within: tuple[str, int] | None = None
) -> list[Finding]:
    """Colour literals (outside the brand file) and restyled ac-ui component classes in one stylesheet.

    ``within`` is (the whole template, where the stylesheet starts in it) for a ``<style>`` block.
    """
    source, base = within or (css, 0)
    blank = COMMENT.sub(lambda m: " " * len(m.group(0)), css)
    findings = []
    for rule in css_rules(blank):
        for selector in rule.selector.split(","):
            hit = sorted(_subject_classes(selector) & owned)
            styling = [name for name, _, _ in rule.declarations if name not in PLACEMENT]
            if hit and styling:
                findings.append(
                    Finding(
                        path,
                        _line_of(source, base + rule.offset),
                        f"`{selector.strip()}` restyles ac-ui's `.{hit[0]}` ({', '.join(styling[:3])});"
                        " change the component in ac-ui or set a --ui-* token in the brand file",
                    )
                )
        if not brand:
            findings.extend(
                Finding(
                    path,
                    _line_of(source, base + at),
                    f"colour `{literal}` in `{name}`; set it as a --ui-* token in the brand file",
                )
                for name, value, at in rule.declarations
                for literal in colours_in_value(value)
            )
    return findings


def check_template(html: str, path: str, owned: frozenset[str], *, brand: bool) -> list[Finding]:
    findings = []
    for match in STYLE_BLOCK.finditer(html):
        css = TEMPLATE_TAG.sub(lambda m: " " * len(m.group(0)), match.group(2))
        findings += check_css(css, path, owned, brand=brand, within=(html, match.start(2)))
    if not brand:
        for match in STYLE_ATTR.finditer(html):
            for part in match.group(2).split(";"):
                name, _, value = part.partition(":")
                line = _line_of(html, match.start(2))
                findings += [
                    Finding(path, line, f"colour `{literal}` in an inline style `{name.strip()}`")
                    for literal in colours_in_value(TEMPLATE_TAG.sub(" ", value))
                ]
    return findings


def local_components(text: str, path: str) -> list[Finding]:
    return [
        Finding(path, _line_of(text, m.start()), m.group(1))
        for pattern in (LOCAL_HTML, LOCAL_CSS)
        for m in pattern.finditer(text)
    ]


# ---------------------------------------------------------------------- run


def _parse(argv: list[str]) -> tuple[set[str], list[str]]:
    brands: set[str] = set()
    files: list[str] = []
    args = iter(argv)
    for arg in args:
        if arg == "--brand":
            brands.add(Path(next(args, "")).as_posix())
        elif arg.startswith("--brand="):
            brands.add(Path(arg.split("=", 1)[1]).as_posix())
        else:
            files.append(arg)
    return brands, files


def check_files(files: Iterable[str], brands: set[str]) -> tuple[list[Finding], list[Finding], list[str]]:
    """(duplication, local components, unreadable files) across the given files."""
    owned = component_classes()
    findings: list[Finding] = []
    local: list[Finding] = []
    unreadable: list[str] = []
    for name in files:
        path = Path(name)
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            unreadable.append(name)
            continue
        is_brand = path.as_posix() in brands
        if path.suffix in CSS_SUFFIXES:
            findings += check_css(text, name, owned, brand=is_brand)
        else:
            findings += check_template(text, name, owned, brand=is_brand)
        local += local_components(text, name)
    return findings, local, unreadable


def main(argv: list[str]) -> int:
    brands, files = _parse(argv)
    findings, local, unreadable = check_files(files, brands)
    for finding in findings:
        print(finding)
    if local:
        print("Local components, candidates to move into ac-ui (not an error):")
        for item in local:
            print(f"  {item.message} ({item.path}:{item.line})")
    for name in unreadable:
        print(f"{name}: could not be read as UTF-8 text")
    if findings:
        return 1
    return 2 if unreadable else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
