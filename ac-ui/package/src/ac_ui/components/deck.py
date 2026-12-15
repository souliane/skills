"""The one-item-at-a-time review deck."""

from collections.abc import Iterable
from typing import Any

from ac_ui.components._markup import _badges, _pairs, _render
from ac_ui.registry import ComponentError, Example, choose, component, require_word, safe_url

DECK_ACTION_KINDS = frozenset({"primary", "default", "ghost", "danger"})


def _deck_buttons(actions: Iterable[Any], what: str) -> list[dict[str, Any]]:
    """(name, label[, kind[, key]]) specs as rendered buttons and their keyboard keys."""
    out = []
    for spec in actions:
        parts = list(spec) if isinstance(spec, (tuple, list)) else [spec, spec]
        name, text = parts[0], parts[1]
        kind = parts[2] if len(parts) > 2 else "default"  # ruff: ignore[magic-value-comparison] - optional parts
        key = parts[3] if len(parts) > 3 else ""  # ruff: ignore[magic-value-comparison]
        if key and len(str(key)) != 1:
            msg = f"{what} key is one character, not {key!r}"
            raise ComponentError(msg)
        extra = {
            "deck_action": name,
            "shortcut": str(key).lower(),
            "aria_keyshortcuts": str(key).upper() or None,
        }
        out.append(
            {
                "html": _render("button", text, kind=choose(kind, DECK_ACTION_KINDS, f"{what} kind"), **extra),
                "label": text,
                "key": str(key).upper(),
            }
        )
    return out


@component(
    markup=("end_actions",),
    block=True,
    example=Example(
        ("orders",),
        {"label": "Orders to check", "actions": [("skip", "Skip", "ghost"), ("done", "Done", "primary")]},
        "",
    ),
)
def deck(
    content: str,
    name: str,
    *,
    label: str,
    filters: Iterable[Any] = (),
    actions: Iterable[Any] = (),
    empty: str = "Nothing left in this filter.",
    end_title: str = "All done",
    end_text: str = "",
    end_after_last: bool = False,
    end_actions: Iterable[str] | str = (),
    start: str = "",
    remember: bool = True,
    escape: str = "",
    keys_hint: bool = True,
) -> dict[str, Any]:
    """One item at a time; moves only on the reader's input or the app's ``deck.next()``.

    ``actions`` are (name, label[, kind[, key]]); a key answers from the keyboard. A ``deck_item``
    may bring its own actions instead. ``start`` opens on that item's key; ``remember=False`` does
    not resume the reader's last spot. ``end_after_last`` shows the end screen after the last item
    (Next past it), with a tally of the outcomes the app recorded (``deck.outcome(key, word)``) and
    a Back button. ``end_actions`` are the app's own buttons on the end screen (ac-ui output, one or
    a list: ``{% ac_button "Go through the skipped" deck_action="skipped" as again %}``); a
    ``deck_action`` there reports ``ui:deck-action`` with no item. ``escape`` is where Esc leads
    (a URL).
    """
    buttons = _deck_buttons(actions, "deck action")
    return {
        "content": content,
        "name": name,
        "label": require_word(label, "deck label"),
        "filters": _pairs(filters, "deck filters"),
        "actions": [b["html"] for b in buttons],
        "keys": [(b["key"], b["label"]) for b in buttons if b["key"]],
        "empty": empty,
        "end_title": require_word(end_title, "deck end_title"),
        "end_text": end_text,
        "end_after_last": end_after_last,
        "end_actions": [end_actions] if isinstance(end_actions, str) else list(end_actions),
        "start": start,
        "remember": remember,
        "escape": safe_url(escape, "deck escape"),
        "keys_hint": keys_hint,
    }


@component(block=True, example=Example(("o1001",), {"title": "Acme Ltd", "subtitle": "2 Mar 2026"}, "<p>Body</p>"))
def deck_item(
    content: str,
    key: object,
    *,
    title: str,
    subtitle: str = "",
    tags: str = "",
    badges: Iterable[Any] = (),
    doc: str = "",
    doc_kind: str = "image",
    doc_pages: Iterable[str] | str = (),
    doc_total: int = 0,
    actions: Iterable[Any] | None = None,
    lazy_url: str = "",
) -> dict[str, Any]:
    """One item of a deck; ``key`` keeps the reader's place across reloads and swaps.

    ``doc`` shows the item's document beside the content (above it on phones); see ``doc_viewer``
    for ``doc_kind``, ``doc_pages`` and ``doc_total``. ``actions`` replaces the deck's buttons while
    this item is current (an empty list: none). ``lazy_url`` is fetched into the item, through htmx,
    the first time it becomes current.
    """
    own = None if actions is None else [b["html"] for b in _deck_buttons(actions, "deck_item action")]
    doc_html = (
        _render("doc_viewer", doc, title=f"Document: {title}", kind=doc_kind, pages=doc_pages, total=doc_total)
        if doc
        else ""
    )
    return {
        "content": content,
        "key": require_word(key, "deck_item key"),
        "title": require_word(title, "deck_item title"),
        "doc": doc_html,
        "subtitle": subtitle,
        "tags": tags,
        "badges": _badges(badges),
        "own_actions": own is not None,
        "actions": own or [],
        "lazy_url": safe_url(lazy_url, "deck_item lazy_url"),
    }
