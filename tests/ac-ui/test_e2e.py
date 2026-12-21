"""Drive the generated ac-ui catalogue in headless Chromium and check what a person would.

The catalogue is rendered from the package with `cli.py catalogue`'s code into
a temporary folder and served locally, with one live endpoint for the HTMX
survival page. These tests need Playwright and its Chromium, which the repo's
default environment does not carry, so they skip there:

    uv run --with playwright==1.66.0 pytest tests/ac-ui/test_e2e.py --no-cov -m e2e

Screenshots for the README gallery are written to ac-ui/assets/screenshots/
(ignored by git) only with AC_UI_WRITE_SCREENSHOTS=1. CI sets it and publishes
them on the `screenshots` branch.
"""

import functools
import html
import itertools
import json
import os
import re
import shutil
import struct
import subprocess
import threading
import time
import zlib
from email.message import Message
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qsl, urlparse

import ac_ui
import pytest
import uibuild
import uicatalogue
from _ac_ui import ALLOWED_LINKS, REFUSED_LINKS, SHOTS_DIR
from ac_ui import assets, fragments
from ac_ui.assets import NOFLASH_CSP
from ac_ui.registry import REGISTRY
from ac_ui.testing import LayoutFinding, layout_audit
from django.utils.safestring import SafeString

sync_api = pytest.importorskip("playwright.sync_api")

pytestmark = pytest.mark.e2e

VIEWPORTS = {"phone": {"width": 375, "height": 812}, "laptop": {"width": 1440, "height": 900}}
STATIC = uicatalogue.STATIC_BASE
DECK = "[data-ui-deck='payments']"
COUNT = f"{DECK} [data-ui-deck-count]"
TOTAL = len(uicatalogue.DECK_ITEMS)
WRITE_SHOTS = os.environ.get("AC_UI_WRITE_SCREENSHOTS") == "1"
# What a project with no inline anything allows; the no-flash line comes in by its hash.
CSP = (
    "default-src 'self'; img-src 'self' blob:; style-src 'self'; "
    f"script-src 'self' {NOFLASH_CSP}; object-src 'none'; frame-ancestors 'none'; base-uri 'none'"
)


@pytest.fixture(scope="session")
def site(tmp_path_factory: pytest.TempPathFactory) -> Path:
    out = tmp_path_factory.mktemp("catalogue")
    uicatalogue.render_catalogue(out)
    return out


def _list(params: dict[str, str]) -> str:
    names = [n for n in ("Acme Ltd", "Blue Harbour Co", "Orbit Supplies") if params.get("q", "").lower() in n.lower()]
    return '<ul id="live-list">' + "".join(f"<li>{n}</li>" for n in names) + "</ul>"


def _received(_headers: Message, body: bytes) -> str:
    return f"Received {'a JPEG photo' if b'image/jpeg' in body else 'a file'}."


def _toggle(seen: list[str], headers: Message, body: bytes) -> str:
    """A posting button's endpoint: answers with the fields it got, and records whether htmx sent it."""
    fields = dict(parse_qsl(body.decode()))
    seen.append(headers.get("HX-Request", ""))
    token = "with token" if fields.get("csrfmiddlewaretoken") else "without token"
    return f'<p id="toggled">{html.escape(fields.get("state", ""))} {token}</p>'


def _save_setting(seen: list[str], headers: Message, body: bytes) -> str:
    """An inline_edit's endpoint: answers with what it got, and records whether htmx sent it."""
    fields = dict(parse_qsl(body.decode()))
    seen.append(headers.get("HX-Request", ""))
    saved = f"Saved {fields.get('amount')} for {fields.get('row')} with {headers.get('X-Token')}"
    return f'<p id="setting-saved">{html.escape(saved)}</p>'


SHELL_CASES = {
    "short": ("Acme", "Demo", "Sam Lee"),
    "long": ("Northwind Operations Portal", "staging", "sam.lee@northwind.example"),
}
PLACES = (
    "Overview", "Orders", "Customers", "Invoices", "Settings", "Reports", "Products", "Suppliers", "Shipments",
    "Returns", "Payments", "Audit log", "Help",
)  # fmt: skip


def _shell_page(case: str, places: int) -> str:
    """A page whose top bar carries the brand, note and user of ``case`` and the first ``places`` places."""
    brand, note, user = SHELL_CASES[case]
    shell = ac_ui.render(
        "app_shell",
        brand,
        content="<p>Orders leave the same day.</p>",
        nav=[(label, "#" + label.lower().replace(" ", "-")) for label in PLACES[:places]],
        brand_mark=uicatalogue.SAMPLE_MARK,
        brand_note=note,
        user=user,
        sign_out="#sign-out",
        account_actions=ac_ui.render("button", "Add a passkey", kind="ghost", size="sm"),
    )
    head = assets.head(STATIC, noflash=False)
    return f'<!doctype html><html lang="en"><head><title>Shell</title>{head}</head><body>{shell}</body></html>'


# The endpoints the htmx page loads its parts from.
ROUTES = {
    "/panel-fragment": lambda _: '<p id="panel-text">Order 1042 is packed; the courier comes on Friday.</p>',
    "/detail-fragment": lambda p: f'<p id="md-text">{p.get("place", "").title()}: numbers and terms.</p>',
    "/list-fragment": _list,
    "/lazy-fragment": lambda p: f'<p class="lazy-loaded">Loaded {p.get("key", "")}.</p>',
    "/pages-fragment": lambda p: f'<p class="pages-loaded">Pages of {p.get("key", "")}.</p>',
    "/bad-fragment": lambda _: (400, '<p id="bad">Enter a number, like 40.00.</p>'),
    "/swap-page": lambda p: _swap_page(swap_errors=p.get("on") == "1"),
    "/shell-page": lambda p: _shell_page(p.get("case", "short"), int(p.get("places", "0"))),
}


DIAGRAM_CSP = CSP.replace("style-src 'self'", "style-src 'self' 'unsafe-inline'")


def _swap_page(*, swap_errors: bool) -> str:
    """A page with htmx, with or without swap_errors, and a button that gets a 400 answer."""
    head = assets.head(STATIC, htmx=True, noflash=False, swap_errors=swap_errors)
    deck = ac_ui.render("deck", "swap", label="Swap", content="")
    return (
        f'<!doctype html><html lang="en"><head><title>Swap</title>{head}</head><body hx-ext="morph"><main>{deck}'
        '<button id="get-bad" hx-get="/bad-fragment" hx-target="#out">Check</button><div id="out">Before</div>'
        "</main></body></html>"
    )


@pytest.fixture(scope="session")
def base_url(site: Path, lazy_loads: list[str], setting_posts: list[str]):
    reads = itertools.count(1)

    class Handler(SimpleHTTPRequestHandler):
        def log_message(self, format: str, *args: object) -> None:  # ruff: ignore[builtin-argument-shadowing] - the stdlib names it so
            pass

        def end_headers(self) -> None:
            # mermaid writes a <style> into each drawing: the diagrams page allows inline styles, as
            # adopting.md tells a project to do on its diagram pages only.
            policy = DIAGRAM_CSP if self.path.startswith("/diagrams.html") else CSP
            self.send_header("Content-Security-Policy", policy)
            super().end_headers()

        def _answer(self, html: str | tuple[int, str]) -> None:
            status, html = html if isinstance(html, tuple) else (200, html)
            body = html.encode()
            self.send_response(status)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:
            path, _, query = self.path.partition("?")
            params = dict(parse_qsl(query))
            if path == "/survival-fragment":
                return self._answer(uicatalogue.render_fragment(next(reads)))
            route = ROUTES.get(path)
            if route is None:
                return super().do_GET()
            if path in {"/lazy-fragment", "/pages-fragment"}:
                lazy_loads.append(f"{path[1:5]}:{params.get('key', '')}")
            return self._answer(route(params))

        def do_POST(self) -> None:
            size = int(self.headers.get("Content-Length", "0"))
            body = self.rfile.read(size)
            route = posts.get(self.path.partition("?")[0])
            if route is None:
                self.send_error(404)
                return None
            return self._answer(route(self.headers, body))

    posts = {
        "/upload-fragment": _received,
        "/setting-fragment": functools.partial(_save_setting, setting_posts),
        "/toggle-fragment": functools.partial(_toggle, setting_posts),
    }

    server = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Handler, directory=str(site)))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_address[1]}"
    server.shutdown()
    server.server_close()


@pytest.fixture(scope="session")
def lazy_loads() -> list[str]:
    return []


@pytest.fixture(scope="session")
def setting_posts() -> list[str]:
    """The HX-Request header of every post to /setting-fragment ("true" through htmx)."""
    return []


