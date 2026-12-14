"""A table's rows= path with its column plan, parts and row keys; posting buttons; hidden fields; links.

``rows=`` must write what the per-cell tags write for the same table, byte for byte; the posting
button and the forms share one home for their hidden inputs; every value stays text unless it is
ac-ui's own output.
"""

import ac_ui
import markupsafe
import pytest
from ac_ui.engine import make_engine
from ac_ui.registry import ComponentError
from django.template import Context
from django.template.context_processors import csrf
from django.test import RequestFactory
from django.utils.safestring import SafeString

FORM_TOKEN = "t0k3n" * 4  # a made-up request token
PAYLOAD = '"x" onx="y'
ENCODED = "&quot;x&quot; onx=&quot;y"


class _SafeStr:
    def __str__(self) -> str:
        return SafeString(PAYLOAD)


MARKED = {
    "SafeString": SafeString(PAYLOAD),
    "Markup": markupsafe.Markup(PAYLOAD),  # ruff: ignore[unsafe-markup-use] - the marked value under test
    "__str__": _SafeStr(),
}


def _rendered(source: str, **context: object) -> str:
    return make_engine().from_string(source).render(Context(context))


class TestRowsMatchTheCellTags:
    def test_primary_code_numeric_ids_and_parts(self) -> None:
        badge = ac_ui.render("badge", "Running", tone="ok")
        link = ac_ui.render("link", "sync/stock", "/loops/sync", code=True)
        rows = [
            {"key": "nightly-export", "cells": ["Nightly export", "exports/nightly", 12, [link, badge]]},
            {"key": "stock", "cells": ['<b onx="y">', "sync/stock", 3, ["plain", badge]]},
        ]
        plan = 'primary_column="Loop" code_columns="Key" numeric_columns="Runs"'
        by_cell = _rendered(
            '{% ac_table "Loop|Key|Runs|State" ' + plan + " %}{% for r in rows %}"
            '<tr id="row-{{ r.key }}">'
            '{% ac_cell "Loop" %}{{ r.cells.0 }}{% endac_cell %}{% ac_cell "Key" %}{{ r.cells.1 }}{% endac_cell %}'
            '{% ac_cell "Runs" %}{{ r.cells.2 }}{% endac_cell %}'
            '{% ac_cell "State" %}{{ r.cells.3.0 }} {{ r.cells.3.1 }}{% endac_cell %}'
            "</tr>{% endfor %}{% endac_table %}",
            rows=rows,
        )
        by_rows = _rendered('{% ac_table "Loop|Key|Runs|State" ' + plan + " rows=rows %}{% endac_table %}", rows=rows)
        assert by_rows == by_cell
        assert '<tr id="row-nightly-export"><td data-label="Loop" class="ac-primary">' in by_rows
        assert '<td data-label="Key" class="ac-code">' in by_rows
        assert '<td data-label="Runs" class="ac-num">' in by_rows

    def test_a_cell_tag_outside_a_table_keeps_its_own_options(self) -> None:
        assert (
            ac_ui.render("cell", "Loop", primary=True, content="x") == '<td data-label="Loop" class="ac-primary">x</td>'
        )

    def test_the_plan_names_only_columns_the_table_has(self) -> None:
        with pytest.raises(ComponentError, match="primary_column names columns"):
            ac_ui.render("table", "A|B", primary_column="C", content="")

    @pytest.mark.parametrize("key", ["", "  ", "!!"])
    def test_a_row_key_needs_a_word(self, key: str) -> None:
        with pytest.raises(ComponentError, match="no letter or digit"):
            ac_ui.render("table", "A", rows=[{"key": key, "cells": ["x"]}])

    def test_a_row_key_is_made_an_id_word(self) -> None:
        html = ac_ui.render("table", "A", rows=[{"key": 'o 1"2', "cells": ["x"]}])
        assert '<tr id="row-o-12">' in html


class TestRowParts:
    @pytest.mark.parametrize("mark", sorted(MARKED))
    def test_a_marked_part_is_encoded(self, mark: str) -> None:
        html = ac_ui.render("table", "A", rows=[[["text", MARKED[mark]]]])
        assert f"text {ENCODED}" in html
        assert 'onx="y' not in html

    def test_ac_ui_parts_are_kept_and_joined_by_a_space(self) -> None:
        button = ac_ui.render("button", "Pause", post="/loops/1/toggle")
        badge = ac_ui.render("badge", "Running", tone="ok")
        html = ac_ui.render("table", "A", rows=[[[button, badge]]])
        assert f'<td data-label="A">{button} {badge}</td>' in html

    def test_concatenated_output_stays_text(self) -> None:
        both = ac_ui.render("badge", "A") + ac_ui.render("badge", "B")
        assert "&lt;span" in ac_ui.render("table", "A", rows=[[both]])


