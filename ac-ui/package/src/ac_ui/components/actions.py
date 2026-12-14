"""Things the reader does: buttons (also posting ones), links, phrases, button groups, confirm."""

from collections.abc import Iterable, Mapping
from typing import Any
from uuid import uuid4

from django.utils.safestring import SafeString
from django.utils.text import slugify

from ac_ui.components._markup import _as_template_writes, _hidden_fields, _hidden_inputs, _pairs, _render, _split_hx
from ac_ui.registry import NEW_TAB, ComponentError, Example, choose, component, html_attrs, require_word, safe_url

BUTTON_CLASSES = {
    "primary": "btn btn-primary",
    "default": "btn",
    "ghost": "btn btn-ghost",
    "danger": "btn btn-error",
    # A row action that removes something: red outline; the confirm step it opens is solid red.
    "danger-outline": "btn btn-outline btn-error",
}


BUTTON_SIZES = {"": "", "sm": "btn-sm"}


def _button_markup(c: Mapping[str, Any]) -> str:
    w = _as_template_writes
    label = w(c["label"])
    if c["href"]:
        current = ' aria-current="page"' if c["pressed"] else ""
        return f'<a class="{w(c["css"])}" href="{w(c["href"])}"{current}{w(c["attrs"])}>{label}</a>'
    extra = ""
    if c["disabled_reason"]:
        extra += f' disabled aria-describedby="{w(c["reason_id"])}"'
    if c["busy"]:
        extra += ' aria-busy="true"'
    if c["pressed"]:
        extra += f' aria-pressed="{w(c["pressed"])}"'
    if c["opens"]:
        extra += f' data-ui-open="{w(c["opens"])}"'
    if c["deck_action"]:
        extra += f' data-ui-deck-action="{w(c["deck_action"])}"'
    if c["shortcut"]:
        extra += f' data-ui-key="{w(c["shortcut"])}"'
    if c["confirm"]:
        extra += f' data-ui-confirm="{w(c["confirm"])}"'
        if c["confirm_body"]:
            extra += f' data-ui-confirm-body="{w(c["confirm_body"])}"'
    spinner = '<span class="ac-spinner" aria-hidden="true"></span>' if c["busy"] else ""
    reason = (
        f'<span class="ac-reason" id="{w(c["reason_id"])}">{w(c["disabled_reason"])}</span>'
        if c["disabled_reason"]
        else ""
    )
    attrs = w(c["attrs"])
    return f'<button class="{w(c["css"])}" type="{w(c["type"])}"{extra}{attrs}>{spinner}{label}</button>{reason}'


def _post_form(action: str, hidden_inputs: str, inner: str, form_attrs: str = "") -> str:
    """A small POST form around one button: the one home of ``confirm`` and ``button(post=...)``."""
    target = _as_template_writes(action)
    return f'<form class="ac-post" method="post" action="{target}"{form_attrs}>{hidden_inputs}{inner}</form>'


def _button_html(c: Mapping[str, Any]) -> str:
    """A button's markup, written here rather than in a template: a page may hold tens of thousands."""
    markup = _button_markup(c)
    return _post_form(c["post"], c["hidden_inputs"], markup, c["form_attrs"]) if c["post"] else markup


