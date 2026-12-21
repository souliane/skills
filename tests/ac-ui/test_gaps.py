"""The fixes and additions the adopting projects asked for, each pinned by a test.

Bugs first (the diagram's source, data: images, the doc viewer's framing), then
attribute pass-through, then the new options and components.
"""

import datetime as dt
import json
import re
from collections.abc import Callable
from decimal import Decimal
from pathlib import Path
from typing import ClassVar

import ac_ui
import markupsafe
import pytest
from _ac_ui import STATIC_DIR, TEMPLATE_DIR, asgi_get
from ac_ui import assets, components, registry, testing, views
from ac_ui.engine import make_engine
from ac_ui.registry import REGISTRY, ComponentError, _Markup
from django import forms
from django.forms.utils import ErrorList
from django.template import Context
from django.utils.functional import lazy
from django.utils.safestring import SafeString
from django.utils.translation import gettext_lazy

BUNDLE = (STATIC_DIR / "ac-ui.css").read_text(encoding="utf-8")
FORM_VALUE = "made-up-form-value"


class TestBugs:
    @pytest.mark.parametrize("content", [SafeString("A--&gt;B"), "A-->B"])
    def test_the_diagram_source_is_encoded_once(self, content: object) -> None:
        html = ac_ui.render("diagram", "Flow", content=content)
        assert ">A--&gt;B</pre>" in html

    @pytest.mark.parametrize("bundle", ["ac-ui.css", "ac-ui-admin.css"])
    def test_no_data_url_is_in_the_built_css(self, bundle: str) -> None:
        assert "data:" not in (STATIC_DIR / bundle).read_text(encoding="utf-8")

    def test_no_data_image_is_ever_used(self) -> None:
        assert ":root{--fx-noise:none}" in BUNDLE.replace(" ", "")
        assert ".loading" not in BUNDLE
        assert ".tooltip:" not in BUNDLE

    @pytest.mark.parametrize("kind", ["pdf", "pages", "image"])
    def test_the_doc_viewer_frames_nothing(self, kind: str) -> None:
        html = ac_ui.render("doc_viewer", "slip.pdf", title="Slip", kind=kind, pages=["p1.png"])
        assert "<object" not in html
        assert "<iframe" not in html

    def test_pages_show_the_pictures_and_what_is_left(self) -> None:
        html = ac_ui.render("doc_viewer", "slip.pdf", title="Slip", kind="pages", pages=["p1.png", "p2.png"], total=5)
        assert html.count('<img class="ac-doc-image"') == 2
        assert "3 more pages: <a" in html

    def test_pages_from_a_url_load_when_shown(self) -> None:
        html = ac_ui.render("doc_viewer", "slip.pdf", title="Slip", kind="pages", pages="/pages/7")
        assert 'hx-get="/pages/7" hx-trigger="intersect once"' in html

    def test_repeated_disabled_reasons_have_distinct_ids(self) -> None:
        renders = [ac_ui.render("button", "Go", disabled_reason="Not yet.") for _ in range(5)]
        ids = {found for html in renders for found in re.findall(r'id="([^"]+)"', html)}
        assert len(ids) == 5