class TestHiddenFields:
    @pytest.mark.parametrize(
        ("name", "kwargs"),
        [
            ("form", {"action": "/f", "content": ""}),
            ("inline_edit", {"name": "n", "value": "1", "action": "/f"}),
            ("button", {"post": "/f"}),
        ],
    )
    def test_keywords_give_the_same_fields_as_the_mapping(self, name: str, kwargs: dict) -> None:
        label = () if name == "form" else ("Save",)
        by_keywords = ac_ui.render(name, *label, hidden_state="on", hidden_preset=7, **kwargs)
        by_mapping = ac_ui.render(name, *label, hidden_fields={"preset": 7, "state": "on"}, **kwargs)
        assert by_keywords == by_mapping
        assert (
            '<input type="hidden" name="preset" value="7"><input type="hidden" name="state" value="on">' in by_mapping
        )
        assert "hidden-state" not in by_keywords  # never an attribute

    @pytest.mark.parametrize("mark", sorted(MARKED))
    def test_values_are_encoded(self, mark: str) -> None:
        html = ac_ui.render("button", "Save", post="/f", hidden_note=MARKED[mark])
        assert f'name="note" value="{ENCODED}"' in html

    @pytest.mark.parametrize("hidden", [{"a b": "1"}, {'"x': "1"}, {"": "1"}, {"<x>": "1"}])
    def test_odd_names_are_refused(self, hidden: dict) -> None:
        with pytest.raises(ComponentError, match="field-name word"):
            ac_ui.render("form", action="/f", hidden_fields=hidden, content="")

    def test_a_name_given_twice_is_refused(self) -> None:
        with pytest.raises(ComponentError, match="given twice"):
            ac_ui.render("button", "Save", post="/f", hidden_fields={"state": "on"}, hidden_state="off")


class TestPostingButton:
    def test_it_writes_its_own_small_form(self) -> None:
        html = ac_ui.render(
            "button", "Pause", post="/loops/1/toggle", hidden_state="off", hx_target="#row-1", id="pause-1",
            confirm="Pause it?", csrf_token=FORM_TOKEN,
        )  # fmt: skip
        assert html == (
            '<form class="ac-post" method="post" action="/loops/1/toggle" hx-post="/loops/1/toggle"'
            f' hx-target="#row-1"><input type="hidden" name="csrfmiddlewaretoken" value="{FORM_TOKEN}">'
            '<input type="hidden" name="state" value="off"><button class="btn" type="submit"'
            ' data-ui-confirm="Pause it?" id="pause-1">Pause</button></form>'
        )

    def test_confirm_uses_the_same_form(self) -> None:
        html = ac_ui.render("confirm", "Approve", question="Sure?", action="/a", csrf_token=FORM_TOKEN)
        assert html.startswith('<form class="ac-post" method="post" action="/a"><input type="hidden"')

    def test_it_takes_the_request_token_of_a_real_request(self) -> None:
        context = Context(csrf(RequestFactory().get("/")))
        html = make_engine().from_string('{% ac_button "Pause" post="/t" hidden_state="off" %}').render(context)
        token = str(context["csrf_token"])
        assert f'name="csrfmiddlewaretoken" value="{token}"' in html

    @pytest.mark.parametrize(
        ("kwargs", "match"),
        [
            ({"post": "javascript:alert(1)"}, "link"),
            ({"post": "/t", "href": "/x"}, "neither a link"),
            ({"post": "/t", "disabled_reason": "No"}, "neither a link"),
            ({"hidden_state": "on"}, "posting button"),
            ({"hidden_fields": {"state": "on"}}, "posting button"),
            ({"post": "/t", "hx_on_click": "x"}, "not allowed"),
        ],
    )
    def test_refusals(self, kwargs: dict, match: str) -> None:
        with pytest.raises(ComponentError, match=match):
            ac_ui.render("button", "Pause", **kwargs)


class TestHiddenAttribute:
    def test_hidden_true_stays_the_html_attribute(self) -> None:
        assert (
            ac_ui.render("button", "Use a passkey", hidden=True)
            == '<button class="btn" type="button" hidden="">Use a passkey</button>'
        )

    def test_a_posting_button_can_be_hidden_and_carry_fields(self) -> None:
        html = ac_ui.render("button", "Pause", post="/t", hidden_fields={"state": "off"}, hidden=True)
        assert '<input type="hidden" name="state" value="off">' in html
        assert '<button class="btn" type="submit" hidden="">Pause</button>' in html

    def test_hidden_fields_is_a_mapping_not_a_field(self) -> None:
        with pytest.raises(ComponentError, match="hidden_fields is a mapping"):
            ac_ui.render("button", "Pause", post="/t", hidden_fields="on")


def _kinds(annotation: object) -> frozenset[str]:
    """A parameter's meaning, by its annotation: flag, number, text, collection or any object.

    A union counts all its members (``None`` adds nothing); a ``str`` beside a collection is the
    ``"a|b"`` shorthand for that collection, so ``Iterable | str`` is a collection.
    """
    found = set()
    for part in str(annotation).replace("typing.", "").split("|"):
        member = part.strip()
        if member in {"None", "NoneType"}:
            continue
        if any(word in member for word in ("Iterable", "Mapping", "list", "tuple")):
            found.add("collection")
        elif "bool" in member:
            found.add("flag")
        elif any(word in member for word in ("int", "float", "Decimal")):
            found.add("number")
        elif "str" in member:
            found.add("text")
        elif "object" in member or "Any" in member:
            found.add("object")
        else:
            found.add(member)
    if "collection" in found:
        found.discard("text")  # a str beside a collection is its "a|b" shorthand
    return frozenset(found)


