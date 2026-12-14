"""Data tables: the table and its column plan, cells (written in Python), detail rows."""

from collections.abc import Iterable, Mapping
from typing import Any

from django.utils.safestring import SafeString

from ac_ui.components._markup import _as_template_writes, _key_slug, shown
from ac_ui.registry import ComponentError, Example, component, html_attrs, require_word


def column_plan(
    columns: str, numeric_columns: str = "", primary_column: str = "", code_columns: str = ""
) -> dict[str, list[str]]:
    """A table's column plan: for each column label, which of numeric, primary and code it is.

    The one home of those column options, for ``rows`` and for the ``ac_cell`` tags inside the table.
    """
    labels = [label.strip() for label in str(columns).split("|") if label.strip()]
    if not labels:
        msg = "table needs its column labels, as 'Name|Status|Total'"
        raise ComponentError(msg)
    plan: dict[str, list[str]] = {label: [] for label in labels}
    given_by = (
        ("numeric", "numeric_columns", numeric_columns),
        ("primary", "primary_column", primary_column),
        ("code", "code_columns", code_columns),
    )
    for flag, option, given in given_by:
        named = [label.strip() for label in str(given).split("|") if label.strip()]
        if flag == "primary" and len(named) > 1:
            msg = f"table primary_column names one column, not {named}"
            raise ComponentError(msg)
        unknown = sorted(set(named) - set(labels))
        if unknown:
            msg = f"table {option} names columns it does not have: {unknown}"
            raise ComponentError(msg)
        for label in named:
            plan[label].append(flag)
    return plan


def _table_block_context(
    columns: str, numeric_columns: str = "", primary_column: str = "", code_columns: str = "", **_: Any
) -> dict:
    """What a table tag hands the cells inside it: its column plan."""
    return {"ac_columns": column_plan(columns, numeric_columns, primary_column, code_columns)}


@component(
    markup=("foot", "rows"),
    block=True,
    block_context=_table_block_context,
    example=Example(
        ("Order|Customer|Total",), {"numeric_columns": "Total"}, "<tr><td>1042</td><td>Acme</td><td>12.00</td></tr>"
    ),
)
def table(
    content: str,
    columns: str,
    *,
    numeric_columns: str = "",
    primary_column: str = "",
    code_columns: str = "",
    caption: str = "",
    empty: str = "Nothing to show.",
    dense: bool = False,
    sticky: bool = False,
    sort: bool = False,
    stack: bool = True,
    id: str = "",
    label: str = "",
    foot: str | Iterable[Any] | Mapping[str, Any] = (),
    rows: Iterable[Any] = (),
) -> dict[str, Any]:
    """A data table: rows of ``ac_cell``; cards on phones (``stack``), numbers right-aligned, an empty state.

    ``numeric_columns``, ``primary_column`` (the one column that heads a phone card) and
    ``code_columns`` (identifiers) name columns, as ``"Period|Key"``: the table's column plan, for
    its ``ac_cell`` tags and its ``rows``.
    ``rows`` writes the body in one pass, the same cells as ``ac_cell`` gives, much faster for a
    large table: each row a list of values, one per column, or ``{"key": ..., "cells": [...]}``
    for a row with ``id="row-<key>"``. A value is text or ac-ui's own output (a badge), or a list
    of those, joined by a space. Give ``rows`` or row content, not both.

    The scroll region is named by ``caption`` or, without one, by ``label``. ``foot`` is a footer row
    (totals) with the columns' alignment: one value per column, as ``"Total|||1,140.50 EUR|"``, a list,
    or a mapping from column label to value; its first value heads the row.
    """
    plan = column_plan(columns, numeric_columns, primary_column, code_columns)
    labels = list(plan)
    numeric_labels = {label for label, flags in plan.items() if "numeric" in flags}
    body = _rows_html(rows, labels, plan)
    if body and str(content).strip():
        msg = "table takes rows= or row content, not both"
        raise ComponentError(msg)
    content = SafeString(body) if body else content
    return {
        "content": content,
        "columns": [{"label": label, "numeric": label in numeric_labels} for label in labels],
        "has_rows": "<tr" in str(content),
        "caption": caption,
        "empty": empty,
        "dense": dense,
        "sticky": sticky,
        "sort": sort,
        "stack": stack,
        "id": id,
        "label": label or caption or "Table",
        "foot": _foot(foot, labels, numeric_labels),
    }


def _foot(foot: str | Iterable[Any] | Mapping[str, Any], labels: list[str], numeric: set[str]) -> list[dict[str, Any]]:
    """The footer row's cells, one per column, or none."""
    if isinstance(foot, Mapping):
        unknown = set(foot) - set(labels)
        if unknown:
            msg = f"table foot names columns it does not have: {sorted(unknown)}"
            raise ComponentError(msg)
        values = [foot.get(label, "") for label in labels]
    else:
        values = foot.split("|") if isinstance(foot, str) else list(foot)
        if not any(str(v).strip() for v in values):
            return []
        if len(values) != len(labels):
            msg = f"table foot has {len(values)} values for {len(labels)} columns"
            raise ComponentError(msg)
    if not any(str(v).strip() for v in values):
        return []
    return [
        {"label": label, "value": value, "numeric": label in numeric, "head": index == 0}
        for index, (label, value) in enumerate(zip(labels, values, strict=True))
    ]