class TestAttributes:
    @pytest.mark.parametrize(
        ("attrs", "expected"),
        [
            ({"min": 1, "max": 10, "step": 1}, ' min="1" max="10" step="1"'),
            ({"maxlength": 6, "minlength": 6}, ' maxlength="6" minlength="6"'),
            ({"accept": "image/*"}, ' accept="image/*"'),
            ({"hidden": True}, ' hidden=""'),
        ],
    )
    def test_field_takes_the_allowed_attributes(self, attrs: dict, expected: str) -> None:
        assert expected in ac_ui.render("field", "Boxes", **attrs)

    @pytest.mark.parametrize(
        "swap",
        [
            "morph:alert(1)",
            "morph:{x:1}",
            "innerHTML settle:1s;alert(1)",
            "innerHTML jump:top",
            "",
            "outerhtml",
            "innerHTML scroll:#a b:top",
            "morph:outerHTML show:x[y]:top",
            "morph:outerHTML\x1cswap:1s",
            "innerHTML\tswap:1s",
            "innerHTML  swap:1s",
        ],
    )
    def test_hx_swap_takes_a_style_and_known_modifiers_only(self, swap: str) -> None:
        with pytest.raises(ComponentError, match="hx-swap"):
            ac_ui.render("button", "Load", hx_get="/x", hx_swap=swap)

    @pytest.mark.parametrize(
        "swap",
        [
            "innerHTML",
            "morph:outerHTML",
            "outerHTML swap:200ms settle:1s",
            "innerHTML scroll:top show:#list:bottom",
            "beforeend show:none focus-scroll:false transition:true ignoreTitle:true",
            "morph",
        ],
    )
    def test_hx_swap_values_that_pass(self, swap: str) -> None:
        assert f'hx-swap="{swap}"' in ac_ui.render("button", "Load", hx_get="/x", hx_swap=swap)

    def test_every_hx_swap_ac_ui_writes_passes(self) -> None:
        from ac_ui.registry import swap_spec_ok  # ruff: ignore[import-outside-top-level]

        written = set(re.findall(r'hx-swap="([^"{]+)"', " ".join(p.read_text() for p in TEMPLATE_DIR.glob("*.html"))))
        python = " ".join(p.read_text() for p in (TEMPLATE_DIR.parents[1] / "components").glob("*.py"))
        written |= set(re.findall(r'"hx_swap": "([^"]+)"', python))
        assert written
        assert [swap for swap in written if not swap_spec_ok(swap)] == []

    @pytest.mark.parametrize("ext", ["json-enc", "morph, ignore:morph", "morph,debug", "ignore:head-support"])
    def test_hx_ext_names_only_shipped_extensions(self, ext: str) -> None:
        with pytest.raises(ComponentError, match="hx-ext"):
            ac_ui.render("button", "Load", hx_ext=ext)
        assert 'hx-ext="morph"' in ac_ui.render("button", "Load", hx_ext="morph")

    def test_a_new_tab_link_gets_noopener_and_noreferrer(self) -> None:
        html = ac_ui.render("badge", "Log", href="/log/7", target="_blank")
        assert 'target="_blank" rel="noopener noreferrer"' in html
        link = ac_ui.render("link", "Log", "/log/7", new_tab=True)
        assert link == '<a class="link" href="/log/7" target="_blank" rel="noopener noreferrer">Log</a>'

    def test_formnovalidate_on_a_button(self) -> None:
        assert 'formnovalidate=""' in ac_ui.render("button", "Refuse", type="submit", formnovalidate=True)

    @pytest.mark.parametrize(
        ("name", "args", "kwargs"),
        [
            ("badge", ("Open",), {"hx_get": "/x", "hx_target": "#t"}),
            ("tab", ("Open",), {"href": "?a", "hx_get": "/x"}),
            ("board_column", ("Waiting",), {"data_state": "waiting", "content": ""}),
            ("cell", ("Total",), {"data_sort": "12", "content": "12"}),
            ("filter_bar", (), {"id": "filters", "hx_get": "/x", "content": ""}),
            ("sign_in", ("Sign in",), {"hx_post": "/x", "content": ""}),
            ("object_card", ("Order",), {"hx_get": "/x", "content": ""}),
            ("dialog", ("Detail",), {"id": "d", "data_kind": "panel", "content": ""}),
        ],
    )
    def test_components_pass_attributes_through_the_one_helper(self, name: str, args: tuple, kwargs: dict) -> None:
        html = ac_ui.render(name, *args, **kwargs)
        for key in (k for k in kwargs if k != "content"):
            assert f'{key.replace("_", "-")}="' in html

    def test_the_one_helper_still_refuses_handlers(self) -> None:
        with pytest.raises(ComponentError, match="not allowed"):
            ac_ui.render("object_card", "Order", onclick="x()", content="")


class TestAttributeAllowList:
    @pytest.mark.parametrize(
        "attrs",
        [
            {"data_hx_on_click": "x()"},
            {"hx_on_click": "x()"},
            {"data_on_click": "x()"},
            {"hx_on__after_swap": "x()"},
            {"hx_vals": "js:{a: x()}"},
            {"hx_vals": " JavaScript :{a: 1}"},
            {"hx_vals": "\ufeffjs:x"},
            {"hx_vals": "javascript:x"},
            {"hx_vals": "[1]"},
            {"hx_headers": "js:x"},
            {"hx_headers": "not json"},
            {"data_hx_headers": "javascript:{}"},
            {"data_": "x"},
            {"aria_": "x"},
            {"data__ui_x": "x"},
            {"aria__label": "x"},
            {"hx_trigger": "click[x()]"},
            {"data_hx_trigger": "load[true]"},
            {"data_hx_get": "javascript:alert(1)"},
            {"hx_push_url": "javascript:alert(1)"},
            {"hx_replace_url": "//example.invalid/"},
            {"hx_boost": "true"},
            {"hx_eval": "x"},
            {"DATA_HX_ON_CLICK": "x()"},
            {"data_style": "color: red"},
            {"data_hx_get": "/rows"},
            {"data_ui_escape": "javascript:alert(1)"},
            {"data_ui_lazy": "//example.invalid/part"},
            {"data_ui_open": "dialog"},
            {"data_ui_keep": True},
            {"data_hx": "x"},
        ],
    )
    def test_script_carrying_attributes_are_refused(self, attrs: dict) -> None:
        with pytest.raises(ComponentError):
            ac_ui.render("button", "Go", **attrs)

    @pytest.mark.parametrize(
        ("attrs", "expected"),
        [
            ({"hx_push_url": "true"}, 'hx-push-url="true"'),
            ({"hx_vals": '{"answer": "yes"}'}, 'hx-vals="{&quot;answer&quot;: &quot;yes&quot;}"'),
            ({"hx_vals": "{}"}, 'hx-vals="{}"'),
            ({"title": SafeString('" onmouseover="x')}, 'title="&quot; onmouseover=&quot;x"'),
            ({"hx_trigger": "input changed delay:300ms"}, 'hx-trigger="input changed delay:300ms"'),
            ({"data_order": "1042"}, 'data-order="1042"'),
        ],
    )
    def test_ordinary_htmx_and_data_attributes_pass(self, attrs: dict, expected: str) -> None:
        assert expected in ac_ui.render("button", "Go", **attrs)

    def test_a_button_opens_a_dialog_and_answers_a_deck_through_its_own_parameters(self) -> None:
        html = ac_ui.render("button", "File", opens="d1", deck_action="file", shortcut="F")
        assert 'data-ui-open="d1" data-ui-deck-action="file" data-ui-key="f"' in html
        with pytest.raises(ComponentError, match="one character"):
            ac_ui.render("button", "File", shortcut="ff")

    def test_the_allow_list_has_one_home(self) -> None:
        package = TEMPLATE_DIR.parents[1]
        homes = [
            path.name
            for path in package.rglob("*.py")
            if re.search(r"frozenset\(\{[^}]*\"hx_get\"", path.read_text(encoding="utf-8"))
        ]
        assert homes == ["registry.py"]


