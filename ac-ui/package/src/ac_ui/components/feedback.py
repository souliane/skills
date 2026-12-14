"""What the page tells the reader: toasts, notices, badges, counts, steps, timelines, meters, logs."""

from collections.abc import Iterable, Mapping
from typing import Any

from ac_ui.components._markup import HUE_CLASSES, _number, _pairs, _render, format_number
from ac_ui.registry import ComponentError, Example, choose, component, html_attrs, plain_text, require_word, safe_url

TONES = frozenset({"neutral", "info", "ok", "warn", "danger"})


# The one place a status word becomes a tone. An unknown word reads neutral, so
# red appears only for words that name a real fault.
STATUS_TONES = {
    "success": "ok",
    "done": "ok",
    "passed": "ok",
    "green": "ok",
    "warning": "warn",
    "yellow": "warn",
    "error": "danger",
    "critical": "danger",
    "failed": "danger",
    "red": "danger",
    "debug": "neutral",
}


GLYPHS = {"neutral": "", "info": "i", "ok": "✓", "warn": "!", "danger": "✕"}


BADGE_CLASSES = {
    "neutral": "badge badge-ghost",
    "info": "badge badge-soft badge-info",
    "ok": "badge badge-soft badge-success",
    "warn": "badge badge-soft badge-warning",
    "danger": "badge badge-soft badge-error",
}


ALERT_CLASSES = {
    "neutral": "alert alert-soft",
    "info": "alert alert-soft alert-info",
    "ok": "alert alert-soft alert-success",
    "warn": "alert alert-soft alert-warning",
    "danger": "alert alert-soft alert-error",
}


def tone_of(word: object) -> str:
    """A tone name, or a status word mapped to one; anything else is neutral."""
    key = str(word or "").strip().lower()
    return key if key in TONES else STATUS_TONES.get(key, "neutral")


@component(raw=("messages",), example=Example(([("Order 1042 saved", "success")],)))
def toasts(messages: Iterable[Any] = ()) -> dict[str, Any]:
    """Django messages (or (text, tone) pairs) handed to the JS, which shows them as toasts."""
    items = []
    for message in messages:
        if isinstance(message, (tuple, list)):
            text, tone = message[0], message[1] if len(message) > 1 else ""
        elif isinstance(message, Mapping):
            text, tone = message.get("text", ""), message.get("tone", "")
        else:
            text, tone = getattr(message, "message", message), getattr(message, "tags", "")
        tones = [tone_of(part) for part in str(plain_text(tone)).split()] or ["neutral"]
        chosen = next((t for t in tones if t != "neutral"), "neutral")
        items.append({"text": require_word(plain_text(str(text)), "toast"), "tone": chosen})
    return {"items": items}


@component(block=True, example=Example(("Read-only.",), {"tone": "warn"}, "Changes are paused during the upgrade."))
def notice(content: str, title: str = "", *, tone: str = "info", dismissible: bool = False) -> dict[str, Any]:
    """A page or form note. A danger notice is an alert; the others are a status."""
    if not str(title).strip() and not str(content).strip():
        require_word("", "notice")
    resolved = tone_of(tone)
    return {
        "content": content,
        "title": title,
        "css": ALERT_CLASSES[resolved],
        "glyph": GLYPHS[resolved] or "i",
        "role": "alert" if resolved == "danger" else "status",
        "dismissible": dismissible,
    }


@component(
    example=Example(
        ("No orders yet",),
        {"text": "New orders show here.", "action_label": "Add an order", "action_href": "/orders/new"},
    )
)
def empty_state(title: str, *, text: str = "", action_label: str = "", action_href: str = "") -> dict[str, Any]:
    """What is empty, and what to do next."""
    if bool(action_label) != bool(action_href):
        msg = "empty_state takes both action_label and action_href, or neither"
        raise ComponentError(msg)
    return {
        "title": require_word(title, "empty_state title"),
        "text": text,
        "label": action_label,
        "href": safe_url(action_href, "empty_state action_href"),
    }


@component(example=Example(("Paid",), {"tone": "ok"}))
def badge(
    word: object,
    tone: str = "neutral",
    *,
    value: object = "",
    href: str = "",
    hue: int = 0,
    title: str = "",
    glyph: bool = True,
    **attrs: Any,
) -> dict[str, Any]:
    """A status or label with its word (and a glyph for status tones); ``hue`` 1-6 marks a category.

    A linked badge takes ``target="_blank"`` (``rel="noopener"`` is added) or ``hx_*`` attributes.
    """
    resolved = tone_of(tone)
    if hue and hue not in HUE_CLASSES:
        msg = f"badge hue is 1 to 6, not {hue!r}"
        raise ComponentError(msg)
    css = BADGE_CLASSES[resolved] + (" " + HUE_CLASSES[hue] if hue else "")
    return {
        "word": require_word(word, "badge"),
        "css": css,
        "glyph": GLYPHS[resolved] if glyph else "",
        "value": "" if value is None else value,
        "href": safe_url(href, "badge href"),
        "title": title,
        "attrs": html_attrs(attrs),
    }


