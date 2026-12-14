"""Render the ac-ui catalogue: every component in its states, built with the package's own tags.

The pages are Django templates in ``catalogue/`` rendered by ``ac_ui.engine``
(the same path a FastAPI app uses), with made-up "Acme" data. The output folder
gets ``index.html``, the HTMX survival page and a copy of the package's static
files, so it opens from any static file server.
"""

import shutil
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from django.template import Engine

SKILL_DIR = Path(__file__).resolve().parents[1]
PACKAGE_SRC = SKILL_DIR / "package" / "src"
CATALOGUE_DIR = SKILL_DIR / "catalogue"
STATIC_BASE = "static"
PAGES = {
    "index.html": "catalogue.html",
    "survival.html": "survival.html",
    "diagrams.html": "diagrams.html",
    "ticket-detail.html": "ticket_detail.html",  # the fragment the diagrams page loads into its panel
}
# Mermaid sources for the diagrams page, kept beside its templates.
ORDER_FLOW = (CATALOGUE_DIR / "order_flow.mmd").read_text(encoding="utf-8").strip()
LIFECYCLE = (CATALOGUE_DIR / "lifecycle.mmd").read_text(encoding="utf-8").strip()
DIAGRAM_DRAWN = "#on-the-page .ac-diagram-drawing[data-ui-drawn] svg"
# The README gallery: CI renders these from the catalogue and publishes them on
# the `screenshots` branch, outside the main tree. One home for names and links.
SCREENSHOT_URL = "https://raw.githubusercontent.com/souliane/skills/screenshots/ac-ui/assets/screenshots/{name}.png"


@dataclass(frozen=True, slots=True)
class Screenshot:
    name: str
    device: str  # phone (375x812) or laptop (1440x900)
    scheme: str  # light or dark
    section: str = ""  # selector scrolled to the top; empty for the page top
    steps: int = 0  # deck items to move past first
    page: str = "index.html"  # the catalogue page: index.html (the default theme) or theme-<name>.html
    ready: str = "[data-ui-deck][data-ui-ready]"  # what shows the page is ready to be shot


SCREENSHOTS = (
    Screenshot("overview-laptop-light", "laptop", "light"),
    Screenshot("overview-laptop-dark", "laptop", "dark"),
    Screenshot("overview-phone-light", "phone", "light"),
    Screenshot("overview-phone-dark", "phone", "dark"),
    Screenshot("actions-laptop-light", "laptop", "light", "#actions"),
    Screenshot("data-laptop-light", "laptop", "light", "#data"),
    Screenshot("data-phone-light", "phone", "light", "#orders"),
    Screenshot("objects-laptop-light", "laptop", "light", "#objects"),
    Screenshot("charts-laptop-light", "laptop", "light", "#charts"),
    Screenshot("charts-laptop-dark", "laptop", "dark", "#charts"),
    Screenshot("progress-laptop-light", "laptop", "light", "#progress"),
    Screenshot("progress-phone-dark", "phone", "dark", "#progress"),
    Screenshot("forms-laptop-dark", "laptop", "dark", "#forms"),
    Screenshot("sign-in-phone-light", "phone", "light", "#sign-in"),
    Screenshot("deck-laptop-light", "laptop", "light", "#deck", steps=4),
    Screenshot("deck-phone-dark", "phone", "dark", "#deck", steps=4),
    *(
        Screenshot(f"theme-{theme}-{device}-{scheme}", device, scheme, page=f"theme-{theme}.html")
        for theme in ("navy", "forest", "sand")
        for device in ("laptop", "phone")
        for scheme in ("light", "dark")
    ),
    Screenshot("tabs-laptop-light", "laptop", "light", "#tabs"),
    Screenshot("tabs-phone-light", "phone", "light", "#tabs"),
    Screenshot("diagrams-laptop-light", "laptop", "light", page="diagrams.html", ready=DIAGRAM_DRAWN),
    Screenshot("diagrams-phone-dark", "phone", "dark", page="diagrams.html", ready=DIAGRAM_DRAWN),
)
FRAGMENT = "survival_fragment.html"
SAMPLE_DOC = "sample-slip.svg"