PAYLOAD = '"x" onx="y'


class _Html:
    """Not a str, but marked safe the way Django and Jinja recognise: it has ``__html__``."""

    def __init__(self, text: str) -> None:
        self.text = text

    def __str__(self) -> str:
        return self.text

    def __html__(self) -> str:
        return self.text


class _SafeStr:
    """Not text, but its ``str()`` is marked safe: Django writes it as it is."""

    def __init__(self, text: str) -> None:
        self.text = text

    def __str__(self) -> str:
        return SafeString(self.text)


class _SafeInt(int):
    """A number whose ``str()`` is marked-safe text."""

    text = ""

    def __str__(self) -> str:
        return SafeString(self.text)


def _safe_int(text: str) -> _SafeInt:
    number = _SafeInt(7)
    number.text = text
    return number


# The marks a caller may put on text: Django's, markupsafe's (Jinja, FastAPI), and a bare __html__.
MARKS = {"SafeString": SafeString, "markupsafe.Markup": markupsafe.Markup, "__html__": _Html}
# Objects that are not text but write marked-safe text through str().
STR_MARKS = {**MARKS, "safe __str__": _SafeStr, "int with safe __str__": _safe_int}


def _attribute_bound_renders(mark: Callable[[str], object] = SafeString) -> list[str]:
    """Every component rendered with a marked-safe quote-breaking value in each of its text parameters."""
    from ac_ui.registry import REGISTRY  # ruff: ignore[import-outside-top-level]
    from ac_ui.rendering import render_component  # ruff: ignore[import-outside-top-level]

    rendered = []
    for component in REGISTRY.values():
        example = component.example
        bound = component.signature.bind_partial(
            *((SafeString(example.content),) if component.block else ()), *example.args, **example.kwargs
        )
        for name, param in component.signature.parameters.items():
            if name == "content" or name in component.markup or param.kind in {param.VAR_KEYWORD, param.VAR_POSITIONAL}:
                continue
            shapes = (
                lambda: mark(PAYLOAD),
                lambda: [(mark(PAYLOAD), mark(PAYLOAD))],
                lambda: ((mark(PAYLOAD), mark(PAYLOAD)) for _ in range(1)),
                lambda: [mark(PAYLOAD)],
                lambda: {mark(PAYLOAD)},
                lambda: (mark(PAYLOAD) for _ in range(1)),
            )
            for shape in shapes:
                trial = dict(bound.arguments)
                trial[name] = shape()
                args = [trial.pop("content")] if component.block else []
                try:
                    rendered.append(render_component(component, *args, **trial))
                except (ComponentError, TypeError, ValueError, AttributeError, KeyError, IndexError):
                    continue
    return rendered


FOREIGN_HTML = '<b onx="y">x</b>'


def _markup_cases(foreign: object) -> dict[str, tuple[tuple, dict]]:
    """One call per component with a markup parameter, ``foreign`` (marked safe elsewhere) in it.

    Checked against the registry, so a new markup parameter needs a case.
    """
    return {
        "group": (("G",), {"id": "g", "content": "", "bulk_action": foreign}),
        "key_value": (([("K", foreign)],), {}),
        "object_card": (("Order",), {"content": "", "facts": [("K", foreign)]}),
        "table": (("A|B",), {"content": SafeString("<tr><td>1</td><td>2</td></tr>"), "foot": ["Total", foreign]}),
        "sign_in": (("Sign in",), {"content": "", "alternatives": foreign}),
        "deck": (("d",), {"label": "D", "content": "", "end_actions": [foreign]}),
        "app_shell": (("Acme",), {"content": "", "account_actions": [foreign]}),
    }


