"""Page structure: the app shell, page heads, sections, tabs, dialogs, groups, master-detail, polling."""

from collections.abc import Iterable, Mapping
from typing import Any

from django.utils.text import slugify

from ac_ui.components._markup import _hidden_fields, _hidden_inputs, _render
from ac_ui.registry import ComponentError, Example, choose, component, html_attrs, require_word, safe_url


@component(
    block=True,
    markup=("account_actions",),
    context_keys=("csrf_token",),
    example=Example(
        ("Acme",),
        {"nav": [("Overview", "/"), ("Orders", "/orders"), ("Reports", "/reports")], "current": "/orders"},
        "<p>Page content</p>",
    ),
)
def app_shell(
    content: str,
    brand: str,
    *,
    nav: Iterable[Any] = (),
    current: str = "",
    brand_href: str = "/",
    brand_mark: str = "",
    brand_note: str = "",
    user: str = "",
    sign_out: str = "",
    sign_out_fields: Mapping[str, Any] | None = None,
    sign_out_headers: str = "",
    account_actions: str | Iterable[str] = (),
    theme_toggle: bool = True,
    csrf_token: object = "",
) -> dict[str, Any]:
    """Skip link, top bar (brand, menu, theme, who is signed in), main, and a dock on phones.

    ``nav`` holds (label, href) pairs, or (label, href, count[, what the count counts]) for a
    place with new items. ``brand_mark`` is an image shown before the brand (decorative),
    ``brand_note`` a quieter second label (an environment, a host). ``sign_out`` is the URL
    a small POST form signs out at, with the CSRF token; ``sign_out_fields`` adds hidden fields
    (an app's own request token), and ``sign_out_headers`` (a JSON object, e.g. the token's
    header) makes it post through htmx with those headers, the answer replacing the page.
    ``account_actions`` is ac-ui output (one, or a list) shown beside the user, before Sign out.
    """
    items = []
    for entry in nav:
        label, href, *rest = (*entry,) if isinstance(entry, (tuple, list)) else (entry, entry)
        number = rest[0] if rest else None
        counted = rest[1] if len(rest) > 1 else "new"
        items.append(
            {
                "href": safe_url(href, "app_shell nav"),
                "label": require_word(label, "app_shell nav label"),
                "current": current in {href, label},
                "count": _render("count", number, label=counted) if number else "",
            }
        )
    return {
        "content": content,
        "brand": require_word(brand, "app_shell brand"),
        "brand_href": safe_url(brand_href, "app_shell brand_href"),
        "brand_mark": safe_url(brand_mark, "app_shell brand_mark"),
        "brand_note": brand_note,
        "items": items,
        "dock": 0 < len(items) <= 5,  # ruff: ignore[magic-value-comparison] - a dock holds five places at most
        "user": user,
        "sign_out": safe_url(sign_out, "app_shell sign_out"),
        "sign_out_attrs": html_attrs(
            {"hx_post": sign_out, "hx_headers": sign_out_headers, "hx_target": "body", "hx_swap": "outerHTML"}
            if sign_out_headers
            else {}
        ),
        "account_actions": [account_actions] if isinstance(account_actions, str) else list(account_actions),
        "theme_toggle": theme_toggle,
        "hidden_inputs": _hidden_inputs(csrf_token, _hidden_fields(sign_out_fields, {})),
    }


TITLE_SIZES = frozenset({"", "large"})


@component(block=True, example=Example(("3 orders need a decision",), {"lead": "Oldest first."}, ""))
def page_head(content: str, title: str, *, lead: str = "", size: str = "") -> dict[str, Any]:
    """The page's one h1, written as the finding; a lead line; actions on the right.

    ``size="large"`` is the landing-page size (fluid, about 2 to 3rem).
    """
    return {
        "content": content,
        "title": require_word(title, "page_head title"),
        "lead": lead,
        "large": choose(size, TITLE_SIZES, "page_head size") == "large",
    }


@component(block=True, example=Example(("Waiting for review",), {"note": "4 items"}, "<p>Rows</p>"))
def section(content: str, title: str = "", *, note: str = "", id: str = "", size: str = "") -> dict[str, Any]:
    """A titled part of the page; ``size="large"`` is the landing-page title size (fluid, about 1.75 to 2.25rem)."""
    return {
        "content": content,
        "title": title,
        "note": note,
        "id": id or (slugify(title) if title else ""),
        "large": choose(size, TITLE_SIZES, "section size") == "large",
    }


@component(block=True, example=Example((), {"id": "why"}, "<h2>Why Acme</h2><p>Three reasons.</p>"))
def band(content: str, *, id: str = "") -> dict[str, Any]:
    """A full-width part of the page in the theme's band colours (navy's dark band on a light page).

    Text, links, fields and borders inside take the band's colours; in a theme without a band colour
    it is a framed strip of the page. Its content keeps the page's width.
    """
    return {"content": content, "id": id}


@component(block=True, example=Example((), {}, "<p>Content at the page's width.</p>"))
def container(content: str, *, id: str = "") -> dict[str, Any]:
    """The page's content width without the app shell, for a static page whose parts share one width."""
    return {"content": content, "id": id}


