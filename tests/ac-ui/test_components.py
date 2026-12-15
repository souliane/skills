"""The ac_ui package: one home per component, the same HTML from every entry point, and the rules each holds.

Every registered component has exactly one template, and its tag (in a Django
project), ``ac_ui.render()`` and the standalone engine (FastAPI) give the same
HTML for it. Components refuse what the rules forbid: a status without a word,
an inline event handler, a numeric column the table does not have.
"""

import base64
import hashlib
import re
from pathlib import Path
from typing import Any

import ac_ui
import pytest
from _ac_ui import ALLOWED_LINKS, PACKAGE_DIR, REFUSED_LINKS, SKILL_DIR, TEMPLATE_DIR, asgi_get
from ac_ui import assets, components, testing
from ac_ui.engine import ensure_settings, make_engine, render_page
from ac_ui.registry import REGISTRY, Component, ComponentError, safe_url
from django import forms
from django.template import Context, Template
from django.test import Client
from django.utils.safestring import SafeString, mark_safe

COMPONENTS = sorted(REGISTRY.values(), key=lambda c: c.name)


def _tag_source(component: Component, *, load: bool) -> tuple[str, dict[str, Any]]:
    """The tag call for the component's example, with every value passed through the context."""
    example = component.example
    context: dict[str, Any] = {}
    bits = []
    for i, value in enumerate(example.args):
        context[f"a{i}"] = value
        bits.append(f"a{i}")
    for key, value in example.kwargs.items():
        context[f"k_{key}"] = value
        bits.append(f"{key}=k_{key}")
    call = " ".join([component.tag_name, *bits])
    body = f"{{% {call} %}}{example.content}{{% end{component.tag_name} %}}" if component.block else f"{{% {call} %}}"
    return ("{% load ac_ui %}" if load else "") + body, context


def _via_render(component: Component) -> str:
    example = component.example
    if component.block:
        return ac_ui.render(component.name, *example.args, content=mark_safe(example.content), **example.kwargs)  # ruff: ignore[suspicious-mark-safe-usage] - the example's own markup
    return ac_ui.render(component.name, *example.args, **example.kwargs)


class TestOneHome:
    def test_every_component_has_one_home_for_its_markup(self) -> None:
        templated = {c.name for c in COMPONENTS if (TEMPLATE_DIR / f"{c.name}.html").is_file()}
        in_python = {c.name for c in COMPONENTS if c.html is not None}
        assert templated | in_python == {c.name for c in COMPONENTS}
        assert templated & in_python == set()

    def test_every_template_belongs_to_a_component(self) -> None:
        names = {p.stem for p in TEMPLATE_DIR.glob("*.html") if not p.name.startswith("_")}
        assert names - set(REGISTRY) == set()

    def test_a_second_registration_is_refused(self) -> None:
        with pytest.raises(ComponentError, match="registered twice"):
            components.component("badge")(lambda word: {"word": word})

    def test_a_block_component_must_take_content_first(self) -> None:
        with pytest.raises(ComponentError, match="content"):
            components.component("not_a_block_really", block=True)(lambda title: {"title": title})

    def test_an_unknown_component_names_the_known_ones(self) -> None:
        with pytest.raises(ComponentError, match="known: "):
            ac_ui.render("carousel")

    def test_the_package_version_is_the_skills(self, cli) -> None:
        assert ac_ui.__version__ == cli.skill_version()

    def test_every_component_is_in_the_skills_table(self) -> None:
        table = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
        assert [c.name for c in COMPONENTS if f"`{c.name}`" not in table] == []

    def test_no_template_reads_settings_or_translations(self) -> None:
        for path in TEMPLATE_DIR.rglob("*.html"):
            text = path.read_text(encoding="utf-8")
            assert "{% trans" not in text
            assert "{% now" not in text
            assert "|date" not in text


class TestParity:
    @pytest.mark.parametrize("component", COMPONENTS, ids=lambda c: c.name)
    def test_tag_render_and_engine_give_the_same_html(self, component: Component) -> None:
        django_source, context = _tag_source(component, load=True)
        engine_source, _ = _tag_source(component, load=False)
        via_tag = Template(django_source).render(Context(context))
        via_engine = make_engine().from_string(engine_source).render(Context(context))
        via_render = _via_render(component)
        assert via_tag == via_render
        assert via_engine == via_render
        assert via_render.strip()