class TestMarkupParameters:
    def test_every_markup_parameter_has_a_case(self) -> None:
        assert set(_markup_cases("")) == {c.name for c in REGISTRY.values() if c.markup}

    @pytest.mark.parametrize("mark", sorted(STR_MARKS))
    @pytest.mark.parametrize("name", sorted(c.name for c in REGISTRY.values() if c.markup))
    def test_a_marked_safe_value_from_elsewhere_is_encoded(self, name: str, mark: str) -> None:
        args, kwargs = _markup_cases(STR_MARKS[mark](FOREIGN_HTML))[name]
        html = ac_ui.render(name, *args, **kwargs)
        assert "<b onx" not in html
        assert "&lt;b onx=&quot;y&quot;&gt;x&lt;/b&gt;" in html

    def test_ac_ui_output_passes_through(self) -> None:
        button = ac_ui.render("button", "File all")
        assert isinstance(button, _Markup)
        html = ac_ui.render("group", "G", id="g", bulk_action=button, content="")
        assert '<div class="ac-group-action"><button' in html

    def test_no_public_name_creates_component_output(self) -> None:
        public = {name for name in vars(registry) if not name.startswith("_")}
        assert not {"Markup", "rendered"} & public

    def test_a_template_variable_from_as_keeps_ac_ui_output(self) -> None:
        source = (
            '{% ac_button "File all" as file_all %}'
            '{% ac_group "Office" id="g" bulk_action=file_all %}{% endac_group %}'
            '{% ac_group "Other" id="h" bulk_action=foreign %}{% endac_group %}'
        )
        html = make_engine().from_string(source).render(Context({"foreign": SafeString('<b onx="y">x</b>')}))
        assert '<div class="ac-group-action"><button class="btn"' in html
        assert "<b onx" not in html

    def test_a_qr_code_keeps_its_own_rule(self) -> None:
        svg = SafeString('<svg viewBox="0 0 1 1"></svg>')
        key = "ABCD"
        assert svg in ac_ui.render("qr_figure", svg, secret=key)


class TestTextLikeValues:
    def test_a_lazy_translation_renders_as_text(self) -> None:
        label = gettext_lazy("Save order")
        assert ">Save order</button>" in ac_ui.render("button", label)
        assert "Save order</span>" in ac_ui.render("badge", label)
        assert 'id="save-order"' in ac_ui.render("section", label, content="")

    def test_a_marked_safe_lazy_string_is_encoded_in_an_attribute(self) -> None:
        marked = lazy(lambda: SafeString('"x" onx="y'), str)()
        html = ac_ui.render("tooltip", marked, content="Price")
        assert 'onx="y' not in html
        assert 'data-tip="&quot;x&quot; onx=&quot;y"' in html

    def test_bytes_are_text(self) -> None:
        assert ">Save</button>" in ac_ui.render("button", b"Save")

    def test_an_error_list_shows_its_messages(self) -> None:
        errors = ErrorList(["Enter a number.", "Use two decimals."])
        html = ac_ui.render("field", "Amount", error=errors)
        assert '<p class="ac-error" id="f-amount-error">Enter a number. Use two decimals.</p>' in html
        notice = ac_ui.render("form", error=errors, content="")
        assert "Enter a number. Use two decimals." in notice
        assert "[" not in notice


class TestPlainText:
    @pytest.mark.parametrize(
        "make",
        [
            lambda v: (v for _ in range(1)),
            lambda v: {v},
            lambda v: map(str.lower, [v]),
            lambda v: {v: 1}.keys(),
            lambda v: frozenset({v}),
        ],
        ids=["generator", "set", "map", "keys", "frozenset"],
    )
    def test_every_iterable_loses_the_mark(self, make) -> None:
        from ac_ui.registry import plain_text  # ruff: ignore[import-outside-top-level]

        out = plain_text(make(SafeString("x")))
        assert out == ["x"]
        assert not any(isinstance(v, SafeString) for v in out)

    def test_only_declared_parameters_take_objects(self) -> None:
        declared = {(c.name, name) for c in REGISTRY.values() for name in c.raw}
        assert declared == {
            ("qr_figure", "svg"),
            ("field", "field"),
            ("otp_input", "bound"),
            ("toasts", "messages"),
            ("cell", "ac_columns"),
        }

    @pytest.mark.parametrize("mark", sorted(STR_MARKS))
    def test_an_object_in_a_declared_parameter_still_writes_text(self, mark: str) -> None:
        payload = STR_MARKS[mark]

        class F(forms.Form):
            code = forms.CharField(label=payload(PAYLOAD), help_text=payload(PAYLOAD))

        class Message:
            message = payload(PAYLOAD)
            tags = payload("success")

        bound = F(data={})
        bound.is_valid()
        rendered = [
            ac_ui.render("field", bound["code"]),
            ac_ui.render("otp_input", bound["code"]),
            ac_ui.render("toasts", [Message()]),
            ac_ui.render("field", payload(PAYLOAD)),
        ]
        assert [html for html in rendered if 'onx="y' in html] == []

    def test_a_marked_safe_toast_is_text(self) -> None:
        html = ac_ui.render("toasts", [(SafeString("<b>Saved</b>"), "ok")])
        assert "&lt;b&gt;Saved&lt;/b&gt;" in html


