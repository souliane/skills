"""Checks for consumer test suites: page layout in a real browser, and no raw component markup in templates.

``layout_audit(page)`` takes a Playwright page (sync API) and lists what a
reader would see break: the page scrolling sideways, an element wider than its
box, text drawn over other text (inside a scrolling or clipping box, only the
part that shows counts), a truncated label without its full text, and text
squeezed into a box too narrow to read (a heading, paragraph, label or cell
narrower than 8 characters of its font whose longer text wraps there, text set
one letter per line, or a ``data-scroll`` box narrower than its narrowest item).
Mark an element meant to be that narrow with ``data-ui-narrow``.

``assert_no_raw_component_markup(templates)`` fails when a project template
writes component markup (``class="btn``, ``<table``, ``<dialog`` ...) instead of
using the ac-ui tag that owns it.
"""

import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

_AUDIT = """async (scope) => {
    await document.fonts.ready;
    const root = document.querySelector(scope);
    const viewport = document.documentElement.clientWidth;
    const classes = (el) => (typeof el.className === 'string' && el.className.trim())
        ? '.' + el.className.trim().split(/\\s+/).join('.') : '';
    const describe = (el) => el.tagName.toLowerCase() + (el.id ? '#' + el.id : '') + classes(el);
    const visuallyHidden = (el) => {
        for (let node = el; node && node !== root; node = node.parentElement) {
            const box = node.getBoundingClientRect();
            if (box.width <= 2 && box.height <= 2 && getComputedStyle(node).overflow === 'hidden') { return true; }
        }
        return false;
    };
    const overlay = (el) => {
        for (let node = el; node && node !== root; node = node.parentElement) {
            if (['fixed', 'sticky'].includes(getComputedStyle(node).position)) { return true; }
        }
        return false;
    };
    const hidden = (el) => {
        const style = getComputedStyle(el);
        return style.visibility === 'hidden' || style.display === 'none'
            || (el.checkVisibility && !el.checkVisibility({ contentVisibilityAuto: true })) || visuallyHidden(el);
    };
    const invisible = (el) => {
        const box = el.getBoundingClientRect();
        return box.width <= 2 || box.height <= 2 || hidden(el);
    };
    const narrowOnPurpose = (el) => el.closest('[data-ui-narrow]');
    const textOf = (el) => el.textContent.replace(/\\s+/g, ' ').trim();
    const clippedBy = (el) => {
        const clip = { left: -Infinity, top: -Infinity, right: Infinity, bottom: Infinity };
        for (let node = el; node && node !== document.documentElement; node = node.parentElement) {
            const style = getComputedStyle(node);
            if (style.overflowX === 'visible' && style.overflowY === 'visible') { continue; }
            const box = node.getBoundingClientRect();
            clip.left = Math.max(clip.left, box.left);
            clip.top = Math.max(clip.top, box.top);
            clip.right = Math.min(clip.right, box.right);
            clip.bottom = Math.min(clip.bottom, box.bottom);
        }
        return clip;
    };
    const found = {
        page: document.documentElement.scrollWidth - viewport, elements: [], untitled: [], overlaps: [], squeezed: [],
    };
    const TEXT_BOXES = 'h1, h2, h3, h4, h5, h6, p, label, legend, td, th, dt, dd, li, figcaption';
    const em = (el) => parseFloat(getComputedStyle(el).fontSize) || 16;
    const contentWidth = (el) => {
        const style = getComputedStyle(el);
        return el.clientWidth - parseFloat(style.paddingLeft) - parseFloat(style.paddingRight);
    };
    /* How many lines the text of an element takes: its line boxes, told apart by their top. */
    const lineCount = (el) => {
        const range = document.createRange();
        range.selectNodeContents(el);
        const tops = [];
        for (const rect of range.getClientRects()) {
            if (rect.width < 1 || rect.height < 1) { continue; }
            if (!tops.some((top) => Math.abs(top - rect.top) < rect.height / 2)) { tops.push(rect.top); }
        }
        return tops.length;
    };
    for (const el of root.querySelectorAll(TEXT_BOXES)) {
        if (narrowOnPurpose(el) || el.closest('.skip-link, .ac-skip') || invisible(el)) { continue; }
        const text = textOf(el);
        const chars = 8;
        /* Squeezed: a narrow box whose text wraps. Text that fits on one line is never squeezed. */
        if (text.length > chars && contentWidth(el) < chars * 0.5 * em(el) && lineCount(el) > 1) {
            found.squeezed.push({ where: describe(el), width: Math.round(contentWidth(el)), text: text.slice(0, 30) });
        }
    }
    /* A box that scrolls on purpose still shows its narrowest item, even squeezed below what `invisible` skips. */
    const widthOf = (el) => el.getBoundingClientRect().width;
    for (const box of root.querySelectorAll('[data-scroll]')) {
        const items = [...box.querySelectorAll('li, a, button, th')].filter((item) => !hidden(item));
        if (narrowOnPurpose(box) || hidden(box) || !items.length) { continue; }
        const narrowest = items.reduce((a, b) => (widthOf(b) < widthOf(a) ? b : a));
        if (box.clientWidth < widthOf(narrowest) - 1) {
            const text = textOf(narrowest).slice(0, 30);
            found.squeezed.push({ where: describe(box), width: Math.round(box.clientWidth), text });
        }
    }
    for (const el of root.querySelectorAll('*')) {
        if (el.closest('.skip-link, .ac-skip') || invisible(el)) { continue; }
        if (el.matches('[data-scroll]')) {
            const reach = el.getBoundingClientRect().right - viewport;
            if (reach > 1) { found.elements.push({ where: describe(el), by: reach }); }
            continue;
        }
        if (el.matches('input, textarea, select')) { continue; }
        const style = getComputedStyle(el);
        if (style.textOverflow === 'ellipsis' && style.overflowX === 'hidden') {
            /* shortened on purpose: fine when its title holds the whole text */
            if (el.scrollWidth > el.clientWidth + 1 && !(el.getAttribute('title') || '').trim()) {
                found.untitled.push(describe(el));
            }
            continue;
        }
        const by = el.scrollWidth - el.clientWidth;
        if (by > 1 && getComputedStyle(el).display !== 'inline') { found.elements.push({ where: describe(el), by }); }
        if (el.matches('[data-truncate]') && !(el.getAttribute('title') || '').trim()) {
            found.untitled.push(describe(el));
        }
    }
    const boxes = [];
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    while (walker.nextNode()) {
        const node = walker.currentNode;
        const owner = node.parentElement;
        if (!node.textContent.trim() || !owner) { continue; }
        if (owner.closest('.skip-link, .ac-skip, script, style, noscript')) { continue; }
        if (invisible(owner) || overlay(owner)) { continue; }
        const clip = clippedBy(owner);
        const range = document.createRange();
        range.selectNodeContents(node);
        const letters = node.textContent.replace(/\\s+/g, '');
        if (letters.length >= 4 && !narrowOnPurpose(owner)) {
            const narrowLines = [...range.getClientRects()].filter((r) => r.width > 0 && r.width < 0.9 * em(owner));
            if (narrowLines.length >= 3) {
                found.squeezed.push({ where: describe(owner), width: Math.round(narrowLines[0].width),
                    text: letters.slice(0, 30), letters: true });
            }
        }
        for (const box of range.getClientRects()) {
            /* Only the part a scrolling or clipping box lets through can overlap other text. */
            const seen = {
                left: Math.max(box.left, clip.left), right: Math.min(box.right, clip.right),
                top: Math.max(box.top, clip.top), bottom: Math.min(box.bottom, clip.bottom),
            };
            if (seen.right - seen.left >= 2 && seen.bottom - seen.top >= 2) { boxes.push({ node, box: seen }); }
        }
    }
    boxes.sort((a, b) => a.box.top - b.box.top);
    for (let i = 0; i < boxes.length; i += 1) {
        for (let j = i + 1; j < boxes.length && boxes[j].box.top < boxes[i].box.bottom; j += 1) {
            if (boxes[i].node === boxes[j].node) { continue; }
            const [a, b] = [boxes[i].box, boxes[j].box];
            const width = Math.min(a.right, b.right) - Math.max(a.left, b.left);
            const height = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
            if (width > 1 && height > 1 && width * height > 4) {
                found.overlaps.push({
                    first: boxes[i].node.textContent.trim().slice(0, 40),
                    second: boxes[j].node.textContent.trim().slice(0, 40),
                    area: Math.round(width * height),
                });
            }
        }
    }
    return found;
}"""