def import_package() -> None:
    """Put the package source on the path, for scripts run without installing it."""
    if str(PACKAGE_SRC) not in sys.path:
        sys.path.insert(0, str(PACKAGE_SRC))


ORDERS = [
    ("1042", "Acme Ltd", "Waiting", "warn", "1,240.50", "2 Mar"),
    ("1043", "Blue Harbour Co", "Paid", "ok", "86.00", "2 Mar"),
    ("1044", "Orbit Supplies", "Failed", "danger", "312.75", "3 Mar"),
    ("1045", "Maple and Stone", "Draft", "neutral", "18.20", "4 Mar"),
    ("1046", "Acme Ltd", "Paid", "ok", "2,045.00", "5 Mar"),
]

MATCHED_PAYMENT = 3  # the payment that is already matched and brings no answers
DECK_ITEMS = [
    {
        "key": f"r{n}",
        "title": title,
        "subtitle": day,
        "tags": tags,
        "amount": amount,
        "badge_list": [badge],
        "doc": SAMPLE_DOC if n % 2 else "",
        # The third payment is already matched: it brings no answers of its own.
        "actions": [] if n == MATCHED_PAYMENT else None,
        "pages_url": f"pages-fragment?key=r{n}",
        "facts": [("Paid on", day), ("Reference", f"ACME-PAY-{1000 + n}"), ("Matched to", f"Order {1040 + n}")],
    }
    for n, (title, day, tags, amount, badge) in enumerate(
        [
            ("Acme Ltd", "2 Mar 2026", "open", "12.40", ("Suggested match", "info")),
            ("Blue Harbour Co", "2 Mar 2026", "open", "86.00", ("Suggested match", "info")),
            ("Orbit Supplies", "3 Mar 2026", "open missing", "312.75", ("Document missing", "warn")),
            ("Maple and Stone", "4 Mar 2026", "open", "18.20", ("Suggested match", "info")),
            ("Northfield Studio", "4 Mar 2026", "open", "940.00", ("New supplier", "neutral")),
            ("Acme Ltd", "5 Mar 2026", "open missing", "2,045.00", ("Document missing", "warn")),
            ("Harbour Lights", "6 Mar 2026", "open", "55.10", ("Suggested match", "info")),
            ("Orbit Supplies", "7 Mar 2026", "open", "120.00", ("Suggested match", "info")),
        ],
        start=1,
    )
]

LINE_ROWS = [
    ("Jan", "4,200", "1,900"),
    ("Feb", "4,600", "2,300"),
    ("Mar", "5,100", "2,250"),
    ("Apr", "4,900", "2,800"),
    ("May", "5,600", "3,200"),
    ("Jun", "6,100", "3,500"),
]
RANGE_ROWS = [
    ("2026", "100", "100", "100", "100", "100", "100"),
    ("2027", "96", "100", "104", "108", "113", ""),
    ("2028", "94", "101", "108", "116", "126", ""),
    ("2029", "93", "102", "112", "124", "140", ""),
    ("2030", "92", "104", "117", "133", "155", ""),
]
BAR_ROWS = [("Web shop", "48"), ("Phone", "27"), ("Market stall", "15"), ("Wholesale", "10")]


LOOPS = [
    ("nightly-export", "Nightly export", "Every day, 02:00", "exports/nightly", True, "2026-03-02T02:00Z"),
    ("stock-sync", "Stock sync", "Every 15 minutes", "sync/stock", True, "2026-03-02T09:15Z"),
    ("old-invoices", "Old invoices", "Every Sunday", "archive/invoices", False, "2026-03-01T03:00Z"),
]


