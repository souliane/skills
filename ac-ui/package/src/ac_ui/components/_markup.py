"""Helpers every component module shares: writing values as a template does, hidden fields, pairs, numbers."""

import html
import re
from collections.abc import Iterable, Mapping
from decimal import Decimal, InvalidOperation
from typing import Any

from django.utils.formats import localize
from django.utils.html import conditional_escape
from django.utils.safestring import SafeString
from django.utils.text import slugify
from django.utils.timezone import template_localtime

from ac_ui.registry import ComponentError, get

HUE_CLASSES = {1: "ac-hue-1", 2: "ac-hue-2", 3: "ac-hue-3", 4: "ac-hue-4", 5: "ac-hue-5", 6: "ac-hue-6"}


MINUS = chr(0x2212)  # the real minus sign


def _pairs(items: Iterable[Any] | Mapping[str, Any] | str, what: str) -> list[tuple[str, str]]:
    """``"a|b"``, a mapping, or an iterable of values or (value, label) pairs, as (value, label) pairs."""
    if isinstance(items, str):
        return [(part.strip(), part.strip()) for part in items.split("|") if part.strip()]
    if isinstance(items, Mapping):
        return [(str(k), str(v)) for k, v in items.items()]
    pairs = []
    for item in items:
        if isinstance(item, (tuple, list)):
            if len(item) != 2:  # ruff: ignore[magic-value-comparison] - a pair
                msg = f"{what}: expected (value, label) pairs, got {item!r}"
                raise ComponentError(msg)
            pairs.append((str(item[0]), str(item[1])))
        else:
            pairs.append((str(item), str(item)))
    return pairs


def _number(value: object, what: str) -> Decimal:
    try:
        return Decimal(str(value).replace(MINUS, "-").replace(",", ""))
    except InvalidOperation:
        msg = f"{what} needs a number, not {value!r}"
        raise ComponentError(msg) from None


def format_number(value: object, decimals: int | None = None, *, signed: bool = False) -> str:
    """Thousands separators, a real minus sign, and an explicit plus when ``signed``.

    Done here rather than with Django's locale filters, so the output is the same
    with or without Django settings.
    """
    number = _number(value, "a number")
    places = decimals if decimals is not None else max(0, -number.as_tuple().exponent)  # ty: ignore[unsupported-operator]
    text = f"{abs(number):,.{places}f}"
    if number < 0:
        return MINUS + text
    if signed and number > 0:
        return "+" + text
    return text


def _render(name: str, *args: Any, **kwargs: Any) -> SafeString:
    from ac_ui.rendering import render_component  # ruff: ignore[import-outside-top-level] - rendering imports this module's registry

    return render_component(get(name), *args, **kwargs)


FIELD_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_-]*$")


def _hidden_fields(hidden_fields: Mapping[str, Any] | None, attrs: dict[str, Any]) -> list[tuple[str, Any]]:
    """A form's hidden fields: ``hidden_fields`` plus every ``hidden_<name>=`` keyword, in name order.

    ``hidden_<name>`` is how a template gives them (it cannot build a mapping); those keywords are
    taken out of ``attrs``, so they never reach the attribute pass-through. ``hidden_fields`` is the
    mapping itself, never a field called "fields"; ``hidden=True`` stays the HTML attribute. A name is
    a field-name word, and the same name given both ways is refused.
    """
    if hidden_fields is not None and not isinstance(hidden_fields, Mapping):
        msg = "hidden_fields is a mapping of field names to values (a field called 'fields' goes inside it)"
        raise ComponentError(msg)
    fields = {str(k): v for k, v in (hidden_fields or {}).items()}
    for key in [k for k in attrs if k.startswith("hidden_")]:
        name = key.removeprefix("hidden_")
        if name in fields:
            msg = f"hidden field {name!r} is given twice (hidden_fields= and hidden_{name}=)"
            raise ComponentError(msg)
        fields[name] = attrs.pop(key)
    for name in fields:
        if not FIELD_NAME.match(name):
            msg = f"hidden field name {name!r} is not a field-name word (letters, digits, _ and -)"
            raise ComponentError(msg)
    return sorted(fields.items())


def _hidden_inputs(csrf_token: object = "", fields: Iterable[tuple[str, Any]] = ()) -> SafeString:
    """The hidden inputs of a form ac-ui writes: the request token when there is one, then the fields.

    The one home of that markup, for the templates (through their builders) and the Python-built
    post button alike; every value is encoded as a template writes it.
    """
    token = (
        f'<input type="hidden" name="csrfmiddlewaretoken" value="{_as_template_writes(csrf_token)}">'
        if csrf_token
        else ""
    )
    inputs = "".join(
        f'<input type="hidden" name="{_as_template_writes(name)}" value="{_as_template_writes(value)}">'
        for name, value in fields
    )
    return SafeString(token + inputs)


def _split_hx(attrs: Mapping[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    """(``hx_*`` attributes, the others): a form that makes the request takes the first."""
    hx = {key: value for key, value in attrs.items() if key.startswith("hx_")}
    return hx, {key: value for key, value in attrs.items() if not key.startswith("hx_")}


def _fact_pairs(facts: Iterable[Any] | Mapping[str, Any]) -> list[tuple[Any, Any]]:
    return list(facts.items()) if isinstance(facts, Mapping) else [tuple(pair) for pair in facts]


def _badges(badges: Iterable[Any]) -> list[SafeString]:
    out = []
    for badge_spec in badges:
        if isinstance(badge_spec, Mapping):
            out.append(_render("badge", **badge_spec))
        elif isinstance(badge_spec, (tuple, list)):
            out.append(_render("badge", *badge_spec))
        else:
            out.append(_render("badge", badge_spec))
    return out


EMPTY = "\u2013"  # an en dash: how a missing value reads in a cell, an amount or a fact


def shown(value: object) -> object:
    """A value as a component shows it: a missing one (``None``) as ``EMPTY``, never "None"."""
    return EMPTY if value is None else value


def _as_template_writes(value: object) -> str:
    """``value`` as ``{{ value }}`` writes it in a template: local time, localized, then encoded.

    The common cases first, with the same result: text is encoded as Django's ``escape`` does
    (``html.escape``), and markup that says so (``__html__``) goes to ``conditional_escape`` as is.
    """
    if type(value) is str:
        return html.escape(value)
    if hasattr(value, "__html__"):
        return conditional_escape(value)
    shown = localize(template_localtime(value))
    return conditional_escape(shown if isinstance(shown, str) else str(shown))


def _key_slug(key: object, what: str) -> str:
    """A key as the word an id is made of (``f-<name>-<key>``, ``row-<key>``); refused when it has none."""
    slug = slugify(str(key))
    if not slug:
        msg = f"{what} {key!r} has no letter or digit to make an id from"
        raise ComponentError(msg)
    return slug


# Series a chart draws in their own colour (--ui-chart-1 to 6); ac-ui-charts.js uses the same number.
CHART_MAX_SERIES = 6