def _cell_context(
    label: str, *, numeric: bool = False, primary: bool = False, header: bool = False, code: bool = False, **attrs: Any
) -> dict[str, Any]:
    classes = " ".join(
        c for c in ("ac-num" if numeric else "", "ac-primary" if primary else "", "ac-code" if code else "") if c
    )
    return {
        "label": require_word(label, "cell label"),
        "css": classes,
        "tag": "th" if header else "td",
        "header": header,
        "attrs": html_attrs(attrs),
    }


def _cell_html(c: Mapping[str, Any]) -> str:
    """A cell's markup: the one home for ``cell`` and for a table's ``rows``.

    Written here, not in a template, because a large table renders tens of thousands of them.
    """
    tag = c["tag"]  # "td" or "th", and the classes below are ac-ui's own words: nothing to encode
    scope = ' scope="row"' if c["header"] else ""
    css = f' class="{c["css"]}"' if c["css"] else ""
    attrs = _as_template_writes(c["attrs"])
    label = _as_template_writes(c["label"])
    return f'<{tag} data-label="{label}"{scope}{css}{attrs}>{_as_template_writes(c["content"])}</{tag}>'


@component(
    block=True,
    html=_cell_html,
    context_keys=("ac_columns",),
    raw=("ac_columns",),  # the table's own column plan, only read (its labels are already text)
    example=Example(("Total",), {"numeric": True}, "12.00"),
)
def cell(
    content: str,
    label: str,
    *,
    numeric: bool = False,
    primary: bool = False,
    header: bool = False,
    code: bool = False,
    ac_columns: Mapping[str, Iterable[str]] | None = None,
    **attrs: Any,
) -> dict[str, Any]:
    """One table cell; ``label`` is what a phone card shows beside the value. ``primary`` heads the card.

    ``header`` makes it the row's header (``<th scope="row">``); ``code`` sets an identifier (a path,
    a hash, a key) in the monospace font and lets it break anywhere. Inside a table tag, the
    table's column plan (its ``numeric``, ``primary`` and ``code`` columns) applies too, through
    ``ac_columns``, which the table sets. For a large table, give the table its ``rows`` instead:
    the same cells, written in one pass.
    """
    plan = ac_columns if isinstance(ac_columns, Mapping) else {}
    flags = set(plan.get(label, ()))
    context = _cell_context(
        label,
        numeric=numeric or "numeric" in flags,
        primary=primary or "primary" in flags,
        header=header,
        code=code or "code" in flags,
        **attrs,
    )
    return {"content": content, **context}


def _cell_value(value: object) -> object:
    """A ``rows`` value as a cell writes it: one value (``None`` as a dash), or parts joined by a space."""
    if isinstance(value, list | tuple):
        return SafeString(" ".join(_as_template_writes(shown(part)) for part in value))
    return shown(value)


def _rows_html(rows: Iterable[Any], labels: list[str], plan: Mapping[str, Iterable[str]]) -> str:
    """A table's body from its rows, each cell as ``cell`` writes it under the table's column plan.

    A row is a list of values, one per column, or ``{"key": ..., "cells": [...]}`` for a row whose
    ``id`` is ``row-<key>``. A value may be a list of parts (a toggle and a badge), joined by a space.
    """
    columns = [
        _cell_context(
            label,
            numeric="numeric" in plan.get(label, ()),
            primary="primary" in plan.get(label, ()),
            code="code" in plan.get(label, ()),
        )
        for label in labels
    ]
    out = []
    for row in rows:
        key = row.get("key") if isinstance(row, Mapping) else None
        values = list(row.get("cells", ()) if isinstance(row, Mapping) else row)
        if len(values) != len(columns):
            msg = f"table rows have one value per column ({len(columns)}), not {len(values)}"
            raise ComponentError(msg)
        start = "<tr>" if key is None else f'<tr id="row-{_key_slug(key, "table row key")}">'
        cells = "".join(_cell_html({**col, "content": _cell_value(v)}) for col, v in zip(columns, values, strict=True))
        out.append(f"{start}{cells}</tr>")
    return "".join(out)


@component(block=True, example=Example((), {"span": 3}, "<p>Every attempt and its log.</p>"))
def row_detail(content: str, *, span: int, **attrs: Any) -> dict[str, Any]:
    """A full-width row under a table row, for its detail; one block without a label on phones."""
    if span < 1:
        msg = "row_detail span is the table's column count, at least 1"
        raise ComponentError(msg)
    return {"content": content, "span": span, "attrs": html_attrs(attrs)}