AS_TEXT = [
    ("badge", ("<script>x</script>",), {}),
    ("button", ("<script>x</script>",), {}),
    ("empty_state", ("<script>x</script>",), {}),
    ("tab", ("<script>x</script>",), {"href": "?a"}),
    ("stat", ("<script>x</script>", 1), {}),
    ("field", ("<script>x</script>",), {}),
    ("key_value", ([("<script>x</script>", "<b>v</b>")],), {}),
    ("spark", ("1,2",), {"label": "<script>x</script>"}),
    ("toasts", ([("<script>x</script>", "ok")],), {}),
    ("amount", (12,), {"currency": "<script>x</script>"}),
]
AS_TEXT_BLOCKS = [
    ("section", ("<script>x</script>",), {}),
    ("page_head", ("<script>x</script>",), {}),
    ("notice", ("<script>x</script>",), {}),
    ("dialog", ("<script>x</script>",), {"id": "d"}),
    ("object_card", ("<script>x</script>",), {"subtitle": "<script>x</script>"}),
    ("chart", ("line", "<script>x</script>"), {}),
    ("sign_in", ("<script>x</script>",), {"error": "<script>x</script>"}),
    ("deck_item", ("k1",), {"title": "<script>x</script>"}),
    ("cell", ("<script>x</script>",), {}),
]


class TestTextStaysText:
    @pytest.mark.parametrize(("name", "args", "kwargs"), AS_TEXT, ids=[e[0] for e in AS_TEXT])
    def test_text_is_shown_as_text(self, name: str, args: tuple, kwargs: dict) -> None:
        html = ac_ui.render(name, *args, **kwargs)
        assert "<script>" not in html
        assert "&lt;script&gt;" in html

    @pytest.mark.parametrize(("name", "args", "kwargs"), AS_TEXT_BLOCKS, ids=[e[0] for e in AS_TEXT_BLOCKS])
    def test_block_text_and_plain_content_are_shown_as_text(self, name: str, args: tuple, kwargs: dict) -> None:
        html = ac_ui.render(name, *args, content="<script>y</script>", **kwargs)
        assert "<script>" not in html

    def test_safe_content_is_kept(self) -> None:
        html = ac_ui.render("section", "Queue", content=ac_ui.render("badge", "Paid", tone="ok"))
        assert '<span class="badge badge-soft badge-success">' in html


