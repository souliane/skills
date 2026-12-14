"""Forms and their fields, filters, sign-in, uploads, ranges and inline edits."""

from collections.abc import Iterable, Mapping
from typing import Any

from django.utils.safestring import SafeString
from django.utils.text import slugify

from ac_ui.components._markup import _hidden_fields, _hidden_inputs, _key_slug, _pairs, _render, _split_hx
from ac_ui.registry import (
    ComponentError,
    Example,
    attr_pairs,
    choose,
    component,
    html_attrs,
    is_bound_field,
    plain_text,
    require_word,
    safe_url,
)


def _messages(error: object) -> list[str]:
    """An error as its messages: one text, or a list of them (a Django ErrorList), blank ones left out."""
    items = error if isinstance(error, (list, tuple)) else [error]
    return [str(item) for item in items if item is not None and str(item).strip()]


def _error_notice(error: object) -> str:
    """A danger notice with the error's messages on one line, or nothing when there are none."""
    messages = _messages(error)
    return _render("notice", SafeString(""), " ".join(messages), tone="danger") if messages else ""


def _nav_pairs(nav: Iterable[Any]) -> list[tuple[str, str]]:
    """Navigation items as (href, label): pairs are written (label, href), as people read them."""
    return [(href, label) for label, href in _pairs(nav, "nav")]


WIDGET_CLASSES = {
    "checkbox": "checkbox",
    "radio": "radio",
    "select": "select w-full",
    "textarea": "textarea w-full",
    "input": "input w-full",
}


def _widget_kind(bound: Any) -> str:
    widget = bound.field.widget
    input_type = getattr(widget, "input_type", "")
    if input_type in {"checkbox", "radio"}:
        return input_type
    if input_type == "select" or widget.__class__.__name__.endswith("Select"):
        return "select"
    if widget.__class__.__name__ == "Textarea":
        return "textarea"
    return "input"


def _bound_field_context(bound: Any, extra: Mapping[str, Any], *, hint: str = "", css: str = "") -> dict[str, Any]:
    """A BoundField's context; ``hint`` is used when the field has no help text, ``css`` replaces the class.

    Both are known before the widget renders, so its class and ``aria-describedby`` include them.
    The widget is Django's own markup: attrs the form class itself marks safe are written as Django
    writes them in ``{{ form.field }}``.
    """
    kind = _widget_kind(bound)
    field_id = plain_text(str(bound.id_for_label or bound.html_name))
    errors = [plain_text(str(e)) for e in bound.errors]
    hint = plain_text(str(bound.help_text or "")) or hint
    described = " ".join(x for x in (f"{field_id}-hint" if hint else "", f"{field_id}-error" if errors else "") if x)
    attrs = {"class": css or WIDGET_CLASSES[kind], **dict(attr_pairs(extra))}
    if errors:
        attrs["aria-invalid"] = "true"
    if described:
        attrs["aria-describedby"] = described
    return {
        "label": plain_text(str(bound.label)),
        "id": field_id,
        "control": bound.as_widget(attrs=attrs),  # Django's widget markup, its values encoded by Django
        "kind": kind,
        "check": kind == "checkbox",
        "hint": hint,
        "errors": errors,
        "required": bound.field.required,
    }


