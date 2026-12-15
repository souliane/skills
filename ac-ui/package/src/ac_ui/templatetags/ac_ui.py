"""The ac-ui template tags: one ``ac_<name>`` tag per registered component, plus ``ac_ui_head``.

    {% load ac_ui %}
    {% ac_badge "Paid" tone="ok" %}
    {% ac_section "Waiting for review" %}...{% endac_section %}

Nothing here decides how a component looks or what it accepts: every tag calls
the component's function in ``ac_ui.components`` and renders its template, the
same path as ``ac_ui.render()``.
"""

import inspect
from collections.abc import Callable
from typing import Any

from django import template
from django.template.library import SimpleBlockNode
from django.utils.safestring import SafeString

from ac_ui import assets
from ac_ui.registry import REGISTRY, Component, plain_text
from ac_ui.rendering import render_component

register = template.Library()


def _tag_for(component: Component) -> Any:
    """A tag function whose signature is the component's, with ``context`` in front (and ``content`` for blocks)."""

    def tag(context: template.Context, *args: Any, **kwargs: Any) -> SafeString:
        for key in component.context_keys:
            if key not in kwargs and key in context:
                kwargs[key] = context[key]
        return render_component(component, *args, **kwargs)

    params = list(component.signature.parameters.values())
    context_param = inspect.Parameter("context", inspect.Parameter.POSITIONAL_OR_KEYWORD)
    tag.__signature__ = component.signature.replace(parameters=[context_param, *params])  # ty: ignore[missing-attribute]
    tag.__name__ = component.tag_name
    tag.__doc__ = component.build.__doc__
    return tag


class _BlockContextNode(template.Node):
    """A block tag whose content renders inside its component's ``block_context`` (a table's column plan)."""

    child_nodelists = ("nodelist",)

    def __init__(self, node: SimpleBlockNode, component: Component, make: Callable[..., dict[str, Any]]) -> None:
        self.node, self.component, self.make, self.nodelist = node, component, make, node.nodelist

    def render(self, context: template.Context) -> str:
        args = [arg.resolve(context) for arg in self.node.args]
        kwargs = {key: value.resolve(context) for key, value in self.node.kwargs.items()}
        named, _ = self.component.bind(("", *args), kwargs)  # the content comes later
        given = {key: plain_text(value) for key, value in named.items() if key != "content"}
        with context.push(self.make(**given)):
            return self.node.render(context)


def _with_block_context(component: Component, make: Callable[..., dict[str, Any]]) -> None:
    compile_tag = register.tags[component.tag_name]

    def compile_with_context(parser: template.base.Parser, token: template.base.Token) -> template.Node:
        return _BlockContextNode(compile_tag(parser, token), component, make)

    register.tags[component.tag_name] = compile_with_context


for _component in REGISTRY.values():
    if _component.block:
        register.simple_block_tag(_tag_for(_component), takes_context=True, name=_component.tag_name)
        if _component.block_context is not None:
            _with_block_context(_component, _component.block_context)
    else:
        register.simple_tag(_tag_for(_component), takes_context=True, name=_component.tag_name)


@register.simple_tag
def ac_ui_head(
    base: str | None = None,
    *,
    charts: bool = False,
    htmx: bool = False,
    noflash: bool = True,
    swap_errors: bool = False,
    theme: str = "",
) -> SafeString:
    """The stylesheet, the no-flash theme line, optional htmx + idiomorph, ac-ui.js and optional charts.

    ``swap_errors=True`` (with ``htmx``) swaps 400 and 422 answers into the page; 5xx stay errors.
    ``theme="navy"`` picks a named colour theme (``assets.THEMES``).
    """
    return assets.head(base, charts=charts, htmx=htmx, noflash=noflash, swap_errors=swap_errors, theme=theme)