@dataclass(frozen=True, slots=True)
class LayoutFinding:
    kind: str
    detail: str


def layout_audit(page: Any, scope: str = "body") -> list[LayoutFinding]:
    """What breaks the layout of what sits under ``scope`` on the open page (empty when nothing does)."""
    measured = page.evaluate(_AUDIT, scope)
    found = []
    if measured["page"] > 0:
        found.append(LayoutFinding("page-scrolls-sideways", f"{measured['page']}px wider than the viewport"))
    found.extend(
        LayoutFinding("overflow", f"{item['where']} is {item['by']:.0f}px wider than its box")
        for item in measured["elements"]
    )
    found.extend(
        LayoutFinding("untitled-truncation", f"{where} cuts text and carries no title")
        for where in measured["untitled"]
    )
    found.extend(
        LayoutFinding("overlap", f"{item['first']!r} over {item['second']!r} by {item['area']}px\u00b2")
        for item in measured["overlaps"]
    )
    found.extend(
        LayoutFinding(
            "one-letter-per-line" if item.get("letters") else "squeezed",
            f"{item['where']} is {item['width']}px wide for {item['text']!r}",
        )
        for item in measured.get("squeezed", [])
    )
    return found


def assert_layout_ok(page: Any, where: str, scope: str = "body") -> None:
    """Fail when ``layout_audit`` finds anything in ``scope``, listing every finding under ``where``."""
    if found := layout_audit(page, scope):
        lines = "\n".join(f"  {finding.kind}: {finding.detail}" for finding in found)
        msg = f"{where} breaks its layout:\n{lines}"
        raise AssertionError(msg)


