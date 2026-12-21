# Adopting ac-ui in a project

## Install and pin

Pin the release wheel, built once by CI from the `ac-ui-v<version>` tag and
attached to its GitHub release with its SHA-256:

```toml
dependencies = ["ac-ui @ https://github.com/souliane/skills/releases/download/ac-ui-v1.0.1/ac_ui-1.0.1-py3-none-any.whl"]
```

`uv lock` records the wheel's hash, so an install gets exactly the approved
bytes and nothing is built at install time. An `ac-ui-v*` tag is never moved
or deleted: a change is a new version with a new tag. Compare the hash with the one in
the release notes, or rebuild the same bytes from the tag:
`./ac-ui/scripts/cli.py wheel dist` (it writes `<wheel>.sha256` beside it).

An app without a hash gate may pin a full commit instead (built from source at
install time):

```toml
dependencies = ["ac-ui @ git+https://github.com/souliane/skills@<commit>#subdirectory=ac-ui/package"]
```

Never pin a bare `ac-ui`: that name is not claimed on PyPI, so it could
resolve to someone else's package. Upgrade by changing the URL (or the commit)
and running `uv lock --upgrade-package ac-ui`.

## Page skeleton (Django)

```django
{% load ac_ui %}<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
  <title>Orders</title>
  {% ac_ui_head charts=True htmx=True %}
  <link rel="stylesheet" href="{% static 'app/brand.css' %}">  {# accent and fonts only #}
</head>
<body hx-ext="morph" hx-headers='{"X-CSRFToken": "{{ csrf_token }}"}'>
{% ac_app_shell "Acme" nav=nav current=request.path user=request.user.get_full_name %}
  {% ac_toasts messages %}
  {% ac_page_head "3 orders need a decision" %}{% endac_page_head %}
  ...
{% endac_app_shell %}
</body>
</html>
```

`{% ac_ui_head %}` writes, in this order: the stylesheet, the no-flash theme
line, htmx and idiomorph when `htmx=True` (pinned copies, 0BSD), `ac-ui.js`,
and `ac-ui-charts.js` when `charts=True`. `base="..."` points at another
folder (a CDN-free static host, a catalogue export).

## Theming

The default look, `ink`: white, light grey and black planes, one accent, the
system font stack. Three more named themes change every colour that defines a
look (planes, text, accent, links, highlight, focus ring and, for `navy`, the
app shell's top bar); status and chart colours are shared. Each is checked for
contrast in light and dark.

| Theme | Look | Accent (light / dark) |
| --- | --- | --- |
| `ink` | neutral black, the default | `#1a1a19` / `#f2f2ef` |
| `navy` | a navy top bar and band `#0b1b2b`: text on it white, secondary text light grey `#cdd8e3`, small labels `#6fe3d4`, links `#2dd4bf`; teal accent | `#2dd4bf` (links on the page `#0b6b73` / `#6fe3d4`) |
| `forest` | a deep green with a warm neutral | `#1f5c3f` / `#86c9a1` |
| `sand` | a warm sand with a terracotta accent | `#94452a` / `#e2a07c` |

Secondary text never takes the accent, on the page or on a band (a test checks every theme).
Neutral badges and counts stay in the page's ink and grey in every theme (and
under a project's own accent): they say "no status". The accent is for actions
(primary buttons, the current item); a status takes a tone (`tone="ok"`), a
category a hue (`hue=1` to `6`).

For a static page: `{% ac_container %}` gives the page's width without the app
shell, `{% ac_band %}` a full-width part in the theme's band colours (navy's
dark band; a framed strip in themes without a band colour), and
`size="large"` on `ac_section` or `ac_page_head` the landing-page title size.

Pick one with `{% ac_ui_head theme="navy" %}` (or `assets.head(..., theme="navy")`
from FastAPI), which writes `<meta name="ui-theme" content="navy">`; an unknown
name is refused. A vendored static page sets `<html data-ui-theme="navy">`.

A project can still set its own accent and fonts on top, loaded after
`ac-ui.css`:

```css
:root {
  --ui-accent: light-dark(<light colour>, <dark colour>);
  --ui-on-accent: light-dark(<text on it, light>, <text on it, dark>);
  --ui-font: "Project Sans", system-ui, sans-serif;  /* self-hosted @font-face, no web font service */
  --ui-measure: 45em;  /* 75 x the width of the font's "0" (0.6em here); default 47em */
}
```