class TestRules:
    @pytest.mark.parametrize("word", ["", "   ", None])
    def test_a_badge_without_a_word_is_refused(self, word: object) -> None:
        with pytest.raises(ComponentError, match="never shown by colour alone"):
            ac_ui.render("badge", word, tone="ok")

    @pytest.mark.parametrize(
        ("word", "tone"),
        [
            ("failed", "danger"),
            ("error", "danger"),
            ("success", "ok"),
            ("warning", "warn"),
            ("wobbly", "neutral"),
            ("info", "info"),
        ],
    )
    def test_status_words_map_to_one_tone_and_unknown_words_stay_neutral(self, word: str, tone: str) -> None:
        assert components.tone_of(word) == tone

    def test_red_only_for_faults(self) -> None:
        assert "badge-error" in ac_ui.render("badge", "Payment failed", tone="failed")
        assert "badge-error" not in ac_ui.render("badge", "Late", tone="late")

    @pytest.mark.parametrize("attr", ["onclick", "onload", "style", "class", "srcdoc"])
    def test_inline_handlers_styles_and_unknown_attributes_are_refused(self, attr: str) -> None:
        with pytest.raises(ComponentError, match="not allowed"):
            ac_ui.render("button", "Go", **{attr: "x"})

    def test_hx_data_and_aria_attributes_are_dashed_and_encoded(self) -> None:
        html = ac_ui.render("button", "Save", hx_post="/save?a=1&b=2", data_row=7, aria_label="Save order")
        assert 'hx-post="/save?a=1&amp;b=2"' in html
        assert 'data-row="7"' in html
        assert 'aria-label="Save order"' in html

    def test_a_disabled_button_says_why(self) -> None:
        html = ac_ui.render("button", "Send invoice", disabled_reason="Add a billing address first.")
        reason_id = re.search(r'aria-describedby="(send-invoice-reason-[0-9a-f]{8})"', html)
        assert reason_id
        assert f'<span class="ac-reason" id="{reason_id.group(1)}">Add a billing address first.</span>' in html

    def test_repeated_disabled_buttons_get_their_own_reason_ids(self) -> None:
        first, second = (ac_ui.render("button", "Send", disabled_reason="No address.") for _ in range(2))
        assert re.findall(r'id="([^"]+)"', first) != re.findall(r'id="([^"]+)"', second)

    def test_a_link_button_cannot_be_busy(self) -> None:
        with pytest.raises(ComponentError, match="link button"):
            ac_ui.render("button", "Open", href="/x", busy=True)

    @pytest.mark.parametrize(
        ("args", "kwargs"),
        [(("button", "Go"), {"kind": "loud"}), (("button", "Go"), {"size": "xl"}), (("chart", "pie", "Share"), {})],
    )
    def test_unknown_choices_are_refused(self, args: tuple, kwargs: dict) -> None:
        with pytest.raises(ComponentError, match="must be one of"):
            ac_ui.render(*args, **kwargs)

    def test_a_numeric_column_must_exist(self) -> None:
        with pytest.raises(ComponentError, match="does not have"):
            ac_ui.render("table", "Name|Total", numeric_columns="Amount", content="")

    def test_a_table_without_rows_shows_its_empty_state(self) -> None:
        html = ac_ui.render("table", "Name|Total", empty="No orders yet.", content="")
        assert "<table" not in html
        assert "No orders yet." in html

    def test_numeric_columns_are_marked(self) -> None:
        html = ac_ui.render("table", "Name|Total", numeric_columns="Total", content=mark_safe("<tr><td>a</td></tr>"))
        assert '<th scope="col" class="ac-num">Total</th>' in html

    def test_an_empty_state_action_needs_both_parts(self) -> None:
        with pytest.raises(ComponentError, match="both"):
            ac_ui.render("empty_state", "Nothing", action_label="Add")

    def test_a_badge_hue_is_one_to_six(self) -> None:
        assert "ac-hue-3" in ac_ui.render("badge", "Build", hue=3)
        with pytest.raises(ComponentError, match="1 to 6"):
            ac_ui.render("badge", "Build", hue=7)

    def test_a_danger_notice_is_an_alert_the_others_a_status(self) -> None:
        assert 'role="alert"' in ac_ui.render("notice", "Failed.", tone="danger", content="x")
        assert 'role="status"' in ac_ui.render("notice", "Saved.", tone="ok", content="x")

    def test_toasts_take_django_message_tags(self) -> None:
        class Message:
            message = "Saved"
            tags = "success extra"

        assert 'data-ui-toast="ok"' in ac_ui.render("toasts", [Message()])

    def test_the_confirm_form_carries_the_csrf_token(self) -> None:
        html = ac_ui.render("confirm", "Approve", question="Approve?", action="/a", csrf_token="tok123")  # ruff: ignore[hardcoded-password-func-arg] - made up
        assert 'name="csrfmiddlewaretoken" value="tok123"' in html
        assert 'data-ui-confirm="Approve?"' in html

    def test_the_tag_takes_the_csrf_token_from_the_context(self) -> None:
        html = Template('{% load ac_ui %}{% ac_confirm "Approve" question="Sure?" action="/a" %}').render(
            Context({"csrf_token": "fromcontext"})
        )
        assert 'value="fromcontext"' in html

    def test_the_one_time_code_is_one_real_input(self) -> None:
        html = ac_ui.render("otp_input", label="6-digit code")
        assert html.count("<input") == 1
        assert 'inputmode="numeric"' in html
        assert 'autocomplete="one-time-code"' in html
        assert "maxlength" not in html

    def test_a_deck_moves_nothing_on_the_server(self) -> None:
        html = ac_ui.render("deck", "orders", label="Orders", actions=[("done", "Done", "primary")], content="")
        assert 'data-ui-deck-action="done"' in html
        assert "data-ui-current" not in html


# Every component parameter that becomes an href or a form action.
LINK_PARAMS = {
    ("app_shell", "brand_href"),
    ("app_shell", "nav"),
    ("badge", "href"),
    ("button", "href"),
    ("button", "post"),
    ("link", "href"),
    ("phrase", "href"),
    ("confirm", "action"),
    ("empty_state", "action_href"),
    ("filter_bar", "action"),
    ("filter_bar", "reset_href"),
    ("object_card", "href"),
    ("pagination", "href"),
    ("sign_in", "action"),
    ("sign_in", "links"),
    ("tab", "href"),
    ("master_detail", "items"),
    ("board_column", "prev_href"),
    ("board_column", "next_href"),
    ("inline_edit", "action"),
    ("doc_viewer", "url"),
    ("poll", "url"),
    ("deck_item", "doc"),
    ("deck_item", "lazy_url"),
    ("deck", "escape"),
    ("app_shell", "brand_mark"),
    ("app_shell", "sign_out"),
    ("upload", "action"),
    ("form", "action"),
    ("doc_pages", "url"),
    ("doc_viewer", "pages"),
}
# Parameters named like links that hold something else.
NOT_LINKS = {("group", "action")}
LINK_ATTR = re.compile(r'\b(?:href|action|src|data|hx-get|hx-post)="\{\{')


