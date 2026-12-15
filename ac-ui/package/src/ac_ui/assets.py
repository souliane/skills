"""Where the ac-ui files live and how a page links them: the one home of asset paths and URLs.

Django with staticfiles links them through ``{% static %}``. Anything else
serves them from the package under a versioned path (``ac_ui.urls`` for Django
without staticfiles, ``ac_ui.starlette.mount`` for Starlette and FastAPI), so a
browser may cache them for a year.
"""

import base64
import hashlib
import json
import mimetypes
from functools import cache
from pathlib import Path
from typing import Any

from django.utils.html import format_html, format_html_join
from django.utils.safestring import SafeString

from ac_ui import __version__
from ac_ui.registry import ComponentError

STATIC_ROOT = Path(__file__).resolve().parent / "static"
CSS = "ac_ui/ac-ui.css"
ADMIN_CSS = "ac_ui/ac-ui-admin.css"
JS = "ac_ui/ac-ui.js"
THEME_JS = "ac_ui/ac-ui-theme.js"
CHARTS_JS = "ac_ui/ac-ui-charts.js"
TEMPLATES_FILE = "ac-ui-templates.html"  # written by `cli.py vendor` (ac_ui.fragments), not shipped
HTMX_JS = "ac_ui/vendor/htmx-2.0.11.min.js"
IDIOMORPH_JS = "ac_ui/vendor/idiomorph-ext-0.8.0.min.js"
URL_PREFIX = f"/ac-ui/{__version__}/"
CACHE_CONTROL = "public, max-age=31536000, immutable"

# Applies a remembered theme before first paint. Django admin's own key and values.
NOFLASH_SCRIPT = (
    'try{var t=localStorage.getItem("theme");'
    'if(t==="light"||t==="dark")document.documentElement.dataset.theme=t}catch(e){}'
)
# htmx 2's own default answer handling, with 400 and 422 swapped in front of its error rule.
HTMX_DEFAULT_RESPONSES = [
    {"code": "204", "swap": False},
    {"code": "[23]..", "swap": True},
    {"code": "[45]..", "swap": False, "error": True},
]
SWAPPED_ERRORS = [{"code": "400", "swap": True, "error": False}, {"code": "422", "swap": True, "error": False}]


def htmx_config(*, swap_errors: bool = False) -> str:
    """The htmx config meta: the one home of htmx settings, ``allowEval`` always off.

    ``swap_errors`` swaps a 400 or 422 answer's body (a form shown again with its errors) while
    every other 4xx and 5xx stays an error; without it, htmx's own handling stays.
    """
    config: dict[str, Any] = {"includeIndicatorStyles": False, "allowEval": False}
    if swap_errors:
        config["responseHandling"] = [*HTMX_DEFAULT_RESPONSES[:2], *SWAPPED_ERRORS, HTMX_DEFAULT_RESPONSES[2]]
    return f"<meta name=\"htmx-config\" content='{json.dumps(config, separators=(',', ':'))}'>"


# The named colour themes, defined in build/tokens.css (a test keeps the two equal). "ink" is the default.
THEMES = ("ink", "navy", "forest", "sand")


def theme_meta(theme: str) -> SafeString:
    """The line that picks a named theme (``<meta name="ui-theme">``, read by the stylesheet); refuses others."""
    if theme not in THEMES:
        msg = f"ac-ui has no theme {theme!r}; the themes are {', '.join(THEMES)}"
        raise ComponentError(msg)
    return format_html('<meta name="ui-theme" content="{}">', theme)


NOFLASH_CSP = "'sha256-" + base64.b64encode(hashlib.sha256(NOFLASH_SCRIPT.encode()).digest()).decode() + "'"


@cache
def fingerprint(path: str) -> str:
    """The first 8 hex digits of the file's SHA-256: a URL that changes whenever the bytes do."""
    found = file_for(path)
    return hashlib.sha256(found.read_bytes()).hexdigest()[:8] if found else ""


def file_for(path: str) -> Path | None:
    """The packaged file served at ``path`` (relative to the static root), or None outside it."""
    try:
        candidate = (STATIC_ROOT / path).resolve()
        found = candidate.is_relative_to(STATIC_ROOT) and candidate.is_file()
    except (OSError, ValueError):  # a NUL byte or another name the file system refuses
        return None
    return candidate if found else None


def content_type(path: Path) -> str:
    kind = {".css": "text/css", ".js": "text/javascript", ".txt": "text/plain"}.get(path.suffix)
    kind = kind or mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    return f"{kind}; charset=utf-8" if kind.startswith("text/") else kind


def _staticfiles_installed() -> bool:
    from django.apps import apps  # ruff: ignore[import-outside-top-level] - Django may not be set up in a FastAPI app

    return apps.ready and apps.is_installed("django.contrib.staticfiles")


def asset_url(path: str, base: str | None = None) -> str:
    if base is not None:
        return base.rstrip("/") + "/" + path
    if _staticfiles_installed():
        from django.templatetags.static import static  # ruff: ignore[import-outside-top-level]

        return static(path)
    # Served for a year as immutable: the fingerprint makes a changed file a new URL.
    return f"{URL_PREFIX}{path}?v={fingerprint(path)}"


def head(
    base: str | None = None,
    *,
    charts: bool = False,
    htmx: bool = False,
    noflash: bool | str = True,
    swap_errors: bool = False,
    theme: str = "",
) -> SafeString:
    """The <head> lines: stylesheet, no-flash theme line, htmx + idiomorph when asked, ac-ui.js, charts.

    ``noflash=True`` inlines the theme line (allow it with ``NOFLASH_CSP``); ``noflash="file"``
    loads the same line from a small blocking script, for a policy that allows no inline script.
    With ``htmx``, htmx is told not to add its indicator styles (an inline style), and
    ``swap_errors`` has it swap 400 and 422 answers (see ``htmx_config``). ``theme`` picks one of
    ``THEMES`` (an unknown name is refused); without it the page keeps the default, ``ink``.
    """
    deferred = [HTMX_JS, IDIOMORPH_JS] if htmx else []
    modules = [JS, *([CHARTS_JS] if charts else [])]
    if noflash == "file":
        theme_line = format_html('<script src="{}"></script>', asset_url(THEME_JS, base))
    elif noflash:
        theme_line = format_html("<script>{}</script>", SafeString(NOFLASH_SCRIPT))
    else:
        theme_line = ""
    return SafeString(
        (theme_meta(theme) if theme else "")
        + format_html('<link rel="stylesheet" href="{}">', asset_url(CSS, base))
        + theme_line
        + (SafeString(htmx_config(swap_errors=swap_errors)) if htmx else "")
        + format_html_join("", '<script src="{}" defer></script>', ((asset_url(p, base),) for p in deferred))
        + format_html_join("", '<script type="module" src="{}"></script>', ((asset_url(p, base),) for p in modules))
    )