@component(
    raw=("field",),
    example=Example(
        ("Amount",),
        {"name": "amount", "inputmode": "decimal", "hint": "In euros.", "error": "Enter a number, like 40.00."},
    ),
)
def field(
    field: Any,
    *,
    name: str = "",
    type: str = "text",
    value: object = "",
    hint: str = "",
    error: str | Iterable[str] = "",
    required: bool = False,
    options: Iterable[Any] | str = (),
    height: int = 0,
    id: str = "",
    placeholder: str = "",
    label_hidden: bool = False,
    optional_note: bool = True,
    **attrs: Any,
) -> dict[str, Any]:
    """A labelled control with hint and error: a Django BoundField, or a label plus the control's details.

    Optional fields say "(optional)"; required ones are the default. ``optional_note=False`` drops
    that word (a form where every field is optional says so once instead). ``label_hidden`` keeps
    the label for screen readers only, for a control in a table cell or a toolbar whose column or
    group already names it. ``height`` (a number of lines) makes it a text area. Extra attributes
    (``min``, ``max``, ``step``, ``maxlength``, ``hx_*`` ...) go on the control.
    """
    if is_bound_field(field):
        context = _bound_field_context(field, attrs, hint=hint)
        return {**context, "label_hidden": label_hidden, "optional_note": optional_note}
    label = require_word(plain_text(field), "field label")
    field_name = name or slugify(label).replace("-", "_")
    field_id = id or f"f-{field_name}"
    option_pairs = _pairs(options, "field options")
    kind = "select" if option_pairs else "textarea" if height else "checkbox" if type == "checkbox" else "input"
    return {
        "label": label,
        "id": field_id,
        "name": field_name,
        "type": type,
        "value": "" if value is None else value,
        "kind": kind,
        "check": kind == "checkbox",
        "css": WIDGET_CLASSES[kind],
        "options": [
            {"value": v, "label": lbl, "selected": v == str(value)} for v, lbl in _pairs(options, "field options")
        ],
        "rows": height,
        "hint": hint,
        "errors": _messages(error),
        "required": required,
        "placeholder": placeholder,
        "label_hidden": label_hidden,
        "optional_note": optional_note,
        "attrs": html_attrs(attrs),
    }


OTP_ATTRS = {"inputmode": "numeric", "autocomplete": "one-time-code", "pattern": "[0-9 ]*"}


OTP_CSS = "input w-full ac-otp"


@component(raw=("bound",), example=Example((), {"label": "6-digit code"}))
def otp_input(
    bound: Any = None,
    *,
    label: str = "Code",
    name: str = "code",
    length: int = 6,
    error: str | Iterable[str] = "",
    hint: str = "",
    id: str = "",
    **attrs: Any,
) -> dict[str, Any]:
    """One real one-time-code input: paste, autofill and the number pad all work.

    Takes a Django BoundField (its errors and id come with it) or a label; ``id`` tells several
    apart on one page.
    """
    hint = hint or f"{length} digits."
    if bound is not None and is_bound_field(bound):
        context = _bound_field_context(bound, {**OTP_ATTRS, **attrs}, hint=hint, css=OTP_CSS)
        return {**context, "label_hidden": False, "optional_note": True}
    context = field(label, name=name, error=error, hint=hint, required=True, id=id, **OTP_ATTRS, **attrs)
    return {**context, "css": OTP_CSS}


@component(block=True, example=Example((), {"label": "Filter orders"}, ""))
def filter_bar(
    content: str,
    *,
    label: str = "Filter",
    action: str = "",
    submit: str = "Apply",
    reset_href: str = "",
    live: str = "",
    **attrs: Any,
) -> dict[str, Any]:
    """Search and filters in one row above what they filter; folded behind a button on phones.

    ``live="#target"`` narrows as the reader types: htmx gets the form's action into that target
    (``hx-trigger="input changed delay:300ms, change"``, morphed, the URL pushed). The Apply button
    stays for pages without JS. Other attributes (``id``, ``hx_*``) go on the form.
    """
    if live:
        attrs = {
            "hx_get": action or "",
            "hx_trigger": "input changed delay:300ms, change",
            "hx_target": live,
            "hx_swap": "morph:outerHTML",
            "hx_sync": "this:replace",
            "hx_push_url": "true",
            **attrs,
        }
    return {
        "attrs": html_attrs(attrs),
        "content": content,
        "label": require_word(label, "filter_bar label"),
        "action": safe_url(action, "filter_bar action"),
        "submit": require_word(submit, "filter_bar submit"),
        "reset_href": safe_url(reset_href, "filter_bar reset_href"),
    }