def _with_link(component: Component, param: str, link: str) -> dict[str, Any]:
    kwargs = dict(component.example.kwargs)
    if param in {"nav", "links", "items"}:
        kwargs[param] = [("Somewhere", link)]
    elif param == "action_href":
        kwargs.update(action_label="Go", action_href=link)
    else:
        kwargs[param] = link
    return kwargs


class TestLinkChecking:
    @pytest.mark.parametrize("link", REFUSED_LINKS)
    def test_other_schemes_and_protocol_relative_links_are_refused(self, link: str) -> None:
        with pytest.raises(ComponentError, match="link"):
            safe_url(link, "href")

    @pytest.mark.parametrize("link", ALLOWED_LINKS)
    def test_web_mail_and_relative_links_pass(self, link: str) -> None:
        assert safe_url(link, "href") == link.strip()

    @pytest.mark.parametrize(("name", "param"), sorted(LINK_PARAMS))
    def test_every_link_parameter_is_checked(self, name: str, param: str) -> None:
        component = REGISTRY[name]
        content = (mark_safe("<p>x</p>"),) if component.block else ()
        if param == "url" and name in {"doc_viewer", "poll"}:  # the link is the first argument
            args, kwargs = ("javascript:alert(1)",), dict(component.example.kwargs)
        elif (name, param) == ("link", "href"):  # the link is the second argument
            args, kwargs = (component.example.args[0], "javascript:alert(1)"), {}
        else:
            args, kwargs = component.example.args, _with_link(component, param, "javascript:alert(1)")
        with pytest.raises(ComponentError, match="link"):
            component.build(*content, *args, **kwargs)

    def test_no_link_parameter_is_left_out(self) -> None:
        named = {
            (c.name, p)
            for c in COMPONENTS
            for p in c.signature.parameters
            if "href" in p
            or p
            in {"action", "nav", "links", "url", "doc", "lazy_url", "escape", "brand_mark", "sign_out", "pages", "post"}
        } | {("master_detail", "items")}
        named -= NOT_LINKS
        named -= {("doc_pages", "pages"), ("pagination", "pages")}
        assert named == LINK_PARAMS

    def test_only_checked_components_write_links(self) -> None:
        writing = {p.stem for p in TEMPLATE_DIR.glob("*.html") if LINK_ATTR.search(p.read_text(encoding="utf-8"))}
        assert writing <= {name for name, _ in LINK_PARAMS}

    def test_hx_urls_are_checked_too(self) -> None:
        with pytest.raises(ComponentError, match="link"):
            ac_ui.render("button", "Load", hx_get="javascript:alert(1)")
        assert 'hx-get="/orders?page=2"' in ac_ui.render("button", "Load", hx_get="/orders?page=2")


class TestConfirmPosts:
    def test_confirm_has_no_method_choice(self) -> None:
        with pytest.raises(TypeError, match="method"):
            ac_ui.render("confirm", "Approve", question="Sure?", action="/a", method="get")
        assert 'method="post"' in ac_ui.render("confirm", "Approve", question="Sure?", action="/a")

    def test_the_csrf_input_is_only_ever_in_post_forms(self) -> None:
        for path in TEMPLATE_DIR.rglob("*.html"):
            text = path.read_text(encoding="utf-8")
            if "_csrf.html" not in text:
                continue
            methods = set(re.findall(r"<form[^>]*\bmethod=\"([^\"]*)\"", text))
            assert methods, path.name
            # A form whose method is a choice includes the token only under {% if method == "post" %}.
            guarded = '{% if method == "post" %}{% include "ac_ui/_csrf.html" %}' in text
            assert methods == {"post"} or (methods == {"{{ method }}"} and guarded), path.name

    def test_a_get_form_never_carries_the_token(self) -> None:
        made_up = "made-up-form-value"
        assert made_up not in ac_ui.render("form", method="get", csrf_token=made_up, content="")
        assert made_up in ac_ui.render("form", csrf_token=made_up, content="")


