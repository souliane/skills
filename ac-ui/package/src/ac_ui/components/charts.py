"""Charts drawn from their tables, and sparklines."""

from collections.abc import Iterable
from typing import Any

from ac_ui.registry import Example, choose, component, require_word

CHART_KINDS = frozenset({"line", "range", "bars", "stack"})


@component(block=True, example=Example(("line", "Visits per month"), {"sub": "Web and app"}, ""))
def chart(
    content: str,
    kind: str,
    title: str,
    *,
    sub: str = "",
    unit: str = "",
    decimals: int | None = None,
    zero: bool = True,
    inner: str = "",
    outer: str = "",
    other: str = "Other",
) -> dict[str, Any]:
    """A chart drawn by ac-ui-charts.js from the table in the block, which stays as its data view.

    ``range`` reads 3 value columns (low, median, high: one band) or 5 (two bands), plus an optional
    last "actual" column. ``stack`` draws at most ``CHART_MAX_SERIES`` parts and folds the rest into
    one part named ``other``, so every share is of the whole.
    """
    return {
        "content": content,
        "kind": choose(kind, CHART_KINDS, "chart kind"),
        "title": require_word(title, "chart title"),
        "sub": sub,
        "unit": unit,
        "decimals": "" if decimals is None else decimals,
        "zero": zero,
        "inner": inner,
        "outer": outer,
        "other": other,
    }


@component(example=Example(("3,5,4,8,7",), {"label": "Orders per day, last 5 days"}))
def spark(values: str | Iterable[object], *, label: str) -> dict[str, Any]:
    """A tiny trend line for a stat tile; ``label`` says what it shows."""
    numbers = values if isinstance(values, str) else ",".join(str(v) for v in values)
    return {"values": numbers, "label": require_word(label, "spark label")}
