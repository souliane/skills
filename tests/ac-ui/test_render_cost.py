"""What every render costs, pinned without timing: the work done once per component stays once.

A page may hold tens of thousands of components. Reading a component's signature or looking up
its template on every call made such pages several times slower; these tests count the calls.
A table's ``rows`` path writes the same cells as ``ac_cell``, byte for byte.
"""

import datetime as dt
import inspect
from decimal import Decimal

import ac_ui
import markupsafe
import pytest
from ac_ui import rendering
from ac_ui.engine import component_engine, make_engine
from ac_ui.registry import REGISTRY, ComponentError
from django.template import Context
from django.utils.safestring import SafeString

RENDERS = 1000


def test_no_signature_is_read_while_rendering(monkeypatch: pytest.MonkeyPatch) -> None:
    builds = {c.build for c in REGISTRY.values()}
    reads = []
    real = inspect.signature

    def counting(obj, *args, **kwargs):
        if obj in builds:
            reads.append(obj)
        return real(obj, *args, **kwargs)

    monkeypatch.setattr(inspect, "signature", counting)
    for _ in range(RENDERS):
        ac_ui.render("object_card", "Order 1042", badges=[("Paid", "ok")], facts=[("Total", "1.00")], content="")
        ac_ui.render("button", "Open", href="/orders/1042")
    assert reads == []


def test_each_template_is_looked_up_once(monkeypatch: pytest.MonkeyPatch) -> None:
    engine = component_engine()
    looked_up = []
    real = engine.get_template
    monkeypatch.setattr(engine, "get_template", lambda name: (looked_up.append(name), real(name))[1])
    rendering.template_of.cache_clear()
    for _ in range(RENDERS):
        ac_ui.render("badge", "Paid", tone="ok")
        ac_ui.render("object_card", "Order 1042", badges=[("Paid", "ok")], content="")
    assert sorted(looked_up) == ["ac_ui/badge.html", "ac_ui/object_card.html"]


VALUES = [
    "Acme Ltd",
    '<b onx="y">x</b>',
    1240,
    Decimal("12.50"),
    dt.datetime(2026, 3, 2, 9, 12, tzinfo=dt.UTC),
]


def test_rows_write_the_same_cells_as_ac_cell() -> None:
    badge = ac_ui.render("badge", "Paid", tone="ok")
    rows = [[value, badge] for value in VALUES]
    by_cell = make_engine().from_string(
        '{% ac_table "Value|Status" numeric_columns="Status" %}{% for v, b in rows %}<tr>'
        '{% ac_cell "Value" %}{{ v }}{% endac_cell %}{% ac_cell "Status" numeric=True %}{{ b }}{% endac_cell %}'
        "</tr>{% endfor %}{% endac_table %}"
    )
    by_rows = make_engine().from_string(
        '{% ac_table "Value|Status" numeric_columns="Status" rows=rows %}{% endac_table %}'
    )
    expected = by_cell.render(Context({"rows": rows}))
    assert by_rows.render(Context({"rows": rows})) == expected
    assert "&lt;b onx=&quot;y&quot;&gt;x&lt;/b&gt;" in expected
    assert '<span class="badge' in expected


@pytest.mark.parametrize(
    "marked", [SafeString("<i>x</i>"), markupsafe.Markup("<i>x</i>")], ids=["SafeString", "Markup"]
)
def test_a_row_value_keeps_only_ac_ui_output(marked: str) -> None:
    html = ac_ui.render("table", "A", rows=[[marked]])
    assert "&lt;i&gt;x&lt;/i&gt;" in html  # a parameter, like any other: only ac-ui's own output stays HTML


def test_rows_and_row_content_do_not_mix() -> None:
    with pytest.raises(ComponentError, match="not both"):
        ac_ui.render("table", "A", rows=[["1"]], content=SafeString("<tr><td>2</td></tr>"))
    with pytest.raises(ComponentError, match="one value per column"):
        ac_ui.render("table", "A|B", rows=[["1"]])


def test_a_missing_value_reads_as_a_dash_everywhere() -> None:
    dash = "\u2013"
    assert f'<td data-label="A">{dash}</td>' in ac_ui.render("table", "A", rows=[[None]])
    assert f'<td data-label="A">x {dash}</td>' in ac_ui.render("table", "A", rows=[[["x", None]]])
    assert f'<span class="ac-amount">{dash}</span>' in ac_ui.render("amount", None, currency="EUR")
    assert f"<dd>{dash}</dd>" in ac_ui.render("key_value", [("Due", None)])
    assert "None" not in ac_ui.render("key_value", [("Due", None)]) + ac_ui.render("table", "A", rows=[[None]])