@component(html=_button_html, context_keys=("csrf_token",), example=Example(("Save order",), {"kind": "primary"}))
def button(
    label: str,
    *,
    kind: str = "default",
    size: str = "",
    block: bool = False,
    type: str = "button",
    href: str = "",
    busy: bool = False,
    disabled_reason: str = "",
    pressed: bool | None = None,
    joined: bool = False,
    confirm: str = "",
    confirm_body: str = "",
    opens: str = "",
    deck_action: str = "",
    shortcut: str = "",
    post: str = "",
    hidden_fields: Mapping[str, Any] | None = None,
    csrf_token: object = "",
    **attrs: Any,
) -> dict[str, Any]:
    """A button or a link that looks like one. Disabled always says why.

    ``opens`` is the id of a dialog it opens; ``deck_action`` and ``shortcut`` (one key) make it an
    answer of a deck. ``post`` makes it a submit button in its own small form that posts there
    through htmx (``hx-post``), with the request token and the hidden fields (``hidden_fields=`` or
    ``hidden_<name>=``); ``hx_*`` attributes then go on that form, the others on the button.
    ``hidden=True`` is the HTML attribute, as on every component.
    ``confirm`` asks first, there too.
    """
    if shortcut and len(shortcut) != 1:
        msg = f"button shortcut is one character, not {shortcut!r}"
        raise ComponentError(msg)
    if not post and (hidden_fields or any(key.startswith("hidden_") for key in attrs)):
        msg = "hidden fields belong to a posting button (post=...)"
        raise ComponentError(msg)
    if post and (href or disabled_reason):
        msg = "a posting button is neither a link nor disabled"
        raise ComponentError(msg)
    fields = _hidden_fields(hidden_fields, attrs) if post else []
    hx, attrs = _split_hx(attrs) if post else ({}, attrs)
    text = require_word(label, "button label")
    css = " ".join(
        part
        for part in (
            BUTTON_CLASSES[choose(kind, BUTTON_CLASSES, "button kind")],
            BUTTON_SIZES[choose(size, BUTTON_SIZES, "button size")],
            "btn-block" if block else "",
            "join-item" if joined else "",
            "btn-active ac-pressed" if pressed else "",
        )
        if part
    )
    if href and (disabled_reason or busy):
        msg = "a link button cannot be busy or disabled; render a button instead"
        raise ComponentError(msg)
    # Unique per render: the same disabled button may repeat on every row of a table.
    reason_id = f"{attrs.get('id') or slugify(text)}-reason-{uuid4().hex[:8]}" if disabled_reason else ""
    target = safe_url(post, "button post")
    return {
        "label": text,
        "css": css,
        "type": "submit" if post else choose(type, frozenset({"button", "submit", "reset"}), "button type"),
        "href": safe_url(href, "button href"),
        "busy": busy,
        "disabled_reason": disabled_reason,
        "reason_id": reason_id,
        "pressed": "" if pressed is None else ("true" if pressed else "false"),
        "confirm": confirm,
        "confirm_body": confirm_body,
        "opens": opens,
        "deck_action": deck_action,
        "shortcut": shortcut.lower(),
        "attrs": html_attrs(attrs),
        "post": target,
        "form_attrs": html_attrs({"hx_post": target, **hx}) if post else "",
        "hidden_inputs": _hidden_inputs(csrf_token, fields) if post else "",
    }


def _link_markup(href: str, attrs: str, inner: str) -> str:
    """A link around markup already written: the one home of ac-ui's plain link."""
    return f'<a class="link" href="{_as_template_writes(href)}"{_as_template_writes(attrs)}>{inner}</a>'


def _link_html(c: Mapping[str, Any]) -> str:
    w = _as_template_writes
    text = f"<code>{w(c['text'])}</code>" if c["code"] else w(c["text"])
    return _link_markup(c["href"], c["attrs"], text)


def _phrase_html(c: Mapping[str, Any]) -> str:
    w = _as_template_writes
    words = f"<code>{w(c['value'])}</code>" if c["code"] else w(c["value"])
    if c["datetime"]:
        words = f'<time datetime="{w(c["datetime"])}">{words}</time>'
    tag = "strong" if c["strong"] else "span"
    classes = " ".join(name for name, on in (("ac-muted", c["muted"]), ("ac-nowrap", c["nowrap"])) if on)
    css = f' class="{classes}"' if classes else ""
    inner = f"<{tag}{css}>{words}</{tag}>"
    return _link_markup(c["href"], "", inner) if c["href"] else inner