class TestNumbers:
    @pytest.mark.parametrize(
        ("value", "decimals", "signed", "text"),
        [
            (-1240.5, 2, False, components.MINUS + "1,240.50"),
            (1240, None, False, "1,240"),
            (2.4, 1, True, "+2.4"),
            (0, 0, True, "0"),
            ("1,000.5", 2, False, "1,000.50"),
        ],
    )
    def test_format_number(self, value: object, decimals: int | None, signed: bool, text: str) -> None:  # ruff: ignore[boolean-type-hint-positional-argument] - parametrised
        assert components.format_number(value, decimals, signed=signed) == text

    def test_a_non_number_is_refused(self) -> None:
        with pytest.raises(ComponentError, match="needs a number"):
            ac_ui.render("amount", "about forty")

    @pytest.mark.parametrize(
        ("value", "better", "judged", "word"),
        [
            (3, "up", "good", "Up"),
            (-3, "up", "bad", "Down"),
            (-3, "down", "good", "Down"),
            (0, "up", "neutral", "No change"),
            (3, "none", "neutral", "Up"),
        ],
    )
    def test_a_delta_says_its_direction_in_words(self, value: int, better: str, judged: str, word: str) -> None:
        html = ac_ui.render("delta", value, better=better)
        assert f"ac-delta-{judged}" in html
        assert f'<span class="sr-only">{word} </span>' in html


class OrderForm(forms.Form):
    customer = forms.CharField(help_text="As on the invoice.")
    amount = forms.DecimalField()
    note = forms.CharField(required=False, widget=forms.Textarea)
    delivery = forms.ChoiceField(choices=[("standard", "Standard"), ("express", "Express")])
    confirmation = forms.BooleanField(required=False)

    def clean(self) -> dict:
        msg = "Orders close at 18:00."
        raise forms.ValidationError(msg)


class TestDjangoForms:
    def test_the_form_renders_every_field_through_the_field_component(self) -> None:
        html = str(OrderForm(data={"customer": "Acme Ltd", "amount": "about forty", "delivery": "express"}))
        assert html.count('class="ac-field') == 5
        assert 'class="input w-full" aria-invalid="true" aria-describedby="id_amount-error"' in html
        assert 'aria-describedby="id_customer-hint"' in html
        assert '<p class="ac-hint" id="id_customer-hint">As on the invoice.</p>' in html
        assert 'class="ac-error" id="id_amount-error">Enter a number.' in html
        assert "Note for" not in html
        assert 'Note <span class="ac-optional">(optional)</span>' in html
        assert 'class="select w-full"' in html
        assert 'class="ac-field ac-field-check"' in html
        assert 'role="alert"' in html
        assert "Orders close at 18:00." in html

    def test_a_bound_field_through_the_tag(self) -> None:
        form = OrderForm()
        html = Template("{% load ac_ui %}{% ac_field form.customer %}").render(Context({"form": form}))
        assert '<label class="ac-label" for="id_customer">Customer</label>' in html