def _copy_mermaid(static: Path) -> None:
    """Put the pinned mermaid beside the static files, for the diagrams page; skipped when it cannot be fetched."""
    import uibuild

    try:
        path = uibuild.fetch(uibuild.mermaid_tool(uibuild.load_pins()), uibuild.cache_dir())
    except (OSError, uibuild.BuildError):
        return  # offline: the diagrams page shows each diagram's title and its text
    shutil.copyfile(path, static / "mermaid.min.js")


def theme_page(theme: str) -> str:
    """The catalogue page that shows a theme: index.html for the default, theme-<name>.html for the others."""
    return "index.html" if theme == "ink" else f"theme-{theme}.html"


def context(base: str = STATIC_BASE, *, read: int = 1, theme: str = "") -> dict[str, Any]:
    from ac_ui.assets import THEMES

    return {
        "base": base,
        "theme": theme,
        "theme_links": [(name, theme_page(name), name == (theme or "ink")) for name in THEMES],
        "order_flow": ORDER_FLOW,
        "lifecycle": LIFECYCLE,
        "nav": [
            ("Overview", "#overview"),
            ("Actions", "#actions"),
            ("Data", "#data"),
            ("Forms", "#forms"),
            ("Deck", "#deck"),
        ],
        "orders": ORDERS,
        "deck_items": DECK_ITEMS,
        "line_rows": LINE_ROWS,
        "range_rows": RANGE_ROWS,
        "bar_rows": BAR_ROWS,
        "messages": [("Order 1043 marked as paid", "success")],
        "view_options": [("list", "List"), ("cards", "Cards"), ("board", "Board")],
        "deck_filters": [("all", "All"), ("missing", "Document missing")],
        "deck_actions": [("skip", "Skip", "ghost", "s"), ("done", "Confirm match", "primary", "c")],
        "order_badges": [("Waiting", "warn"), ("Express", "neutral")],
        "order_facts": [("Customer", "Acme Ltd"), ("Total", "1,240.50 EUR"), ("Due", "12 Mar 2026")],
        "invoice_lines": [
            ("Goods", "1,034.25 EUR"),
            ("Shipping", "12.00 EUR"),
            ("Discount", None),
            ("Total", "1,046.25 EUR"),
        ],
        "kv": [("Customer", "Acme Ltd"), ("Contact", "Sam Lee"), ("Terms", "30 days"), ("Account", "ACME-0042")],
        "status_options": [("", "Any status"), ("waiting", "Waiting"), ("paid", "Paid"), ("failed", "Failed")],
        "sign_in_links": [("Use a recovery code", "#forms"), ("Get help signing in", "#forms")],
        "chip_selected": ["Gift"],
        "timeline_events": [
            ("2 Mar, 09:12", "Order placed on the web shop"),
            ("2 Mar, 09:40", "Payment received"),
            ("3 Mar, 11:05", "Packed by the warehouse"),
        ],
        "health_rows": [
            {"state": "ok", "word": "Running", "name": "Web shop", "detail": "Orders come in as usual.", "when": "now"},
            {
                "state": "waiting",
                "word": "Waiting",
                "name": "Courier pick-up",
                "detail": "The courier comes between 14:00 and 16:00.",
                "when": "14:00",
            },
            {
                "state": "fix",
                "word": "Needs fixing",
                "name": "Nightly export",
                "detail": "Storage is full. Remove old exports or raise the limit.",
                "when": "02:00",
            },
        ],
        "log_lines": [
            ("02:00:01", "Export started", "info"),
            ("02:00:04", "Reading 1,240 orders", "info"),
            ("02:03:12", "Storage at 98%, the export may not fit", "warn"),
            ("02:03:15", "Writing orders-2026-03.csv failed: no space left", "error"),
        ],
        "sample_doc": SAMPLE_DOC,
        "sample_pages": [SAMPLE_DOC, SAMPLE_DOC],
        "brand_mark": SAMPLE_MARK,
        "long_word": "Reconciliation-pending-supplier-confirmation-and-a-second-review",
        "long_title": "Order " + "ACME-2026-03-" + "X" * 60,
        "long_label": "Handling instructions for the warehouse team when the parcel is larger than a standard box",
        "long_facts": [("Reference", "acme/orders/2026/03/" + "0123456789abcdef" * 4)],
        "totals": [("Subtotal", "1,128.00 EUR"), ("Delivery", "12.50 EUR"), ("Total", "1,140.50 EUR")],
        "answer_options": [
            ("all", "All (7)"),
            ("open", "Undecided (4)"),
            ("filed", "To file (1)"),
            ("dropped", "Dropped (1)"),
            ("sent", "Sent on (1)"),
        ],
        "group_facts": ["3 items", "451.79 EUR", "2 suppliers"],
        "travel_facts": ["2 items", "118.00 EUR"],
        "group_rows": [
            ("Paper, 5 boxes", "ACME-PO-7781", "84.50"),
            ("Printer toner", "ACME-PO-7790", "312.29"),
            ("Desk lamps", "ACME-PO-7802", "55.00"),
        ],
        "file_all": _render_button("File all 3", "primary"),
        "loop_rows": _loop_rows(),
        "approval_hidden": {"request": 7},
        "packing_note": "Packed on 3 March.\nThe courier comes on Friday between 14:00 and 16:00.",
        "detail_places": [
            ("Delivery", "detail-fragment?place=delivery"),
            ("Invoices", "detail-fragment?place=invoices"),
        ],
        "band_rows": [
            ("W1", "80", "100", "120"),
            ("W2", "78", "104", "131"),
            ("W3", "75", "107", "142"),
            ("W4", "73", "110", "150"),
        ],
        "stack_rows": [
            ("Web shop", "38"),
            ("Phone", "21"),
            ("Market stall", "12"),
            ("Wholesale", "10"),
            ("App", "8"),
            ("Email", "5"),
            ("Fairs", "4"),
            ("Other shops", "2"),
        ],
        "qr_svg": _sample_qr(),
        "recovery_codes": ["4F7K-2Q9D", "8M3T-6W1X", "J2R8-5N4C", "T9V6-3H7B", "Q5L2-8P1Z", "X3D7-1K6M"],
        "settings_pages": [
            ("Delivery", "#objects", "Days and couriers"),
            ("Invoices", "#objects", "Numbers and terms"),
            ("Team", "#objects", "Who can approve"),
        ],
        "chat": [
            {"who": "Sam Lee", "when": "09:12", "text": "Can order 1042 come on Friday instead?"},
            {
                "who": "Acme support",
                "when": "09:20",
                "text": "Yes, Friday works.\nThe courier comes between 14:00 and 16:00.",
            },
            {"who": "Sam Lee", "when": "09:21", "text": "Thank you."},
        ],
        "read": read,
    }


