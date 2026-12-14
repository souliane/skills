"""Objects: cards, boards, documents and diagrams."""

from collections.abc import Iterable, Mapping
from html import unescape
from typing import Any

from django.utils.text import slugify

from ac_ui.components._markup import HUE_CLASSES, _badges, _fact_pairs, _render, format_number
from ac_ui.registry import NEW_TAB, ComponentError, Example, choose, component, html_attrs, require_word, safe_url


@component(
    markup=("facts",),
    block=True,
    example=Example(
        ("Order 1042",),
        {
            "subtitle": "Acme Ltd",
            "badges": [("Waiting", "warn")],
            "facts": [("Total", "1,240.50 EUR")],
            "next": "Confirm the delivery day",
        },
        "",
    ),
)
def object_card(
    content: str,
    title: str,
    *,
    href: str = "",
    subtitle: str = "",
    badges: Iterable[Any] = (),
    facts: Iterable[Any] | Mapping[str, Any] = (),
    next: str = "",
    attention: bool = False,
    clickable: bool = False,
    **attrs: Any,
) -> dict[str, Any]:
    """One object: head with badges, key facts, the block (free content), the next action.

    Put the card's buttons in ``{% ac_card_actions %}...{% endac_card_actions %}`` inside the block.
    ``attention`` puts the card on the walker's Previous / Next path. ``clickable`` makes the whole
    card the click target of its ``hx_*`` attributes (and Enter when focused); a click on a link,
    button or field inside it does not reach the card's request.
    """
    return {
        "content": content,
        "title": require_word(title, "object_card title"),
        "href": safe_url(href, "object_card href"),
        "subtitle": subtitle,
        "badges": _badges(badges),
        "facts": _render("key_value", fact_pairs) if (fact_pairs := _fact_pairs(facts)) else "",
        "next": next,
        "attention": attention,
        "clickable": clickable,
        "attrs": html_attrs(attrs),
    }


@component(block=True, example=Example((), {}, "<button>Open</button>"))
def card_actions(content: str) -> dict[str, Any]:
    """The row of buttons at the foot of an ``object_card``."""
    return {"content": content}


@component(block=True, example=Example(("Building",), {"hue": 2}, "<p>Columns</p>"))
def board_group(content: str, title: str, *, hue: int = 0) -> dict[str, Any]:
    """A named group of columns inside a ``board``; every group sits in the board's one sideways scroll."""
    if hue and hue not in HUE_CLASSES:
        msg = f"board_group hue is 1 to 6, not {hue!r}"
        raise ComponentError(msg)
    return {"content": content, "title": require_word(title, "board_group title"), "hue": HUE_CLASSES.get(hue, "")}


@component(block=True, example=Example(("Orders by stage",), {}, ""))
def board(content: str, label: str) -> dict[str, Any]:
    """Columns of cards side by side; the board scrolls sideways on phones."""
    return {"content": content, "label": require_word(label, "board label")}


@component(block=True, example=Example(("Packed",), {"count": 2}, "<p>Card</p>"))
def board_column(
    content: str,
    title: str,
    *,
    count: object = None,
    collapsed: bool = False,
    hue: int = 0,
    prev_href: str = "",
    next_href: str = "",
    page_size: int = 0,
    open: bool = False,
    empty: str = "Nothing here.",
    **attrs: Any,
) -> dict[str, Any]:
    """One column of a board, with its count, optional pages, and folded when ``collapsed``.

    ``open`` starts a collapsed column unfolded (when the reader paged into it); with ``page_size``
    the page links say "Previous 10" and "Next 10". Other attributes (``data_*``, ``id``) go on the column.
    """
    if hue and hue not in HUE_CLASSES:
        msg = f"board_column hue is 1 to 6, not {hue!r}"
        raise ComponentError(msg)
    return {
        "content": content,
        "title": require_word(title, "board_column title"),
        "id": f"col-{slugify(title)}",
        "count": "" if count is None else _render("count", count, label="items"),
        "count_text": "" if count is None else format_number(count, 0),
        "collapsed": collapsed,
        "hue": HUE_CLASSES.get(hue, ""),
        "prev_href": safe_url(prev_href, "board_column prev_href"),
        "next_href": safe_url(next_href, "board_column next_href"),
        "page_size": format_number(page_size, 0) if page_size else "",
        "open": open,
        "empty": empty,
        "attrs": html_attrs(attrs),
    }


DOC_KINDS = frozenset({"image", "pdf", "pages"})


@component(example=Example(("slip.png",), {"title": "Delivery slip"}))
def doc_viewer(
    url: str, *, title: str, kind: str = "image", pages: Iterable[str] | str = (), total: int = 0
) -> dict[str, Any]:
    """A document in the page, with a link that opens it alone. Nothing is framed (no object, no iframe).

    ``kind="image"`` shows the picture. ``kind="pdf"`` shows a link that opens the PDF. ``kind="pages"``
    shows pictures of the first pages, one under the other, each opening full size: ``pages`` is a
    list of picture URLs, or one URL the pictures are fetched from (through htmx, when the viewer comes
    into view; it answers with ``{% ac_doc_pages %}``). ``total`` is the PDF's page count.
    """
    chosen = choose(kind, DOC_KINDS, "doc_viewer kind")
    lazy = pages if isinstance(pages, str) else ""
    return {
        "url": safe_url(require_word(url, "doc_viewer url"), "doc_viewer url"),
        "title": require_word(title, "doc_viewer title"),
        "kind": chosen,
        "lazy": safe_url(lazy, "doc_viewer pages"),
        "new_tab": html_attrs(NEW_TAB),
        "pages": "" if lazy or chosen != "pages" else _render("doc_pages", pages, url=url, total=total),
    }


@component(example=Example((["page-1.png", "page-2.png"],), {"url": "slip.pdf", "total": 5}))
def doc_pages(pictures: Iterable[str], *, url: str, total: int = 0) -> dict[str, Any]:
    """Pictures of a PDF's first pages, each opening full size, and "n more pages: open the PDF"."""
    shown = [safe_url(p, "doc_pages pictures") for p in pictures]
    more = max(total - len(shown), 0)
    return {
        "pictures": [(n, p) for n, p in enumerate(shown, start=1)],
        "url": safe_url(url, "doc_pages url"),
        "more": f"{more} more page{'s' if more != 1 else ''}" if more else "",
        "new_tab": html_attrs(NEW_TAB),
    }


@component(block=True, example=Example(("Order lifecycle",), {}, "graph LR; Placed-->Paid-->Packed"))
def diagram(content: str, title: str, *, sub: str = "") -> dict[str, Any]:
    """A mermaid diagram from the source in the block, drawn in the token colours when the page loads mermaid.

    ac-ui does not load mermaid: the page does (a deferred script is fine). The drawing waits until
    it is visible and has a width (a closed panel draws when it opens); the source is also there as
    text, behind "The diagram as text", for screen readers and pages without mermaid.
    """
    # The block arrives as HTML (template output, or render()'s encoded text); the template encodes
    # the source once, so decode it here rather than encode it twice ("-->" must stay "-->").
    return {"source": unescape(str(content)).strip(), "title": require_word(title, "diagram title"), "sub": sub}