The longest line of prose is `--ui-measure`, in em rather than `ch`: `ch` is
measured on whichever font is loaded at that moment, so with
`font-display: swap` some loads keep the fallback font's width.

Keep text on the accent at 4.5:1 or more in both themes. Category hues (for
example the stages of a lifecycle) use `--ui-chart-1` to `--ui-chart-6`,
through `{% ac_badge "Build" hue=2 %}`.

Light and dark follow the OS. `data-theme="light"` or `"dark"` on `<html>`
pins one; `"auto"` follows the OS again. The JS stores the choice under
Django admin's own localStorage key and values (`theme`: `auto`, `light`,
`dark`), so the app and `/admin/` agree.

## Django

- `INSTALLED_APPS += ["ac_ui"]`; optionally
  `TEMPLATES[0]["OPTIONS"]["builtins"] = ["ac_ui.templatetags.ac_ui"]`.
- Forms: `FORM_RENDERER = "ac_ui.forms.FormRenderer"` draws `{{ form }}`
  through the `field` component: label, "(optional)", hint, error,
  `aria-invalid` and `aria-describedby`, and non-field errors as a danger
  notice. A single field: `{% ac_field form.amount %}`. A field's label, help
  text and errors are shown as text, like every value a component writes: a
  link marked with `mark_safe` in `help_text` shows as its characters (put it
  next to the field instead).
- Messages: `{% ac_toasts messages %}`; Django's tags map to tones
  (`error` is danger, `warning` warn, `success` ok).
- Validation errors from an HTMX or fetch call: return
  `form.errors.get_json_data()` with status 422 and call
  `acUi.showErrors(form, body)`.
- Admin: load `ac_ui/ac-ui-admin.css` (`ac_ui.assets.ADMIN_CSS`, for
  `{% static %}` or `assets.asset_url`) after the admin's CSS (override
  `admin/base.html`'s `extrastyle` block), plus the project's accent file.
  It maps the admin's variables onto the same tokens, without preflight or
  daisyUI, so the admin keeps its markup.
- Without staticfiles: `path("", include("ac_ui.urls"))` serves the files from
  the package at `/ac-ui/<version>/` with a one-year cache. A service worker
  that caches the shell lists those URLs and bumps its cache name on upgrade.

## Templates held in Python

A project that keeps its templates as Python strings (a locmem loader, no
HTML files) uses the tags the same way, and `ac_ui.render()` where it builds
HTML in code:

```python
import ac_ui

cell = ac_ui.render("amount", order.total, currency="EUR")
card = ac_ui.render("object_card", order.title, badges=[(order.state, "warn")], content=cell)
```

`content` that is a plain `str` is shown as text; another component's output
(a safe string) is kept as HTML.

## FastAPI and Starlette

```python
from ac_ui.engine import make_engine, render_page
from ac_ui.starlette import mount

app = FastAPI()
mount(app)
pages = make_engine(dirs=[Path(__file__).parent / "templates"])


@app.get("/orders", response_class=HTMLResponse)
def orders() -> str:
    return render_page(pages, "orders.html", {"orders": load_orders()})
```

Templates use Django template syntax with the ac-ui tags built in. When no
Django settings exist, `make_engine` sets minimal ones once (time zones on,
no translations); a Django project's settings are never touched. FastAPI's
422 body (`{"detail": [{"loc": [..., "amount"], "msg": ...}]}`) goes straight
into `acUi.showErrors(form, body)`.

Rows built in the browser come from a server-rendered
`<template data-ui-template="row">` filled with `acUi.fill("row", data)`,
which writes text only: `[data-ui-field]` gets text, `[data-ui-href]` a checked
link, `data-ui-attr="data-id:id"` sets `id`, `title`, `value`, `name`, `alt`,
`data-*` or `aria-*` attributes, and `data-ui-if="key"` / `data-ui-unless="key"`
drop a part. For variants (a tone, a label), keep one template per variant.

## Components built in the browser (no Python)

A page with no Python behind it takes the components' markup from
`ac-ui-templates.html`, which `cli.py vendor` writes next to the other files.
It holds one `<template data-ui-template="ac_<component>">` per component,
generated from the package: the component rendered with the values `fill()`
can change taken from its catalogue example and every other optional value at
its default, plus markers for `fill()`. A test fills each one and compares it
with `render()`, so a fragment never drifts from the component.