class TestAttributeEncoding:
    @pytest.mark.parametrize("mark", sorted(STR_MARKS))
    def test_no_marked_safe_value_adds_an_attribute_anywhere(self, mark: str) -> None:
        rendered = _attribute_bound_renders(STR_MARKS[mark])
        assert len(rendered) > 100
        assert [html for html in rendered if 'onx="y' in html] == []

    @pytest.mark.parametrize("mark", sorted(STR_MARKS))
    def test_rows_and_cells_write_any_marked_value_as_text(self, mark: str) -> None:
        value = STR_MARKS[mark](PAYLOAD)
        rendered = [
            ac_ui.render("table", "A|B", rows=[[value, "x"]]),
            ac_ui.render("cell", value, content="x"),
            ac_ui.render("cell", "A", data_note=value, content="x"),
            ac_ui.render("badge", "w", title=value),
        ]
        assert [html for html in rendered if 'onx="y' in html] == []
        assert all("&quot;x&quot; onx=&quot;y" in html for html in rendered)

    def test_numbers_and_dates_stay_for_the_template_to_localize(self) -> None:
        from ac_ui.registry import plain_text  # ruff: ignore[import-outside-top-level]

        for value in (
            7,
            1.5,
            True,
            None,
            Decimal("1.50"),
            dt.date(2026, 3, 2),
            dt.datetime(2026, 3, 2, 9, tzinfo=dt.UTC),
            dt.time(9),
        ):
            assert plain_text(value) is value

    def test_a_markupsafe_value_becomes_an_exact_str(self) -> None:
        from ac_ui.registry import plain_text  # ruff: ignore[import-outside-top-level]

        for out in (plain_text(markupsafe.Markup("<b>")), plain_text(_Html("<b>"))):
            assert out == "<b>"
            assert type(out) is str
        assert [type(v) for v in plain_text([markupsafe.Markup("a"), (markupsafe.Markup("b"),)])[1]] == [str]
        assert "&lt;b&gt;Paid&lt;/b&gt;" in ac_ui.render("badge", markupsafe.Markup("<b>Paid</b>"))

    def test_extra_attributes_are_encoded_even_when_marked_safe(self) -> None:
        html = ac_ui.render("badge", "Paid", data_note=SafeString('" onmouseover="x'))
        assert 'data-note="&quot; onmouseover=&quot;x"' in html
        assert ' onmouseover="' not in html

    def test_markup_parameters_keep_their_markup(self) -> None:
        amount = ac_ui.render("amount", 12, currency="EUR")
        assert '<span class="ac-amount">' in ac_ui.render("key_value", [("Total", amount)])


