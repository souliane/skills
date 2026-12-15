"""Serve the packaged ac-ui files from a Starlette or FastAPI app.

from ac_ui.starlette import mount
mount(app)   # files at /ac-ui/<version>/..., what make_engine pages link to
"""

from typing import Any

from starlette.applications import Starlette
from starlette.exceptions import HTTPException
from starlette.requests import Request
from starlette.responses import FileResponse
from starlette.routing import Route

from ac_ui.assets import CACHE_CONTROL, URL_PREFIX, content_type, file_for


async def asset(request: Request) -> FileResponse:  # ruff: ignore[unused-async] - Starlette endpoints are async
    found = file_for(request.path_params["path"])
    if found is None:
        raise HTTPException(status_code=404)
    return FileResponse(
        found,
        media_type=content_type(found),
        headers={"Cache-Control": CACHE_CONTROL, "X-Content-Type-Options": "nosniff"},
    )


def assets_app() -> Starlette:
    return Starlette(routes=[Route("/{path:path}", asset)])


def mount(app: Any, prefix: str = URL_PREFIX) -> None:
    """Mount the files under ``prefix`` on a Starlette or FastAPI app."""
    app.mount(prefix.rstrip("/"), assets_app(), name="ac_ui")