@component(
    markup=("alternatives",),
    block=True,
    context_keys=("csrf_token",),
    example=Example(("Sign in to Acme",), {"action": "/sign-in"}, ""),
)
def sign_in(
    content: str,
    title: str,
    *,
    action: str = "",
    submit: str = "Sign in",
    lead: str = "",
    brand: str = "",
    error: str | Iterable[str] = "",
    links: Iterable[Any] = (),
    alternatives: object = "",
    csrf_token: object = "",
    **attrs: Any,
) -> dict[str, Any]:
    """A sign-in card: fields are the block; an error says what to do; links below (reset, help).

    ``alternatives`` is rendered HTML shown above the fields (a passkey button, made with
    ``{% ac_button ... as passkey %}``). Other attributes (``hx_post``, ``data_*``, ``id``) go on the form.
    """
    return {
        "attrs": html_attrs(attrs),
        "alternatives": alternatives,
        "content": content,
        "title": require_word(title, "sign_in title"),
        "action": safe_url(action, "sign_in action"),
        "submit": require_word(submit, "sign_in submit"),
        "lead": lead,
        "brand": brand,
        "error": _error_notice(error),
        "links": [(safe_url(href, "sign_in links"), label) for href, label in _nav_pairs(links)],
        "hidden_inputs": _hidden_inputs(csrf_token),
    }


@component(
    context_keys=("csrf_token",),
    example=Example(("Photo of the delivery slip",), {"hint": "A photo or a PDF, up to 10 MB."}),
)
def upload(
    label: str,
    *,
    name: str = "file",
    accept: str = "image/*,application/pdf",
    camera: bool = True,
    multiple: bool = False,
    hint: str = "",
    id: str = "",
    action: str = "",
    target: str = "",
    csrf_token: object = "",
) -> dict[str, Any]:
    """A file field that previews images and offers the camera (on phones, and a webcam on a computer).

    On a computer with a webcam, a "Take a picture" button opens it in the page.

    With ``action``, the chosen file is posted there at once (multipart, through htmx, with the
    CSRF token) and the answer is swapped into ``target``.
    """
    return {
        "action": safe_url(action, "upload action"),
        "target": target,
        "hidden_inputs": _hidden_inputs(csrf_token),
        "label": require_word(label, "upload label"),
        "name": name,
        "accept": accept,
        "camera": camera,
        "multiple": multiple,
        "hint": hint,
        "id": id or f"f-{slugify(label)}",
    }


@component(example=Example(("Status",), {"name": "status", "options": "Waiting|Paid|Failed", "selected": ["Waiting"]}))
def filter_chips(
    label: str, *, name: str, options: Iterable[Any] | str, selected: Iterable[str] = ()
) -> dict[str, Any]:
    """Toggle chips for a filter form: checkboxes drawn as buttons, no JS."""
    chosen = {str(s) for s in selected}
    return {
        "label": require_word(label, "filter_chips label"),
        "name": name,
        "options": [
            {"value": v, "label": lbl, "checked": v in chosen} for v, lbl in _pairs(options, "filter_chips options")
        ],
    }


RANGE_TYPES = frozenset({"number", "date"})


@component(name="range", example=Example(("Amount",), {"name": "amount", "unit": "EUR"}))
def range_(
    label: str,
    *,
    name: str,
    low: object = "",
    high: object = "",
    type: str = "number",
    unit: str = "",
    hint: str = "",
) -> dict[str, Any]:
    """A from-to pair for amounts or dates, as ``<name>_min`` and ``<name>_max``."""
    return {
        "label": require_word(label, "range label"),
        "name": name,
        "id": f"f-{slugify(name)}",
        "low": low,
        "high": high,
        "type": choose(type, RANGE_TYPES, "range type"),
        "unit": unit,
        "hint": hint,
    }