class TestOptions:
    def test_app_shell_brand_mark_note_counts_and_sign_out(self) -> None:
        html = ac_ui.render(
            "app_shell",
            "Acme",
            brand_mark="/static/mark.svg",
            brand_note="Demo",
            nav=[("Inbox", "/inbox", 3, "unread")],
            sign_out="/sign-out",
            csrf_token=FORM_VALUE,
            content="",
        )
        assert '<img class="ac-brand-mark" src="/static/mark.svg" alt="">' in html
        assert '<span class="ac-brand-note">Demo</span>' in html
        assert '<span class="sr-only"> unread</span>' in html
        assert 'action="/sign-out"' in html
        assert f'value="{FORM_VALUE}"' in html

    def test_field_with_a_hidden_label_and_no_optional_note(self) -> None:
        html = ac_ui.render("field", "Amount", label_hidden=True, optional_note=False)
        assert 'class="ac-label sr-only"' in html
        assert "(optional)" not in html

    def test_otp_input_takes_a_bound_field_and_an_id(self) -> None:
        class CodeForm(forms.Form):
            code = forms.CharField(max_length=6)

        bound = CodeForm(data={"code": "12"})
        bound.is_valid()
        html = ac_ui.render("otp_input", bound["code"])
        assert 'autocomplete="one-time-code"' in html
        assert 'id="id_code"' in html
        assert 'id="approve-3"' in ac_ui.render("otp_input", id="approve-3")
        assert "6 digits." in ac_ui.render("otp_input")

    def test_a_bound_otp_input_keeps_its_class_and_points_at_its_hint(self) -> None:
        class CodeForm(forms.Form):
            code = forms.CharField(max_length=6)

        html = ac_ui.render("otp_input", CodeForm()["code"])
        assert 'class="input w-full ac-otp"' in html
        assert 'aria-describedby="id_code-hint"' in html
        assert '<p class="ac-hint" id="id_code-hint">6 digits.</p>' in html
        invalid = CodeForm(data={"code": ""})
        invalid.is_valid()
        assert 'aria-describedby="id_code-hint id_code-error"' in ac_ui.render("otp_input", invalid["code"])

    def test_a_bound_field_takes_a_hint_when_it_has_no_help_text(self) -> None:
        class OrderForm(forms.Form):
            amount = forms.DecimalField()
            note = forms.CharField(help_text="Shown on the slip.")

        form = OrderForm()
        html = ac_ui.render("field", form["amount"], hint="In euros.")
        assert 'aria-describedby="id_amount-hint"' in html
        assert '<p class="ac-hint" id="id_amount-hint">In euros.</p>' in html
        assert "Shown on the slip." in ac_ui.render("field", form["note"], hint="In euros.")

    def test_cells_as_row_headers_identifiers_and_a_detail_row(self) -> None:
        assert ac_ui.render("cell", "Order", header=True, content="1042").startswith(
            '<th data-label="Order" scope="row">'
        )
        assert 'class="ac-code"' in ac_ui.render("cell", "Hash", code=True, content="abc")
        assert '<td colspan="4">' in ac_ui.render("row_detail", span=4, content="x")

    def test_a_table_region_takes_a_label(self) -> None:
        html = ac_ui.render("table", "A|B", label="Holdings", content=SafeString("<tr><td>1</td></tr>"))
        assert 'aria-label="Holdings"' in html

    def test_object_card_body_actions_and_click(self) -> None:
        actions = ac_ui.render("card_actions", content=ac_ui.render("button", "Open"))
        html = ac_ui.render(
            "object_card", "Order", clickable=True, hx_get="/o/1", content=SafeString("<p>Body</p>" + actions)
        )
        assert "data-ui-card" in html
        assert 'tabindex="0"' in html
        assert "<p>Body</p>" in html
        assert '<div class="card-actions">' in html

    def test_button_group_options_with_their_own_attributes(self) -> None:
        html = ac_ui.render(
            "button_group", "Answer", name="answer", submits=True, current="yes",
            options=[("yes", "Yes", {"hx_post": "/a/1", "hx_vals": '{"v": 1}'}), ("no", "No", {"hx_post": "/a/1"})],
        )  # fmt: skip
        assert html.count('hx-post="/a/1"') == 2
        assert "ac-pressed" in html

    def test_key_value_numeric(self) -> None:
        assert 'class="ac-kv ac-kv-numeric"' in ac_ui.render("key_value", [("Total", "12.00")], numeric=True)

    def test_deck_start_memory_keys_escape_and_end(self) -> None:
        html = ac_ui.render(
            "deck", "d", label="Items", start="k2", remember=False, escape="/list", end_after_last=True,
            actions=[("file", "File", "primary", "f")], content="",
        )  # fmt: skip
        for part in ('data-ui-pos="k2"', 'data-ui-remember="off"', 'data-ui-escape="/list"', "data-ui-end-after-last"):
            assert part in html
        assert 'data-ui-key="f"' in html
        assert '<kbd class="kbd kbd-sm">F</kbd> file' in html
        with pytest.raises(ComponentError, match="one character"):
            ac_ui.render("deck", "d", label="Items", actions=[("file", "File", "primary", "ff")], content="")

    def test_deck_item_own_actions_and_lazy_content(self) -> None:
        html = ac_ui.render("deck_item", "k1", title="One", actions=[], lazy_url="/items/1", content="")
        assert "<template data-ui-item-actions></template>" in html
        assert 'data-ui-lazy="/items/1"' in html

    def test_board_column_open_and_page_size(self) -> None:
        html = ac_ui.render(
            "board_column", "Done", collapsed=True, open=True, next_href="?p=2", page_size=10, content=""
        )
        assert '<details class="ac-board-fold" open>' in html
        assert ">Next 10</a>" in html

    def test_master_detail_loads_the_pane_through_htmx(self) -> None:
        html = ac_ui.render("master_detail", "Settings", items=[("A", "/s/a")], detail_id="pane", content="")
        assert 'hx-get="/s/a" hx-target="#pane" hx-push-url="true"' in html
        assert 'id="pane"' in html

    def test_a_live_filter_bar(self) -> None:
        html = ac_ui.render("filter_bar", action="/list", live="#rows", id="filters", content="")
        assert 'hx-get="/list"' in html
        assert 'hx-target="#rows"' in html
        assert 'id="filters"' in html

    def test_inline_edit_compact(self) -> None:
        html = ac_ui.render(
            "inline_edit", "Amount", name="amount", value="1", action="/a", compact=True, key=7, inputmode="decimal"
        )
        assert 'class="ac-label sr-only"' in html
        assert "<noscript><button" in html
        assert 'inputmode="decimal"' in html

    def test_each_inline_edit_row_has_its_own_id(self) -> None:
        rows = [
            ac_ui.render("inline_edit", "Amount", name="amount", value="1", action="/a", compact=True, key=key)
            for key in ("o-1001", "o-1002")
        ]
        assert 'for="f-amount-o-1001"' in rows[0]
        assert 'id="f-amount-o-1001"' in rows[0]
        assert 'id="f-amount-o-1002"' in rows[1]
        assert 'id="price-7"' in ac_ui.render(
            "inline_edit", "Price", name="price", value="1", action="/a", id="price-7"
        )
        assert 'id="f-price"' in ac_ui.render("inline_edit", "Price", name="price", value="1", action="/a")
        with pytest.raises(ComponentError, match="key="):
            ac_ui.render("inline_edit", "Amount", name="amount", value="1", action="/a", compact=True)

    def test_inline_edit_carries_an_apps_own_request_token(self) -> None:
        html = ac_ui.render(
            "inline_edit", "Amount", name="amount", value="1", action="/a", hidden_fields={"request_token": FORM_VALUE}
        )
        assert f'<input type="hidden" name="request_token" value="{FORM_VALUE}">' in html
        assert html.index('name="request_token"') < html.index("</form>")
        sent = ac_ui.render(
            "inline_edit",
            "Amount",
            name="amount",
            value="1",
            action="/a",
            hx_headers=json.dumps({"X-Token": FORM_VALUE}),
        )
        assert f'hx-headers="{{&quot;X-Token&quot;: &quot;{FORM_VALUE}&quot;}}"' in sent
        with pytest.raises(ComponentError):
            ac_ui.render("inline_edit", "Amount", name="amount", value="1", action="/a", hx_headers="js:{}")

    def test_sign_in_alternatives_and_form_attributes(self) -> None:
        html = ac_ui.render(
            "sign_in", "Sign in", alternatives=ac_ui.render("button", "Use a passkey"), hx_post="/x", content=""
        )
        assert '<div class="ac-auth-alternatives"><button' in html
        assert 'hx-post="/x"' in html

    def test_upload_posts_when_given_an_action(self) -> None:
        html = ac_ui.render("upload", "Receipt", action="/receipts", target="#out", csrf_token=FORM_VALUE)
        assert 'hx-encoding="multipart/form-data"' in html
        assert 'hx-target="#out"' in html
        assert 'data-ui-camera="f-receipt"' in html

    def test_text_keeps_line_breaks_as_text(self) -> None:
        assert ac_ui.render("text", "a\n<b>b</b>") == '<p class="ac-text">a\n&lt;b&gt;b&lt;/b&gt;</p>'

    @pytest.mark.parametrize(
        "foot",
        ["Total||3.00", ["Total", "", "3.00"], {"Item": "Total", "Amount": "3.00"}],
        ids=["string", "list", "mapping"],
    )
    def test_a_table_footer_row(self, foot: object) -> None:
        rows = SafeString("<tr><td>a</td><td>b</td><td>1</td></tr>")
        html = ac_ui.render("table", "Item|Note|Amount", numeric_columns="Amount", foot=foot, content=rows)
        assert '<tfoot><tr><th scope="row" data-label="Item">Total</th>' in html
        assert '<td data-label="Note" class="ac-blank"></td>' in html
        assert '<td data-label="Amount" class="ac-num">3.00</td>' in html

    def test_a_table_footer_must_fit_the_columns(self) -> None:
        with pytest.raises(ComponentError, match="2 values for 3 columns"):
            ac_ui.render("table", "A|B|C", foot="x|y", content=SafeString("<tr></tr>"))
        with pytest.raises(ComponentError, match="does not have"):
            ac_ui.render("table", "A|B|C", foot={"D": "x"}, content=SafeString("<tr></tr>"))
        assert "<tfoot>" not in ac_ui.render("table", "A|B", foot="|", content=SafeString("<tr></tr>"))

    def test_a_form_where_every_field_is_optional_says_so_once(self) -> None:
        fields = ac_ui.render("field", "Note") + ac_ui.render("field", "Reference")
        html = ac_ui.render("form", optional_note=False, content=fields)
        assert html.count("All fields are optional.") == 1
        assert 'class="ac-form ac-all-optional"' in html
        assert "All fields are optional." not in ac_ui.render("form", content=fields)

    def test_form_with_hidden_values_and_an_error(self) -> None:
        html = ac_ui.render(
            "form", action="/enrol", hidden_fields={"request": 3}, error="Code expired.", submit="Enrol", content=""
        )
        assert '<input type="hidden" name="request" value="3">' in html
        assert 'role="alert"' in html
        assert ">Enrol</button>" in html

    def test_group_keeps_its_action_out_of_the_head(self) -> None:
        html = ac_ui.render(
            "group", "Office", id="g1", facts=["3 items"], bulk_action=ac_ui.render("button", "File all"), content=""
        )
        head, _, body = html.partition("</summary>")
        assert "<button" not in head
        assert "<button" in body

    def test_chart_series_limit_is_the_scripts(self) -> None:
        source = (STATIC_DIR / "ac-ui-charts.js").read_text(encoding="utf-8")
        assert f"const MAX_SERIES = {components.CHART_MAX_SERIES};" in source


