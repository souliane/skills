# Components

Generated from the component registry by `./ac-ui/scripts/cli.py docs`; do not edit by hand.
Every component is a Django tag (`{% ac_<name> ... %}`, a block ends with `{% endac_<name> %}`)
and `ac_ui.render("<name>", ...)`. Extra keyword arguments, where a component takes them, pass
through the attribute allow-list (`hx_*`, `aria_*`, `data_*` and a few plain names).

## Actions

Things the reader does: buttons (also posting ones), links, phrases, button groups, confirm.

### `button` (tag: `{% ac_button %}`)

A button or a link that looks like one. Disabled always says why.

``opens`` is the id of a dialog it opens; ``deck_action`` and ``shortcut`` (one key) make it an
answer of a deck. ``post`` makes it a submit button in its own small form that posts there
through htmx (``hx-post``), with the request token and the hidden fields (``hidden_fields=`` or
``hidden_<name>=``); ``hx_*`` attributes then go on that form, the others on the button.
``hidden=True`` is the HTML attribute, as on every component.
``confirm`` asks first, there too.

| Parameter | Type | Default |
| --- | --- | --- |
| `label` | `str` | required |
| `kind` | `str` | `'default'` |
| `size` | `str` | `''` |
| `block` | `bool` | `False` |
| `type` | `str` | `'button'` |
| `href` | `str` | `''` |
| `busy` | `bool` | `False` |
| `disabled_reason` | `str` | `''` |
| `pressed` | `bool \| None` | `None` |
| `joined` | `bool` | `False` |
| `confirm` | `str` | `''` |
| `confirm_body` | `str` | `''` |
| `opens` | `str` | `''` |
| `deck_action` | `str` | `''` |
| `shortcut` | `str` | `''` |
| `post` | `str` | `''` |
| `hidden_fields` | `Mapping[str, Any] \| None` | `None` |
| `csrf_token` (from the page's context) | `object` | `''` |
| `**attrs` | `Any` | attributes |

### `button_group` (tag: `{% ac_button_group %}`)

Joined choices: radios (a form field, no JS), or with ``submits`` buttons that post their value.

An option may be (value, label, {attrs}) to give its own button ``hx_post``, ``hx_vals`` and the
like (with ``submits``). The choices wrap onto more lines on a narrow screen.

| Parameter | Type | Default |
| --- | --- | --- |
| `label` | `str` | required |
| `options` | `Iterable[Any] \| str` | required |
| `current` | `str` | `''` |
| `name` | `str` | required |
| `submits` | `bool` | `False` |
| `**attrs` | `Any` | attributes |

### `confirm` (tag: `{% ac_confirm %}`)

A POST form whose button asks first (in a daisyUI modal, no inline script).

A confirmed action changes state, so it always posts, with the CSRF token.

| Parameter | Type | Default |
| --- | --- | --- |
| `label` | `str` | required |
| `question` | `str` | required |
| `action` | `str` | required |
| `body` | `str` | `''` |
| `kind` | `str` | `'primary'` |
| `csrf_token` (from the page's context) | `object` | `''` |

### `link` (tag: `{% ac_link %}`)

A plain link; ``code`` sets its text as code (a path, a key), ``new_tab`` opens it in a new tab.

Usable as a part of a table row (``rows=``); ``href`` is link-checked like every other.

| Parameter | Type | Default |
| --- | --- | --- |
| `text` | `str` | required |
| `href` | `str` | required |
| `code` | `bool` | `False` |
| `new_tab` | `bool` | `False` |
| `**attrs` | `Any` | attributes |

### `phrase` (tag: `{% ac_phrase %}`)

A few words inline: ``strong``, ``muted`` (secondary), ``code``, or a link (``href``).

``nowrap`` keeps the words on one line (a date, an amount with its unit). ``datetime`` (ISO
8601) makes the words a ``<time>`` that does not break either, for a date as text:
``phrase("30 Nov 2026, 09:12 UTC", datetime="2026-11-30T09:12Z")``.
For a part of a table cell (``rows=``): ``[phrase(vendor, strong=True), phrase(detail, muted=True)]``.
``text`` is the block of text as written, with its line breaks.

| Parameter | Type | Default |
| --- | --- | --- |
| `value` | `object` | required |
| `strong` | `bool` | `False` |
| `muted` | `bool` | `False` |
| `code` | `bool` | `False` |
| `href` | `str` | `''` |
| `nowrap` | `bool` | `False` |
| `datetime` | `str` | `''` |

## Charts

Charts drawn from their tables, and sparklines.

### `chart` (block: `{% ac_chart %}`)

A chart drawn by ac-ui-charts.js from the table in the block, which stays as its data view.

``range`` reads 3 value columns (low, median, high: one band) or 5 (two bands), plus an optional
last "actual" column. ``stack`` draws at most ``CHART_MAX_SERIES`` parts and folds the rest into
one part named ``other``, so every share is of the whole.

| Parameter | Type | Default |
| --- | --- | --- |
| `kind` | `str` | required |
| `title` | `str` | required |
| `sub` | `str` | `''` |
| `unit` | `str` | `''` |
| `decimals` | `int \| None` | `None` |
| `zero` | `bool` | `True` |
| `inner` | `str` | `''` |
| `outer` | `str` | `''` |
| `other` | `str` | `'Other'` |

### `spark` (tag: `{% ac_spark %}`)

A tiny trend line for a stat tile; ``label`` says what it shows.

| Parameter | Type | Default |
| --- | --- | --- |
| `values` | `str \| Iterable[object]` | required |
| `label` | `str` | required |

## Data

Figures and text: key-value lists, key figures, amounts, deltas, text, pagination, codes.

### `amount` (tag: `{% ac_amount %}`)

Money with tabular figures, the sign in the text and the currency after it; ``None`` shows a dash.

| Parameter | Type | Default |
| --- | --- | --- |
| `value` | `object` | required |
| `currency` | `str` | `''` |
| `decimals` | `int` | `2` |
| `signed` | `bool` | `False` |

### `delta` (tag: `{% ac_delta %}`)

A change with an arrow, a sign and a word for screen readers; colour only repeats them.

| Parameter | Type | Default |
| --- | --- | --- |
| `value` | `object` | required |
| `unit` | `str` | `''` |
| `better` | `str` | `'up'` |
| `decimals` | `int \| None` | `None` |

### `key_value` (tag: `{% ac_key_value %}`)

Facts as a description list; values may be other components' output (a missing one shows a dash).

``numeric`` lines the values up on the right with tabular figures, key and value on one row.
``emphasis`` names the key of the line that sums the others up (a total), set apart in bold.

| Parameter | Type | Default |
| --- | --- | --- |
| `pairs` | `Iterable[Any] \| Mapping[str, Any]` | required |
| `numeric` | `bool` | `False` |
| `emphasis` | `str` | `''` |

### `pagination` (tag: `{% ac_pagination %}`)

Previous, a few page numbers, next. Phones keep the current page and the arrows.

| Parameter | Type | Default |
| --- | --- | --- |
| `page` | `int` | required |
| `page_count` | `int` | required |
| `href` | `str` | `'?page={n}'` |
| `label` | `str` | `'Pages'` |

### `qr_figure` (tag: `{% ac_qr_figure %}`)

A QR code the server drew as SVG, with the same key as text for people who cannot scan.

| Parameter | Type | Default |
| --- | --- | --- |
| `svg` | `object` | required |
| `secret` | `str` | required |
| `label` | `str` | `'Scan this code with your authenticator app.'` |

### `secret_codes` (tag: `{% ac_secret_codes %}`)

One-time codes to keep, with a Copy button; each works once.

| Parameter | Type | Default |
| --- | --- | --- |
| `codes` | `Iterable[str]` | required |
| `label` | `str` | `'Recovery codes'` |
| `id` | `str` | `'recovery-codes'` |

### `stat` (tag: `{% ac_stat %}`)

One key figure, large, with its label, an optional change and a note.

| Parameter | Type | Default |
| --- | --- | --- |
| `label` | `str` | required |
| `value` | `object` | required |
| `unit` | `str` | `''` |
| `decimals` | `int \| None` | `None` |
| `delta` | `object` | `None` |
| `delta_unit` | `str` | `''` |
| `better` | `str` | `'up'` |
| `note` | `str` | `''` |

### `stats` (block: `{% ac_stats %}`)

A row of ``ac_stat`` tiles that wraps on phones.

### `text` (tag: `{% ac_text %}`)

Plain text as written: line breaks kept, long lines and words wrapped, never markup.

| Parameter | Type | Default |
| --- | --- | --- |
| `value` | `object` | required |
| `label` | `str` | `''` |

### `truncate` (tag: `{% ac_truncate %}`)

A label cut to its box after ``max_lines`` lines; the full text stays in the title and for screen readers.

| Parameter | Type | Default |
| --- | --- | --- |
| `text` | `str` | required |
| `max_lines` | `int` | `1` |

## Deck

The one-item-at-a-time review deck.

### `deck` (block: `{% ac_deck %}`)

One item at a time; moves only on the reader's input or the app's ``deck.next()``.

``actions`` are (name, label[, kind[, key]]); a key answers from the keyboard. A ``deck_item``
may bring its own actions instead. ``start`` opens on that item's key; ``remember=False`` does
not resume the reader's last spot. ``end_after_last`` shows the end screen after the last item
(Next past it), with a tally of the outcomes the app recorded (``deck.outcome(key, word)``) and
a Back button. ``end_actions`` are the app's own buttons on the end screen (ac-ui output, one or
a list: ``{% ac_button "Go through the skipped" deck_action="skipped" as again %}``); a
``deck_action`` there reports ``ui:deck-action`` with no item. ``escape`` is where Esc leads
(a URL).

| Parameter | Type | Default |
| --- | --- | --- |
| `name` | `str` | required |
| `label` | `str` | required |
| `filters` | `Iterable[Any]` | `()` |
| `actions` | `Iterable[Any]` | `()` |
| `empty` | `str` | `'Nothing left in this filter.'` |
| `end_title` | `str` | `'All done'` |
| `end_text` | `str` | `''` |
| `end_after_last` | `bool` | `False` |
| `end_actions` | `Iterable[str] \| str` | `()` |
| `start` | `str` | `''` |
| `remember` | `bool` | `True` |
| `escape` | `str` | `''` |
| `keys_hint` | `bool` | `True` |

### `deck_item` (block: `{% ac_deck_item %}`)

One item of a deck; ``key`` keeps the reader's place across reloads and swaps.

``doc`` shows the item's document beside the content (above it on phones); see ``doc_viewer``
for ``doc_kind``, ``doc_pages`` and ``doc_total``. ``actions`` replaces the deck's buttons while
this item is current (an empty list: none). ``lazy_url`` is fetched into the item, through htmx,
the first time it becomes current.

| Parameter | Type | Default |
| --- | --- | --- |
| `key` | `object` | required |
| `title` | `str` | required |
| `subtitle` | `str` | `''` |
| `tags` | `str` | `''` |
| `badges` | `Iterable[Any]` | `()` |
| `doc` | `str` | `''` |
| `doc_kind` | `str` | `'image'` |
| `doc_pages` | `Iterable[str] \| str` | `()` |
| `doc_total` | `int` | `0` |
| `actions` | `Iterable[Any] \| None` | `None` |
| `lazy_url` | `str` | `''` |

## Feedback

What the page tells the reader: toasts, notices, badges, counts, steps, timelines, meters, logs.

### `badge` (tag: `{% ac_badge %}`)

A status or label with its word (and a glyph for status tones); ``hue`` 1-6 marks a category.

A linked badge takes ``target="_blank"`` (``rel="noopener"`` is added) or ``hx_*`` attributes.

| Parameter | Type | Default |
| --- | --- | --- |
| `word` | `object` | required |
| `tone` | `str` | `'neutral'` |
| `value` | `object` | `''` |
| `href` | `str` | `''` |
| `hue` | `int` | `0` |
| `title` | `str` | `''` |
| `glyph` | `bool` | `True` |
| `**attrs` | `Any` | attributes |

### `count` (tag: `{% ac_count %}`)

A small number next to a place or a heading; ``label`` says what it counts, for screen readers.

| Parameter | Type | Default |
| --- | --- | --- |
| `value` | `object` | required |
| `label` | `str` | required |

### `empty_state` (tag: `{% ac_empty_state %}`)

What is empty, and what to do next.

| Parameter | Type | Default |
| --- | --- | --- |
| `title` | `str` | required |
| `text` | `str` | `''` |
| `action_label` | `str` | `''` |
| `action_href` | `str` | `''` |

### `health_list` (tag: `{% ac_health_list %}`)

Status, name, what to do, when. Only a row that needs fixing is red, and it says what to do.

| Parameter | Type | Default |
| --- | --- | --- |
| `rows` | `Iterable[Mapping[str, Any]]` | required |

### `log` (tag: `{% ac_log %}`)

A log for drill-down pages: follows new lines only while the reader is at the end.

| Parameter | Type | Default |
| --- | --- | --- |
| `lines` | `Iterable[Any]` | required |
| `id` | `str` | required |
| `title` | `str` | `'Log'` |

### `meter` (tag: `{% ac_meter %}`)

A measured amount (a number) against its limit, with the figures in words.

| Parameter | Type | Default |
| --- | --- | --- |
| `label` | `str` | required |
| `value` | `object` | required |
| `max` | `float` | `100` |
| `text` | `str` | `''` |
| `tone` | `str` | `'neutral'` |

### `notice` (block: `{% ac_notice %}`)

A page or form note. A danger notice is an alert; the others are a status.

| Parameter | Type | Default |
| --- | --- | --- |
| `title` | `str` | `''` |
| `tone` | `str` | `'info'` |
| `dismissible` | `bool` | `False` |

### `steps` (tag: `{% ac_steps %}`)

A lifecycle rail: done steps filled, the current one marked; stacked on phones.

| Parameter | Type | Default |
| --- | --- | --- |
| `items` | `Iterable[Any] \| str` | required |
| `current` | `str` | required |
| `label` | `str` | `'Progress'` |

### `timeline` (tag: `{% ac_timeline %}`)

What happened, newest last: a time and a sentence per event.

| Parameter | Type | Default |
| --- | --- | --- |
| `events` | `Iterable[Any]` | required |

### `toasts` (tag: `{% ac_toasts %}`)

Django messages (or (text, tone) pairs) handed to the JS, which shows them as toasts.

| Parameter | Type | Default |
| --- | --- | --- |
| `messages` | `Iterable[Any]` | `()` |

### `tooltip` (block: `{% ac_tooltip %}`)

Extra words on hover and keyboard focus; never the only place for information.

| Parameter | Type | Default |
| --- | --- | --- |
| `text` | `str` | required |

### `transcript` (tag: `{% ac_transcript %}`)

Who said what and when, for a drill-down page; who wrote it is always in words.

| Parameter | Type | Default |
| --- | --- | --- |
| `entries` | `Iterable[Any]` | required |
| `label` | `str` | `'Conversation'` |
| `me` | `str` | `''` |

## Forms

Forms and their fields, filters, sign-in, uploads, ranges and inline edits.

### `field` (tag: `{% ac_field %}`)

A labelled control with hint and error: a Django BoundField, or a label plus the control's details.

Optional fields say "(optional)"; required ones are the default. ``optional_note=False`` drops
that word (a form where every field is optional says so once instead). ``label_hidden`` keeps
the label for screen readers only, for a control in a table cell or a toolbar whose column or
group already names it. ``height`` (a number of lines) makes it a text area. Extra attributes
(``min``, ``max``, ``step``, ``maxlength``, ``hx_*`` ...) go on the control.

| Parameter | Type | Default |
| --- | --- | --- |
| `field` | `Any` | required |
| `name` | `str` | `''` |
| `type` | `str` | `'text'` |
| `value` | `object` | `''` |
| `hint` | `str` | `''` |
| `error` | `str \| Iterable[str]` | `''` |
| `required` | `bool` | `False` |
| `options` | `Iterable[Any] \| str` | `()` |
| `height` | `int` | `0` |
| `id` | `str` | `''` |
| `placeholder` | `str` | `''` |
| `label_hidden` | `bool` | `False` |
| `optional_note` | `bool` | `True` |
| `**attrs` | `Any` | attributes |

### `filter_bar` (block: `{% ac_filter_bar %}`)

Search and filters in one row above what they filter; folded behind a button on phones.

``live="#target"`` narrows as the reader types: htmx gets the form's action into that target
(``hx-trigger="input changed delay:300ms, change"``, morphed, the URL pushed). The Apply button
stays for pages without JS. Other attributes (``id``, ``hx_*``) go on the form.

| Parameter | Type | Default |
| --- | --- | --- |
| `label` | `str` | `'Filter'` |
| `action` | `str` | `''` |
| `submit` | `str` | `'Apply'` |
| `reset_href` | `str` | `''` |
| `live` | `str` | `''` |
| `**attrs` | `Any` | attributes |

### `filter_chips` (tag: `{% ac_filter_chips %}`)

Toggle chips for a filter form: checkboxes drawn as buttons, no JS.

| Parameter | Type | Default |
| --- | --- | --- |
| `label` | `str` | required |
| `name` | `str` | required |
| `options` | `Iterable[Any] \| str` | required |
| `selected` | `Iterable[str]` | `()` |

### `form` (block: `{% ac_form %}`)

A form: the fields are the block; hidden values, a non-field error and an optional submit button.

``optional_note=False`` (a form where every field is optional) says "All fields are optional." once
and drops the "(optional)" of each field inside it, Django-rendered fields included.

A POST form carries the CSRF token; a GET form never does. Buttons that each post their own value
go in the block (``{% ac_button "Approve" type="submit" name="verdict" value="approve" confirm=... %}``).

| Parameter | Type | Default |
| --- | --- | --- |
| `action` | `str` | `''` |
| `method` | `str` | `'post'` |
| `submit` | `str` | `''` |
| `hidden_fields` | `Mapping[str, Any] \| None` | `None` |
| `error` | `str \| Iterable[str]` | `''` |
| `optional_note` | `bool` | `True` |
| `csrf_token` (from the page's context) | `object` | `''` |
| `**attrs` | `Any` | attributes |

### `inline_edit` (tag: `{% ac_inline_edit %}`)

One setting saved on change (htmx posts it and swaps the answer in), with a Save button without JS.

With ``default``, a badge says whether the value is the default or differs from it. ``compact``
(a cell of a table) keeps the label for screen readers only and the Save button for pages without
JS only. ``key`` (the row's key) gives each row its own control id, ``f-<name>-<key>``; ``id``
sets it outright. A compact one needs either, since it sits in a row among others.
``hidden_fields`` (or ``hidden_<name>=``) adds hidden fields, sent with and without JS (an
app's own request token, the row's key); ``hx_headers`` (a JSON object) sends headers instead.
The form makes the request, on a change and on Enter alike (never a whole-page post while htmx
runs), so it carries the hidden fields and every ``hx_*`` attribute (``hx_target``,
``hx_swap``, ``hx_vals``, ``hx_headers`` override the defaults). Other extra attributes
(``inputmode``, ``placeholder``) go on the control.

| Parameter | Type | Default |
| --- | --- | --- |
| `label` | `str` | required |
| `name` | `str` | required |
| `value` | `object` | required |
| `action` | `str` | required |
| `default` | `object` | `None` |
| `options` | `Iterable[Any] \| str` | `()` |
| `type` | `str` | `'text'` |
| `compact` | `bool` | `False` |
| `key` | `object` | `''` |
| `id` | `str` | `''` |
| `hidden_fields` | `Mapping[str, Any] \| None` | `None` |
| `csrf_token` (from the page's context) | `object` | `''` |
| `**attrs` | `Any` | attributes |

### `otp_input` (tag: `{% ac_otp_input %}`)

One real one-time-code input: paste, autofill and the number pad all work.

Takes a Django BoundField (its errors and id come with it) or a label; ``id`` tells several
apart on one page.

| Parameter | Type | Default |
| --- | --- | --- |
| `bound` | `Any` | `None` |
| `label` | `str` | `'Code'` |
| `name` | `str` | `'code'` |
| `length` | `int` | `6` |
| `error` | `str \| Iterable[str]` | `''` |
| `hint` | `str` | `''` |
| `id` | `str` | `''` |
| `**attrs` | `Any` | attributes |

### `range` (tag: `{% ac_range %}`)

A from-to pair for amounts or dates, as ``<name>_min`` and ``<name>_max``.

| Parameter | Type | Default |
| --- | --- | --- |
| `label` | `str` | required |
| `name` | `str` | required |
| `low` | `object` | `''` |
| `high` | `object` | `''` |
| `type` | `str` | `'number'` |
| `unit` | `str` | `''` |
| `hint` | `str` | `''` |

### `sign_in` (block: `{% ac_sign_in %}`)

A sign-in card: fields are the block; an error says what to do; links below (reset, help).

``alternatives`` is rendered HTML shown above the fields (a passkey button, made with
``{% ac_button ... as passkey %}``). Other attributes (``hx_post``, ``data_*``, ``id``) go on the form.

| Parameter | Type | Default |
| --- | --- | --- |
| `title` | `str` | required |
| `action` | `str` | `''` |
| `submit` | `str` | `'Sign in'` |
| `lead` | `str` | `''` |
| `brand` | `str` | `''` |
| `error` | `str \| Iterable[str]` | `''` |
| `links` | `Iterable[Any]` | `()` |
| `alternatives` | `object` | `''` |
| `csrf_token` (from the page's context) | `object` | `''` |
| `**attrs` | `Any` | attributes |

### `upload` (tag: `{% ac_upload %}`)

A file field that previews images and offers the camera (on phones, and a webcam on a computer).

On a computer with a webcam, a "Take a picture" button opens it in the page.

With ``action``, the chosen file is posted there at once (multipart, through htmx, with the
CSRF token) and the answer is swapped into ``target``.

| Parameter | Type | Default |
| --- | --- | --- |
| `label` | `str` | required |
| `name` | `str` | `'file'` |
| `accept` | `str` | `'image/*,application/pdf'` |
| `camera` | `bool` | `True` |
| `multiple` | `bool` | `False` |
| `hint` | `str` | `''` |
| `id` | `str` | `''` |
| `action` | `str` | `''` |
| `target` | `str` | `''` |
| `csrf_token` (from the page's context) | `object` | `''` |

## Layout

Page structure: the app shell, page heads, sections, tabs, dialogs, groups, master-detail, polling.

### `app_shell` (block: `{% ac_app_shell %}`)

Skip link, top bar (brand, menu, theme, who is signed in), main, and a dock on phones.

``nav`` holds (label, href) pairs, or (label, href, count[, what the count counts]) for a
place with new items. ``brand_mark`` is an image shown before the brand (decorative),
``brand_note`` a quieter second label (an environment, a host). ``sign_out`` is the URL
a small POST form signs out at, with the CSRF token; ``sign_out_fields`` adds hidden fields
(an app's own request token), and ``sign_out_headers`` (a JSON object, e.g. the token's
header) makes it post through htmx with those headers, the answer replacing the page.
``account_actions`` is ac-ui output (one, or a list) shown beside the user, before Sign out.

| Parameter | Type | Default |
| --- | --- | --- |
| `brand` | `str` | required |
| `nav` | `Iterable[Any]` | `()` |
| `current` | `str` | `''` |
| `brand_href` | `str` | `'/'` |
| `brand_mark` | `str` | `''` |
| `brand_note` | `str` | `''` |
| `user` | `str` | `''` |
| `sign_out` | `str` | `''` |
| `sign_out_fields` | `Mapping[str, Any] \| None` | `None` |
| `sign_out_headers` | `str` | `''` |
| `account_actions` | `str \| Iterable[str]` | `()` |
| `theme_toggle` | `bool` | `True` |
| `csrf_token` (from the page's context) | `object` | `''` |

### `band` (block: `{% ac_band %}`)

A full-width part of the page in the theme's band colours (navy's dark band on a light page).

Text, links, fields and borders inside take the band's colours; in a theme without a band colour
it is a framed strip of the page. Its content keeps the page's width.

| Parameter | Type | Default |
| --- | --- | --- |
| `id` | `str` | `''` |

### `container` (block: `{% ac_container %}`)

The page's content width without the app shell, for a static page whose parts share one width.

| Parameter | Type | Default |
| --- | --- | --- |
| `id` | `str` | `''` |

### `dialog` (block: `{% ac_dialog %}`)

A modal dialog (or with ``side`` a side panel); open it with ``data-ui-open="<id>"``.

With ``panel="<target id>"`` the block sits in an element with that id: an htmx swap into
it opens the dialog, and closing the dialog empties it, so no stale content shows next time.

| Parameter | Type | Default |
| --- | --- | --- |
| `title` | `str` | required |
| `id` | `str` | required |
| `side` | `bool` | `False` |
| `panel` | `str` | `''` |
| `close` | `str` | `'Close'` |
| `**attrs` | `Any` | attributes |

### `group` (block: `{% ac_group %}`)

A foldable group of rows: its title and figures in the head, an optional action for the whole group.

``bulk_action`` (ac-ui output, e.g. ``{% ac_button "File all" as file_all %}``) sits at the top of
the body, never in the head, where a button would fold the group. Open groups stay open through a morph.

| Parameter | Type | Default |
| --- | --- | --- |
| `title` | `str` | required |
| `id` | `str` | required |
| `facts` | `Iterable[Any]` | `()` |
| `open` | `bool` | `False` |
| `bulk_action` | `object` | `''` |

### `master_detail` (block: `{% ac_master_detail %}`)

A list of places on the left and the chosen one's detail (the block); stacked on phones.

``items`` holds (label, href) pairs or (label, href, note). With ``detail_id``, a place loads only
the detail pane through htmx (the URL is pushed, the place marked current); the plain link stays
for pages without JS. The endpoint answers with the pane's inner HTML for an htmx request.

| Parameter | Type | Default |
| --- | --- | --- |
| `label` | `str` | required |
| `items` | `Iterable[Any]` | required |
| `current` | `str` | `''` |
| `detail_id` | `str` | `''` |

### `offline_banner` (tag: `{% ac_offline_banner %}`)

Shown only while the browser is offline.

| Parameter | Type | Default |
| --- | --- | --- |
| `text` | `str` | `'You are offline. What you see may be out of date.'` |

### `page_head` (block: `{% ac_page_head %}`)

The page's one h1, written as the finding; a lead line; actions on the right.

``size="large"`` is the landing-page size (fluid, about 2 to 3rem).

| Parameter | Type | Default |
| --- | --- | --- |
| `title` | `str` | required |
| `lead` | `str` | `''` |
| `size` | `str` | `''` |

### `poll` (block: `{% ac_poll %}`)

A fragment fetched again every ``every`` seconds and morphed in, so the reader's state survives.

The endpoint answers with the new inner HTML. Needs htmx and idiomorph (``{% ac_ui_head htmx=True %}``).

| Parameter | Type | Default |
| --- | --- | --- |
| `url` | `str` | required |
| `id` | `str` | required |
| `every` | `int` | `10` |
| `read_at` | `str` | `''` |

### `section` (block: `{% ac_section %}`)

A titled part of the page; ``size="large"`` is the landing-page title size (fluid, about 1.75 to 2.25rem).

| Parameter | Type | Default |
| --- | --- | --- |
| `title` | `str` | `''` |
| `note` | `str` | `''` |
| `id` | `str` | `''` |
| `size` | `str` | `''` |

### `tab` (tag: `{% ac_tab %}`)

One link tab inside ``{% ac_tabs %}``; ``active`` marks the page it leads to, ``count`` adds a number.

| Parameter | Type | Default |
| --- | --- | --- |
| `label` | `str` | required |
| `href` | `str` | required |
| `active` | `bool` | `False` |
| `count` | `object` | `''` |
| `**attrs` | `Any` | attributes |

### `tab_panel` (block: `{% ac_tab_panel %}`)

One CSS-only tab and its panel, inside ``{% ac_tabs ... radio=True %}``.

| Parameter | Type | Default |
| --- | --- | --- |
| `label` | `str` | required |
| `name` | `str` | required |
| `checked` | `bool` | `False` |

### `tabs` (block: `{% ac_tabs %}`)

Link tabs (each a page) or, with ``radio``, CSS-only tabs holding ``ac_tab_panel`` blocks.

| Parameter | Type | Default |
| --- | --- | --- |
| `label` | `str` | required |
| `radio` | `bool` | `False` |

### `walker` (tag: `{% ac_walker %}`)

Previous / Next through everything marked ``data-ui-attention`` on the page; hidden when nothing is.

| Parameter | Type | Default |
| --- | --- | --- |
| `label` | `str` | `'Items that need attention'` |

## Objects

Objects: cards, boards, documents and diagrams.

### `board` (block: `{% ac_board %}`)

Columns of cards side by side; the board scrolls sideways on phones.

| Parameter | Type | Default |
| --- | --- | --- |
| `label` | `str` | required |

### `board_column` (block: `{% ac_board_column %}`)

One column of a board, with its count, optional pages, and folded when ``collapsed``.

``open`` starts a collapsed column unfolded (when the reader paged into it); with ``page_size``
the page links say "Previous 10" and "Next 10". Other attributes (``data_*``, ``id``) go on the column.

| Parameter | Type | Default |
| --- | --- | --- |
| `title` | `str` | required |
| `count` | `object` | `None` |
| `collapsed` | `bool` | `False` |
| `hue` | `int` | `0` |
| `prev_href` | `str` | `''` |
| `next_href` | `str` | `''` |
| `page_size` | `int` | `0` |
| `open` | `bool` | `False` |
| `empty` | `str` | `'Nothing here.'` |
| `**attrs` | `Any` | attributes |

### `board_group` (block: `{% ac_board_group %}`)

A named group of columns inside a ``board``; every group sits in the board's one sideways scroll.

| Parameter | Type | Default |
| --- | --- | --- |
| `title` | `str` | required |
| `hue` | `int` | `0` |

### `card_actions` (block: `{% ac_card_actions %}`)

The row of buttons at the foot of an ``object_card``.

### `diagram` (block: `{% ac_diagram %}`)

A mermaid diagram from the source in the block, drawn in the token colours when the page loads mermaid.

ac-ui does not load mermaid: the page does (a deferred script is fine). The drawing waits until
it is visible and has a width (a closed panel draws when it opens); the source is also there as
text, behind "The diagram as text", for screen readers and pages without mermaid.

| Parameter | Type | Default |
| --- | --- | --- |
| `title` | `str` | required |
| `sub` | `str` | `''` |

### `doc_pages` (tag: `{% ac_doc_pages %}`)

Pictures of a PDF's first pages, each opening full size, and "n more pages: open the PDF".

| Parameter | Type | Default |
| --- | --- | --- |
| `pictures` | `Iterable[str]` | required |
| `url` | `str` | required |
| `total` | `int` | `0` |

### `doc_viewer` (tag: `{% ac_doc_viewer %}`)

A document in the page, with a link that opens it alone. Nothing is framed (no object, no iframe).

``kind="image"`` shows the picture. ``kind="pdf"`` shows a link that opens the PDF. ``kind="pages"``
shows pictures of the first pages, one under the other, each opening full size: ``pages`` is a
list of picture URLs, or one URL the pictures are fetched from (through htmx, when the viewer comes
into view; it answers with ``{% ac_doc_pages %}``). ``total`` is the PDF's page count.

| Parameter | Type | Default |
| --- | --- | --- |
| `url` | `str` | required |
| `title` | `str` | required |
| `kind` | `str` | `'image'` |
| `pages` | `Iterable[str] \| str` | `()` |
| `total` | `int` | `0` |

### `object_card` (block: `{% ac_object_card %}`)

One object: head with badges, key facts, the block (free content), the next action.

Put the card's buttons in ``{% ac_card_actions %}...{% endac_card_actions %}`` inside the block.
``attention`` puts the card on the walker's Previous / Next path. ``clickable`` makes the whole
card the click target of its ``hx_*`` attributes (and Enter when focused); a click on a link,
button or field inside it does not reach the card's request.

| Parameter | Type | Default |
| --- | --- | --- |
| `title` | `str` | required |
| `href` | `str` | `''` |
| `subtitle` | `str` | `''` |
| `badges` | `Iterable[Any]` | `()` |
| `facts` | `Iterable[Any] \| Mapping[str, Any]` | `()` |
| `next` | `str` | `''` |
| `attention` | `bool` | `False` |
| `clickable` | `bool` | `False` |
| `**attrs` | `Any` | attributes |

## Tables

Data tables: the table and its column plan, cells (written in Python), detail rows.

### `cell` (block: `{% ac_cell %}`)

One table cell; ``label`` is what a phone card shows beside the value. ``primary`` heads the card.

``header`` makes it the row's header (``<th scope="row">``); ``code`` sets an identifier (a path,
a hash, a key) in the monospace font and lets it break anywhere. Inside a table tag, the
table's column plan (its ``numeric``, ``primary`` and ``code`` columns) applies too, through
``ac_columns``, which the table sets. For a large table, give the table its ``rows`` instead:
the same cells, written in one pass.

| Parameter | Type | Default |
| --- | --- | --- |
| `label` | `str` | required |
| `numeric` | `bool` | `False` |
| `primary` | `bool` | `False` |
| `header` | `bool` | `False` |
| `code` | `bool` | `False` |
| `**attrs` | `Any` | attributes |

### `row_detail` (block: `{% ac_row_detail %}`)

A full-width row under a table row, for its detail; one block without a label on phones.

| Parameter | Type | Default |
| --- | --- | --- |
| `span` | `int` | required |
| `**attrs` | `Any` | attributes |

### `table` (block: `{% ac_table %}`)

A data table: rows of ``ac_cell``; cards on phones (``stack``), numbers right-aligned, an empty state.

``numeric_columns``, ``primary_column`` (the one column that heads a phone card) and
``code_columns`` (identifiers) name columns, as ``"Period|Key"``: the table's column plan, for
its ``ac_cell`` tags and its ``rows``.
``rows`` writes the body in one pass, the same cells as ``ac_cell`` gives, much faster for a
large table: each row a list of values, one per column, or ``{"key": ..., "cells": [...]}``
for a row with ``id="row-<key>"``. A value is text or ac-ui's own output (a badge), or a list
of those, joined by a space. Give ``rows`` or row content, not both.

The scroll region is named by ``caption`` or, without one, by ``label``. ``foot`` is a footer row
(totals) with the columns' alignment: one value per column, as ``"Total|||1,140.50 EUR|"``, a list,
or a mapping from column label to value; its first value heads the row.

| Parameter | Type | Default |
| --- | --- | --- |
| `columns` | `str` | required |
| `numeric_columns` | `str` | `''` |
| `primary_column` | `str` | `''` |
| `code_columns` | `str` | `''` |
| `caption` | `str` | `''` |
| `empty` | `str` | `'Nothing to show.'` |
| `dense` | `bool` | `False` |
| `sticky` | `bool` | `False` |
| `sort` | `bool` | `False` |
| `stack` | `bool` | `True` |
| `id` | `str` | `''` |
| `label` | `str` | `''` |
| `foot` | `str \| Iterable[Any] \| Mapping[str, Any]` | `()` |
| `rows` | `Iterable[Any]` | `()` |
