---
name: ac-ui
description: One shared UI kit for server-rendered web apps and dashboards — daisyUI 5 on Tailwind CSS v4, prebuilt into one CSS file, with Django template tags (also usable from FastAPI through a standalone engine), a small vanilla JS module and optional SVG charts. No Node, no CDN and no build step in the project. Covers an app shell, page heads, sections, tabs, buttons, confirmations, toasts, notices, badges, forms and a Django form renderer, sign-in with a one-time code, filters, data tables that become cards on phones, key figures, amounts, object cards, a one-item-at-a-time review deck that never moves by itself, charts with their tables, logs, timelines and health lists, in light and dark, and keeps the reader's state through HTMX morph swaps. Use when building or restyling a web page, dashboard, admin or review screen for Django, FastAPI or another Python backend, or when the user wants the same look across projects.
compatibility: Python 3.13+ with Django 5.2+ (Starlette for the FastAPI mount). Needs a current evergreen browser (light-dark(), cascade layers, :has()). The build CLI needs uv; it downloads the pinned Tailwind standalone CLI and daisyUI files on first use.
metadata:
  version: 1.0.1
  subagent_safe: true
---

# ac-ui

A Python package, `ac_ui`, in [`package/`](package/): one template and one
function per component, Django template tags generated from them, the same
components from Python (`ac_ui.render()`) and from FastAPI
(`ac_ui.engine.make_engine()`), and the built CSS and JS. The look is
[daisyUI 5](https://daisyui.com) on Tailwind CSS v4, themed by one block of
`--ui-*` tokens, compiled once in this repository by the pinned Tailwind
standalone CLI into `ac-ui.css`. Projects install files only.

[`catalogue/`](catalogue/) renders every component with made-up "Acme" data;
[README.md](README.md) shows the screenshots CI takes of it.

## When to use

- A new web UI on a Python backend: a dashboard, a review queue, sign-in
  pages, reports with charts, settings, an operations page.
- Restyling a page so it matches the other projects.
- Any "go through these one at a time" flow (documents, photos, records,
  suggestions): use the deck.

Not for: a product with its own design system, or marketing pages.

## How the kit is built

These hold for ac-ui's own components; the tests check them.

1. **One token set.** Colours, fonts and radius live in `build/tokens.css`
   between `tokens:start` and `tokens:end`. The daisyUI theme and the Django
   admin skin only point at those tokens. A project overrides the accent and
   the fonts.
2. **Mobile first.** Usable at 375 px with no sideways scroll; long labels wrap
   or truncate with the full text kept. Checked at 375x812 and 1440x900, light
   and dark.
3. **Never colour alone.** Every status carries a word (the badge refuses to
   render without one) and a glyph; amounts and deltas carry their sign and a
   word for screen readers. Red is only for real faults: an unknown status word
   is neutral.
4. **Nothing moves by itself.** No timers, carousels or auto-advance. The deck
   moves only on input or the app's `deck.next()`; a log follows new lines
   only while the reader is at its end; a polled fragment is morphed, and the
   morph keeps open details and dialogs, checked tabs and edited fields.
5. **State, not logs.** A page says what is true now and what to do next.
   Logs and transcripts belong on drill-down pages.
6. **No network, CSP-safe.** No CDN, web font, icon font or tracker; no inline
   event handlers (`onclick` is refused by the components). The only inline
   script is the optional no-flash theme line, allowed by its hash.
7. **Accessible by default.** 16 px base, nothing under 13 px, 44 px targets
   on touch screens, a visible focus ring, real `<button>`, `<a>`, `<label>`,
   `<details>` and `<dialog>` elements, `prefers-reduced-motion` respected.
8. **Charts keep their data.** Series colours in the fixed order of
   `--ui-chart-1` to `--ui-chart-6`, never a status colour; every chart keeps
   its data table.
9. **Plain words.** Sentence case; buttons say what happens ("Save order");
   errors say what to fix; empty states say what to do next.

## Adopting it (opt-in, per project)

ac-ui is a choice a project makes, not a requirement: a project that has its
own look, or no need for one, simply does not use it. For a project that does
adopt it, this is the advice:

- **Prefer an ac-ui component.** When none fits, build a local one in the
  project, mark it `data-ui-local="<name>"` in its template (or
  `/* ac-ui-local: <name> */` in its CSS), and propose it for ac-ui once it has
  settled. Nothing blocks a local component.
- **Keep colours in one brand file** that sets the `--ui-*` tokens (accent and
  fonts, as a rule), and let the project's own CSS do layout: grids, flex,
  margins.
- **Draw each kind of object the same way everywhere** (an order, a customer),
  so a fact is shown once and a change lands in one place.

Optional checks, each added only if the project wants it:

- The **`ac-ui-check` hook** fails on clear duplication only: a colour outside
  the brand file, or a rule that restyles one of ac-ui's component classes
  (`btn`, `badge`, `card`, `modal`, the `ac-*` extras ...). Placing a component
  (margins, grid placement, alignment) is fine. Local components are listed as
  candidates for ac-ui and never fail.

  ```yaml
  - repo: https://github.com/souliane/skills
    rev: <sha>
    hooks:
      - id: ac-ui-check
        args: [--brand, static/app/brand.css]
  ```

- **A layout audit in the project's end-to-end tests** (recommended):
  `ac_ui.testing.layout_audit(page)` lists sideways scroll, an element wider
  than its box, text drawn over text (only where it shows through a scrolling
  or clipping box), and text squeezed too narrow to read, a scrolling box narrower than its
  narrowest item included, at 375x812 and 1440x900.
- **A markup test**, for a project that wants templates to use the tags only:
  `ac_ui.testing.assert_no_raw_component_markup(paths)`.

## Install

```toml
# pyproject.toml of the project
dependencies = ["ac-ui @ https://github.com/souliane/skills/releases/download/ac-ui-v1.0.1/ac_ui-1.0.1-py3-none-any.whl"]
```

The release wheel, with its hash in the lock; a full commit pin is the
alternative, and a bare `ac-ui` never. For `ac_ui.starlette.mount` (FastAPI,
Starlette), add the extra: `ac-ui[starlette] @ <the same URL>`. Details and
the rebuild command: [`references/adopting.md`](references/adopting.md) § Install and pin.
Every component's parameters: [`references/components.md`](references/components.md)
(generated from the registry).

## Dependencies

- **Python 3.13+ and Django 5.2+**: the only required dependency (tags, templates,
  the standalone engine for FastAPI or anything else).
- **Starlette 0.40+**, optional (`[starlette]` extra): only for `ac_ui.starlette.mount`.
- **In the browser**: nothing from a CDN. ac-ui.css, ac-ui.js and the optional chart
  module ship in the package; htmx and idiomorph ship as pinned copies, loaded with
  `{% ac_ui_head htmx=True %}`. Mermaid is not shipped: a page that draws diagrams
  loads it itself.
- **To build the CSS** (maintainers only): the pinned Tailwind standalone CLI and
  daisyUI files in `build/pins.toml`; no Node.

## Versioning

ac-ui 1.x keeps, until 2.0: the tag names and their parameters, `ac_ui.render()`,
`ac_ui.engine`, the JS exports and events (`references/javascript.md`), the
`data-ui-*` attributes, the `--ui-*` tokens, the `ac-*` class names a page may
use, and the theme names. A change that breaks any of these is 2.0. New
components, parameters, tokens and themes come in minor versions; fixes in
patch versions. Each release's changes: [`CHANGELOG.md`](CHANGELOG.md).

**Django**: add `"ac_ui"` to `INSTALLED_APPS` (and to the template
`builtins` if pages should not `{% load ac_ui %}`), optionally
`FORM_RENDERER = "ac_ui.forms.FormRenderer"`. With staticfiles,
`{% ac_ui_head %}` links the files through `{% static %}`; without it, add
`path("", include("ac_ui.urls"))` and the files are served from the package
at `/ac-ui/<version>/` with a content fingerprint in the URL (open to anonymous
visitors, outside request transactions).

**FastAPI / Starlette**:

```python
from ac_ui.engine import make_engine, render_page
from ac_ui.starlette import mount

mount(app)  # serves /ac-ui/<version>/...
pages = make_engine(dirs=["templates"])  # Django template syntax, ac-ui tags built in
html = render_page(pages, "orders.html", {"orders": orders})
```

**Themes**: `ink` (default), `navy`, `forest`, `sand`, picked with
`{% ac_ui_head theme="navy" %}` or `<html data-ui-theme="navy">`; see
[`references/adopting.md`](references/adopting.md) § Theming.

**Python-held templates** (template strings in code, no HTML files):
`ac_ui.render("badge", "Paid", tone="ok")` returns safe HTML.

**No Python at all**: `./ac-ui/scripts/cli.py vendor <folder> --charts`
copies stamped files, plus `ac-ui-templates.html`: every component's markup as
a `<template>` for `acUi.fill()`, generated from the package, so rows built in
the browser never copy markup by hand.
`./ac-ui/scripts/cli.py check <folder> [<page> ...] --version 1.0.1` fails when
the copy was edited (exit 3 missing, 4 no header, 5 edited, 6 other version);
a file other than ac-ui.css is required only when one of the pages names it
(a static page without behaviour needs no ac-ui.js).

Theming, the page skeleton, Django forms and admin, FastAPI, HTMX and the
Content Security Policy: [`references/adopting.md`](references/adopting.md).

## Components

Each is `{% ac_<name> ... %}` in a template and `ac_ui.render("<name>", ...)`
in Python. Parameters that take HTML (`action`, `alternatives`, `pairs`, `facts`,
`foot`) keep only ac-ui's own output, from a render or `{% ac_... as name %}`;
any other text, marked safe or not, is encoded. Block components close with `{% endac_<name> %}`. Arguments are in
the docstrings in `package/src/ac_ui/components.py`; the catalogue shows each
in use.

| Component | Built on | What it is |
| --- | --- | --- |
| `app_shell` (block) | navbar, menu, dock | Skip link, top bar (brand, menu, signed-in name, theme), main; a dock on phones for up to five places; `account_actions=` (ac-ui output beside the user), and `sign_out_fields=`/`sign_out_headers=` for an app's own request token |
| `page_head` (block) | own | The page's one h1, written as the finding, a lead and the actions |
| `section` (block) | own | A titled band with an optional note |
| `band` (block), `container` (block) | own | A part of the page in the theme's band colours (navy's dark band), and the page's width without the app shell, for static pages |
| `tabs` (block), `tab`, `tab_panel` (block) | tabs | Link tabs, or CSS-only radio tabs |
| `button` | btn | primary, default, ghost, danger, danger-outline (a row action that removes something; its confirm step is solid red); `sm`; `block`; `busy`; `disabled_reason` (always says why); `confirm=` asks first; `post=` posts it through htmx in its own small form, with the request token and `hidden_<name>=` fields; `hx_*`, `data_*`, `aria_*` attributes |
| `button_group` | join | Radio choices (a form field) or submit buttons with `aria-pressed` |
| `confirm` | modal | A form whose button asks in a modal first |
| `phrase` | own | A few words inline: strong, muted, code or a link; a part of a table row |
| `link` | link | A plain link, link-checked; `code=True` sets it as code, `new_tab=True` opens a new tab; a part of a table row |
| `dialog` (block) | modal | A dialog, or with `side=True` a side panel; opened by `data_ui_open="<id>"` |
| `toasts` | toast, alert | Django messages (or pairs) shown as toasts; danger stays until dismissed |
| `notice` (block) | alert | info, ok, warn, danger (danger is an alert, the others a status) |
| `empty_state` | own | What is empty and what to do next |
| `offline_banner` | alert | Shown only while offline |
| `badge` | badge | A word with a tone and glyph; `value`, `href`, `hue` (1-6, a category) |
| `tooltip` (block), `truncate` | tooltip, own | Extra words on hover and focus; a cut label that keeps its full text |
| `field` | input, select, textarea, checkbox | Label, control, "(optional)", hint, error; takes a Django BoundField too |
| `otp_input` | input | One real one-time-code input (paste, autofill, number pad) |
| `upload` | file-input | A file field with image previews, the camera on phones and a computer's webcam; with `action=` it posts the file as multipart through htmx (no raw-body mode: a FastAPI app reads it with python-multipart) |
| `filter_bar` (block) | own | Filters in one row; folded behind a button on phones |
| `filter_chips` | btn | Checkbox chips for a filter form |
| `sign_in` (block) | card | A sign-in card with an error, the fields and links below |
| `table` (block), `cell` (block), `row_detail` (block) | table | Numeric columns, a caption or label, an empty state, sort, sticky head; rows become cards on phones; `header=True` row headers, `code=True` identifiers; a full-width detail row; `foot=` adds a totals row; `primary=` and `code=` name columns; `rows=` writes a large body in one pass (parts per cell, row keys) |
| `key_value` | own | Facts as a description list; `emphasis=` sets a key line (a total) apart; a missing value (`None`) reads as a dash here, in amounts and in `rows=` |
| `stats` (block), `stat` | stat | Key figures, large, with a change and a note |
| `amount`, `delta` | own | Money with the sign in the text; a change with an arrow and a word |
| `object_card` (block), `card_actions` (block) | card | Head with badges, facts, free content (the block), the next action; buttons in `card_actions`; `attention=True`; `clickable=True` makes the whole card the target of its `hx_*` attributes |
| `walker` | join | Previous / Next through everything that needs attention |
| `steps`, `meter`, `timeline`, `pagination` | steps, progress, own, join | A lifecycle rail, a measured amount, what happened, pages |
| `health_list` | own | Status, name, what to do, when |
| `log` | own | A log for drill-downs: follow, wrap, copy |
| `chart` (block), `spark` | ac-ui-charts.js | line, range, bars, stack, from the table inside; a sparkline |
| `deck` (block), `deck_item` (block) | own | One item at a time; filters, jump list, keys, swipe, actions, an end screen with the app's own buttons (`end_actions=`), and a document pane (`doc=`) beside the item |
| `count` | badge | A small number with a word for screen readers; `app_shell` nav items take one as a third value |
| `master_detail` (block) | menu | Places on the left, the chosen one's detail on the right; stacked on phones |
| `board` (block), `board_group` (block), `board_column` (block) | own | Columns of cards, grouped or not, in one sideways scroll; counts, pages ("Next 10"), folding, `open` |
| `range` | input | From and to, for amounts or dates (`<name>_min`, `<name>_max`) |
| `inline_edit` | input, select | One setting saved on change through htmx (a Save button without JS); says whether it differs from the default; `key=` gives each row its own id, `hidden_fields=` (or `hidden_<name>=`) carries an app's own request token |
| `secret_codes`, `qr_figure` | own | One-time recovery codes with Copy; a server-made QR code with its key as text |
| `doc_viewer`, `doc_pages` | own | An image, a PDF link, or pictures of a PDF's pages (loaded when shown); nothing framed |
| `diagram` (block) | own + mermaid | A themed mermaid diagram when the page loads mermaid; readable source otherwise |
| `poll` (block) | htmx | A fragment fetched every few seconds and morphed in, with an optional "read at" line |
| `transcript` | own | Who wrote what and when, for drill-down pages |
| `text` | own | Plain text as written: line breaks kept, long words wrapped |
| `form` (block) | own | A form with hidden values, a non-field error and an optional submit; the token only in POST forms; `optional_note=False` says "All fields are optional." once instead of on every field |
| `group` (block) | details | A foldable group with its figures in the head and an action for the whole group in the body |

