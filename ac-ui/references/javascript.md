# ac-ui.js reference

`ac-ui.js` is an ES module with no dependencies, linked by `{% ac_ui_head %}`.
It starts on `DOMContentLoaded` (or at once) and puts its exports on
`window.acUi` for code that is not a module. The components write the
attributes below; pages rarely need them by hand.

## How it stays safe with HTMX and idiomorph

- **One set of listeners on `document`.** Clicks, keys, swipes, submits and
  file changes are handled by delegation, so a swapped element loses nothing.
- **State lives in attributes and localStorage**: the deck position is
  `data-ui-pos` / `data-ui-index` on the deck and `ac-ui:deck:<name>` in
  localStorage; the theme is `data-theme` on `<html>` and `theme` in
  localStorage (Django admin's key and values: `auto`, `light`, `dark`); a
  log's follow state is `data-ui-follow`.
- **`init(root)` is idempotent** and re-runs by itself on `htmx:load`,
  `htmx:afterSettle`, and when a morph adds nodes or strips `data-ui-ready`.
- **The morph guard.** When idiomorph is on the page, the module wraps
  `Idiomorph.defaults.callbacks.beforeAttributeUpdated` (an existing callback
  still runs) and refuses to change: `open` on `<details>` and `<dialog>`;
  `checked` on UI-state inputs (`.tab`, `.drawer-toggle`, `.modal-toggle`,
  `.theme-controller`, `[data-ui-state]`); `value`, `checked` and `selected`
  on the focused field and on any field edited since its form was last
  submitted; any attribute inside `[data-ui-keep]`. It also wraps
  `beforeNodeMorphed` to leave alone what the JS writes into a deck (its count,
  progress, tally and filter counts), so a poll never blanks them. Without the guard, a poll
  closes an open `<details>`, unchecks the chosen tab, wipes what is being
  typed, and leaves an open modal `<dialog>` without its `open` attribute
  while it still blocks the page.
- An HTMX swap into a `<dialog data-ui-panel>` opens it (a side panel loaded
  on demand).

## Data attributes

| Attribute | On | Meaning |
| --- | --- | --- |
| `data-ui-deck="<name>"` | deck root | Turns on the deck; the name keys the remembered position. |
| `data-ui-deck-item`, `data-key`, `data-title`, `data-tags` | each item | One item, its stable key, its label in the jump list, its filter tags. |
| `data-ui-filter="<tag>"` | button | Filters the deck (`all` shows every item); `[data-ui-filter-count]` inside gets the count. |
| `data-ui-deck-prev` / `-next` / `-jump` / `-count` / `-progress` / `-empty` | deck parts | Move one item (never wraps), open the jump list, show the position, the bar, the empty note. |
| `data-ui-deck-action="<name>"` | button | Emits `ui:deck-action`; does not move. |
| `data-ui-deck-end`, `data-ui-finished` | deck parts / deck | The end screen shows once no item is left (the app removed the last one); the deck then hides its bar and buttons. |
| `data-ui-docked` | deck | Set on phones while the current item fills the screen; only then the action bar sticks to the bottom, inside the deck. |
| `data-ui-pos`, `data-ui-remember="off"` | deck | Open on that item's key; do not resume or store the reader's spot. |
| `data-ui-end-after-last`, `data-ui-deck-back`, `data-ui-deck-tally` | deck / end screen | Next past the last item shows the end screen with the recorded outcomes ("2 filed, 1 dropped"); Back returns to the last item. |
| `.ac-deck-end-actions` | end screen | The app's own buttons (`end_actions=`); one with `deck_action` reports `ui:deck-action` with no item, and stays enabled. |
| `data-ui-key="f"` | deck action button | That key answers while the deck is current; the hint lists it. |
| `data-ui-escape="<url>"` | deck | Esc goes there (after `ui:deck-escape`). |
| `template[data-ui-item-actions]` | deck item | The item's own buttons, shown in the docked bar while it is current. |
| `data-ui-keep-disabled` | deck action button | The deck leaves its `disabled` alone. |
| `data-ui-lazy="<url>"` | deck item | Fetched through htmx into `[data-ui-lazy-target]` the first time the item is current. |
| `data-ui-card` | object_card | The whole card is the click (and Enter) target of its `hx-*`; clicks on links, buttons and fields inside it are theirs. |
| `dialog[data-ui-panel]`, `[data-ui-panel-target]` | dialog | An htmx swap into the target opens the dialog; closing it empties the target. |
| `data-ui-place` | master_detail link | Marked current when clicked (the htmx request loads the pane). |
| `data-ui-camera="<input id>"` | upload button | On a computer with a webcam: live view, Snap, Retake / Use this photo / Cancel; the photo goes into the input. |
| `data-ui-attr`, `data-ui-if`, `data-ui-unless` | inside a fill() template | Set allowed attributes from data; drop a part when a value is false (or true). |
| `data-ui-slot` | a fragment in `ac-ui-templates.html` | Marks where a block component's content goes; `fill()` leaves it alone. |
| `data-ui-keys="off"`, `data-ui-noswipe`, `data-ui-nokeys` | deck / any | No keys for this deck; ignore swipes or keys that start inside. |
| `data-ui-open="<dialog id>"` | button | Opens that dialog as a modal. |
| `data-ui-confirm="Question?"` (+ `-body`, `-ok`) | button or link | Asks in a modal first; a `btn-error` button gets a danger confirm button. |
| `data-ui-toast="<tone>"` | hidden element | Shown as a toast on init, then removed. |
| `data-ui-dismiss` | button in an alert | Removes it. |
| `data-ui-theme-toggle`, `data-ui-theme-label`, `data-ui-theme-set` | button | Cycles the theme like Django admin's toggle; shows the mode; sets one. |
| `data-ui-sort` | table | `.ac-sort` buttons in the head sort; a cell's `data-sort` overrides its text. |
| `data-ui-dropzone`, `data-ui-dropzone-preview` | upload | Previews chosen files; emits `ui:files`. |
| `data-ui-log`, `data-ui-log-follow`, `data-ui-log-wrap` | log | Follows its end only while the reader is there; wrap long lines. |
| `data-ui-copy="#id"` / `data-ui-copy-text` | button | Copies, with a toast; selects the text when the clipboard is blocked. |
| `data-ui-attention`, `data-ui-walker`, `data-ui-walker-step` | items / walker | Previous / Next through what needs attention. |
| `data-ui-fold` | details | Folded on phones, open from 40rem. |
| `data-ui-fold-current` | a folded filter bar's summary | Shows the chosen filter values after the label, so a closed bar on a phone says what it filters by. |
| `data-ui-offline` | element | Shown only while offline. |
| `data-ui-diagram="mermaid"`, `data-ui-source` | the diagram's drawing area | Drawn from `data-ui-source` with the token colours once the page has mermaid (also when it arrives later, deferred) and the area has a width (a closed panel draws when it opens); one at a time, at its natural size; redrawn on theme change. `data-ui-drawn` marks a drawn one. |
| `data-ui-keep`, `data-ui-state` | any / input | Kept by the morph guard. |
| `textarea[data-ui-enter-submits]` | textarea | Enter submits, Shift+Enter adds a line. |

## Exports

| Export | Does |
| --- | --- |
| `init(root)` | Enhance `root`; idempotent. |
| `deck(nameOrElement)` | `next()`, `prev()`, `go(i)`, `goTo(key)`, `filter(name)`, `refresh()`, `current()`, `outcome(key, word)`. |
| `toast(text, { tone, timeout, undo })` | A toast; `undo` adds an Undo button that calls it; danger stays. |
| `confirmDialog({ title, body, confirm, cancel, danger })` | Resolves `true` on confirm. |
| `setTheme("auto" \| "light" \| "dark")`, `getTheme()` | Stored like Django admin does. |
| `showErrors(form, errors)`, `clearErrors(form)` | `{field: [msg]}`, Django's `get_json_data()`, or FastAPI's 422 body. |
| `fill(template, data)` | Fill a `<template data-ui-template>`: text into `[data-ui-field]`, safe URLs into `[data-ui-href]`. |
| `safeUrl(url)` | The link check every component uses: the URL when it is http, https, mailto or relative, else `null`. The server's `safe_url` checks the same way. |
| `installMorphGuard(Idiomorph)` | Runs on init; call it yourself only for a second idiomorph instance. |
| `drawCharts(root)` (charts module) | Draw the charts under `root`; also runs on every `init`. |

## Events

All bubble from the component: `ui:deck-change` (once per move), `ui:deck-end`, `ui:deck-escape`, `ui:deck-filter`,
`ui:deck-action` (`detail`: `action`, `deck`, `item`, `key`, `index`,
`total`), `ui:theme`, `ui:sort`, `ui:files`, `ui:init`.

```js
document.addEventListener("ui:deck-action", async ({ detail }) => {
  if (detail.action !== "done") return;
  await fetch(`/items/${detail.key}/done`, { method: "POST", headers: { "X-CSRFToken": csrf } });
  detail.item.remove();
  detail.deck.refresh();       // the next item takes its place
  acUi.toast("Marked as done", { tone: "ok", undo: () => restore(detail.key) });
});
```