# Markup that only an ac-ui component may write, and the tag to use instead.
RAW_MARKUP: Mapping[str, str] = {
    'class="btn': "ac_button",
    'class="badge': "ac_badge",
    'class="alert': "ac_notice",
    'class="card': "ac_object_card",
    'class="tabs': "ac_tabs",
    'class="stats': "ac_stats",
    "<table": "ac_table",
    "<dialog": "ac_dialog",
}
_TAG = re.compile(r"\{%.*?%\}", re.DOTALL)


def raw_component_markup(sources: Mapping[str, str], homes: Mapping[str, Iterable[str]] | None = None) -> list[str]:
    """Each template that writes markup an ac-ui tag owns. ``homes`` allows a markup in named templates."""
    allowed = {markup: set(names) for markup, names in (homes or {}).items()}
    found = []
    for name, source in sorted(sources.items()):
        text = _TAG.sub("", source)
        found.extend(
            f"{name}: writes {markup!r}; use {{% {tag} %}}, or allow this template in `homes`"
            for markup, tag in RAW_MARKUP.items()
            if markup in text and name not in allowed.get(markup, set())
        )
    return found


def assert_no_raw_component_markup(
    templates: Iterable[str | Path] | Mapping[str, str], homes: Mapping[str, Iterable[str]] | None = None
) -> None:
    """Fail when a template writes component markup by hand. Takes paths, or a name-to-source mapping."""
    sources: dict[str, str] = (
        {str(name): str(text) for name, text in templates.items()}
        if isinstance(templates, Mapping)
        else {str(path): Path(path).read_text(encoding="utf-8") for path in templates}
    )
    if found := raw_component_markup(sources, homes):
        raise AssertionError("\n".join(found))