@component(example=Example(("Requested|Approved|Packed|Shipped",), {"current": "Packed"}))
def steps(items: Iterable[Any] | str, *, current: str, label: str = "Progress") -> dict[str, Any]:
    """A lifecycle rail: done steps filled, the current one marked; stacked on phones."""
    names = [name for _, name in _pairs(items, "steps")]
    if current not in names:
        msg = f"steps current must be one of {names}, not {current!r}"
        raise ComponentError(msg)
    at = names.index(current)
    return {
        "label": require_word(label, "steps label"),
        "items": [{"name": n, "done": i <= at, "current": i == at} for i, n in enumerate(names)],
    }


@component(example=Example(([("2 Mar, 09:12", "Order placed"), ("3 Mar, 14:40", "Paid")],)))
def timeline(events: Iterable[Any]) -> dict[str, Any]:
    """What happened, newest last: a time and a sentence per event."""
    rows = []
    for event in events:
        when, text = (event["when"], event["text"]) if isinstance(event, Mapping) else event
        rows.append({"when": when, "text": require_word(text, "timeline event")})
    return {"events": rows}


METER_CLASSES = {
    "neutral": "progress",
    "info": "progress progress-info",
    "ok": "progress progress-success",
    "warn": "progress progress-warning",
    "danger": "progress progress-error",
}


@component(example=Example(("Storage used", 62), {"text": "62 of 100 GB"}))
def meter(label: str, value: object, *, max: float = 100, text: str = "", tone: str = "neutral") -> dict[str, Any]:
    """A measured amount (a number) against its limit, with the figures in words."""
    value = _number(value, "meter value")
    if not 0 <= value <= max:
        msg = f"meter value {value} is outside 0 to {max}"
        raise ComponentError(msg)
    return {
        "label": require_word(label, "meter label"),
        "value": value,
        "max": max,
        "text": text or f"{format_number(value)} of {format_number(max)}",
        "css": METER_CLASSES[tone_of(tone)],
    }


HEALTH_TONES = {"ok": "ok", "waiting": "warn", "fix": "danger"}


@component(
    example=Example(
        (
            [
                {
                    "state": "ok",
                    "word": "Running",
                    "name": "Nightly export",
                    "detail": "Last run at 02:00.",
                    "when": "02:00",
                }
            ],
        )
    )
)
def health_list(rows: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
    """Status, name, what to do, when. Only a row that needs fixing is red, and it says what to do."""
    items = []
    for row in rows:
        state = choose(str(row.get("state", "")), HEALTH_TONES, "health_list state")
        if state == "fix" and not str(row.get("detail", "")).strip():
            msg = "a health row that needs fixing says what to do (detail)"
            raise ComponentError(msg)
        items.append(
            {
                "badge": _render("badge", row.get("word", ""), HEALTH_TONES[state]),
                "name": require_word(row.get("name"), "health_list name"),
                "detail": row.get("detail", ""),
                "when": row.get("when", ""),
            }
        )
    return {"rows": items}


@component(block=True, example=Example(("Prices include VAT.",), {}, "Price"))
def tooltip(content: str, text: str) -> dict[str, Any]:
    """Extra words on hover and keyboard focus; never the only place for information."""
    return {"content": content, "text": require_word(text, "tooltip text")}


LOG_LEVELS = frozenset({"info", "warn", "error"})


@component(example=Example(([("09:12:01", "Export started", "info")],), {"id": "export-log"}))
def log(lines: Iterable[Any], *, id: str, title: str = "Log") -> dict[str, Any]:
    """A log for drill-down pages: follows new lines only while the reader is at the end."""
    rows = []
    for line in lines:
        if isinstance(line, str):
            rows.append({"time": "", "text": line, "level": "info"})
        else:
            time, text, level = (*line, "info")[:3]
            rows.append({"time": time, "text": text, "level": choose(level, LOG_LEVELS, "log level")})
    return {"rows": rows, "id": require_word(id, "log id"), "title": title}


@component(example=Example((3,), {"label": "new"}))
def count(value: object, *, label: str) -> dict[str, Any]:
    """A small number next to a place or a heading; ``label`` says what it counts, for screen readers."""
    return {"value": format_number(value, 0), "label": require_word(label, "count label")}


@component(
    example=Example(
        ([("Sam Lee", "09:12", "Can it come on Friday?"), ("Acme support", "09:20", "Yes, Friday works.")],)
    )
)
def transcript(entries: Iterable[Any], *, label: str = "Conversation", me: str = "") -> dict[str, Any]:
    """Who said what and when, for a drill-down page; who wrote it is always in words."""
    rows = []
    for entry in entries:
        who, when, text = (entry["who"], entry.get("when", ""), entry["text"]) if isinstance(entry, Mapping) else entry
        rows.append(
            {"who": require_word(who, "transcript who"), "when": when, "text": text, "mine": bool(me) and who == me}
        )
    return {"entries": rows, "label": require_word(label, "transcript label")}