class TestAssets:
    def test_the_head_links_the_files_in_order(self) -> None:
        html = assets.head("/static", charts=True, htmx=True)
        order = [
            html.index(p)
            for p in (
                assets.CSS,
                assets.NOFLASH_SCRIPT,
                assets.HTMX_JS,
                assets.IDIOMORPH_JS,
                assets.JS,
                assets.CHARTS_JS,
            )
        ]
        assert order == sorted(order)
        assert '<script type="module" src="/static/ac_ui/ac-ui.js"></script>' in html

    def test_the_noflash_hash_matches_its_script(self) -> None:
        digest = base64.b64encode(hashlib.sha256(assets.NOFLASH_SCRIPT.encode()).digest()).decode()
        assert f"'sha256-{digest}'" == assets.NOFLASH_CSP
        assert "<script>" + assets.NOFLASH_SCRIPT + "</script>" in assets.head("/s")

    def test_without_staticfiles_the_versioned_path_is_used(self) -> None:
        digest = hashlib.sha256((assets.STATIC_ROOT / assets.CSS).read_bytes()).hexdigest()[:8]
        assert assets.asset_url(assets.CSS) == f"/ac-ui/{ac_ui.__version__}/ac_ui/ac-ui.css?v={digest}"

    @pytest.mark.parametrize("path", ["../__init__.py", "ac_ui/../../assets.py", "ac_ui/missing.css", "/etc/hosts"])
    def test_only_packaged_files_are_served(self, path: str) -> None:
        assert assets.file_for(path) is None

    def test_every_linked_file_exists(self) -> None:
        for path in (assets.CSS, assets.ADMIN_CSS, assets.JS, assets.CHARTS_JS, assets.HTMX_JS, assets.IDIOMORPH_JS):
            assert assets.file_for(path) is not None, path

    def test_the_django_view_serves_with_long_caching(self) -> None:
        response = Client().get(f"{assets.URL_PREFIX}ac_ui/ac-ui.css")
        body = b"".join(response.streaming_content)
        response.close()
        assert response.status_code == 200
        assert response["Cache-Control"] == assets.CACHE_CONTROL
        assert response["Content-Type"].startswith("text/css")
        assert body.startswith(b"/*! daisyUI")
        assert Client().get(f"{assets.URL_PREFIX}ac_ui/nothing.css").status_code == 404

    def test_the_head_tag(self) -> None:
        html = Template("{% load ac_ui %}{% ac_ui_head noflash=False %}").render(Context({}))
        assert html.startswith('<link rel="stylesheet" href="/ac-ui/')
        assert "localStorage" not in html


class TestStarlette:
    def test_mount_serves_the_files_under_the_versioned_path(self) -> None:
        from ac_ui.starlette import mount  # ruff: ignore[import-outside-top-level] - the optional extra
        from starlette.applications import Starlette  # ruff: ignore[import-outside-top-level]

        app = Starlette()
        mount(app)
        status, headers, body = asgi_get(app, f"{assets.URL_PREFIX}ac_ui/ac-ui.js")
        assert status == 200
        assert headers[b"cache-control"] == assets.CACHE_CONTROL.encode()
        assert body.startswith(b"/*\n * ac-ui.js")
        assert asgi_get(app, f"{assets.URL_PREFIX}ac_ui/missing.js")[0] == 404


class TestEngine:
    def test_ensure_settings_leaves_configured_settings_alone(self) -> None:
        from django.conf import settings  # ruff: ignore[import-outside-top-level]

        ensure_settings()
        assert settings.FORM_RENDERER == "ac_ui.forms.FormRenderer"

    def test_a_page_from_the_callers_folder_uses_the_tags_without_load(self, tmp_path: Path) -> None:
        (tmp_path / "orders.html").write_text('<main>{% ac_badge word tone="ok" %}</main>', encoding="utf-8")
        html = render_page(make_engine(dirs=[tmp_path]), "orders.html", {"word": "<Paid>"})
        assert (
            html
            == '<main><span class="badge badge-soft badge-success"><span class="ac-glyph" aria-hidden="true">'
            + components.GLYPHS["ok"]
            + "</span><span>&lt;Paid&gt;</span></span></main>"
        )

    def test_the_package_ships_its_templates_and_static_files(self) -> None:
        assert (PACKAGE_DIR / "templates" / "ac_ui" / "badge.html").is_file()
        assert (PACKAGE_DIR / "static" / "ac_ui" / "ac-ui.css").is_file()


class TestConsumerChecks:
    def test_raw_component_markup_is_reported_with_the_tag_to_use(self) -> None:
        found = testing.raw_component_markup(
            {"orders.html": '<button class="btn btn-primary">Go</button><table></table>'}
        )
        assert any("ac_button" in line for line in found)
        assert any("ac_table" in line for line in found)

    def test_markup_inside_tags_and_allowed_homes_passes(self) -> None:
        sources = {"a.html": '{% ac_button "Go" %}', "legacy.html": "<table></table>"}
        testing.assert_no_raw_component_markup(sources, homes={"<table": ["legacy.html"]})

    def test_paths_are_read(self, tmp_path: Path) -> None:
        page = tmp_path / "page.html"
        page.write_text('<span class="badge">x</span>', encoding="utf-8")
        with pytest.raises(AssertionError, match="ac_badge"):
            testing.assert_no_raw_component_markup([page])

    def test_the_catalogue_is_built_from_tags_only(self) -> None:
        testing.assert_no_raw_component_markup(sorted((SKILL_DIR / "catalogue").glob("*.html")))

    def test_render_returns_safe_html(self) -> None:
        assert isinstance(ac_ui.render("badge", "Paid"), SafeString)
