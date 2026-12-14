"""Figures and text: key-value lists, key figures, amounts, deltas, text, pagination, codes."""

from collections.abc import Iterable, Mapping
from decimal import Decimal
from typing import Any

from django.utils.safestring import SafeString

from ac_ui.components._markup import EMPTY, _fact_pairs, _number, _render, format_number, shown
from ac_ui.registry import ComponentError, Example, choose, component, require_word, safe_url


@component(markup=("pairs",), example=Example(([("Customer", "Acme Ltd"), ("Due", "12 Mar 2026")],)))
def key_value(pairs: Iterable[Any] | Mapping[str, Any], *, numeric: bool = False, emphasis: str = "") -> dict[str, Any]:
    """Facts as a description list; values may be other components' output (a missing one shows a dash).

    ``numeric`` lines the values up on the right with tabular figures, key and value on one row.
    ``emphasis`` names the key of the line that sums the others up (a total), set apart in bold.
    """
    rows = [(require_word(k, "key_value key"), shown(v)) for k, v in _fact_pairs(pairs)]
    if emphasis and emphasis not in {k for k, _ in rows}:
        msg = f"key_value emphasis names a key it does not have: {emphasis!r}"
        raise ComponentError(msg)
    return {"pairs": [(k, v, k == emphasis) for k, v in rows], "numeric": numeric}


@component(block=True, example=Example((), {}, ""))
def stats(content: str) -> dict[str, Any]:
    """A row of ``ac_stat`` tiles that wraps on phones."""
    return {"content": content}


@component(example=Example(("Open orders", 1240), {"delta": 12, "note": "since Monday"}))
def stat(
    label: str,
    value: object,
    *,
    unit: str = "",
    decimals: int | None = None,
    delta: object = None,
    delta_unit: str = "",
    better: str = "up",
    note: str = "",
) -> dict[str, Any]:
    """One key figure, large, with its label, an optional change and a note."""
    shown = format_number(value, decimals) if isinstance(value, (int, float, Decimal)) else value
    return {
        "label": require_word(label, "stat label"),
        "value": shown,
        "unit": unit,
        "delta": _render("delta", delta, unit=delta_unit, better=better) if delta is not None else "",
        "note": note,
    }


@component(example=Example((-1240.5,), {"currency": "EUR"}))
def amount(value: object, *, currency: str = "", decimals: int = 2, signed: bool = False) -> dict[str, Any]:
    """Money with tabular figures, the sign in the text and the currency after it; ``None`` shows a dash."""
    if value is None:
        return {"text": EMPTY, "currency": "", "negative": False}
    number = _number(value, "amount")
    return {
        "text": format_number(number, decimals, signed=signed),
        "currency": currency,
        "negative": number < 0,
    }


@component(example=Example((2.4,), {"unit": "%"}))
def delta(value: object, *, unit: str = "", better: str = "up", decimals: int | None = None) -> dict[str, Any]:
    """A change with an arrow, a sign and a word for screen readers; colour only repeats them."""
    number = _number(value, "delta")
    direction = "up" if number > 0 else "down" if number < 0 else "flat"
    choose(better, frozenset({"up", "down", "none"}), "delta better")
    judged = "neutral" if better == "none" or direction == "flat" else ("good" if direction == better else "bad")
    return {
        "text": format_number(number, decimals, signed=True) + unit,
        "glyph": {"up": "▲", "down": "▼", "flat": "▬"}[direction],
        "word": {"up": "Up", "down": "Down", "flat": "No change"}[direction],
        "judged": judged,
    }


_PAGE_MARKER = "{n}"


def _page_url(href: str, page: int) -> str:
    """``href`` with its literal page marker replaced by the page number; nothing else in it is read."""
    return safe_url(href.replace(_PAGE_MARKER, str(page)), "pagination href")


@component(example=Example((), {"page": 3, "page_count": 9}))
def pagination(*, page: int, page_count: int, href: str = "?page={n}", label: str = "Pages") -> dict[str, Any]:
    """Previous, a few page numbers, next. Phones keep the current page and the arrows."""
    pages = page_count
    if pages < 1 or not 1 <= page <= pages:
        msg = f"pagination page {page} is outside 1 to {pages}"
        raise ComponentError(msg)
    window = sorted({1, pages, *range(max(1, page - 1), min(pages, page + 1) + 1)})
    links, last = [], 0
    for n in window:
        if n - last > 1:
            links.append({"gap": True})
        links.append({"n": n, "href": _page_url(href, n), "current": n == page})
        last = n
    return {
        "label": require_word(label, "pagination label"),
        "links": links,
        "prev": _page_url(href, page - 1) if page > 1 else "",
        "next": _page_url(href, page + 1) if page < pages else "",
    }


@component(example=Example(("A very long customer name that does not fit on a phone",), {}))
def truncate(text: str, *, max_lines: int = 1) -> dict[str, Any]:
    """A label cut to its box after ``max_lines`` lines; the full text stays in the title and for screen readers."""
    return {
        "text": require_word(text, "truncate text"),
        "lines": choose(str(max_lines), frozenset({"1", "2", "3"}), "truncate max_lines"),
    }


@component(example=Example((["4F7K-2Q9D", "8M3T-6W1X"],), {}))
def secret_codes(codes: Iterable[str], *, label: str = "Recovery codes", id: str = "recovery-codes") -> dict[str, Any]:
    """One-time codes to keep, with a Copy button; each works once."""
    items = [require_word(code, "secret_codes code") for code in codes]
    if not items:
        msg = "secret_codes needs at least one code"
        raise ComponentError(msg)
    return {"codes": items, "label": require_word(label, "secret_codes label"), "id": id}


@component(
    raw=("svg",), example=Example((SafeString('<svg viewBox="0 0 1 1"></svg>'),), {"secret": "JBSWY3DPEHPK3PXP"})
)
def qr_figure(
    svg: object, *, secret: str, label: str = "Scan this code with your authenticator app."
) -> dict[str, Any]:
    """A QR code the server drew as SVG, with the same key as text for people who cannot scan."""
    if not isinstance(svg, SafeString) or not str(svg).lstrip().startswith("<svg"):
        msg = "qr_figure takes an <svg> the server made, marked safe; it never draws or fetches one"
        raise ComponentError(msg)
    key = require_word(secret, "qr_figure secret").replace(" ", "")
    return {"svg": svg, "key": " ".join(key[i : i + 4] for i in range(0, len(key), 4)), "label": label}


@component(example=Example(("First line\nSecond line, kept as written.",)))
def text(value: object, *, label: str = "") -> dict[str, Any]:
    """Plain text as written: line breaks kept, long lines and words wrapped, never markup."""
    return {"value": "" if value is None else str(value), "label": label}