SAMPLE_DOC_SVG = """\
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 400" font-family="sans-serif">
<rect width="300" height="400" fill="#fbfbf8"/>
<rect x="20" y="20" width="260" height="360" fill="none" stroke="#d8d8d4"/>
<text x="40" y="64" font-size="20" font-weight="700" fill="#1a1a19">Acme Ltd</text>
<text x="40" y="90" font-size="12" fill="#5b5b57">Delivery slip, sample</text>
<g fill="#d8d8d4"><rect x="40" y="120" width="220" height="8"/>
<rect x="40" y="140" width="180" height="8"/><rect x="40" y="160" width="200" height="8"/>
<rect x="40" y="200" width="220" height="8"/><rect x="40" y="220" width="150" height="8"/></g>
<text x="40" y="330" font-size="16" font-weight="700" fill="#1a1a19">Total 12.40 EUR</text></svg>
"""


# A made-up QR-like pattern for the catalogue (21 x 21 modules); it encodes nothing.
SAMPLE_QR = (
    "#######.#.#...#######",
    "#.....#..#.#..#.....#",
    "#.###.#...##..#.###.#",
    "#.###.#.......#.###.#",
    "#.###.#.##....#.###.#",
    "#.....#.#.#...#.....#",
    "#######..#.#..#######",
    "..........##.........",
    ".....................",
    "...##...##...##...##.",
    "#..#.#..#.#..#.#..#.#",
    ".#..#.#..#.#..#.#..#.",
    "##...##...##...##...#",
    ".....................",
    "#######.##...##...##.",
    "#.....#.#.#..#.#..#.#",
    "#.###.#..#.#..#.#..#.",
    "#.###.#...##...##...#",
    "#.###.#..............",
    "#.....#.##...##...##.",
    "#######.#.#..#.#..#.#",
)


