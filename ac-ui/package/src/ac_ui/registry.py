"""The component registry: one entry per component, the single source of its tag, render() and engine forms.

A component is a Python function plus one template, ``ac_ui/<name>.html``. The
function holds the signature and the rules (a status carries a word, a tone is
one of the known ones, no inline event handler) and returns the template
context. ``templatetags/ac_ui.py`` turns every entry into a Django tag named
``ac_<name>``; ``ac_ui.render()`` calls the same function and template.
"""

import datetime as dt
import functools
import inspect
import json
import re
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any

from django.utils.functional import Promise
from django.utils.html import escape
from django.utils.safestring import SafeString

type ContextBuilder = Callable[..., dict[str, Any]]


class ComponentError(ValueError):
    """A component was called in a way its rules refuse."""


@dataclass(frozen=True, slots=True)
class Example:
    """Arguments that render the component in one representative state."""

    args: tuple[Any, ...] = ()
    kwargs: Mapping[str, Any] = field(default_factory=dict)
    content: str = ""


@dataclass(frozen=True, slots=True)
class Component:
    """One registered component; what every render needs from its signature is read once, here."""

    name: str
    build: ContextBuilder
    block: bool
    context_keys: tuple[str, ...]
    example: Example
    markup: frozenset[str] = frozenset()
    raw: frozenset[str] = frozenset()
    # Writes the markup from the context instead of a template, for a leaf rendered in bulk (a table
    # cell): its one home is then this function, and the component has no template.
    html: Callable[[dict[str, Any]], str] | None = None
    # For a block: the context its content renders in, from the block tag's own arguments (a
    # table hands its column plan to the cells inside it).
    block_context: Callable[..., dict[str, Any]] | None = None
    signature: inspect.Signature = field(init=False, repr=False, compare=False)
    positional: tuple[str, ...] = field(init=False, repr=False, compare=False)
    named: frozenset[str] = field(init=False, repr=False, compare=False)
    extra: str | None = field(init=False, repr=False, compare=False)  # the **name, if any
    verbatim: frozenset[str] = field(init=False, repr=False, compare=False)  # content and raw: not made text

    def __post_init__(self) -> None:
        signature = inspect.signature(self.build)
        params = signature.parameters.values()
        kinds = {inspect.Parameter.POSITIONAL_OR_KEYWORD, inspect.Parameter.KEYWORD_ONLY}
        if any(p.kind not in {*kinds, inspect.Parameter.VAR_KEYWORD} for p in params):
            msg = f"component {self.name!r} takes positional-only or *args parameters, which render() does not bind"
            raise ComponentError(msg)
        for key, value in (
            ("signature", signature),
            ("positional", tuple(p.name for p in params if p.kind is inspect.Parameter.POSITIONAL_OR_KEYWORD)),
            ("named", frozenset(p.name for p in params if p.kind in kinds)),
            ("extra", next((p.name for p in params if p.kind is inspect.Parameter.VAR_KEYWORD), None)),
            ("verbatim", frozenset({"content", *self.raw})),
        ):
            object.__setattr__(self, key, value)

    @property
    def template(self) -> str:
        return f"ac_ui/{self.name}.html"

    @property
    def tag_name(self) -> str:
        return f"ac_{self.name}"

    def bind(self, args: tuple[Any, ...], kwargs: Mapping[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
        """A call's (named, extra) arguments, as ``inspect.Signature.bind`` sorts them, at a dict's cost.

        A missing required argument is left to the builder, which raises the same TypeError.
        """
        if len(args) > len(self.positional):
            msg = f"{self.name}() takes {len(self.positional)} positional arguments but {len(args)} were given"
            raise TypeError(msg)
        named = dict(zip(self.positional, args, strict=False))
        extra: dict[str, Any] = {}
        for key, value in kwargs.items():
            if key in self.named:
                if key in named:
                    msg = f"{self.name}() got multiple values for argument {key!r}"
                    raise TypeError(msg)
                named[key] = value
            elif self.extra is not None:
                extra[key] = value
            else:
                msg = f"{self.name}() got an unexpected keyword argument {key!r}"
                raise TypeError(msg)
        return named, extra


REGISTRY: dict[str, Component] = {}


def component(
    name: str | None = None,
    *,
    block: bool = False,
    context_keys: tuple[str, ...] = (),
    example: Example | None = None,
    markup: tuple[str, ...] = (),
    raw: tuple[str, ...] = (),
    html: Callable[[dict[str, Any]], str] | None = None,
    block_context: Callable[..., dict[str, Any]] | None = None,
) -> Callable[[ContextBuilder], ContextBuilder]:
    """Register a context builder as a component.

    A block component's builder takes the rendered block as its first argument,
    ``content``. ``context_keys`` are read from the template context when the tag
    does not pass them (``csrf_token``, as a rule). ``markup`` names the parameters that
    take another component's output (any other value is encoded); ``raw`` names
    a parameter that takes an object its builder reads itself (``qr_figure``'s server-made SVG, a
    Django BoundField, Django messages), making text of whatever it writes. Every other value
    reaches the template as text, so it is encoded wherever it lands. ``html`` writes the
    markup in Python instead of a template, encoding every value the way a template does.
    """

    def register(build: ContextBuilder) -> ContextBuilder:
        key = name or getattr(build, "__name__", "")
        if key in REGISTRY:
            msg = f"component {key!r} is registered twice"
            raise ComponentError(msg)
        entry = Component(
            key,
            build,
            block,
            context_keys,
            example or Example(),
            frozenset(markup),
            frozenset(raw),
            html,
            block_context,
        )
        if block and entry.positional[:1] != ("content",):
            msg = f"block component {key!r} must take `content` first"
            raise ComponentError(msg)
        REGISTRY[key] = entry
        return build

    return register


def get(name: str) -> Component:
    try:
        return REGISTRY[name]
    except KeyError:
        msg = f"no ac-ui component named {name!r}; known: {', '.join(sorted(REGISTRY))}"
        raise ComponentError(msg) from None


# --------------------------------------------------------------------- rules

ATTR_NAMES = frozenset({
    "id", "name", "value", "form", "autocomplete", "inputmode", "pattern", "placeholder", "title", "rel",
    "target", "min", "max", "step", "minlength", "maxlength", "size", "accept", "formnovalidate", "hidden",
    "tabindex", "role",
})  # fmt: skip
# The htmx attributes a component may carry. htmx reads `data-hx-*` like `hx-*`, so both spellings are
# checked against this one list; anything else starting with hx is refused (hx-on runs script).
HX_ATTRS = frozenset({
    "hx_get", "hx_post", "hx_put", "hx_patch", "hx_delete", "hx_target", "hx_swap", "hx_select",
    "hx_trigger", "hx_push_url", "hx_replace_url", "hx_include", "hx_indicator", "hx_sync", "hx_confirm",
    "hx_disabled_elt", "hx_vals", "hx_headers", "hx_ext", "hx_preserve", "hx_encoding",
})  # fmt: skip
URL_ATTRS = frozenset({"hx_get", "hx_post", "hx_put", "hx_patch", "hx_delete", "hx_push_url", "hx_replace_url"})
# hx-push-url and hx-replace-url also take "true" or "false" instead of a URL.
URL_SWITCHES = frozenset({"true", "false"})
# hx-vals and hx-headers must be a JSON object (htmx evaluates other forms).
JSON_ATTRS = frozenset({"hx_vals", "hx_headers"})
_ATTR_KEY = re.compile(r"^[a-z][a-z0-9_]*$")


def require_word(word: object, what: str) -> str:
    """A status, badge or label is never shown by colour or glyph alone."""
    text = "" if word is None else str(word).strip()
    if not text:
        msg = f"{what} carries a word; a status is never shown by colour alone"
        raise ComponentError(msg)
    return text


# Link checking: the only schemes a component writes into href or action.
URL_SCHEMES = frozenset({"http", "https", "mailto"})
# Characters a browser drops or trims around a link: controls, spaces and the byte-order mark.
# ac-ui.js holds the same class (LINK_NOISE); a test keeps both checks in agreement.
_NOISE = r"[\x00-\x20\x7f-\x9f\u00a0\u1680\u2000-\u200b\u2028\u2029\u202f\u205f\u3000\ufeff]"
_INVISIBLE = re.compile(_NOISE)
_EDGES = re.compile(rf"^{_NOISE}+|{_NOISE}+$")
_SCHEME = re.compile(r"^([a-z][a-z0-9+.-]*):")


def safe_url(value: object, what: str) -> str:
    """A link target a component may write: http, https, mailto, a relative path, ``#...`` or ``?...``.

    The scheme is read case-insensitively after removing whitespace and control
    characters, as browsers do; a protocol-relative ``//host`` is refused too.
    An empty value means "no link" and is returned as is.
    """
    text = _EDGES.sub("", "" if value is None else str(value))
    probe = _INVISIBLE.sub("", text).lower().replace("\\", "/")
    scheme = _SCHEME.match(probe)
    if probe.startswith("//") or (scheme and scheme.group(1) not in URL_SCHEMES):
        msg = f"{what} must be an http, https, mailto or relative link, not {text!r}"
        raise ComponentError(msg)
    return text


def choose(value: str, allowed: Mapping[str, Any] | frozenset[str], what: str) -> str:
    if value not in allowed:
        msg = f"{what} must be one of {', '.join(sorted(allowed))}, not {value!r}"
        raise ComponentError(msg)
    return value


def _refuse(key: str, why: str) -> ComponentError:
    return ComponentError(f"attribute {key!r} is not allowed on an ac-ui component ({why})")


def _checked_value(key: str, name: str, value: str) -> str:
    """The value of an allowed attribute, or a refusal; ``name`` is the key without a data_ prefix."""
    if name in URL_ATTRS and not (name in {"hx_push_url", "hx_replace_url"} and value.strip().lower() in URL_SWITCHES):
        return safe_url(value, f"attribute {key}")
    if name in JSON_ATTRS:
        try:
            parsed = json.loads(value)
        except ValueError:
            parsed = None
        if not isinstance(parsed, dict):
            raise _refuse(key, "hx-vals and hx-headers must be a JSON object")
    if name == "hx_trigger" and "[" in value:
        raise _refuse(key, "a trigger filter runs script")
    if name == "hx_swap" and not swap_spec_ok(value):
        raise _refuse(key, f"hx-swap takes one of {sorted(SWAP_STYLES)} and known modifiers (swap:1s, scroll:top ...)")
    if name == "hx_ext" and not {part.strip() for part in value.split(",")} <= SHIPPED_EXTENSIONS:
        raise _refuse(key, f"hx-ext names extensions ac-ui ships: {sorted(SHIPPED_EXTENSIONS)}")
    return value


# hx-swap: a style, then modifiers, each read strictly (idiomorph reads what follows "morph:" as
# its own settings, so only the two plain forms are accepted).
SWAP_STYLES = frozenset({
    "innerHTML", "outerHTML", "textContent", "beforebegin", "afterbegin", "beforeend", "afterend", "delete", "none",
    "morph", "morph:innerHTML", "morph:outerHTML",
})  # fmt: skip
_SELECTOR = r"(?:window|[#.]?[A-Za-z][\w-]*)"
_SWAP_MODIFIER = re.compile(
    r"(?:swap|settle):\d+(?:ms|s)?"
    rf"|scroll:(?:{_SELECTOR}:)?(?:top|bottom)"
    rf"|show:(?:(?:{_SELECTOR}:)?(?:top|bottom)|none)"
    r"|(?:focus-scroll|transition|ignoreTitle):(?:true|false)"
)
# The htmx extensions ac-ui ships (idiomorph's); hx-ext names no other.
SHIPPED_EXTENSIONS = frozenset({"morph"})


_SWAP_CHARS = re.compile(r"[A-Za-z0-9:#._-]+(?: [A-Za-z0-9:#._-]+)*")


def swap_spec_ok(value: str) -> bool:
    """Whether an hx-swap value is a known style followed only by known modifiers.

    Only plain characters and single spaces, so this reads the value exactly as htmx splits it.
    """
    if not _SWAP_CHARS.fullmatch(value):
        return False
    style, *modifiers = value.split(" ") if value else [""]
    return style in SWAP_STYLES and all(_SWAP_MODIFIER.fullmatch(part) for part in modifiers)


# What a link that opens a new tab carries: the new page gets no handle on this one, nor its address.
NEW_TAB_REL = "noopener noreferrer"
NEW_TAB = {"target": "_blank"}


def attr_pairs(attrs: Mapping[str, Any]) -> list[tuple[str, str]]:
    """Checked (name, value) pairs for extra attributes, by the one attribute allow-list.

    Allowed: the htmx attributes in ``HX_ATTRS`` (``hx_*`` spelling only), ``aria_*``, ``data_*``
    for the project's own inert data, and ``ATTR_NAMES``. Refused: the ``data_ui_*`` names ac-ui's
    JS acts on and the ``data_hx_*`` spelling of htmx (components set those themselves, links through
    ``safe_url``), inline handlers (``on*``, ``hx_on*``), styles, classes, script values in
    ``hx_vals``/``hx_headers`` and trigger filters. Link-valued htmx attributes go through
    ``safe_url``; ``target="_blank"`` gets ``rel`` ``NEW_TAB_REL``. The one home of attribute
    pass-through, and of that new-tab rule.
    """
    pairs: list[tuple[str, str]] = []
    if attrs.get("target") == "_blank" and not attrs.get("rel"):
        attrs = {**attrs, "rel": NEW_TAB_REL}
    for key, value in attrs.items():
        if value is None or value is False:
            continue
        if not _ATTR_KEY.match(key) or key.endswith("_") or "__" in key:
            raise _refuse(key, "lower-case names with single underscores, not ending in one")
        if key.startswith(("data_ui_", "data_hx_")) or key in {"data_ui", "data_hx"}:
            raise _refuse(key, "ac-ui and htmx behaviour is set by the components' own parameters")
        name = key.removeprefix("data_")  # htmx and browsers read some data-* spellings too
        if name.startswith(("on", "hx_on")) or name in {"style", "class"}:
            raise _refuse(key, "no inline handlers, styles or classes")
        if key.startswith("hx_") and key not in HX_ATTRS:
            raise _refuse(key, f"htmx attributes are limited to {sorted(HX_ATTRS)}")
        if not (key in HX_ATTRS or key.startswith(("data_", "aria_")) or key in ATTR_NAMES):
            raise _refuse(key, f"use an allowed hx_* attribute, data_*, aria_* or one of {sorted(ATTR_NAMES)}")
        if key == "hidden" and isinstance(value, Mapping):
            raise _refuse(key, "hidden is the HTML attribute; hidden fields go in hidden_fields={...}")
        text = "" if value is True else plain_text(str(value))
        pairs.append((key.replace("_", "-"), plain_text(_checked_value(key, key, text))))
    return pairs


def html_attrs(attrs: Mapping[str, Any]) -> SafeString:
    """The checked extra attributes (see ``attr_pairs``), each value encoded whatever its type."""
    return SafeString("".join(f' {name}="{escape(value)}"' for name, value in attr_pairs(attrs)))


class _Markup(SafeString):
    """HTML that ac-ui rendered: the only value a markup parameter (``action``, ``facts`` ...) keeps raw.

    Only the render path (``rendering.render_component``) creates it; ``{% ac_... as name %}`` keeps
    it, so another component's output passes through, and any other marked-safe text is encoded.
    """

    __slots__ = ()


def is_bound_field(value: object) -> bool:
    return hasattr(value, "as_widget") and hasattr(value, "field")


def _exact(text: str) -> str:
    """The characters of ``text`` as an exact ``str``: no subclass, so none of its mark or methods.

    ``value[:]`` is not enough: a subclass may override slicing (markupsafe's Markup does, and
    keeps its mark). ``str``'s own slicing of a whole subclass instance returns a new exact str.
    """
    return str.__getitem__(text, slice(None))  # ruff: ignore[unnecessary-dunder-call] - str's own slicing, never the subclass's


# Exact types that are already plain: text, and the values a template localizes (numbers, dates).
# A subclass is not: its __str__ may return marked-safe text.
_PLAIN = frozenset({str, int, float, bool, type(None), Decimal, dt.date, dt.datetime, dt.time})


def plain_text(value: object, *, keep_markup: bool = False) -> Any:
    """``value`` with every string in it as plain text, however deeply it is held.

    A marked-safe string (Django's SafeString, markupsafe's Markup, any str subclass) or a lazy
    proxy of one (SimpleLazyObject) becomes an exact str (with ``keep_markup``, only ac-ui's own
    output keeps its mark), in mappings and in any other iterable (lists, tuples, sets, generators,
    querysets, views), which become lists. A lazy translation and bytes are text first. Exact
    numbers, dates and times stay as they are, so the template localizes them; any other object
    becomes the exact characters of its ``str()``, never its ``__html__()`` nor a marked-safe
    ``__str__``. A parameter that takes an object (a BoundField, Django messages) is declared
    ``raw`` on its component and never reaches here. Applied in the one render path, so a value is
    encoded wherever the template writes it, attributes included.
    """
    if type(value) in _PLAIN:  # most values: nothing to do
        return value
    deeper = functools.partial(plain_text, keep_markup=keep_markup)
    if isinstance(value, Promise):  # a lazy translation is text, not an iterable of characters
        value = str(value)
    if isinstance(value, (bytes, bytearray)):
        value = bytes(value).decode("utf-8", errors="replace")
    if isinstance(value, str):
        # A str subclass or a lazy proxy (Django's csrf_token is a SimpleLazyObject that passes
        # isinstance(str)): its str() first, which resolves the proxy, then the exact characters.
        return value if keep_markup and type(value) is _Markup else _exact(str(value))
    if isinstance(value, Mapping):
        return {deeper(k): deeper(v) for k, v in value.items()}
    if isinstance(value, Iterable):
        return tuple(map(deeper, value)) if isinstance(value, tuple) else list(map(deeper, value))
    return _exact(str(value))
