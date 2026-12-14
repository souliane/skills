"""The <template> fragments a page without Python fills in the browser come from the registry.

Each is ``render()`` of the component's example with markers for ``acUi.fill()``; taking the
markers out gives ``render()`` back, so a fragment cannot drift from the component.
"""

import re

import pytest
from _ac_ui import STATIC_DIR
from ac_ui import fragments
from ac_ui.registry import REGISTRY


@pytest.mark.parametrize("name", sorted(REGISTRY))
def test_a_fragment_is_the_components_markup(name: str) -> None:
    assert fragments.unmarked(name) == fragments.expected(name)


@pytest.mark.parametrize("name", sorted(REGISTRY))
def test_every_marker_names_a_parameter_with_its_example_value(name: str) -> None:
    keys = set(re.findall(r'data-ui-(?:field|href)="([^"]*)"', fragments.fragment(name)))
    keys |= {
        pair.split(":")[1]
        for found in re.findall(r'data-ui-attr="([^"]*)"', fragments.fragment(name))
        for pair in found.split(",")
    }
    assert keys == set(fragments.example_data(name))
    assert keys <= set(REGISTRY[name].signature.parameters) | {"id", "name"}


def test_the_card_name_and_the_row_key_are_fillable() -> None:
    card = fragments.fragment("object_card")
    assert '<h3 class="card-title" data-ui-field="title">' in card
    assert '<p class="ac-muted" data-ui-field="subtitle">' in card
    assert '<p class="ac-next"><span class="ac-next-label">Next:</span> <span data-ui-field="next">' in card
    assert '<span data-ui-field="word">Paid</span>' in fragments.fragment("badge")
    item = fragments.fragment("deck_item")
    assert 'data-ui-attr="data-key:key,data-title:title"' in item


def test_no_example_value_that_fill_cannot_change_repeats_in_every_copy() -> None:
    card = fragments.fragment("object_card")
    assert "Waiting" not in card  # the example's badge
    assert "1,240.50" not in card  # the example's fact


def test_a_block_marks_where_its_content_goes() -> None:
    assert 'data-ui-slot="content"' in fragments.fragment("section")
    assert "data-ui-slot-probe" not in fragments.templates()


def test_a_value_that_also_feeds_an_id_is_not_fillable() -> None:
    section = fragments.fragment("section")
    assert 'data-ui-field="title"' not in section  # the title gives the section its id


def test_every_component_has_one_template() -> None:
    names = re.findall(r'<template data-ui-template="([^"]+)">', fragments.templates())
    assert names == [REGISTRY[name].tag_name for name in REGISTRY]


def test_the_attributes_fill_may_set_are_the_scripts() -> None:
    script = (STATIC_DIR / "ac-ui.js").read_text(encoding="utf-8")
    assert f"const FILL_ATTR = /{fragments.FILL_ATTR.pattern}/;" in script
