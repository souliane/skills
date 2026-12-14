"""Components rendered the way a Django view renders them: inside a real request context.

Django's ``csrf_token`` there is a SimpleLazyObject, which passes ``isinstance(value, str)``
without being a str. Every component renders once this way, so a value of that kind can never
again break a page that renders fine in a unit test with plain strings.
"""

import ac_ui.components  # ruff: ignore[unused-import] - importing it registers every component
import pytest
from ac_ui.engine import make_engine
from ac_ui.registry import REGISTRY, Component, plain_text
from django.template import Context, Template
from django.template.context_processors import csrf
from django.test import RequestFactory
from django.utils.functional import SimpleLazyObject
from django.utils.safestring import SafeString


def _request_context(extra: dict, method: str = "get") -> Context:
    """What a view's RequestContext holds: the variables plus Django's csrf context processor's."""
    request = getattr(RequestFactory(), method)("/orders")
    return Context({**extra, **csrf(request)})


def _tag_source(component: Component) -> tuple[str, dict]:
    """``{% ac_<name> ... %}`` with the registry example passed through context variables."""
    example = component.example
    context: dict = {f"a{i}": value for i, value in enumerate(example.args)}
    context.update({f"k_{key}": value for key, value in example.kwargs.items()})
    words = [f"a{i}" for i in range(len(example.args))] + [f"{key}=k_{key}" for key in example.kwargs]
    source = "{% load ac_ui %}{% " + " ".join([component.tag_name, *words]) + " %}"
    if component.block:
        context["body"] = SafeString(example.content)
        source += "{{ body }}{% end" + component.tag_name + " %}"
    return source, context


@pytest.mark.parametrize("name", sorted(REGISTRY))
def test_every_component_renders_inside_a_request_context(name: str) -> None:
    source, context = _tag_source(REGISTRY[name])
    request_context = _request_context(context)
    assert isinstance(request_context["csrf_token"], SimpleLazyObject)
    assert Template(source).render(request_context).strip()


def test_the_csrf_token_of_a_request_reaches_app_shell_and_a_post_form() -> None:
    context = _request_context({}, "post")
    source = (
        "{% load ac_ui %}"
        '{% ac_app_shell "Acme" sign_out="/sign-out" %}'
        '{% ac_form action="/orders" submit="Save" %}{% endac_form %}'
        "{% endac_app_shell %}"
    )
    html = Template(source).render(context)
    token = str(context["csrf_token"])  # the lazy value the page used, resolved once
    assert len(token) == 64
    assert html.count(f'<input type="hidden" name="csrfmiddlewaretoken" value="{token}">') == 2


def test_the_standalone_engine_takes_a_lazy_token() -> None:
    lazy = SimpleLazyObject(lambda: 'tok"en')
    source = '{% ac_form action="/orders" submit="Save" %}{% endac_form %}'
    html = make_engine().from_string(source).render(Context({"csrf_token": lazy}))
    assert 'name="csrfmiddlewaretoken" value="tok&quot;en"' in html


@pytest.mark.parametrize(
    "wrapped", ["x", SafeString('<b onx="y">'), SimpleLazyObject(lambda: SafeString("<b>"))], ids=repr
)
def test_a_lazy_proxy_becomes_an_exact_str(wrapped: object) -> None:
    out = plain_text(SimpleLazyObject(lambda: wrapped))
    assert out == str(wrapped)
    assert type(out) is str
    assert type(plain_text([SimpleLazyObject(lambda: wrapped)])[0]) is str


def test_a_str_subclass_whose_str_returns_itself_still_ends_as_an_exact_str() -> None:
    class Sticky(str):  # ruff: ignore[subclass-builtin] - the case under test is a str subclass
        __slots__ = ()

        def __str__(self) -> str:
            return self

    out = plain_text(Sticky("<b>"))
    assert out == "<b>"
    assert type(out) is str
