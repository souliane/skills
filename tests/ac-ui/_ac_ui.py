"""Paths of the ac-ui skill, its CLI and its package, for every ac-ui test.

The CLI is loaded by file path under its own module name: two other skills in
this repo also ship a `scripts/cli.py`, so importing `cli` by name would pick
up whichever came first on `sys.path`. Its sibling modules (`uibuild`,
`uicatalogue`) are importable once the scripts folder is on `sys.path`.
"""

import asyncio
import importlib.util
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

SKILL_DIR = Path(__file__).resolve().parents[2] / "ac-ui"
SCRIPTS_DIR = SKILL_DIR / "scripts"
BUILD_DIR = SKILL_DIR / "build"
PACKAGE_DIR = SKILL_DIR / "package" / "src" / "ac_ui"
STATIC_DIR = PACKAGE_DIR / "static" / "ac_ui"
TEMPLATE_DIR = PACKAGE_DIR / "templates" / "ac_ui"
SHOTS_DIR = SKILL_DIR / "assets" / "screenshots"

# Planted links for the server's and the browser's link check, which must agree.
REFUSED_LINKS = [
    "javascript:alert(1)",
    "JaVaScRiPt:alert(1)",
    " javascript:alert(1)",
    "java\tscript:alert(1)",
    "java\x00script:alert(1)",
    "\x01javascript:alert(1)",
    "data:text/html,hello",
    "vbscript:msgbox(1)",
    "//example.invalid/page",
    "\\\\example.invalid/page",
    "\ufeffjavascript:alert(1)",
    "\u00a0javascript:alert(1)",
    "java\u200bscript:alert(1)",
]
ALLOWED_LINKS = [
    "",
    "/orders",
    "orders/7",
    "./orders",
    "../orders",
    "#totals",
    "?page=2",
    "mailto:someone@example.com",
    "https://example.com/a",
    "HTTP://example.com/a",
]

if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))


def load_cli() -> ModuleType:
    existing = sys.modules.get("ac_ui_cli")
    if existing is not None:
        return existing
    spec = importlib.util.spec_from_file_location("ac_ui_cli", SCRIPTS_DIR / "cli.py")
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["ac_ui_cli"] = module
    spec.loader.exec_module(module)
    return module


def asgi_get(app: Any, path: str) -> tuple[int, dict[bytes, bytes], bytes]:
    sent: list[dict] = []
    requests = [{"type": "http.request", "body": b"", "more_body": False}]
    finished = asyncio.Event()

    async def receive() -> dict:
        if requests:
            return requests.pop()
        await finished.wait()
        return {"type": "http.disconnect"}

    async def send(message: dict) -> None:
        sent.append(message)
        if message["type"] == "http.response.body" and not message.get("more_body"):
            finished.set()
        await asyncio.sleep(0)

    scope = {
        "type": "http",
        "method": "GET",
        "path": path,
        "raw_path": path.encode(),
        "query_string": b"",
        "headers": [],
        "root_path": "",
    }
    asyncio.run(app(scope, receive, send))
    start = next(m for m in sent if m["type"] == "http.response.start")
    body = b"".join(m.get("body", b"") for m in sent if m["type"] == "http.response.body")
    return start["status"], dict(start["headers"]), body