class TestAssetsAndHead:
    def test_the_theme_file_is_the_inline_line(self) -> None:
        assert (STATIC_DIR / "ac-ui-theme.js").read_text(encoding="utf-8") == assets.NOFLASH_SCRIPT + "\n"

    def test_noflash_from_a_file_needs_no_inline_script(self) -> None:
        html = assets.head("/s", noflash="file")
        assert '<script src="/s/ac_ui/ac-ui-theme.js"></script>' in html
        assert "<script>" not in html

    def test_htmx_is_told_not_to_add_inline_styles_nor_evaluate(self) -> None:
        head = assets.head("/s", htmx=True)
        assert assets.htmx_config() in head
        assert '"allowEval":false' in head
        assert '"includeIndicatorStyles":false' in head
        assert "htmx-config" not in assets.head("/s")

    def test_swap_errors_is_htmx_config_only(self) -> None:
        plain = assets.head("/s", htmx=True)
        swapping = assets.head("/s", htmx=True, swap_errors=True)
        assert plain == assets.head("/s", htmx=True, swap_errors=False)  # the default is htmx's own handling
        assert '"responseHandling"' not in plain
        meta = re.search(r"content='([^']*)'", swapping)
        assert meta is not None
        config = json.loads(meta.group(1))
        assert config["allowEval"] is False
        codes = [(rule["code"], rule["swap"]) for rule in config["responseHandling"]]
        assert codes == [("204", False), ("[23]..", True), ("400", True), ("422", True), ("[45]..", False)]
        assert "<script>" not in swapping.replace("<script>try{var t=localStorage", "")

    @pytest.mark.parametrize("path", ["ac_ui/\x00ac-ui.css", "ac_ui/ac-ui.css\x00"])
    def test_a_nul_byte_in_an_asset_path_finds_nothing(self, path: str) -> None:
        assert assets.file_for(path) is None

    def test_the_django_view_answers_404_to_a_nul_byte(self) -> None:
        from django.test import Client  # ruff: ignore[import-outside-top-level]

        assert Client().get(f"{assets.URL_PREFIX}ac_ui/%00ac-ui.css").status_code == 404

    def test_the_starlette_mount_answers_404_to_a_nul_byte(self) -> None:
        from ac_ui.starlette import mount  # ruff: ignore[import-outside-top-level]
        from starlette.applications import Starlette  # ruff: ignore[import-outside-top-level]

        app = Starlette()
        mount(app)
        assert asgi_get(app, f"{assets.URL_PREFIX}ac_ui/\x00ac-ui.css")[0] == 404

    @pytest.mark.parametrize(
        ("name", "kind"),
        [
            ("a.css", "text/css; charset=utf-8"),
            ("a.js", "text/javascript; charset=utf-8"),
            ("a.svg", "image/svg+xml"),
            ("a.png", "image/png"),
        ],
    )
    def test_only_text_types_carry_a_charset(self, name: str, kind: str) -> None:
        assert assets.content_type(Path(name)) == kind

    def test_the_asset_view_is_open_and_outside_transactions(self) -> None:
        assert views.asset.login_required is False
        assert getattr(views.asset, "_non_atomic_requests", None)

    def test_every_template_is_registered_or_a_partial(self) -> None:
        stems = {p.stem for p in TEMPLATE_DIR.glob("*.html")}
        assert {"text", "form", "group", "card_actions", "row_detail", "board_group", "doc_pages"} <= stems

    def test_the_skills_docs_pin_the_wheel_or_a_commit_never_a_bare_name(self) -> None:
        skill_dir = TEMPLATE_DIR.parents[4]
        skill = (skill_dir / "SKILL.md").read_text(encoding="utf-8")
        adopting = (skill_dir / "references" / "adopting.md").read_text(encoding="utf-8")
        assert "ac-ui @ https://github.com/souliane/skills/releases/download/ac-ui-v" in skill
        assert "a bare `ac-ui` never" in skill
        assert "ac-ui @ git+https://github.com/souliane/skills@<commit>#subdirectory=ac-ui/package" in adopting
        assert "Never pin a bare `ac-ui`" in adopting


