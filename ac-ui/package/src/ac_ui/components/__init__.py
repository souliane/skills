"""ac-ui's components, one module per concern; importing this package registers every one of them.

Each component is a function plus its markup (a template in ``templates/ac_ui/``, or a Python
writer for the few rendered in bulk), registered in ``ac_ui.registry``. ``_markup`` holds what the
modules share.
"""

from ac_ui.components import actions, charts, data, deck, feedback, forms, layout, objects, tables
from ac_ui.components._markup import CHART_MAX_SERIES, MINUS, format_number
from ac_ui.components.feedback import GLYPHS, tone_of
from ac_ui.registry import component

__all__ = [
    "CHART_MAX_SERIES",
    "GLYPHS",
    "MINUS",
    "actions",
    "charts",
    "component",
    "data",
    "deck",
    "feedback",
    "format_number",
    "forms",
    "layout",
    "objects",
    "tables",
    "tone_of",
]