def test_no_parameter_name_means_two_things() -> None:
    from collections import defaultdict  # ruff: ignore[import-outside-top-level]

    from ac_ui.registry import REGISTRY  # ruff: ignore[import-outside-top-level]

    kinds: dict[str, set[frozenset[str]]] = defaultdict(set)
    for component in REGISTRY.values():
        for param in component.signature.parameters.values():
            if param.kind is not param.VAR_KEYWORD:
                kinds[param.name].add(_kinds(param.annotation))
    mixed = {name: sorted(sorted(k) for k in found) for name, found in kinds.items() if len(found) > 1}
    assert mixed == {}
    assert "hidden" not in kinds  # always the HTML attribute, through the attribute pass-through
    assert kinds["hidden_fields"] == {frozenset({"collection"})}


class TestPhrase:
    def test_variants(self) -> None:
        assert ac_ui.render("phrase", "Acme", strong=True) == "<strong>Acme</strong>"
        assert ac_ui.render("phrase", "net 30", muted=True) == '<span class="ac-muted">net 30</span>'
        assert (
            ac_ui.render("phrase", "a/b", code=True, href="/x")
            == '<a class="link" href="/x"><span><code>a/b</code></span></a>'
        )

    def test_nowrap_and_a_date(self) -> None:
        assert ac_ui.render("phrase", "12.50 EUR", nowrap=True) == '<span class="ac-nowrap">12.50 EUR</span>'
        html = ac_ui.render("phrase", "30 Nov 2026, 09:12 UTC", datetime='2026-11-30T09:12Z"', muted=True)
        assert html == (
            '<span class="ac-muted ac-nowrap"><time datetime="2026-11-30T09:12Z&quot;">'
            "30 Nov 2026, 09:12 UTC</time></span>"
        )

    def test_a_vendor_cell_as_parts(self) -> None:
        parts = [ac_ui.render("phrase", "Acme", strong=True), ac_ui.render("phrase", "2 boxes", muted=True)]
        html = ac_ui.render("table", "Item", rows=[[parts]])
        assert '<td data-label="Item"><strong>Acme</strong> <span class="ac-muted">2 boxes</span></td>' in html

    @pytest.mark.parametrize("mark", sorted(MARKED))
    def test_text_is_encoded(self, mark: str) -> None:
        assert ENCODED in ac_ui.render("phrase", MARKED[mark], strong=True)

    def test_href_is_link_checked(self) -> None:
        with pytest.raises(ComponentError, match="link"):
            ac_ui.render("phrase", "x", href="javascript:alert(1)")


class TestLink:
    def test_code_and_new_tab(self) -> None:
        assert ac_ui.render("link", "a/b", "/x", code=True) == '<a class="link" href="/x"><code>a/b</code></a>'
        html = ac_ui.render("link", "Log", "/x", new_tab=True)
        assert 'target="_blank" rel="noopener noreferrer"' in html

    @pytest.mark.parametrize("mark", sorted(MARKED))
    def test_text_is_encoded(self, mark: str) -> None:
        assert ENCODED in ac_ui.render("link", MARKED[mark], "/x")


def test_a_mapping_given_as_hidden_points_to_hidden_fields() -> None:
    with pytest.raises(ComponentError, match="hidden_fields"):
        ac_ui.render("form", hidden={"a": "1"}, content="")


class TestAppShellAccount:
    def test_account_actions_sit_before_sign_out_and_keep_only_ac_ui_output(self) -> None:
        passkey = ac_ui.render("button", "Add a passkey", size="sm", kind="ghost")
        html = ac_ui.render(
            "app_shell",
            "Acme",
            user="Sam",
            sign_out="/out",
            account_actions=[passkey, MARKED["SafeString"]],
            content="",
        )
        assert f'<div class="ac-account-actions">{passkey}' in html
        assert html.index("ac-account-actions") < html.index('class="ac-sign-out"')
        assert ENCODED in html  # marked-safe text from elsewhere stays text

    def test_sign_out_carries_an_apps_own_token(self) -> None:
        by_field = ac_ui.render(
            "app_shell", "Acme", sign_out="/out", sign_out_fields={"request_token": "t1"}, content=""
        )
        assert '<input type="hidden" name="request_token" value="t1">' in by_field
        by_header = ac_ui.render(
            "app_shell", "Acme", sign_out="/out", sign_out_headers='{"X-Request-Token": "t1"}', content=""
        )
        assert 'hx-post="/out"' in by_header
        assert 'hx-headers="{&quot;X-Request-Token&quot;: &quot;t1&quot;}"' in by_header
        assert "hx-post" not in by_field
        with pytest.raises(ComponentError, match="JSON object"):
            ac_ui.render("app_shell", "Acme", sign_out="/out", sign_out_headers="js:alert(1)", content="")