@pytest.mark.parametrize("href", ["?page={n}&q={x}", "?page={n}&w={0:>99999999}", "/list/{n}/{n.__class__}"])
def test_pagination_replaces_only_its_page_marker(href: str) -> None:
    html = ac_ui.render("pagination", page=2, page_count=3, href=href)
    assert "page=1" in html or "/list/1/" in html
    assert len(html) < 5000


class _MeasuredPage:
    """Stands in for a Playwright page: answers the layout audit's script with fixed measurements."""

    def __init__(self, measured: dict) -> None:
        self.measured = measured
        self.scope = ""

    def evaluate(self, _script: str, scope: str) -> dict:
        self.scope = scope
        return self.measured


class TestAssertLayoutOk:
    CLEAN: ClassVar[dict] = {"page": 0, "elements": [], "untitled": [], "overlaps": []}

    @pytest.mark.parametrize("rule", ["[data-ui-narrow]", "checkVisibility(", ".replace(/\\s+/g, ' ')"])
    def test_each_audit_rule_has_one_home(self, rule: str) -> None:
        assert testing._AUDIT.count(rule) == 1

    def test_a_clean_page_passes(self) -> None:
        page = _MeasuredPage(self.CLEAN)
        testing.assert_layout_ok(page, "orders", scope="main")
        assert page.scope == "main"

    def test_squeezed_text_is_a_finding(self) -> None:
        squeezed = [
            {"where": "h3.title", "width": 35, "text": "Account overview"},
            {"where": "p", "width": 9, "text": "Acmeorders", "letters": True},
        ]
        page = _MeasuredPage({**self.CLEAN, "squeezed": squeezed})
        found = testing.layout_audit(page)
        assert [(f.kind, f.detail) for f in found] == [
            ("squeezed", "h3.title is 35px wide for 'Account overview'"),
            ("one-letter-per-line", "p is 9px wide for 'Acmeorders'"),
        ]

    def test_it_lists_every_finding(self) -> None:
        page = _MeasuredPage({**self.CLEAN, "page": 12, "untitled": ["td.name"]})
        with pytest.raises(AssertionError, match="orders breaks its layout") as raised:
            testing.assert_layout_ok(page, "orders")
        assert "page-scrolls-sideways: 12px wider than the viewport" in str(raised.value)
        assert "untitled-truncation: td.name cuts text and carries no title" in str(raised.value)