## JavaScript

`ac-ui.js` starts itself, survives HTMX swaps and idiomorph morphs, and is
driven by data attributes. Its exports, the attributes, the events and the
morph guard: [`references/javascript.md`](references/javascript.md).

## Building and testing

- `./ac-ui/scripts/cli.py build` compiles `build/input.css` (and `admin.css`)
  with the Tailwind and daisyUI versions in `build/pins.toml`, each checked
  against its SHA-256, into `package/src/ac_ui/static/ac_ui/`. Commit the
  result; CI runs `build --check` and fails when it is not a fresh build.
- `./ac-ui/scripts/cli.py catalogue <folder>` writes the catalogue pages.
- Unit tests (registry, parity of tag, `render()` and engine, rules,
  text handling, forms, assets, build): `uv run pytest tests/ac-ui --no-cov`.
- End-to-end tests (layout audit at 375x812 and 1440x900 in light and dark,
  an accessibility check with axe-core on every catalogue section, deck,
  confirm, theme, toasts, errors, sorting, HTMX survival, no network):
  `uv run --with playwright==1.66.0 pytest tests/ac-ui/test_e2e.py --no-cov -m e2e`.
  With `AC_UI_WRITE_SCREENSHOTS=1` they also write the README screenshots
  (git ignores them; CI publishes them on the `screenshots` branch).

When adding a component: the function in `components.py`, the template in
`templates/ac_ui/`, a row in the table above, a use in the catalogue, an
end-to-end test if it has behaviour. Then rebuild the CSS.