def _sample_qr() -> str:
    from django.utils.safestring import mark_safe

    cells = "".join(
        f'<rect x="{x}" y="{y}" width="1" height="1"/>'
        for y, row in enumerate(SAMPLE_QR)
        for x, module in enumerate(row)
        if module == "#"
    )
    return mark_safe(  # ruff: ignore[suspicious-mark-safe-usage] - fixed markup built here
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="-1 -1 23 23">'
        '<rect x="-1" y="-1" width="23" height="23" fill="#fff"/>'
        f'<g fill="#000">{cells}</g></svg>'
    )


SAMPLE_MARK = "sample-mark.svg"
SAMPLE_MARK_SVG = """\
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect width="24" height="24" rx="5" fill="#1a1a19"/>
<path d="M6 17 12 6l6 11z" fill="#ffe600"/></svg>
"""


def _loop_rows() -> list[dict[str, Any]]:
    """Rows for the bulk table: a key per row, parts in a cell (a posting toggle and a badge, a link)."""
    from ac_ui import render

    rows = []
    for key, name, period, path, running, last in LOOPS:
        toggle = render(
            "button", "Pause" if running else "Resume", size="sm", kind="ghost",
            post=f"/loops/{key}/toggle", hidden_state="off" if running else "on", hx_target=f"#row-{key}",
        )  # fmt: skip
        state = render("badge", "Running" if running else "Paused", tone="ok" if running else "neutral")
        log = render("link", path, f"/loops/{key}/log", code=True)
        when = render("phrase", period, muted=True)
        last_run = render("phrase", last.replace("T", " ").replace("Z", " UTC"), datetime=last)
        rows.append({"key": key, "cells": [name, key, when, last_run, log, [toggle, state]]})
    return rows


def _render_button(label: str, kind: str) -> str:
    from ac_ui import render

    return render("button", label, kind=kind, size="sm")


def engine() -> Engine:
    import_package()
    from ac_ui.engine import make_engine

    return make_engine(dirs=[CATALOGUE_DIR])


def render_fragment(read: int, base: str = STATIC_BASE) -> str:
    from ac_ui.engine import render_page

    return render_page(engine(), FRAGMENT, context(base, read=read))


def render_catalogue(out: Path, base: str = STATIC_BASE) -> list[Path]:
    """Write the catalogue pages and a copy of the static files into ``out``."""
    pages = engine()
    from ac_ui.assets import STATIC_ROOT, TEMPLATES_FILE
    from ac_ui.engine import render_page

    out.mkdir(parents=True, exist_ok=True)
    shutil.copytree(STATIC_ROOT, out / base, dirs_exist_ok=True)
    (out / SAMPLE_DOC).write_text(SAMPLE_DOC_SVG, encoding="utf-8")
    (out / SAMPLE_MARK).write_text(SAMPLE_MARK_SVG, encoding="utf-8")
    from ac_ui import fragments

    (out / base / "ac_ui" / TEMPLATES_FILE).write_text(fragments.templates(), encoding="utf-8")
    _copy_mermaid(out / base)
    from ac_ui.assets import THEMES

    written = []
    for target, template in PAGES.items():
        path = out / target
        path.write_text(render_page(pages, template, context(base)), encoding="utf-8")
        written.append(path)
    for theme in THEMES[1:]:  # the default is index.html
        path = out / theme_page(theme)
        path.write_text(render_page(pages, PAGES["index.html"], context(base, theme=theme)), encoding="utf-8")
        written.append(path)
    return written