@component(html=_phrase_html, example=Example(("Acme Ltd",), {"strong": True}))
def phrase(
    value: object,
    *,
    strong: bool = False,
    muted: bool = False,
    code: bool = False,
    href: str = "",
    nowrap: bool = False,
    datetime: str = "",
) -> dict[str, Any]:
    """A few words inline: ``strong``, ``muted`` (secondary), ``code``, or a link (``href``).

    ``nowrap`` keeps the words on one line (a date, an amount with its unit). ``datetime`` (ISO
    8601) makes the words a ``<time>`` that does not break either, for a date as text:
    ``phrase("30 Nov 2026, 09:12 UTC", datetime="2026-11-30T09:12Z")``.
    For a part of a table cell (``rows=``): ``[phrase(vendor, strong=True), phrase(detail, muted=True)]``.
    ``text`` is the block of text as written, with its line breaks.
    """
    return {
        "value": "" if value is None else value,
        "strong": strong,
        "muted": muted,
        "code": code,
        "href": safe_url(href, "phrase href"),
        "nowrap": nowrap or bool(datetime),
        "datetime": datetime,
    }


@component(html=_link_html, example=Example(("Order 1042", "/orders/1042")))
def link(text: str, href: str, *, code: bool = False, new_tab: bool = False, **attrs: Any) -> dict[str, Any]:
    """A plain link; ``code`` sets its text as code (a path, a key), ``new_tab`` opens it in a new tab.

    Usable as a part of a table row (``rows=``); ``href`` is link-checked like every other.
    """
    return {
        "text": require_word(text, "link text"),
        "href": safe_url(require_word(href, "link href"), "link href"),
        "code": code,
        "attrs": html_attrs({**(NEW_TAB if new_tab else {}), **attrs}),
    }


@component(
    example=Example(("View",), {"options": [("list", "List"), ("cards", "Cards")], "current": "list", "name": "view"})
)
def button_group(
    label: str,
    *,
    options: Iterable[Any] | str,
    current: str = "",
    name: str,
    submits: bool = False,
    **attrs: Any,
) -> dict[str, Any]:
    """Joined choices: radios (a form field, no JS), or with ``submits`` buttons that post their value.

    An option may be (value, label, {attrs}) to give its own button ``hx_post``, ``hx_vals`` and the
    like (with ``submits``). The choices wrap onto more lines on a narrow screen.
    """
    options_out: list[tuple[str, str, SafeString]] = []
    for entry in _pairs(options, "button_group options") if isinstance(options, str) else options:
        if isinstance(entry, (tuple, list)) and len(entry) == 3:  # ruff: ignore[magic-value-comparison] - with attrs
            options_out.append((str(entry[0]), str(entry[1]), html_attrs(entry[2])))
        else:
            options_out += [(v, lbl, SafeString("")) for v, lbl in _pairs([entry], "button_group options")]
    if not options_out:
        msg = "button_group needs at least one option"
        raise ComponentError(msg)
    return {
        "label": require_word(label, "button_group label"),
        "options": [
            {"value": v, "label": lbl, "current": v == str(current), "attrs": extra} for v, lbl, extra in options_out
        ],
        "name": name,
        "submit": submits,
        "attrs": html_attrs(attrs),
    }


def _confirm_html(c: Mapping[str, Any]) -> str:
    return _post_form(c["action"], c["hidden_inputs"], c["button"])


@component(
    html=_confirm_html,
    context_keys=("csrf_token",),
    example=Example(("Approve",), {"question": "Approve this request?", "action": "/requests/7/approve"}),
)
def confirm(
    label: str,
    *,
    question: str,
    action: str,
    body: str = "",
    kind: str = "primary",
    csrf_token: object = "",
) -> dict[str, Any]:
    """A POST form whose button asks first (in a daisyUI modal, no inline script).

    A confirmed action changes state, so it always posts, with the CSRF token.
    """
    return {
        "button": _render(
            "button",
            label,
            kind=kind,
            type="submit",
            confirm=require_word(question, "confirm question"),
            confirm_body=body,
        ),
        "action": safe_url(action, "confirm action"),
        "hidden_inputs": _hidden_inputs(csrf_token),
    }