@pytest.fixture(scope="session")
def browser():
    playwright = sync_api.sync_playwright().start()
    # A fake webcam, granted without a prompt, for the camera test.
    chromium = playwright.chromium.launch(args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"])
    yield chromium
    chromium.close()
    playwright.stop()


@pytest.fixture
def external_requests() -> list[str]:
    return []


@pytest.fixture
def policy_reports() -> list[str]:
    return []


@pytest.fixture
def open_page(browser, base_url, external_requests, policy_reports):
    """Open a page in a fresh context under a strict Content Security Policy.

    Any request to another host is blocked and recorded, and so is every report of the policy
    refusing something (an inline script or style, a data: image): both must stay empty.
    """
    contexts = []

    def _open(device: str = "laptop", scheme: str = "light", **options: object):
        """``page`` (index.html), ``touch``, ``init`` (a script run first), ``bypass_csp``, ``ready`` (a selector)."""
        page = str(options.get("page", "index.html"))
        touch = bool(options.get("touch"))
        init = str(options.get("init", ""))
        bypass_csp = bool(options.get("bypass_csp"))
        context = browser.new_context(
            viewport=VIEWPORTS[device],
            color_scheme=scheme,
            reduced_motion="reduce",
            device_scale_factor=1,
            has_touch=touch,
            is_mobile=touch,
            bypass_csp=bypass_csp,
            permissions=["camera"],
        )
        contexts.append(context)
        if init:
            context.add_init_script(init)

        def _guard(route) -> None:
            if urlparse(route.request.url).hostname == "127.0.0.1":
                route.continue_()
            else:
                external_requests.append(route.request.url)
                route.abort()

        context.route("**/*", _guard)
        tab = context.new_page()
        tab.on("console", lambda m: policy_reports.append(m.text) if "Content Security Policy" in m.text else None)
        tab.goto(f"{base_url}/{page}")
        tab.wait_for_selector(str(options.get("ready", "[data-ui-deck][data-ui-ready]")))
        return tab

    yield _open
    for context in contexts:
        context.close()
    assert external_requests == []
    assert policy_reports == []


def _wait(page, expression: str, timeout: int = 5000) -> None:
    """Poll an expression until it is true.

    Playwright's wait_for_function evaluates a string, which the strict policy these pages run
    under refuses.
    """
    for _ in range(timeout // 50):
        if page.evaluate(f"() => Boolean({expression})"):
            return
        page.wait_for_timeout(50)
    msg = f"still false after {timeout} ms: {expression}"
    raise AssertionError(msg)


def _count(page) -> str:
    return page.locator(COUNT).inner_text()


def _current_title(page) -> str:
    return page.locator(f"{DECK} [data-ui-current] .ac-deck-title").inner_text()


def _png(width: int = 60, height: int = 80) -> bytes:
    """A small light-grey PNG, made here so no file of anyone's ends up in the test."""
    row = b"\x00" + b"\xe8\xe8\xe8" * width

    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", header)
        + chunk(b"IDAT", zlib.compress(row * height))
        + chunk(b"IEND", b"")
    )


# The vendored fragments, read the way a page without Python would: fetched and parsed.
TEMPLATES_DOC = (
    f"new DOMParser().parseFromString(await (await fetch('static/ac_ui/{assets.TEMPLATES_FILE}')).text(), 'text/html')"
)


def _a_font_file() -> bytes:
    """A font installed on this machine, served late to the page; the test skips without one."""
    for folder, pattern in (
        ("/usr/share/fonts", "**/*.ttf"),
        ("/System/Library/Fonts/Supplemental", "*.ttf"),
        ("/Library/Fonts", "*.ttf"),
    ):
        found = sorted(Path(folder).glob(pattern))
        if found:
            return found[0].read_bytes()
    pytest.skip("no font file on this machine")


def _next_frame(page) -> None:
    """Wait until the page has drawn a frame, so styles that follow a scroll or a resize apply."""
    page.evaluate("new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve)))")


def _insert(page, html: str) -> None:
    """Put server-rendered markup at the top of the page's main area, in a ``#probe`` box."""
    page.evaluate(
        """(html) => {
            const box = document.createElement('div');
            box.id = 'probe';
            box.innerHTML = html;
            document.querySelector('main').prepend(box);
        }""",
        html,
    )


def _dismiss_toasts(page) -> None:
    page.evaluate("document.querySelectorAll('.ac-toasts .alert').forEach((n) => n.remove())")


class TestLayout:
    @pytest.mark.parametrize("device", ["phone", "laptop"])
    @pytest.mark.parametrize("scheme", ["light", "dark"])
    def test_the_catalogue_has_no_broken_layout(self, open_page, device: str, scheme: str) -> None:
        page = open_page(device, scheme)
        assert layout_audit(page) == []

    @pytest.mark.parametrize("device", ["phone", "laptop"])
    def test_the_survival_page_has_no_broken_layout(self, open_page, device: str) -> None:
        page = open_page(device, page="survival.html")
        assert layout_audit(page) == []

    def test_a_phone_shows_the_dock_and_a_laptop_the_top_menu(self, open_page) -> None:
        phone = open_page("phone")
        assert phone.locator(".ac-dock").is_visible()
        assert not phone.locator(".ac-nav").is_visible()
        laptop = open_page("laptop")
        assert not laptop.locator(".ac-dock").is_visible()
        assert laptop.locator(".ac-nav").is_visible()

    @pytest.mark.parametrize("scheme", ["light", "dark"])
    def test_a_theme_is_picked_by_the_head_or_by_the_attribute(self, open_page, scheme: str) -> None:
        bar = "getComputedStyle(document.querySelector('.ac-top')).backgroundColor"
        navy = open_page("laptop", scheme, page="theme-navy.html")
        assert navy.evaluate(bar) == "rgb(11, 27, 43)"
        plain = open_page("laptop", scheme)
        before = plain.evaluate(bar)
        assert before != "rgb(11, 27, 43)"
        plain.evaluate("document.documentElement.setAttribute('data-ui-theme', 'navy')")
        _wait(plain, f"{bar} === 'rgb(11, 27, 43)'")

    def test_a_table_becomes_cards_on_a_phone(self, open_page) -> None:
        page = open_page("phone")
        cell = page.locator("#orders td[data-label='Customer']").first
        assert cell.evaluate("(td) => getComputedStyle(td, '::before').content") == '"Customer"'
        assert (
            not page.locator("#orders thead").is_visible() or page.locator("#orders thead").bounding_box()["width"] <= 1
        )

    def test_a_wide_table_wraps_between_words_on_a_laptop(self, open_page) -> None:
        page = open_page("laptop")
        sentence = "Delivered to the side entrance after the second call to the office"
        head = "|".join(["Batch", "Status", *(f"Note {n}" for n in range(1, 7))])
        cells = [f"<td>{word}</td>" for word in ("settlement_batch", "Waiting")]
        cells += [f"<td>{sentence}</td>"] * 6
        badge = ac_ui.render("badge", "Overdue_reminder", tone="warn")
        body = "<tr>" + "".join(cells) + f"</tr><tr><td>{badge}</td>" + "<td>x</td>" * 7 + "</tr>"
        table = ac_ui.render("table", head, content=SafeString(body))
        _insert(page, table)
        lines = page.evaluate(
            """() => [...document.querySelectorAll('#probe td')].slice(0, 2)
                .concat([document.querySelector('#probe .badge > span:not(.ac-glyph)')]).map((cell) => {
                const range = document.createRange();
                const text = [...cell.childNodes].find((n) => n.nodeType === 3 && n.textContent.trim());
                range.selectNodeContents(text);
                return new Set([...range.getClientRects()].map((r) => Math.round(r.top))).size;
            })"""
        )
        assert lines == [1, 1, 1]

    def test_the_prose_measure_does_not_move_when_a_late_font_swaps_in(self, open_page) -> None:
        font = _a_font_file()
        page = open_page("laptop")

        def _late(route) -> None:
            time.sleep(1)  # the font arrives after the first layout, as on a slow network
            route.fulfill(status=200, content_type="font/ttf", body=font)

        page.route("**/late-font.ttf", _late)
        before, after, size, status = page.evaluate(
            """async () => {
                const p = document.querySelector('main p:not(.ac-text)');
                const cap = () => getComputedStyle(p).maxInlineSize;
                document.documentElement.style.setProperty('--ui-font', '"Late Sans", system-ui, sans-serif');
                const face = new FontFace('Late Sans', 'url(late-font.ttf)', {display: 'swap'});
                document.fonts.add(face);
                const before = cap();
                await face.load();
                await document.fonts.ready;
                return [before, cap(), parseFloat(getComputedStyle(p).fontSize), face.status];
            }"""
        )
        assert status == "loaded"
        token = re.search(r"--ui-measure: ([\d.]+)em;", (uibuild.BUILD_DIR / "tokens.css").read_text())
        assert token is not None
        assert before == after == f"{float(token.group(1)) * size:g}px"

    def test_a_long_token_still_fits_a_stacked_table_on_a_phone(self, open_page) -> None:
        page = open_page("phone")
        token = "acme-" + "0123456789abcdef" * 6
        table = ac_ui.render("table", "Reference|Status", content=SafeString(f"<tr><td>{token}</td><td>Paid</td></tr>"))
        _insert(page, table)
        assert page.evaluate(
            """() => [...document.querySelectorAll('#probe td')].every((cell) =>
                cell.scrollWidth <= cell.clientWidth && cell.getBoundingClientRect().right <= innerWidth)"""
        )

    def test_filters_fold_on_a_phone_and_open_on_a_laptop(self, open_page) -> None:
        assert open_page("phone").locator(".ac-filter-bar input[name='q']").is_hidden()
        assert open_page("laptop").locator(".ac-filter-bar input[name='q']").is_visible()


_BAR_OUTSIDE_ITS_DECK = """() => {
    const found = [];
    for (const nav of document.querySelectorAll('.ac-deck-nav')) {
        const deck = nav.closest('[data-ui-deck]');
        const box = nav.getBoundingClientRect();
        if (box.bottom < 0 || box.top > innerHeight) continue;
        const points = [[box.left + 4, box.top + 4], [box.right - 4, box.top + 4],
                        [box.left + 4, box.bottom - 4], [box.right - 4, box.bottom - 4]];
        for (const [x, y] of points) {
            for (const el of document.elementsFromPoint(x, y)) {
                if (nav.contains(el) || el.contains(deck) || deck.contains(el)) continue;
                if (el.closest('.ac-dock, .ac-top, .ac-toasts')) continue;
                found.push(`${el.tagName.toLowerCase()}.${el.className} under the bar at ${Math.round(y)}`);
            }
        }
        const title = deck.querySelector('[data-ui-current] .ac-deck-title');
        const bar = deck.querySelector('.ac-deck-bar');
        for (const part of [title, bar]) {
            if (!part) continue;
            const p = part.getBoundingClientRect();
            if (p.bottom > box.top + 1 && p.top < box.bottom - 1 && p.bottom > 0 && p.top < innerHeight) {
                found.push(`the bar covers ${part.className}`);
            }
        }
    }
    return found;
}"""


class TestReviewDeck:
    def test_the_phone_action_bar_never_covers_anything_outside_its_deck(self, open_page) -> None:
        page = open_page("phone")
        _dismiss_toasts(page)
        height = page.evaluate("document.documentElement.scrollHeight")
        found = set()
        for y in range(0, height, 120):
            page.evaluate(f"window.scrollTo(0, {y})")
            _next_frame(page)
            found |= set(page.evaluate(_BAR_OUTSIDE_ITS_DECK))
        assert sorted(found) == []

    def test_the_phone_action_bar_docks_while_the_deck_fills_the_screen(self, open_page) -> None:
        page = open_page("phone")
        page.locator(f"{DECK} [data-ui-current]").evaluate("el => el.scrollIntoView({ block: 'start' })")
        page.evaluate("window.scrollBy(0, -140)")
        _wait(page, "document.querySelector(\"[data-ui-deck='payments']\").hasAttribute('data-ui-docked')")
        page.evaluate("window.scrollTo(0, 0)")
        _wait(page, "!document.querySelector(\"[data-ui-deck='payments']\").hasAttribute('data-ui-docked')")

    def test_it_opens_on_the_first_item(self, open_page) -> None:
        page = open_page()
        assert _count(page) == f"1 of {TOTAL}"
        assert _current_title(page) == "Acme Ltd"
        assert page.locator(f"{DECK} [data-ui-deck-item]:visible").count() == 1

    def test_buttons_move_exactly_one_item(self, open_page) -> None:
        page = open_page()
        page.click(f"{DECK} [data-ui-deck-next]")
        assert _count(page) == f"2 of {TOTAL}"
        page.click(f"{DECK} [data-ui-deck-next]")
        page.click(f"{DECK} [data-ui-deck-prev]")
        assert _count(page) == f"2 of {TOTAL}"

    @pytest.mark.parametrize(("forward", "back"), [("ArrowRight", "ArrowLeft"), ("j", "k")])
    def test_keys_move_exactly_one_item(self, open_page, forward: str, back: str) -> None:
        page = open_page()
        page.keyboard.press(forward)
        assert _count(page) == f"2 of {TOTAL}"
        page.keyboard.press(back)
        assert _count(page) == f"1 of {TOTAL}"

    def test_it_never_moves_by_itself(self, open_page) -> None:
        page = open_page()
        page.click(f"{DECK} [data-ui-deck-next]")
        page.wait_for_timeout(1500)
        assert _count(page) == f"2 of {TOTAL}"

    def test_an_action_does_not_move_unless_the_app_says_so(self, open_page) -> None:
        page = open_page()
        page.evaluate("document.addEventListener('ui:deck-action', (e) => { window.lastAction = e.detail.action; })")
        page.click(f"{DECK} [data-ui-deck-action='done']")
        assert page.evaluate("window.lastAction") == "done"
        assert _count(page) == f"1 of {TOTAL}"

    def test_jump_from_the_list(self, open_page) -> None:
        page = open_page()
        page.click(f"{DECK} [data-ui-deck-jump]")
        page.click("dialog[open] [data-ui-jump-to='4']")
        assert _count(page) == f"5 of {TOTAL}"

    def test_filters_narrow_the_deck(self, open_page) -> None:
        page = open_page()
        page.click(f"{DECK} [data-ui-filter='missing']")
        assert _count(page) == "1 of 2"
        assert page.locator(f"{DECK} [data-ui-filter='missing']").get_attribute("aria-pressed") == "true"

    def test_the_position_survives_a_reload(self, open_page) -> None:
        page = open_page()
        page.click(f"{DECK} [data-ui-deck-next]")
        page.click(f"{DECK} [data-ui-deck-next]")
        page.reload()
        page.wait_for_selector("[data-ui-deck][data-ui-ready]")
        assert _count(page) == f"3 of {TOTAL}"

    def test_a_swipe_on_a_phone_moves_one_item(self, open_page) -> None:
        page = open_page("phone", touch=True)
        item = page.locator(f"{DECK} [data-ui-current]")
        item.scroll_into_view_if_needed()
        box = item.bounding_box()
        y = box["y"] + box["height"] / 2
        page.evaluate(
            """([x0, x1, y]) => {
                const el = document.querySelector("[data-ui-deck='payments'] [data-ui-current]");
                const touch = (x) => new Touch({ identifier: 1, target: el, clientX: x, clientY: y });
                el.dispatchEvent(new TouchEvent("touchstart", { touches: [touch(x0)], bubbles: true }));
                el.dispatchEvent(new TouchEvent("touchend", { changedTouches: [touch(x1)], bubbles: true }));
            }""",
            [300, 80, y],
        )
        assert _count(page) == f"2 of {TOTAL}"


class TestBehaviour:
    def test_confirm_asks_every_time_and_cancel_does_nothing(self, open_page) -> None:
        page = open_page()
        refund = ".ac-post:has([data-ui-confirm^='Approve the refund'])"
        page.evaluate(
            "document.addEventListener('click', (e) => {"
            f' if (e.target.closest("{refund} button")) window.sent = (window.sent || 0) + 1; }})'
        )
        page.evaluate(
            f'document.querySelector("{refund}")'
            ".addEventListener('submit', (e) => { e.preventDefault(); window.submitted = true; })"
        )
        page.click(f"{refund} button")
        dialog = page.locator("dialog[open][role='alertdialog']")
        assert dialog.locator("h2").inner_text() == "Approve the refund of 86.00 EUR?"
        dialog.locator("button[value='cancel']").click()
        assert page.evaluate("window.submitted") is None
        page.click(f"{refund} button")
        page.locator("dialog[open] button[value='ok']").click()
        _wait(page, "window.submitted === true")

    def test_a_danger_confirm_uses_the_danger_button(self, open_page) -> None:
        page = open_page()
        page.click("button.btn-error[data-ui-confirm]")
        assert page.locator("dialog[open] button[value='ok']").get_attribute("class") == "btn btn-error"

    def test_the_theme_cycles_like_django_admin_and_is_remembered(self, open_page) -> None:
        page = open_page("laptop", "light")
        toggle = page.locator("[data-ui-theme-toggle]")
        seen = []
        for _ in range(3):
            toggle.click()
            seen.append(page.evaluate("[localStorage.getItem('theme'), document.documentElement.dataset.theme]"))
        assert seen == [["dark", "dark"], ["light", "light"], ["auto", "auto"]]
        toggle.click()
        page.reload()
        assert page.evaluate("document.documentElement.dataset.theme") == "dark"
        assert page.evaluate("getComputedStyle(document.body).backgroundColor") == "rgb(26, 26, 25)"
        assert " ".join(toggle.inner_text().split()) == "Theme: Dark"

    def test_a_remembered_theme_applies_without_the_inline_line(self, open_page) -> None:
        page = open_page("laptop", "light", page="survival.html", init="localStorage.setItem('theme', 'dark')")
        assert page.locator("head script:not([src])").count() == 0
        assert page.evaluate("document.documentElement.dataset.theme") == "dark"
        _wait(page, "getComputedStyle(document.body).backgroundColor === 'rgb(26, 26, 25)'", timeout=2000)

    def test_a_django_message_becomes_a_toast(self, open_page) -> None:
        page = open_page()
        toast = page.locator(".ac-toasts .alert-success")
        assert toast.inner_text().startswith("Order 1043 marked as paid")
        toast.locator("[data-ui-dismiss]").click()
        assert page.locator(".ac-toasts .alert").count() == 0

    def test_server_errors_show_on_their_fields(self, open_page) -> None:
        page = open_page()
        page.evaluate(
            "acUi.showErrors(document.getElementById('demo-form'),"
            " {amount: ['Enter a number, like 40.00.'], __all__: ['Orders close at 18:00.']})"
        )
        amount = page.locator("#f-amount")
        assert amount.get_attribute("aria-invalid") == "true"
        assert page.locator("#f-amount-error").inner_text() == "Enter a number, like 40.00."
        assert page.locator("#demo-form [role='alert']").inner_text().endswith("Orders close at 18:00.")
        assert page.evaluate("document.activeElement.id") == "f-amount"
        page.evaluate("acUi.clearErrors(document.getElementById('demo-form'))")
        assert amount.get_attribute("aria-invalid") is None

    def test_fastapi_422_errors_show_too(self, open_page) -> None:
        page = open_page()
        page.evaluate(
            "acUi.showErrors(document.getElementById('demo-form'),"
            " {detail: [{loc: ['body', 'amount'], msg: 'Input should be a number'}]})"
        )
        assert page.locator("#f-amount-error").inner_text() == "Input should be a number"

    def test_a_column_sorts_both_ways(self, open_page) -> None:
        page = open_page()
        header = page.locator("#orders th:has(button:text('Total')) button")
        header.click()
        first = page.locator("#orders tbody tr td[data-label='Total']").first
        assert first.inner_text() == "18.20EUR"
        header.click()
        assert first.inner_text() == "2,045.00EUR"

    def test_fill_writes_text_never_markup(self, open_page) -> None:
        page = open_page()
        html = page.evaluate(
            """() => {
                const t = document.createElement('template');
                t.setAttribute('data-ui-template', 'row');
                t.innerHTML = '<p><b data-ui-field="name"></b><a data-ui-href="url">open</a></p>';
                document.body.append(t);
                const out = document.createElement('div');
                out.append(acUi.fill('row', {name: '<img src=x>', url: 'javascript:alert(1)'}));
                return out.innerHTML;
            }"""
        )
        assert html == '<p><b data-ui-field="name">&lt;img src=x&gt;</b><a data-ui-href="url">open</a></p>'

    def test_every_fragment_filled_with_its_example_is_the_components_markup(self, open_page) -> None:
        page = open_page()
        cases = [(REGISTRY[n].tag_name, fragments.example_data(n), fragments.expected(n)) for n in REGISTRY]
        differ = page.evaluate(
            """async (cases) => {
                const doc = await _templates();
                const markers = ['data-ui-field', 'data-ui-attr', 'data-ui-href', 'data-ui-slot'];
                return cases.filter(([name, data, expected]) => {
                    const filled = acUi.fill(doc.querySelector(`template[data-ui-template="${name}"]`), data);
                    for (const node of filled.querySelectorAll(markers.map((m) => `[${m}]`).join(',')))
                        for (const marker of markers) node.removeAttribute(marker);
                    const want = document.createElement('template');
                    want.innerHTML = expected;
                    return !filled.isEqualNode(want.content);
                }).map(([name]) => name);
            }""".replace("await _templates()", TEMPLATES_DOC),
            cases,
        )
        assert differ == []

    def test_a_card_built_in_the_browser_keeps_its_name(self, open_page) -> None:
        page = open_page()
        page.evaluate(
            """async () => {
                const doc = await _templates();
                const template = doc.querySelector('template[data-ui-template="ac_object_card"]');
                const card = acUi.fill(template, {title: 'Order 2001', subtitle: 'Orbit Supplies'});
                const box = document.createElement('div');
                box.id = 'probe';
                box.append(card);
                document.querySelector('main').prepend(box);
            }""".replace("await _templates()", TEMPLATES_DOC)
        )
        assert page.locator("#probe .card-title").inner_text() == "Order 2001"
        assert page.locator("#probe .ac-card-name .ac-muted").inner_text() == "Orbit Supplies"

    def test_a_dialog_opens_from_its_button(self, open_page) -> None:
        page = open_page()
        page.click("[data-ui-open='delivery-dialog']")
        assert page.locator("#delivery-dialog").evaluate("(d) => d.open && d.matches(':modal')")

    def test_charts_have_a_name_and_keep_their_numbers(self, open_page) -> None:
        page = open_page()
        figures = page.locator("[data-ui-chart]")
        assert figures.count() == 5
        for i in range(5):
            figure = figures.nth(i)
            svg = figure.locator("svg.ac-chart-svg")
            assert svg.get_attribute("role") == "img"
            assert figure.locator("table").count() == 1

    def test_the_walker_steps_through_what_needs_attention(self, open_page) -> None:
        page = open_page()
        walker = page.locator("[data-ui-walker]")
        assert walker.is_visible()
        position = walker.locator("[data-ui-walker-position]")
        assert position.inner_text() == "2 to check"
        walker.locator("[data-ui-walker-step='1']").click()
        assert position.inner_text() == "1 of 2"
        walker.locator("[data-ui-walker-step='-1']").click()
        assert position.inner_text() == "2 of 2"
        assert page.evaluate("document.activeElement.matches('[data-ui-attention]')")

    def test_the_log_wrap_and_follow_buttons_say_their_state(self, open_page) -> None:
        page = open_page()
        wrap = page.locator("[data-ui-log-wrap='export-log']")
        wrap.click()
        assert wrap.get_attribute("aria-pressed") == "true"
        assert page.locator("#export-log").get_attribute("data-ui-wrap") == ""
        follow = page.locator("[data-ui-log-follow='export-log']")
        follow.click()
        assert follow.get_attribute("aria-pressed") == "false"

    def test_a_chosen_photo_shows_a_preview(self, open_page) -> None:
        page = open_page()
        page.set_input_files(
            ".ac-upload input[type=file]", files=[{"name": "slip.png", "mimeType": "image/png", "buffer": _png()}]
        )
        preview = page.locator(".ac-upload [data-ui-dropzone-preview] li")
        assert preview.count() == 1
        assert preview.inner_text() == "slip.png"

    def test_a_long_file_name_is_shortened_with_its_full_name_in_the_title(self, open_page) -> None:
        page = open_page("phone")
        name = "delivery-slip-for-order-1042-acme-ltd-second-scan-2026-03-02.png"
        page.set_input_files(
            ".ac-upload input[type=file]", files=[{"name": name, "mimeType": "image/png", "buffer": _png()}]
        )
        label = page.locator(".ac-upload [data-ui-dropzone-preview] .ac-file-name")
        assert label.get_attribute("title") == name
        lines = label.evaluate(
            "(el) => { const r = document.createRange(); r.selectNodeContents(el);"
            " return new Set([...r.getClientRects()].map((x) => Math.round(x.top))).size; }"
        )
        assert lines == 1
        assert label.evaluate("(el) => el.scrollWidth > el.clientWidth")  # shortened, not wrapped
        assert layout_audit(page, ".ac-upload") == []

    def test_the_camera_button_is_a_normal_button(self, open_page) -> None:
        page = open_page()
        button = page.locator(".ac-camera-button").first
        page.evaluate("document.querySelectorAll('.ac-camera-button').forEach((b) => { b.hidden = false; })")
        heights = page.evaluate(
            "[document.querySelector('.ac-camera-button').getBoundingClientRect().height,"
            " document.querySelector('#actions .btn:not(.btn-sm)').getBoundingClientRect().height]"
        )
        assert "btn-sm" not in button.get_attribute("class")
        assert abs(heights[0] - heights[1]) <= 1

    def test_the_deck_counter_lines_up_with_the_content(self, open_page) -> None:
        page = open_page()
        edges = page.evaluate(
            f"""() => {{ const counter = document.querySelector("{DECK} [data-ui-deck-count]");
                const r = document.createRange(); r.selectNodeContents(counter);
                const text = r.getBoundingClientRect();
                const button = counter.closest('button').getBoundingClientRect();
                return [text.left - button.left, button.right - text.right]; }}"""
        )
        assert max(edges) <= 2  # no padding: the text is the button's edge

    def test_keyboard_focus_is_visible(self, open_page) -> None:
        page = open_page()
        page.keyboard.press("Tab")
        page.keyboard.press("Tab")
        outline = page.evaluate("getComputedStyle(document.activeElement).outlineStyle")
        assert outline == "solid"


class TestDeckBehaviour:
    def test_each_move_reports_one_change(self, open_page) -> None:
        page = open_page()
        page.evaluate(
            "window.changes = []; document.addEventListener('ui:deck-change', (e) => changes.push(e.detail.key))"
        )
        page.click(f"{DECK} [data-ui-deck-next]")
        page.keyboard.press("ArrowRight")
        acui = "acUi.deck('payments')"
        page.evaluate(f"{acui}.goTo('r1')")
        page.evaluate(f"{acui}.goTo('r1')")
        assert page.evaluate("changes") == ["r2", "r3", "r1"]

    def test_the_end_screen_follows_the_last_item_and_counts_outcomes(self, open_page) -> None:
        page = open_page()
        page.evaluate(
            "const d = acUi.deck('payments');"
            " d.outcome('r1', 'matched'); d.outcome('r2', 'matched'); d.outcome('r4', 'skipped')"
        )
        page.evaluate(f"acUi.deck('payments').go({TOTAL - 1})")
        page.click(f"{DECK} [data-ui-deck-next]")
        end = page.locator(f"{DECK} [data-ui-deck-end]")
        assert end.is_visible()
        assert end.locator("[data-ui-deck-tally]").inner_text() == "2 matched, 1 skipped"
        assert page.locator(f"{DECK} [data-ui-deck-item]:visible").count() == 0
        end.locator("[data-ui-deck-back]").click()
        assert _count(page) == f"{TOTAL} of {TOTAL}"

    def test_the_end_screen_carries_the_apps_own_buttons(self, open_page) -> None:
        page = open_page()
        page.evaluate(
            "document.addEventListener('ui:deck-action',"
            " (e) => { window.answered = [e.detail.action, e.detail.item]; })"
        )
        page.evaluate(f"acUi.deck('payments').go({TOTAL - 1})")
        page.click(f"{DECK} [data-ui-deck-next]")
        again = page.locator(f"{DECK} [data-ui-deck-end] .ac-deck-end-actions button")
        assert again.inner_text() == "Go through the skipped"
        assert again.is_enabled()
        again.click()
        assert page.evaluate("window.answered") == ["skipped", None]

    def test_answer_keys_and_escape(self, open_page) -> None:
        page = open_page()
        page.evaluate("document.addEventListener('ui:deck-action', (e) => { window.answered = e.detail.action; })")
        page.keyboard.press("c")
        assert page.evaluate("window.answered") == "done"
        page.keyboard.press("Escape")
        _wait(page, "location.hash === '#overview'")

    def test_an_item_may_bring_its_own_answers(self, open_page) -> None:
        page = open_page()
        actions = page.locator(f"{DECK} [data-ui-deck-actions] button")
        assert actions.count() == 2
        page.evaluate("acUi.deck('payments').goTo('r3')")
        assert actions.count() == 0
        page.evaluate("acUi.deck('payments').goTo('r4')")
        assert actions.count() == 2


class TestLoadedOnDemand:
    def test_a_clickable_card_opens_its_panel_and_inner_buttons_stay_theirs(self, open_page) -> None:
        page = open_page(page="survival.html")
        page.click("#card-inner-button")
        page.wait_for_timeout(300)
        assert not page.locator("#order-drawer").evaluate("(d) => d.open")
        page.click("#card-1042 .card-title")
        page.wait_for_selector("#order-drawer[open] #panel-text")
        page.keyboard.press("Escape")
        _wait(page, "!document.getElementById('order-drawer').open")
        # The dialog's close event, which empties the panel, comes a task after `open` turns false.
        _wait(page, "document.getElementById('panel-body').innerHTML === ''")

    def test_enter_in_a_compact_inline_edit_saves_through_htmx(self, open_page, setting_posts: list[str]) -> None:
        page = open_page(page="survival.html")
        edit = ac_ui.render(
            "inline_edit",
            "Amount",
            name="amount",
            value="1",
            action="/setting-fragment",
            compact=True,
            key="o-1042",
            hidden_fields={"row": "o-1042"},
            hx_headers=json.dumps({"X-Token": "t-123"}),
        )
        _insert(page, edit)
        page.evaluate("htmx.process(document.getElementById('probe')); window.stayed = true")
        before = len(setting_posts)
        page.fill("#f-amount-o-1042", "12.50")
        page.press("#f-amount-o-1042", "Enter")
        page.wait_for_selector("#setting-saved")
        assert page.locator("#setting-saved").inner_text() == "Saved 12.50 for o-1042 with t-123"
        assert page.evaluate("window.stayed") is True  # no whole-page post: the page was not reloaded
        page.wait_for_timeout(300)
        assert setting_posts[before:] == ["true"]  # one request, through htmx

    def test_a_posting_button_posts_through_htmx_with_its_fields(self, open_page, setting_posts: list[str]) -> None:
        page = open_page(page="survival.html")
        button = ac_ui.render(
            "button", "Pause", post="/toggle-fragment", hidden_state="off", csrf_token="t" * 32, hx_target="#out",
        )  # fmt: skip
        _insert(page, f'{button}<div id="out"></div>')
        page.evaluate("htmx.process(document.getElementById('probe')); window.stayed = true")
        before = len(setting_posts)
        page.click("#probe .ac-post button")
        page.wait_for_selector("#toggled")
        assert page.locator("#toggled").inner_text() == "off with token"
        assert page.evaluate("window.stayed") is True
        page.wait_for_timeout(300)
        assert setting_posts[before:] == ["true"]

    @pytest.mark.parametrize("flag", ["on", "off"])
    def test_swap_errors_swaps_a_400_answer_only_when_asked(self, open_page, flag: str) -> None:
        page = open_page(page=f"swap-page?on={int(flag == 'on')}")
        page.click("#get-bad")
        if flag == "on":
            page.wait_for_selector("#bad")
            assert page.locator("#out").inner_text() == "Enter a number, like 40.00."
        else:
            page.wait_for_timeout(500)
            assert page.locator("#out").inner_text() == "Before"

    def test_a_focused_card_opens_with_enter(self, open_page) -> None:
        page = open_page(page="survival.html")
        page.focus("#card-1042")
        page.keyboard.press("Enter")
        page.wait_for_selector("#order-drawer[open] #panel-text")

    def test_master_detail_loads_only_the_pane(self, open_page) -> None:
        page = open_page(page="survival.html")
        page.locator("[data-ui-place]", has_text="Invoices").click()
        _wait(page, "document.getElementById('md-text').textContent.startsWith('Invoices')")
        assert page.locator("[data-ui-place][aria-current='page']").inner_text().startswith("Invoices")
        assert "place=invoices" in page.url

    def test_a_live_filter_narrows_as_you_type(self, open_page) -> None:
        page = open_page(page="survival.html")
        page.fill("#live-q", "orb")
        _wait(page, "document.querySelectorAll('#live-list li').length === 1")
        assert page.locator("#live-list").inner_text() == "Orbit Supplies"

    def test_an_upload_is_sent_when_chosen(self, open_page) -> None:
        page = open_page(page="survival.html")
        page.set_input_files("#live-upload", files=[{"name": "slip.png", "mimeType": "image/png", "buffer": _png()}])
        _wait(page, "document.getElementById('upload-out').textContent.startsWith('Received')")

    def test_the_webcam_takes_a_picture_on_a_computer(self, open_page) -> None:
        page = open_page(page="survival.html")
        button = page.locator("[data-ui-camera='live-upload']")
        assert button.is_visible()
        button.click()
        _wait(page, "document.querySelector('.ac-camera video')?.videoWidth > 0")
        page.click("dialog[open] button:text('Snap')")
        page.click("dialog[open] button:text('Use this photo')")
        _wait(page, "document.getElementById('upload-out').textContent === 'Received a JPEG photo.'")
        assert page.locator(".ac-camera").count() == 0

    def test_lazy_items_load_only_when_shown(self, open_page, lazy_loads: list[str]) -> None:
        lazy_loads.clear()
        page = open_page(page="survival.html")
        page.wait_for_selector("[data-ui-deck='lazy'] [data-ui-current] .lazy-loaded")
        assert page.locator("[data-ui-deck='lazy'] [data-ui-current] .ac-deck-title").inner_text() == "Second"
        page.click("[data-ui-deck='lazy'] [data-ui-deck-next]")
        page.wait_for_selector("[data-ui-deck='lazy'] [data-ui-current] .lazy-loaded")
        assert [k for k in lazy_loads if k.startswith("lazy")] == ["lazy:l2", "lazy:l3"]


class TestLinksInTheBrowser:
    def test_the_browser_check_agrees_with_the_server(self, open_page) -> None:
        page = open_page()
        refused = page.evaluate("(links) => links.map((l) => acUi.safeUrl(l))", REFUSED_LINKS)
        allowed = page.evaluate("(links) => links.map((l) => acUi.safeUrl(l))", ALLOWED_LINKS)
        assert refused == [None] * len(REFUSED_LINKS)
        assert allowed == [link.strip() for link in ALLOWED_LINKS]

    @pytest.mark.parametrize("link", ["javascript:alert(1)", "data:text/html,hi", "//example.invalid/x"])
    def test_fill_drops_a_link_that_fails_the_check(self, open_page, link: str) -> None:
        page = open_page()
        html = page.evaluate(
            """(link) => {
                const t = document.createElement('template');
                t.setAttribute('data-ui-template', 'link');
                t.innerHTML = '<a data-ui-href="url">open</a>';
                document.body.append(t);
                const out = document.createElement('div');
                out.append(acUi.fill('link', {url: link}));
                return out.innerHTML;
            }""",
            link,
        )
        assert html == '<a data-ui-href="url">open</a>'

    def test_fill_never_sets_ac_ui_or_htmx_attributes(self, open_page) -> None:
        page = open_page()
        html = page.evaluate(
            """() => {
                const t = document.createElement('template');
                t.setAttribute('data-ui-template', 'behaviour');
                t.innerHTML = '<p data-ui-attr="data-hx-get:url, data-ui-lazy:url, data-ui-open:id, '
                    + 'hx-get:url, data-row:id"></p>';
                document.body.append(t);
                const out = document.createElement('div');
                out.append(acUi.fill('behaviour', {url: '/x', id: '7'}));
                return out.querySelector('p').getAttributeNames().sort();
            }"""
        )
        assert html == ["data-row", "data-ui-attr"]

    def test_escape_ignores_an_exit_that_fails_the_check(self, open_page) -> None:
        page = open_page()
        page.evaluate("document.querySelector(\"[data-ui-deck='payments']\").dataset.uiEscape = 'javascript:alert(1)'")
        before = page.url
        page.keyboard.press("Escape")
        page.wait_for_timeout(200)
        assert page.url == before

    def test_a_lazy_part_that_fails_the_check_is_not_fetched(self, open_page, external_requests) -> None:
        page = open_page(page="survival.html")
        part = "document.querySelector(\"[data-ui-deck='lazy'] [data-key='l3']\")"
        page.evaluate(f"{part}.dataset.uiLazy = '//example.invalid/part'")
        page.click("[data-ui-deck='lazy'] [data-ui-deck-next]")
        page.wait_for_timeout(300)
        assert external_requests == []
        assert page.locator("[data-ui-deck='lazy'] [data-key='l3']").get_attribute("data-ui-lazy") is None


class TestFootersAndOptionalForms:
    @pytest.mark.parametrize("device", ["phone", "laptop"])
    def test_the_totals_row_shows_with_its_value(self, open_page, device: str) -> None:
        page = open_page(device)
        total = page.locator("#orders tfoot td[data-label='Total']")
        assert total.is_visible()
        assert total.inner_text() == "3,702.45 EUR"
        assert page.locator("#orders tfoot th").inner_text() == "Total"

    def test_sorting_leaves_the_totals_row_last(self, open_page) -> None:
        page = open_page()
        page.locator("#orders th:has(button:text('Total')) button").click()
        assert page.locator("#orders tr").last.locator("th").inner_text() == "Total"

    def test_an_all_optional_form_says_so_once(self, open_page) -> None:
        page = open_page()
        form = page.locator("#preferences")
        assert form.locator(".ac-all-optional-note").is_visible()
        assert form.locator(".ac-optional").first.is_hidden()


# What a drawn diagram must measure: its text at least this big on screen.
READABLE_PX = 12

DIAGRAM_SIZE = """(selector) => {
    const svg = document.querySelector(selector);
    const box = svg.getBoundingClientRect();
    const scale = box.width / svg.viewBox.baseVal.width;
    const label = svg.querySelector('foreignObject span, foreignObject div, text');
    const panel = svg.closest('.modal-box, .ac-diagram').getBoundingClientRect();
    return {width: box.width, panel: panel.width, font: parseFloat(getComputedStyle(label).fontSize) * scale};
}"""


class TestDiagrams:
    """The diagrams page loads mermaid (pinned) the way a project would: deferred, after ac-ui.js."""

    @pytest.mark.parametrize("device", ["laptop", "phone"])
    @pytest.mark.parametrize("scheme", ["light", "dark"])
    def test_a_diagram_on_the_page_is_drawn_readable(self, open_page, device: str, scheme: str) -> None:
        page = open_page(device, scheme, page="diagrams.html", ready="#on-the-page .ac-diagram-drawing svg")
        size = page.evaluate(DIAGRAM_SIZE, "#on-the-page .ac-diagram-drawing svg")
        assert size["font"] >= READABLE_PX
        # Its natural layout: six boxes in two rows (the page runs with reduced motion, which once
        # spread mermaid's layout over two thousand pixels).
        box = page.evaluate("document.querySelector('#on-the-page .ac-diagram-drawing svg').viewBox.baseVal.height")
        assert box < 400
        assert page.locator("#on-the-page .ac-diagram-source").is_hidden()  # the text sits behind its disclosure
        assert "Placed --> Paid" in page.locator("#on-the-page .ac-diagram-source").text_content()

    @pytest.mark.parametrize("device", ["laptop", "phone"])
    def test_the_diagrams_page_has_no_broken_layout(self, open_page, device: str) -> None:
        page = open_page(device, page="diagrams.html", ready="#on-the-page .ac-diagram-drawing[data-ui-drawn] svg")
        assert layout_audit(page) == []

    @pytest.mark.parametrize("device", ["laptop", "phone"])
    @pytest.mark.parametrize("scheme", ["light", "dark"])
    def test_a_diagram_in_a_closed_panel_is_drawn_when_it_opens(self, open_page, device: str, scheme: str) -> None:
        page = open_page(device, scheme, page="diagrams.html", ready="#on-the-page .ac-diagram-drawing svg")
        page.click("#open-lifecycle")
        page.wait_for_selector("#lifecycle-panel .ac-diagram-drawing svg")
        size = page.evaluate(DIAGRAM_SIZE, "#lifecycle-panel .ac-diagram-drawing svg")
        assert size["width"] > size["panel"] / 2
        assert size["font"] >= READABLE_PX

    @pytest.mark.parametrize("device", ["laptop", "phone"])
    @pytest.mark.parametrize("scheme", ["light", "dark"])
    def test_a_diagram_loaded_into_a_closed_panel_is_drawn_and_again_after_a_reswap(
        self, open_page, device: str, scheme: str
    ) -> None:
        page = open_page(device, scheme, page="diagrams.html", ready="#on-the-page .ac-diagram-drawing svg")
        page.click("#ticket-card .card-title")
        page.wait_for_selector("#ticket-panel[open] #drawer .ac-diagram-drawing svg")
        size = page.evaluate(DIAGRAM_SIZE, "#drawer .ac-diagram-drawing svg")
        assert size["width"] > size["panel"] / 2
        assert size["font"] >= READABLE_PX
        page.evaluate("document.querySelector('#drawer svg').dataset.old = '1'")
        page.click("#reload-ticket")
        _wait(page, "document.querySelector('#drawer .ac-diagram-drawing svg:not([data-old])')")
        again = page.evaluate(DIAGRAM_SIZE, "#drawer .ac-diagram-drawing svg")
        assert again["width"] == size["width"]


TEXT_INSIDE = """(selector) => [...document.querySelectorAll(selector)].every((el) => {
    const box = el.getBoundingClientRect();
    const range = document.createRange();
    range.selectNodeContents(el);
    return [...range.getClientRects()].every((r) => r.top >= box.top - 1 && r.bottom <= box.bottom + 1
        && r.left >= box.left - 1 && r.right <= box.right + 1);
})"""


class TestLongLabels:
    @pytest.mark.parametrize("device", ["laptop", "phone"])
    def test_a_long_badge_or_button_label_stays_inside(self, open_page, device: str) -> None:
        page = open_page(device)
        words = "Reconciliation pending the supplier's confirmation and a second review by the office"
        parts = [
            ac_ui.render("badge", words, tone="info"),
            ac_ui.render("button", words),
            ac_ui.render("button", words, kind="primary", size="sm"),
        ]
        _insert(page, f'<div class="max-w-xl" id="narrow">{"".join(parts)}</div>')
        page.evaluate("document.getElementById('narrow').style.width = '12rem'")  # through the CSSOM: allowed
        assert page.evaluate(TEXT_INSIDE, "#probe .badge, #probe .btn")


CONTRAST = """([a, b]) => {
    const lum = (rgb) => {
        const c = rgb.match(/[\\d.]+/g).slice(0, 3).map(Number).map((v) => v / 255)
            .map((v) => (v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4));
        return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
    };
    const [hi, lo] = [lum(a), lum(b)].sort((x, y) => y - x);
    return (hi + 0.05) / (lo + 0.05);
}"""


class TestStaticSiteParts:
    @pytest.mark.parametrize("scheme", ["light", "dark"])
    def test_a_band_takes_the_themes_band_colours_and_keeps_fields_visible(self, open_page, scheme: str) -> None:
        page = open_page("laptop", scheme, page="theme-navy.html")
        band = page.locator("#why-acme")
        assert band.evaluate("(el) => getComputedStyle(el).backgroundColor") == "rgb(11, 27, 43)"
        text, back = band.evaluate(
            "(el) => [getComputedStyle(el.querySelector('p')).color, getComputedStyle(el).backgroundColor]"
        )
        assert page.evaluate(CONTRAST, [text, back]) >= 4.5
        border = band.locator("input").evaluate("(el) => getComputedStyle(el).borderTopColor")
        assert page.evaluate(CONTRAST, [border, back]) >= 3.0

    def test_the_brand_lines_up_with_the_content_and_the_bar_is_one_row(self, open_page) -> None:
        page = open_page("laptop")
        brand, title = page.evaluate(
            "[document.querySelector('.ac-brand').getBoundingClientRect().x,"
            " document.querySelector('.ac-page-head h1').getBoundingClientRect().x]"
        )
        assert abs(brand - title) <= 1
        tops = page.evaluate(
            "[...document.querySelectorAll('.ac-top-inner > *')].filter((el) => el.offsetParent)"
            ".map((el) => Math.round(el.getBoundingClientRect().top + el.getBoundingClientRect().height / 2))"
        )
        assert max(tops) - min(tops) <= 4

    def test_a_container_shares_the_pages_width(self, open_page) -> None:
        page = open_page("laptop")
        edges = page.evaluate(
            "[document.querySelector('#after-band p').getBoundingClientRect().x,"
            " document.querySelector('.ac-page-head h1').getBoundingClientRect().x]"
        )
        assert abs(edges[0] - edges[1]) <= 1

    def test_a_large_section_title_is_larger(self, open_page) -> None:
        page = open_page("laptop")
        large = page.locator("#landing-title").evaluate("(el) => parseFloat(getComputedStyle(el).fontSize)")
        plain = page.locator("#overview-title").evaluate("(el) => parseFloat(getComputedStyle(el).fontSize)")
        assert large >= 28 > plain

    def test_a_dialog_header_stays_in_view_while_its_body_scrolls(self, open_page) -> None:
        page = open_page("phone")
        page.click("#actions [data-ui-open='delivery-dialog']")
        box = page.locator("#delivery-dialog .modal-box")
        box.evaluate(
            "(el) => { el.append(Object.assign(document.createElement('div'), {className: 'h-screen'}));"
            " el.style.height = '20rem'; el.scrollTop = 400; }"
        )
        head = page.locator("#delivery-dialog .ac-dialog-head").bounding_box()
        frame = box.bounding_box()
        assert head["y"] >= frame["y"] - 1
        assert head["y"] + head["height"] <= frame["y"] + frame["height"]

    def test_the_deck_answers_are_in_view_at_1440_by_900(self, open_page) -> None:
        page = open_page("laptop")
        page.locator(DECK).evaluate("(el) => el.scrollIntoView({block: 'start'})")
        bar = page.locator(f"{DECK} .ac-deck-nav").bounding_box()
        assert bar["y"] + bar["height"] <= 900

    def test_dates_codes_and_figures_do_not_break_in_a_cell(self, open_page) -> None:
        page = open_page("laptop")
        table = ac_ui.render(
            "table", "When|Key|Value", code_columns="Key|When", numeric_columns="Value",
            rows=[["2026-11-27 09:12 UTC", "ttl-604800", "604800 s"]] * 2, stack=False,
        )  # fmt: skip
        _insert(page, f'<div id="narrow-table">{table}</div>')
        page.evaluate("document.getElementById('narrow-table').style.width = '14rem'")
        lines = page.evaluate(
            """() => [...document.querySelectorAll('#narrow-table td')].map((td) => {
                const range = document.createRange(); range.selectNodeContents(td);
                return new Set([...range.getClientRects()].map((r) => Math.round(r.top))).size; })"""
        )
        assert set(lines) == {1}
        header = page.locator("#narrow-table th:nth-child(3)").evaluate("(el) => getComputedStyle(el).textAlign")
        assert header in {"end", "right"}


class TestVisualFixes:
    def test_a_side_panel_opened_without_showmodal_still_covers_the_page(self, open_page) -> None:
        page = open_page("laptop", page="diagrams.html", ready="#on-the-page .ac-diagram-drawing svg")
        page.evaluate("window.scrollTo(0, 300); document.getElementById('lifecycle-panel').setAttribute('open', '')")
        page.evaluate("acUi.init(document)")
        state = page.evaluate(
            """() => { const d = document.getElementById('lifecycle-panel');
                const box = d.querySelector('.modal-box').getBoundingClientRect();
                const header = document.elementFromPoint(20, 10).closest('.ac-top') !== null;
                return {modal: d.matches(':modal'), top: box.top, header}; }"""
        )
        assert state == {"modal": True, "top": 0, "header": False}

    def test_currencies_are_one_size_in_a_table(self, open_page) -> None:
        page = open_page("laptop")
        sizes = page.locator("#orders .ac-currency, #orders tfoot .ac-currency").evaluate_all(
            "(els) => [...new Set(els.map((e) => getComputedStyle(e).fontSize))]"
        )
        assert len(sizes) <= 1

    def test_the_filter_bar_labels_share_a_line_and_the_unit_sits_in_its_box(self, open_page) -> None:
        page = open_page("laptop")
        bar = page.locator(".ac-filter-bar").first
        tops = bar.locator(".ac-filter-fields > .ac-field > .ac-label").evaluate_all(
            "(els) => new Set(els.map((e) => Math.round(e.getBoundingClientRect().top))).size"
        )
        assert tops == 1
        inside = bar.locator(".ac-range-box").first.evaluate(
            "(box) => { const b = box.getBoundingClientRect();"
            " const u = box.querySelector('.ac-range-unit').getBoundingClientRect();"
            " return u.left >= b.left && u.right <= b.right && u.top >= b.top && u.bottom <= b.bottom; }"
        )
        assert inside
        button, control = bar.evaluate(
            "(el) => [el.querySelector('.ac-filter-actions .btn').getBoundingClientRect().bottom,"
            " el.querySelector('.ac-filter-fields .input, .ac-filter-fields .select').getBoundingClientRect().bottom]"
        )
        assert abs(button - control) <= 2

    def test_a_folded_filter_bar_shows_what_it_filters_by(self, open_page) -> None:
        page = open_page("phone")
        bar = page.locator(".ac-filter-bar").first
        bar.locator("summary").click()
        bar.locator("select").select_option("waiting")
        assert bar.locator("[data-ui-fold-current]").inner_text() == ": Waiting"

    @pytest.mark.parametrize(("device", "width"), [("laptop", "inline"), ("phone", "full")])
    def test_form_buttons_are_inline_except_on_a_phone(self, open_page, device: str, width: str) -> None:
        page = open_page(device)
        form = ac_ui.render("form", action="/f", submit="Save", content=ac_ui.render("field", "Name"))
        _insert(page, form)
        widths = page.evaluate(
            "[document.querySelector('#probe .ac-form-actions .btn').getBoundingClientRect().width,"
            " document.querySelector('#probe .ac-form').getBoundingClientRect().width]"
        )
        assert (widths[0] >= widths[1] - 1) is (width == "full")

    def test_a_danger_outline_button_asks_with_a_solid_red_confirm(self, open_page) -> None:
        page = open_page()
        assert "btn-outline" in page.locator("#remove-line").get_attribute("class")
        page.click("#remove-line")
        assert page.locator("dialog[open] button[value='ok']").get_attribute("class") == "btn btn-error"

    def test_stat_units_sit_on_the_figures_baseline_and_space_follows(self, open_page) -> None:
        page = open_page("phone")
        offsets = page.locator(".ac-stats .stat-value").evaluate_all(
            """(els) => els.filter((v) => v.querySelector('.ac-unit')).map((v) => {
                const range = document.createRange(); range.selectNodeContents(v.firstChild);
                const figure = range.getBoundingClientRect();
                const unit = v.querySelector('.ac-unit').getBoundingClientRect();
                const sameLine = Math.abs(figure.top - unit.top) < figure.height;
                return Math.abs(figure.bottom - unit.bottom) < figure.height / 2 && sameLine; })"""
        )
        assert offsets
        assert all(offsets)
        gap = page.evaluate(
            "(() => { const s = document.querySelector('.ac-stats'); const n = s.nextElementSibling;"
            " return n ? n.getBoundingClientRect().top - s.getBoundingClientRect().bottom : 99; })()"
        )
        assert gap >= 20

    def test_a_badge_stays_beside_its_value_in_a_stacked_card(self, open_page) -> None:
        page = open_page("phone")
        badge = page.locator("#orders td[data-label='Status']").first.evaluate(
            "(td) => td.querySelector('.badge').getBoundingClientRect().top - td.getBoundingClientRect().top"
        )
        assert badge < 16  # on the label's line, not under it

    def test_a_key_line_is_set_apart(self, open_page) -> None:
        page = open_page()
        page.click("[data-ui-open='order-panel']")
        line = page.locator("#order-panel .ac-kv-emphasis")
        assert line.locator("dt").text_content() == "Total"
        assert line.evaluate("(el) => parseFloat(getComputedStyle(el.querySelector('dd')).fontWeight)") >= 600
        assert "\u2013" in page.locator("#order-panel .ac-kv-numeric").text_content()  # the missing discount

    def test_only_the_current_tab_is_underlined_and_the_page_gap_is_no_button(self, open_page) -> None:
        page = open_page()
        bars = page.locator(".ac-tabs.tabs-border > .tab").evaluate_all(
            "(els) => els.map((t) => [t.matches('.tab-active, [aria-current=page], :checked'),"
            " getComputedStyle(t, '::before').backgroundColor])"
        )
        assert all(colour == "rgba(0, 0, 0, 0)" for active, colour in bars if not active)
        assert page.locator(".ac-page-gap.btn").count() == 0

    def test_an_empty_state_button_is_a_normal_button(self, open_page) -> None:
        page = open_page()
        heights = page.evaluate(
            "[document.querySelector('.ac-empty .btn').getBoundingClientRect().height,"
            " document.querySelector('#actions .btn:not(.btn-sm)').getBoundingClientRect().height]"
        )
        assert abs(heights[0] - heights[1]) <= 1

    def test_receipt_thumbnails_keep_their_top(self, open_page) -> None:
        page = open_page()
        _insert(page, '<ul class="ac-thumbs"><li><img alt="" src="sample-slip.svg"></li></ul>')
        assert page.locator("#probe .ac-thumbs img").evaluate("(el) => getComputedStyle(el).objectPosition") == "50% 0%"


class TestNoBreaks:
    @pytest.mark.parametrize("layout", ["narrow-column", "stacked-card"])
    def test_a_date_phrase_stays_on_one_line_at_375(self, open_page, layout: str) -> None:
        page = open_page("phone")
        date = ac_ui.render("phrase", "2026-11-30 09:12 UTC", datetime="2026-11-30T09:12Z")
        code = ac_ui.render("phrase", "ttl-604800-" * 6, code=True)
        rows = [["Order 1042 for Acme Ltd, two boxes", date, code]]
        _insert(page, ac_ui.render("table", "Item|When|Key", rows=rows, stack=layout == "stacked-card"))
        lines = page.locator("#probe time").evaluate(
            "(el) => { const r = document.createRange(); r.selectNodeContents(el);"
            " return new Set([...r.getClientRects()].map((x) => Math.round(x.top))).size; }"
        )
        assert lines == 1
        assert layout_audit(page, "#probe") == []  # a long code scrolls the table, or breaks in a card


SHELL_WIDTHS = (320, 375, 768, 820, 1024, 1280, 1440)
WIDE_FROM = 768  # 48rem: from here the menu sits in the bar, below it on a phone
# The shown top menu's room left beside its first place, and how far below the brand and the bar's end it starts.
MENU_ROOM = """() => {
    const nav = document.querySelector('.ac-nav');
    if (!nav || !nav.checkVisibility()) { return null; }
    const ends = [...document.querySelectorAll('.ac-brand, .ac-top-end')];
    const rest = ends.map((el) => el.getBoundingClientRect().bottom);
    return {
        room: nav.clientWidth - nav.querySelector('li').getBoundingClientRect().width,
        below: nav.getBoundingClientRect().top - Math.max(...rest),
    };
}"""


class TestTopBar:
    @pytest.mark.parametrize("case", list(SHELL_CASES))
    @pytest.mark.parametrize("places", [0, 5, 13])
    def test_the_bar_fits_every_width_and_keeps_room_for_its_menu(self, open_page, case: str, places: int) -> None:
        page = open_page(page=f"shell-page?case={case}&places={places}", ready=".ac-top")
        broken = {}
        for width in SHELL_WIDTHS:
            page.set_viewport_size({"width": width, "height": 900})
            _next_frame(page)
            problems = [f"{finding.kind}: {finding.detail}" for finding in layout_audit(page, ".ac-top")]
            menu = page.evaluate(MENU_ROOM)
            if places and menu is None and not page.locator(".ac-dock").is_visible():
                problems.append("no menu is shown")
            if menu and menu["room"] < -1:
                problems.append(f"the menu is {-menu['room']:.0f}px narrower than its first place")
            if menu and width < WIDE_FROM and menu["below"] < -1:
                problems.append("on a phone the menu is not the bar's last row")
            if problems:
                broken[width] = problems
        assert broken == {}

    def test_a_long_user_name_is_shortened_not_spilled(self, open_page) -> None:
        page = open_page("phone", page="shell-page?case=long&places=0", ready=".ac-top")
        page.evaluate(
            "document.querySelector('.ac-user').textContent = 'sam.lee.' + 'x'.repeat(80) + '@northwind.example'"
        )
        _next_frame(page)
        assert layout_audit(page, ".ac-top") == []
        assert page.evaluate("(el => el.scrollWidth > el.clientWidth)(document.querySelector('.ac-user'))")


class TestAccountActions:
    @pytest.mark.parametrize("device", ["laptop", "phone"])
    def test_account_actions_fold_into_the_top_bar(self, open_page, device: str) -> None:
        page = open_page(device)
        assert page.locator(".ac-top .ac-account-actions .btn").first.is_visible()
        assert layout_audit(page, ".ac-top") == []


class TestRadioTabs:
    def test_the_page_level_tab_shell_reads_at_375(self, open_page) -> None:
        page = open_page("phone")
        assert layout_audit(page, "#tab-shell") == []
        panel, shell = page.evaluate(
            "[document.querySelector('#tab-shell .tab-content').getBoundingClientRect().width,"
            " document.querySelector('#tab-shell .ac-tabs').getBoundingClientRect().width]"
        )
        assert panel >= shell - 2

    @pytest.mark.parametrize("device", ["laptop", "phone"])
    def test_a_one_line_heading_in_a_narrow_box_is_not_squeezed(self, open_page, device: str) -> None:
        page = open_page(device)
        # A short word in narrow letters: its box is under 8 characters of its font, on one line.
        _insert(page, '<div class="ac-page-head"><h1 class="ac-title-large" id="narrow-word">Portfolio</h1></div>')
        page.evaluate("document.getElementById('narrow-word').style.width = 'max-content'")
        assert layout_audit(page, "#probe") == []

    def test_the_audit_flags_a_scrolling_box_narrower_than_its_narrowest_item(self, open_page) -> None:
        page = open_page(bypass_csp=True)
        links = '<a href="#a">Overview</a> <a href="#b">Orders</a>'
        strips = "".join(
            f'<div id="{name}" data-scroll>{links}</div>' for name in ("squeezed", "roomy", "hidden", "boxless")
        )
        _insert(page, f'{strips}<div data-ui-narrow><div id="narrow" data-scroll>{links}</div></div>')
        page.add_style_tag(
            content="#probe [data-scroll] { overflow-x: auto; white-space: nowrap; width: 0; }"
            " #probe #roomy { width: 5em; }"  # scrolls, and still shows "Orders" whole
            " #probe #hidden { display: none; }"
            " #probe #boxless { display: contents; }"  # no box of its own, its links show in the parent's
        )
        _next_frame(page)
        assert layout_audit(page, "#probe") == [LayoutFinding("squeezed", "div#squeezed is 0px wide for 'Orders'")]

    def test_the_audit_measures_only_the_strip_items_that_show(self, open_page) -> None:
        page = open_page(bypass_csp=True)
        links = '<a href="#a">Overview</a> <a href="#b">Orders</a>'
        _insert(
            page,
            f'<div id="unseen" data-scroll><a href="#c" class="unseen">Go</a> {links}</div>'
            f'<div id="clipped" data-scroll><span class="clip"><a href="#d">Go</a></span> {links}</div>',
        )
        page.add_style_tag(
            content="#probe [data-scroll] { overflow-x: auto; white-space: nowrap; width: 0; }"
            " #probe .unseen { visibility: hidden; }"
            " #probe .clip { display: inline-block; width: 1px; height: 1px; overflow: hidden; }"
        )
        _next_frame(page)
        assert layout_audit(page, "#probe") == [
            LayoutFinding("squeezed", "div#unseen is 0px wide for 'Orders'"),
            LayoutFinding("squeezed", "div#clipped is 0px wide for 'Orders'"),
        ]

    def test_the_audit_reads_an_overlap_only_where_the_text_shows(self, open_page) -> None:
        page = open_page(bypass_csp=True)
        _insert(
            page,
            '<p><span id="strip" data-scroll><span id="cut">Customers</span></span> Sam Lee</p>'
            '<p><span>Orders</span><span id="pulled">Invoices</span></p>',
        )
        shown = 0.7 * page.locator("#cut").bounding_box()["width"]  # the text's middle shows, its end is cut off
        page.add_style_tag(
            content="#strip { display: inline-block; vertical-align: top; overflow-x: auto; white-space: nowrap; }"
            f" #strip {{ width: {shown}px; }} #pulled {{ margin-inline-start: -1.25em; }}"
        )
        _next_frame(page)
        found = layout_audit(page, "#probe")
        assert [finding.kind for finding in found] == ["overlap"]
        assert found[0].detail.startswith("'Orders' over 'Invoices'")

    @pytest.mark.parametrize("showing", [0.7, 0.4])
    def test_the_audit_flags_text_over_the_part_of_a_clipped_strip_that_shows(self, open_page, showing: float) -> None:
        page = open_page(bypass_csp=True)
        _insert(
            page, '<p><span id="strip" data-scroll><span id="cut">Customers</span></span><span id="over">Sam</span></p>'
        )
        shown = showing * page.locator("#cut").bounding_box()["width"]
        page.add_style_tag(
            content="#strip { display: inline-block; vertical-align: top; overflow-x: auto; white-space: nowrap; }"
            f" #strip {{ width: {shown}px; }} #over {{ margin-inline-start: -{shown / 2}px; }}"
        )
        _next_frame(page)
        found = layout_audit(page, "#probe")
        assert [finding.kind for finding in found] == ["overlap"]
        assert found[0].detail.startswith("'Customers' over 'Sam'")

    def test_the_audit_flags_a_squeezed_panel(self, open_page) -> None:
        # What shipped once at 375: a tab panel squeezed into a narrow column beside the tabs, its
        # heading and text wrapping a letter or two per line. A narrow grid column stands in for it.
        page = open_page("phone")
        text = "<h3>Account overview</h3><p>Acme Ltd orders twice a week.</p>"
        _insert(
            page,
            '<div class="grid grid-cols-12"><div class="col-span-6"><div class="grid grid-cols-12">'
            f'<div class="col-span-1">{text}</div></div></div></div>',
        )
        kinds = {finding.kind for finding in layout_audit(page, "#probe")}
        assert {"squeezed", "one-letter-per-line"} <= kinds

    @pytest.mark.parametrize("device", ["laptop", "phone"])
    def test_a_radio_tab_panel_is_below_the_tabs_at_full_width(self, open_page, device: str) -> None:
        page = open_page(device)
        panel, row, panel_top, tabs_bottom = page.evaluate(
            """() => { const tabs = document.querySelector('.ac-tabs[role=radiogroup]');
                const panel = tabs.querySelector('.tab-content');
                const bottoms = [...tabs.querySelectorAll('input.tab')].map((t) => t.getBoundingClientRect().bottom);
                const lowest = Math.max(...bottoms);
                return [panel.getBoundingClientRect().width, tabs.getBoundingClientRect().width,
                        panel.getBoundingClientRect().top, lowest]; }"""
        )
        assert panel >= row - 2
        assert panel_top >= tabs_bottom - 1

    @pytest.mark.parametrize("device", ["laptop", "phone"])
    def test_a_notice_in_a_card_in_a_tab_panel_fits(self, open_page, device: str) -> None:
        page = open_page(device)
        assert layout_audit(page, "#tabs") == []
        right, card = page.evaluate(
            "[document.querySelector('#tab-card .ac-notice-body').getBoundingClientRect().right,"
            " document.querySelector('#tab-card').getBoundingClientRect().right]"
        )
        assert right <= card


class TestGapFixes:
    def test_many_choices_scroll_sideways_on_a_phone_as_touch_targets(self, open_page) -> None:
        page = open_page("phone")
        group = page.locator("[aria-label='Show']")
        tops = group.locator("input").evaluate_all(
            "(els) => new Set(els.map((e) => Math.round(e.getBoundingClientRect().top))).size"
        )
        assert tops == 1  # one row, never a ragged wrap
        assert group.evaluate("(el) => el.scrollWidth > el.clientWidth")
        heights = group.locator("input").evaluate_all("(els) => els.map((e) => e.getBoundingClientRect().height)")
        assert min(heights) >= 44

    def test_the_stack_legend_gives_every_parts_share(self, open_page) -> None:
        page = open_page()
        stack = page.locator("[data-ui-chart='stack']").first
        entries = stack.locator(".ac-chart-legend li").all_inner_texts()
        assert entries
        assert all(re.search(r"\d+%$", entry.strip()) for entry in entries)
        assert stack.locator(".ac-chart-inside").count() >= 1  # wide parts still show it inside the bar

    def test_a_long_stack_folds_into_other_and_a_three_column_range_draws_one_band(self, open_page) -> None:
        page = open_page()
        stack = page.locator("[data-ui-chart='stack']")
        assert "Five others" in stack.locator(".ac-chart-legend").inner_text()
        assert stack.locator(".ac-chart-bar").count() == 6
        band = page.locator("[data-ui-chart='range']").first
        assert band.locator(".ac-chart-band").count() == 1
        assert "Middle 80%" in band.locator(".ac-chart-legend").inner_text()

    def test_fill_sets_allowed_attributes_and_drops_parts(self, open_page) -> None:
        page = open_page()
        html = page.evaluate(
            """() => {
                const t = document.createElement('template');
                t.setAttribute('data-ui-template', 'row2');
                t.innerHTML = '<p data-ui-attr="data-id:id, onclick:id, href:id"><b data-ui-if="pending">Approve</b>'
                    + '<i data-ui-unless="pending">Done</i></p>';
                document.body.append(t);
                const out = document.createElement('div');
                out.append(acUi.fill('row2', {id: '7', pending: false}));
                return out.innerHTML;
            }"""
        )
        assert (
            html
            == '<p data-ui-attr="data-id:id, onclick:id, href:id" data-id="7"><i data-ui-unless="pending">Done</i></p>'
        )


class TestHtmxSurvival:
    """A fragment polled every half second and morphed keeps everything the reader did."""

    def _wait_reads(self, page, more: int = 3) -> None:
        start = int(page.locator("#read").inner_text().split()[1])
        _wait(page, f"Number(document.querySelector('#read').textContent.split(' ')[1]) >= {start + more}")

    def test_open_details_checked_tab_edited_fields_and_deck_position_survive(self, open_page) -> None:
        page = open_page(page="survival.html")
        page.click("#more summary")
        page.check("input.tab[aria-label='History']")
        page.check("#live-urgent")
        page.click("[data-ui-deck='live'] [data-ui-deck-next]")
        page.click("[data-ui-deck='live'] [data-ui-deck-next]")
        page.click("#live-note")
        page.keyboard.type("Leave at the door")
        self._wait_reads(page)
        state = page.evaluate(
            """() => ({
                details: document.getElementById('more').open,
                tab: document.querySelector("input.tab[aria-label='History']").checked,
                urgent: document.getElementById('live-urgent').checked,
                note: document.getElementById('live-note').value,
                focused: document.activeElement.id,
                deck: document.querySelector("[data-ui-deck='live'] [data-ui-deck-count]").textContent,
            })"""
        )
        assert state == {
            "details": True,
            "tab": True,
            "urgent": True,
            "note": "Leave at the door",
            "focused": "live-note",
            "deck": f"3 of {TOTAL}",
        }

    def test_a_deck_that_starts_on_an_item_keeps_the_readers_place_through_polls(self, open_page, lazy_loads) -> None:
        page = open_page(page="survival.html")
        deck = "[data-ui-deck='polled']"
        assert page.locator(f"{deck} [data-ui-deck-count]").inner_text() == f"2 of {TOTAL}"
        page.click(f"{deck} [data-ui-deck-next]")
        self._wait_reads(page)
        assert page.locator(f"{deck} [data-ui-deck-count]").inner_text() == f"3 of {TOTAL}"
        assert page.locator(f"{deck} [data-ui-deck-item]:visible").count() == 1
        fetched = {k.split(":")[1] for k in lazy_loads if k.startswith("page")}
        assert fetched <= {"r2", "r3"}

    def test_an_open_dialog_stays_open_and_modal(self, open_page) -> None:
        page = open_page(page="survival.html")
        page.click("#live-open")
        self._wait_reads(page)
        assert page.locator("#live-dialog").evaluate("(d) => d.open && d.matches(':modal')")
        assert "Read" in page.locator("#live-dialog p").inner_text()


AXE_TAGS = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa", "best-practice"]
_AXE_RUN = """async ([selector, tags]) => {
    const results = await axe.run({ include: [[selector]] }, { runOnly: { type: 'tag', values: tags } });
    return results.violations
        .filter((v) => v.impact === 'serious' || v.impact === 'critical')
        .map((v) => `${v.id} (${v.impact}): ${v.nodes.slice(0, 3).map((n) => n.target.join(' ')).join(', ')}`);
}"""


@pytest.fixture(scope="session")
def axe_source() -> str:
    """axe-core as pinned in build/pins.toml, fetched once into the cache outside the repo and checked."""
    return uibuild.fetch(uibuild.axe_tool(uibuild.load_pins()), uibuild.cache_dir()).read_text(encoding="utf-8")


def _sections(page) -> list[str]:
    return page.evaluate("[...document.querySelectorAll('main section.ac-section[id]')].map((s) => '#' + s.id)")


class TestAccessibility:
    """axe-core on every catalogue section: no serious or critical violation."""

    @pytest.mark.parametrize(("device", "scheme"), [("laptop", "light"), ("laptop", "dark"), ("phone", "light")])
    def test_every_section_passes_axe(self, open_page, axe_source: str, device: str, scheme: str) -> None:
        page = open_page(device, scheme, bypass_csp=True)
        _dismiss_toasts(page)
        page.add_script_tag(content=axe_source)
        sections = _sections(page)
        assert len(sections) >= 8
        found = {section: page.evaluate(_AXE_RUN, [section, AXE_TAGS]) for section in sections}
        found["shell"] = page.evaluate(_AXE_RUN, ["body > header, body > nav", AXE_TAGS])
        problems = [f"{where}: {line}" for where, lines in found.items() for line in lines]
        assert problems == [], "\n".join(problems)

    def test_the_survival_page_passes_axe(self, open_page, axe_source: str) -> None:
        page = open_page(page="survival.html", bypass_csp=True)
        page.add_script_tag(content=axe_source)
        problems = page.evaluate(_AXE_RUN, ["body", AXE_TAGS])
        assert problems == [], "\n".join(problems)


class TestNetwork:
    def test_the_pages_request_nothing_from_another_host(self, open_page, external_requests) -> None:
        open_page()
        open_page(page="survival.html")
        assert external_requests == []


SCREENSHOT_CSS = (
    "*, *::before, *::after { animation: none !important; transition: none !important;"
    " caret-color: transparent !important; }"
)


def _optimise(path: Path) -> None:
    """Shrink a PNG with pngquant when it is installed; keep it as is otherwise."""
    pngquant = shutil.which("pngquant")
    if pngquant:
        subprocess.run(
            [
                pngquant,
                "--force",
                "--skip-if-larger",
                "--strip",
                "--quality",
                "80-98",
                "--output",
                str(path),
                str(path),
            ],
            check=False,
            timeout=60,
        )


def _shoot(page, name: str, section: str = "") -> None:
    """Take the screenshot; write it only with AC_UI_WRITE_SCREENSHOTS=1 (CI publishes it)."""
    _dismiss_toasts(page)
    page.add_style_tag(content=SCREENSHOT_CSS)
    if section:
        page.locator(section).first.evaluate("el => el.scrollIntoView({ block: 'start' })")
        page.evaluate("window.scrollBy(0, -72)")
    page.wait_for_timeout(150)
    png = page.screenshot(animations="disabled", caret="hide")
    if not WRITE_SHOTS:
        return
    SHOTS_DIR.mkdir(parents=True, exist_ok=True)
    path = SHOTS_DIR / f"{name}.png"
    path.write_bytes(png)
    _optimise(path)


class TestScreenshots:
    """Renders the README gallery. Fixed data, no motion, 1x pixels."""

    @pytest.mark.parametrize("shot", uicatalogue.SCREENSHOTS, ids=[shot.name for shot in uicatalogue.SCREENSHOTS])
    def test_gallery(self, open_page, shot: uicatalogue.Screenshot) -> None:
        # bypass_csp: the test adds a style to stop motion
        page = open_page(shot.device, shot.scheme, bypass_csp=True, page=shot.page, ready=shot.ready)
        for _ in range(shot.steps):
            page.click(f"{DECK} [data-ui-deck-next]")
        _shoot(page, shot.name, shot.section)

    @pytest.mark.skipif(not WRITE_SHOTS, reason="screenshots are written only with AC_UI_WRITE_SCREENSHOTS=1")
    def test_the_gallery_stays_small(self) -> None:
        sizes = [p.stat().st_size for p in SHOTS_DIR.glob("*.png")]
        assert len(sizes) == len(uicatalogue.SCREENSHOTS)
        assert sum(sizes) < 6_000_000
