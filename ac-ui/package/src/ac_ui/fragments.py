"""Every component's markup as a ``<template>`` for ``acUi.fill()``, generated from the registry.

A page that builds rows in the browser takes these instead of copying markup by hand, so a
fragment always matches ``render()``. Each fragment is the component rendered with the registry
example's required values and the ones ``fill()`` can change (every other optional value at its
default, so no example badge or fact repeats in every copy), plus markers for them:

- ``data-ui-field="title"``: an element whose whole text is the ``title`` parameter;
- ``data-ui-attr="data-key:key"``: an attribute ``fill()`` may set, holding a parameter whole;
- ``data-ui-href="href"``: a link holding a parameter whole;
- ``data-ui-slot="content"``: where a block component's content goes (left empty).

A parameter is marked only when every place it shows up is one of these slots. One that also
feeds an id, a longer text or an attribute ``fill()`` does not set, or a choice such as a tone,
is the same in every copy: such a variant needs a template of its own.
"""

import dataclasses
import re
from dataclasses import dataclass
from html import unescape
from html.parser import HTMLParser
from typing import Any

from django.utils.safestring import SafeString

from ac_ui.registry import REGISTRY, Component
from ac_ui.rendering import render_component

# The attributes fill() may set; ac-ui.js holds the same pattern and a test keeps the two equal.
FILL_ATTR = re.compile(r"^(id|title|value|name|alt|aria-[a-z]+|data-(?!(ui|hx)(-|$))[a-z0-9-]+)$")
VOID = frozenset({"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"})
MARKERS = re.compile(r' data-ui-(?:field|attr|href|slot)="[^"]*"')
_PROBE = '<tr data-ui-slot-probe=""></tr>'
_SENTINEL = "Qz{}vxq"


@dataclass(slots=True)
class _Tag:
    """One start tag of the markup and the markers it will carry."""

    tag: str
    attrs: list[tuple[str, str | None]]
    raw: str
    text: str = ""
    has_child: bool = False
    field: str = ""
    attr: dict[str, str] = dataclasses.field(default_factory=dict)
    href: str = ""
    slot: bool = False


class _Tokens(HTMLParser):
    """Markup as tokens that serialize back to the same text, start tags as ``_Tag``."""

    def __init__(self, html: str) -> None:
        super().__init__(convert_charrefs=False)
        self.tokens: list[str | _Tag] = []
        self.closed: list[_Tag] = []  # elements in the order they end, with all their text
        self._open: list[_Tag] = []
        self.feed(html)
        self.close()

    def _text(self, raw: str, text: str) -> None:
        self.tokens.append(raw)
        if self._open:
            self._open[-1].text += text

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        node = _Tag(tag, attrs, self.get_starttag_text() or "")
        if self._open:
            self._open[-1].has_child = True
        self.tokens.append(node)
        if tag not in VOID:
            self._open.append(node)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if self._open:
            self._open[-1].has_child = True
        self.tokens.append(_Tag(tag, attrs, self.get_starttag_text() or ""))

    def handle_endtag(self, tag: str) -> None:
        self.tokens.append(f"</{tag}>")
        while self._open:
            node = self._open.pop()
            self.closed.append(node)
            if node.tag == tag:
                break

    def handle_data(self, data: str) -> None:
        self._text(data, data)

    def handle_entityref(self, name: str) -> None:
        self._text(f"&{name};", unescape(f"&{name};"))

    def handle_charref(self, name: str) -> None:
        self._text(f"&#{name};", unescape(f"&#{name};"))

    def handle_comment(self, data: str) -> None:
        self.tokens.append(f"<!--{data}-->")

    def tags(self) -> list[_Tag]:
        return [token for token in self.tokens if isinstance(token, _Tag)]

    def serialize(self) -> str:
        return "".join(token if isinstance(token, str) else _with_markers(token) for token in self.tokens)


def _with_markers(node: _Tag) -> str:
    extra = ""
    if node.field:
        extra += f' data-ui-field="{node.field}"'
    if node.attr:
        extra += f' data-ui-attr="{",".join(f"{name}:{key}" for name, key in node.attr.items())}"'
    if node.href:
        extra += f' data-ui-href="{node.href}"'
    if node.slot:
        extra += ' data-ui-slot="content"'
    end = 2 if node.raw.endswith("/>") else 1
    return node.raw[:-end] + extra + node.raw[-end:]


def _example(component: Component) -> dict[str, Any]:
    """The registry example as keyword arguments, the block content left out."""
    example = component.example
    bound = component.signature.bind_partial(*([""] if component.block else []), *example.args, **example.kwargs)
    arguments = dict(bound.arguments)
    arguments.pop("content", None)
    for name, kind in ((p.name, p.kind) for p in component.signature.parameters.values()):
        if kind is kind.VAR_KEYWORD and name in arguments:
            arguments.update(arguments.pop(name))
    return arguments


def _render(component: Component, arguments: dict[str, Any]) -> str:
    if component.block:
        html = str(render_component(component, SafeString(_PROBE), **arguments))
        if _PROBE in html:
            return html
        return str(render_component(component, "", **arguments))  # a block that shows its content as text
    return str(render_component(component, **arguments))


