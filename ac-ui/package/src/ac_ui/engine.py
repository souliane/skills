"""A standalone Django template engine, for FastAPI or any app without Django settings.

    from ac_ui.engine import make_engine
    pages = make_engine(dirs=["templates"])
    html = pages.get_template("orders.html").render(Context({"orders": orders}))

The engine knows the ac-ui tags as builtins (no ``{% load %}`` needed),
encodes values as text by default, and also finds the ac-ui component templates. When Django
settings are not configured yet, minimal ones are set the first time an engine
is made (time zones on, no translations), so date filters work; a Django
project's own settings are never touched.
"""

import os
from collections.abc import Iterable
from functools import cache
from os import PathLike
from pathlib import Path

from django.conf import settings
from django.template import Context, Engine

TEMPLATE_DIR = Path(__file__).resolve().parent / "templates"
TAGS = "ac_ui.templatetags.ac_ui"


def ensure_settings() -> None:
    """Configure minimal Django settings once, only when nobody has configured any."""
    if not settings.configured and not os.environ.get("DJANGO_SETTINGS_MODULE"):
        settings.configure(USE_TZ=True, USE_I18N=False, TEMPLATES=[], INSTALLED_APPS=[])


def make_engine(
    dirs: Iterable[str | PathLike[str]] = (),
    *,
    debug: bool = False,
    libraries: dict[str, str] | None = None,
    builtins: Iterable[str] = (),
) -> Engine:
    """An engine for the caller's template folders, with the ac-ui tags built in."""
    ensure_settings()
    return Engine(
        dirs=[*map(str, dirs), str(TEMPLATE_DIR)],
        debug=debug,
        libraries=libraries or {},
        builtins=[TAGS, *builtins],
        autoescape=True,
    )


@cache
def component_engine() -> Engine:
    """The engine that renders the component templates, the same for tags, render() and pages."""
    return make_engine()


def render_page(engine: Engine, name: str, context: dict | None = None) -> str:
    return engine.get_template(name).render(Context(context or {}, autoescape=True))
