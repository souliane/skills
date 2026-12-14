"""ac-ui: shared UI components for Django and FastAPI pages.

    import ac_ui
    ac_ui.render("badge", "Paid", tone="ok")

Django: add "ac_ui" to INSTALLED_APPS and ``{% load ac_ui %}``. Other
frameworks: ``ac_ui.engine.make_engine(dirs=[...])``.
"""

import tomllib
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Any


def _version() -> str:
    """The version in pyproject.toml, its one home: from the installed metadata, else the source tree."""
    try:
        return version("ac-ui")
    except PackageNotFoundError:  # run from the source folder (the skill's scripts), not installed
        pyproject = Path(__file__).resolve().parents[2] / "pyproject.toml"
        return tomllib.loads(pyproject.read_text(encoding="utf-8"))["project"]["version"]


__version__ = _version()


def render(name: str, /, *args: Any, **kwargs: Any) -> str:
    """Render one component to safe HTML (see ``ac_ui.rendering.render``)."""
    from ac_ui.engine import ensure_settings  # ruff: ignore[import-outside-top-level] - keeps `import ac_ui` free of Django setup
    from ac_ui.rendering import render as _render  # ruff: ignore[import-outside-top-level]

    ensure_settings()
    return _render(name, *args, **kwargs)


__all__ = ["__version__", "render"]