def _slots(markup: _Tokens, sentinel: str) -> list[tuple[int, str, str]] | None:
    """Where ``sentinel`` fills a whole slot, as (tag index, kind, attribute); None if anywhere else."""
    found: list[tuple[int, str, str]] = []
    tags = markup.tags()
    for index, node in enumerate(tags):
        for name, value in node.attrs:
            if value is None or sentinel.lower() not in value.lower():
                continue
            if value != sentinel or not (name == "href" or FILL_ATTR.match(name)):
                return None
            found.append((index, "href" if name == "href" else "attr", name))
        if not node.has_child and node.text == sentinel:  # fill() writes the text whole
            found.append((index, "field", ""))
    texts = sum(1 for token in markup.tokens if isinstance(token, str) and sentinel.lower() in token.lower())
    if texts != sum(1 for _, kind, _ in found if kind == "field"):
        return None  # part of a longer text
    return found


def _arguments(component: Component) -> dict[str, Any]:
    """The example's required arguments and those ``fill()`` can change; the rest at their default.

    So a fragment carries no example value that every copy would repeat (a badge, a fact).
    """
    example = _example(component)
    keep = _used(_marks(component, example))
    required = {
        p.name
        for p in component.signature.parameters.values()
        if p.default is p.empty and p.kind not in {p.VAR_POSITIONAL, p.VAR_KEYWORD}
    }
    return {name: value for name, value in example.items() if name in required or name in keep}


def _used(markup: _Tokens) -> set[str]:
    used: set[str] = set()
    for node in markup.tags():
        used |= {node.field, node.href, *node.attr.values()}
    return used - {""}


def _mark(component: Component) -> _Tokens:
    """The fragment's markup: the component at ``_arguments()``, with the markers."""
    return _marks(component, _arguments(component))


def _marks(component: Component, arguments: dict[str, Any]) -> _Tokens:
    """The markup at these arguments with the markers of every parameter that ``fill()`` can change."""
    markup = _Tokens(_render(component, arguments))
    tags = markup.tags()
    for number, (name, value) in enumerate(arguments.items()):
        if not isinstance(value, str) or not value.strip():
            continue
        sentinel = _SENTINEL.format(number)
        try:
            probe = _Tokens(_render(component, {**arguments, name: sentinel}))
        except ValueError:  # ComponentError included
            continue  # a choice or a checked value: one template per variant
        if [n.tag for n in probe.tags()] != [n.tag for n in tags]:
            continue
        slots = _slots(probe, sentinel)
        if not slots or not _same_in_example(tags, slots, value):
            continue
        for index, kind, attr in slots:
            node = tags[index]
            if kind == "field" and not node.field:
                node.field = name
            elif kind == "attr":
                node.attr[attr] = name
            elif kind == "href":
                node.href = name
    _mark_slot(markup)
    return markup


def _same_in_example(tags: list[_Tag], slots: list[tuple[int, str, str]], value: str) -> bool:
    """The example shows ``value`` whole in each slot, so filling it with the example gives the example."""
    for index, kind, attr in slots:
        node = tags[index]
        if kind == "field":
            if node.text != value:
                return False
        elif dict(node.attrs).get(attr) != value:
            return False
    return True


def _mark_slot(markup: _Tokens) -> None:
    """Drop the block content probe and mark the element that held it."""
    tokens = markup.tokens
    for index, token in enumerate(tokens):
        if isinstance(token, _Tag) and token.raw == _PROBE.removesuffix("</tr>"):
            del tokens[index : index + 2]
            parent = None
            depth = 0
            for earlier in reversed(tokens[:index]):
                if isinstance(earlier, str) and earlier.startswith("</"):
                    depth += 1
                elif isinstance(earlier, _Tag) and earlier.tag not in VOID:
                    if depth == 0:
                        parent = earlier
                        break
                    depth -= 1
            if parent is not None:
                parent.slot = True
            return


def fragment(name: str) -> str:
    """One component's ``<template data-ui-template="ac_<name>">``."""
    component = REGISTRY[name]
    return f'<template data-ui-template="{component.tag_name}">{_mark(component).serialize()}</template>'


def unmarked(name: str) -> str:
    """The fragment's markup with its markers taken out: what ``render()`` gives for the example."""
    return MARKERS.sub("", _mark(REGISTRY[name]).serialize())


def expected(name: str) -> str:
    """``render()`` of the registry example, with an empty block content."""
    component = REGISTRY[name]
    arguments = _arguments(component)
    return _render(component, arguments).replace(_PROBE, "")


def example_data(name: str) -> dict[str, str]:
    """The example's values for the parameters the fragment marks: filled in, they give ``expected()``."""
    component = REGISTRY[name]
    used = _used(_mark(component))
    return {key: value for key, value in _arguments(component).items() if key in used}


def templates() -> str:
    """Every component's fragment, one per line, in the registry's order."""
    return "\n".join(fragment(name) for name in REGISTRY) + "\n"