@component(block=True, example=Example(("Order views",), {}, '<a class="tab tab-active" href="#">All</a>'))
def tabs(content: str, label: str, *, radio: bool = False) -> dict[str, Any]:
    """Link tabs (each a page) or, with ``radio``, CSS-only tabs holding ``ac_tab_panel`` blocks."""
    return {"content": content, "label": require_word(label, "tabs label"), "radio": radio}


@component(example=Example(("Open",), {"href": "?view=open", "active": True, "count": 4}))
def tab(label: str, *, href: str, active: bool = False, count: object = "", **attrs: Any) -> dict[str, Any]:
    """One link tab inside ``{% ac_tabs %}``; ``active`` marks the page it leads to, ``count`` adds a number."""
    return {
        "label": require_word(label, "tab"),
        "href": safe_url(href, "tab href"),
        "current": active,
        "count": count,
        "attrs": html_attrs(attrs),
    }


@component(block=True, example=Example(("Details",), {"name": "order-tabs", "checked": True}, "<p>Panel</p>"))
def tab_panel(content: str, label: str, *, name: str, checked: bool = False) -> dict[str, Any]:
    """One CSS-only tab and its panel, inside ``{% ac_tabs ... radio=True %}``."""
    return {"content": content, "label": require_word(label, "tab_panel"), "name": name, "checked": checked}


@component(
    block=True,
    example=Example(("Change the delivery day",), {"id": "delivery-dialog"}, "<p>Pick a day.</p>"),
)
def dialog(
    content: str,
    title: str,
    *,
    id: str,
    side: bool = False,
    panel: str = "",
    close: str = "Close",
    **attrs: Any,
) -> dict[str, Any]:
    """A modal dialog (or with ``side`` a side panel); open it with ``data-ui-open="<id>"``.

    With ``panel="<target id>"`` the block sits in an element with that id: an htmx swap into
    it opens the dialog, and closing the dialog empties it, so no stale content shows next time.
    """
    return {
        "content": content,
        "title": require_word(title, "dialog title"),
        "id": id,
        "side": side,
        "panel": panel,
        "close": close,
        "attrs": html_attrs(attrs),
    }


@component(example=Example((), {}))
def walker(*, label: str = "Items that need attention") -> dict[str, Any]:
    """Previous / Next through everything marked ``data-ui-attention`` on the page; hidden when nothing is."""
    return {"label": require_word(label, "walker label")}


@component(example=Example((), {}))
def offline_banner(*, text: str = "You are offline. What you see may be out of date.") -> dict[str, Any]:
    """Shown only while the browser is offline."""
    return {"text": require_word(text, "offline_banner text")}


@component(
    block=True,
    example=Example(
        ("Settings",),
        {"items": [("Delivery", "?s=delivery"), ("Invoices", "?s=invoices")], "current": "?s=delivery"},
        "<p>Pane</p>",
    ),
)
def master_detail(
    content: str, label: str, *, items: Iterable[Any], current: str = "", detail_id: str = ""
) -> dict[str, Any]:
    """A list of places on the left and the chosen one's detail (the block); stacked on phones.

    ``items`` holds (label, href) pairs or (label, href, note). With ``detail_id``, a place loads only
    the detail pane through htmx (the URL is pushed, the place marked current); the plain link stays
    for pages without JS. The endpoint answers with the pane's inner HTML for an htmx request.
    """
    rows = []
    for entry in items:
        text, href, *rest = entry
        rows.append(
            {
                "label": require_word(text, "master_detail item"),
                "href": safe_url(href, "master_detail items"),
                "note": rest[0] if rest else "",
                "current": current in {href, text},
            }
        )
    return {
        "content": content,
        "label": require_word(label, "master_detail label"),
        "items": rows,
        "detail_id": detail_id,
    }


@component(block=True, example=Example(("/orders/live",), {"id": "live-orders"}, "<p>Rows</p>"))
def poll(content: str, url: str, *, id: str, every: int = 10, read_at: str = "") -> dict[str, Any]:
    """A fragment fetched again every ``every`` seconds and morphed in, so the reader's state survives.

    The endpoint answers with the new inner HTML. Needs htmx and idiomorph (``{% ac_ui_head htmx=True %}``).
    """
    if every < 1:
        msg = f"poll every is at least 1 second, not {every!r}"
        raise ComponentError(msg)
    return {
        "content": content,
        "url": safe_url(require_word(url, "poll url"), "poll url"),
        "id": require_word(id, "poll id"),
        "every": every,
        "read_at": read_at,
    }


@component(
    markup=("bulk_action",),
    block=True,
    example=Example(("Office supplies",), {"id": "group-office", "facts": ["7 items", "451.79 EUR"]}, "<p>Rows</p>"),
)
def group(
    content: str,
    title: str,
    *,
    id: str,
    facts: Iterable[Any] = (),
    open: bool = False,
    bulk_action: object = "",
) -> dict[str, Any]:
    """A foldable group of rows: its title and figures in the head, an optional action for the whole group.

    ``bulk_action`` (ac-ui output, e.g. ``{% ac_button "File all" as file_all %}``) sits at the top of
    the body, never in the head, where a button would fold the group. Open groups stay open through a morph.
    """
    return {
        "content": content,
        "title": require_word(title, "group title"),
        "id": require_word(id, "group id"),
        "facts": [str(f) for f in facts],
        "open": open,
        "action": bulk_action,
    }