- `data-ui-field="title"` marks an element whose whole text is a parameter,
  `data-ui-attr` an attribute holding one (`data-key:key`), `data-ui-href` a
  link, and `data-ui-slot="content"` where a block's content goes (empty).
- A parameter that also feeds an id or a longer text (a section title gives
  the section its id), or a choice (a tone), is not fillable: a required one
  keeps the example's value, an optional one its default (the badge fragment
  is neutral). For a tone or another variant, keep a template of your own.
- Ids in a fragment are the example's. A fragment used more than once on a
  page needs its ids set after `fill()`.

Put the file's templates in the page at build time, or fetch it from the same
origin and pick one:

```js
const doc = new DOMParser().parseFromString(await (await fetch("/static/vendor/ac-ui/ac-ui-templates.html")).text(), "text/html");
const card = acUi.fill(doc.querySelector('template[data-ui-template="ac_object_card"]'), { title: "Order 2001", subtitle: "Acme Ltd" });
list.append(card);
```

`./ac-ui/scripts/cli.py check static/vendor/ac-ui templates/*.html` checks the
copy, and requires each optional file (the theme line, the charts, the
templates) only when one of the given pages names it.

## Large tables

A table of thousands of cells takes its values as `rows` (one list per row,
one value per column) instead of one `{% ac_cell %}` per cell:

```django
{% ac_table "Order|Customer|Status|Total" numeric_columns="Total" rows=rows %}{% endac_table %}
```

The cells are the same, byte for byte, as `ac_cell` writes them, in a fraction
of the time: on a 100,000-cell table about 0.1 s against 0.5 s with one tag per
cell, which is also faster than the same markup written inline.

- **Values.** A value is text, or ac-ui's own output (`{% ac_badge ... as paid %}`);
  any other markup is encoded, as in every other parameter. Several things in
  one cell (a posting toggle and its badge, a link and a description) are a
  list of parts, joined by a space; `phrase` writes the words around them
  (`render("phrase", vendor, strong=True)`, `render("phrase", detail, muted=True)`,
  `code=True`, `href=`). Adding two outputs as strings gives text,
  not markup: use the list.
- **Column plan.** `numeric_columns=`, `primary_column=` (the one column that
  heads each card on a phone) and `code_columns=` (identifiers) name columns,
  as `code_columns="Period|Key"`. The plan applies to the table's `rows` and to
  the `ac_cell` tags inside it alike.
- **Row ids.** A row given as `{"key": loop.pk, "cells": [...]}` gets
  `id="row-<key>"` (the key made an id word; one with no letter or digit is
  refused), for an `hx-target` that swaps the row.

```python
rows = [
    {
        "key": loop.pk,
        "cells": [
            loop.name,
            loop.period,
            render("link", loop.path, loop.url, code=True),
            [
                render("button", "Pause", post=loop.toggle_url, hidden_state="off", hx_target=f"#row-{loop.pk}"),
                render("badge", "Running", tone="ok"),
            ],
        ],
    }
    for loop in loops
]
```

## HTMX

- `{% ac_ui_head htmx=True %}` and `hx-ext="morph"` on `<body>`; poll with
  `{% ac_poll url id="orders" every=10 read_at=now %}...{% endac_poll %}`
  (`hx-trigger="every 10s" hx-swap="morph:innerHTML" hx-sync="this:drop"`);
  the endpoint answers with the new inner HTML.
- The morph guard keeps what belongs to the reader: open `<details>` and
  `<dialog>`, checked radio tabs and toggles, the focused field's value, any
  field edited since the last submit, and everything inside `data-ui-keep`.
  A whole element the server must not touch takes `hx-preserve` and an `id`.
- Keep `data-key` on deck items stable, so the reader's place follows the item.
- A side panel loaded on demand: `{% ac_dialog "Detail" id="drawer" side=True panel="drawer-body" %}`
  and `hx-target="#drawer-body"` on what opens it; the swap opens the panel,
  closing it empties it. A whole `object_card` can be the trigger
  (`clickable=True hx_get=...`); its own links and buttons keep their clicks.
