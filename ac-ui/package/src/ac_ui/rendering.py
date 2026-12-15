"""Render one component by name: the path shared by the tags, ``ac_ui.render()`` and the engine."""

from functools import cache
from typing import Any

from django.template import Context, Template
from django.utils.html import conditional_escape
from django.utils.safestring import SafeString

import ac_ui.components  # ruff: ignore[unused-import] - importing it registers every component
from ac_ui.engine import component_engine
from ac_ui.registry import Component, _Markup, get, plain_text


def render_component(component: Component, /, *args: Any, **kwargs: Any) -> SafeString:
    """Build the context and render the template.

    The block ``content`` keeps its HTML; a markup parameter keeps only ac-ui's own output;
    a raw parameter is checked by its builder; every other value becomes plain text.
    """
    named, extra = component.bind(args, kwargs)
    for name, value in named.items():
        if name not in component.verbatim:
            named[name] = plain_text(value, keep_markup=name in component.markup)
    context = component.build(**named, **plain_text(extra)) if extra else component.build(**named)
    if component.html is not None:
        return _Markup(component.html(context).strip())
    return _Markup(template_of(component.template).render(Context(context, autoescape=True)).strip())


@cache
def template_of(name: str) -> Template:
    """A component template, compiled once per process."""
    return component_engine().get_template(name)


def render(name: str, /, *args: Any, content: object = "", **kwargs: Any) -> SafeString:
    """Render the component ``name`` to safe HTML.

    For a block component, ``content`` is the inner HTML; a plain ``str`` is
    shown as text, mark trusted markup with ``django.utils.safestring.mark_safe`` or
    pass another component's output.
    """
    component = get(name)
    if component.block:
        return render_component(component, conditional_escape(content), *args, **kwargs)
    return render_component(component, *args, **kwargs)