@component(
    context_keys=("csrf_token",),
    example=Example(
        ("Delivery day",),
        {
            "name": "delivery_day",
            "value": "Friday",
            "default": "Monday",
            "action": "/settings/delivery",
            "options": "Monday|Wednesday|Friday",
        },
    ),
)
def inline_edit(
    label: str,
    *,
    name: str,
    value: object,
    action: str,
    default: object = None,
    options: Iterable[Any] | str = (),
    type: str = "text",
    compact: bool = False,
    key: object = "",
    id: str = "",
    hidden_fields: Mapping[str, Any] | None = None,
    csrf_token: object = "",
    **attrs: Any,
) -> dict[str, Any]:
    """One setting saved on change (htmx posts it and swaps the answer in), with a Save button without JS.

    With ``default``, a badge says whether the value is the default or differs from it. ``compact``
    (a cell of a table) keeps the label for screen readers only and the Save button for pages without
    JS only. ``key`` (the row's key) gives each row its own control id, ``f-<name>-<key>``; ``id``
    sets it outright. A compact one needs either, since it sits in a row among others.
    ``hidden_fields`` (or ``hidden_<name>=``) adds hidden fields, sent with and without JS (an
    app's own request token, the row's key); ``hx_headers`` (a JSON object) sends headers instead.
    The form makes the request, on a change and on Enter alike (never a whole-page post while htmx
    runs), so it carries the hidden fields and every ``hx_*`` attribute (``hx_target``,
    ``hx_swap``, ``hx_vals``, ``hx_headers`` override the defaults). Other extra attributes
    (``inputmode``, ``placeholder``) go on the control.
    """
    if compact and not (key or id):
        msg = "a compact inline_edit sits in a row among others: give it key= (the row's key) or id="
        raise ComponentError(msg)
    pairs = _pairs(options, "inline_edit options")
    fields = _hidden_fields(hidden_fields, attrs)
    hx, control_attrs = _split_hx(attrs)
    state = ""
    if default is not None:
        same = str(value) == str(default)
        state = (
            _render("badge", "Same as default", glyph=False)
            if same
            else _render("badge", f"Differs from the default ({default})", "info", glyph=False)
        )
    return {
        "label": require_word(label, "inline_edit label"),
        "name": name,
        "id": id
        or "-".join(part for part in ("f", slugify(name), _key_slug(key, "inline_edit key") if key else "") if part),
        "value": value,
        "action": safe_url(action, "inline_edit action"),
        "hidden_inputs": _hidden_inputs(csrf_token, fields),
        "options": [{"value": v, "label": lbl, "selected": v == str(value)} for v, lbl in pairs],
        "type": type,
        "state": state,
        "compact": compact,
        "hx": html_attrs(
            {
                "hx_post": safe_url(action, "inline_edit action"),
                # Enter fires change, then submit: the second is dropped while the first is in flight.
                "hx_trigger": "change, submit",
                "hx_sync": "this:drop",
                "hx_target": "this",
                "hx_swap": "outerHTML",
                **hx,
            }
        ),
        "attrs": html_attrs(control_attrs),
    }


@component(block=True, context_keys=("csrf_token",), example=Example((), {"action": "/enrol", "submit": "Enrol"}, ""))
def form(
    content: str,
    *,
    action: str = "",
    method: str = "post",
    submit: str = "",
    hidden_fields: Mapping[str, Any] | None = None,
    error: str | Iterable[str] = "",
    optional_note: bool = True,
    csrf_token: object = "",
    **attrs: Any,
) -> dict[str, Any]:
    """A form: the fields are the block; hidden values, a non-field error and an optional submit button.

    ``optional_note=False`` (a form where every field is optional) says "All fields are optional." once
    and drops the "(optional)" of each field inside it, Django-rendered fields included.

    A POST form carries the CSRF token; a GET form never does. Buttons that each post their own value
    go in the block (``{% ac_button "Approve" type="submit" name="verdict" value="approve" confirm=... %}``).
    """
    chosen = choose(method.lower(), frozenset({"post", "get"}), "form method")
    return {
        "content": content,
        "action": safe_url(action, "form action"),
        "method": chosen,
        "submit": submit,
        "hidden_inputs": _hidden_inputs(csrf_token if chosen == "post" else "", _hidden_fields(hidden_fields, attrs)),
        "error": _error_notice(error),
        "all_optional": not optional_note,
        "attrs": html_attrs(attrs),
    }