- Send the CSRF token for every request with `hx-headers` on `<body>`.
- A button that changes one thing (a toggle in each row): `{% ac_button "Pause"
  post=url hidden_state="off" hx_target="#row-7" %}` writes its own small form
  (the request token from the page's context, the hidden fields) and posts it
  through htmx; `confirm=` asks first, as on any button. `hidden_<name>=value`
  is how a template gives hidden fields to `ac_button`, `ac_form` and
  `ac_inline_edit` (a mapping, `hidden_fields={...}`, from Python); a name is a
  field-name word and never becomes an attribute.
- Error answers: htmx does not swap a 4xx answer. With
  `{% ac_ui_head htmx=True swap_errors=True %}` (or `assets.head(..., swap_errors=True)`),
  a 400 or 422 answer is swapped in (a form shown again with its errors) and
  5xx answers stay errors. It is htmx configuration in the same meta, no script.
- An `inline_edit` in each row of a table takes the row's key (`key=order.pk`),
  so every control has its own id. An app without Django's CSRF token sends its
  own with `hidden_fields={"request_token": token}` (posted with and without JS) or
  `hx_headers='{"X-Request-Token": "..."}'` (a JSON object).

## Content Security Policy

A strict policy works as is: `default-src 'self'; img-src 'self' blob:;
style-src 'self'; script-src 'self'`, plus either the hash of the no-flash line
(`ac_ui.assets.NOFLASH_CSP`), or `{% ac_ui_head noflash="file" %}`, which loads
the same line from `ac-ui-theme.js` and needs no hash. The stylesheet uses no
`data:` image (daisyUI's noise texture is off, and ac-ui draws its own spinner
and tooltip), htmx is told not to add its inline indicator style nor to evaluate
anything (`allowEval: false`; `hx-vals` must be a JSON object), and the
components refuse inline handlers and `style` attributes. `blob:` is only for
upload previews. The end-to-end tests run every catalogue page under this
policy and fail on any report. ac-ui does not load mermaid: a page that wants
drawn diagrams loads it itself. A themed mermaid diagram carries its own
`<style>`, which needs `style-src 'unsafe-inline'` on that page only.

## Caching

Files served by `ac_ui.urls` or `ac_ui.starlette` carry a fingerprint of their
bytes in the URL (`?v=<sha8>`), so a year of `immutable` caching is safe: a new
build is a new URL. A site whose middleware adds `no-store` to every answer
turns that off; it costs a download per page and nothing else.

## Browser colour (theme-color)

`<meta name="theme-color">` and a web app manifest's `theme_color` need a
literal colour. Write the light accent there, next to the brand file that sets
`--ui-accent`, and change both together; the `ac-ui-check` hook does not read
HTML `<meta>` content or JSON, so it does not flag them.

## Optional checks in the project

Each is opt-in. The `ac-ui-check` hook is described in SKILL.md; the two test
helpers below are for projects that want them.

```python
from ac_ui.testing import assert_layout_ok, assert_no_raw_component_markup, layout_audit


def test_pages_use_the_components():
    assert_no_raw_component_markup(Path("templates").rglob("*.html"))


def test_orders_page_at_375(page):  # a Playwright page
    page.set_viewport_size({"width": 375, "height": 812})
    page.goto(url)
    assert layout_audit(page) == []


def test_orders_page_on_a_laptop(page):
    page.set_viewport_size({"width": 1440, "height": 900})
    page.goto(url)
    assert_layout_ok(page, "orders at 1440", scope="main")  # fails listing every finding
```

`layout_audit` lists sideways scroll, an element wider than its box, text
drawn over text, a truncated label without its full text, and text squeezed
too narrow to read: a heading, paragraph, label or cell narrower than about 8
characters of its font while its text is longer, text set one letter per
line, or a box that scrolls on purpose narrower than its narrowest item.
Text counts as drawn over text only in the part a scrolling or clipping box
lets through. An
element that scrolls on purpose carries `data-scroll`; one meant to be that
narrow carries `data-ui-narrow`.

## Utilities

The bundle keeps a short list of layout utilities (`flex`, `grid`,
`grid-cols-*`, `gap-*`, `p*-*`, `m*-*`, `w-full`, `hidden`, `sr-only`, with
`sm:`, `md:` and `lg:`), listed in `build/input.css`. A project that needs
more runs the same pinned Tailwind CLI on its own input that imports
ac-ui's, or asks for the class to be added to the list.
