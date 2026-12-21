# Changelog

ac-ui follows [semantic versioning](https://semver.org/): what 1.x promises is listed in
SKILL.md § Versioning. The release job copies a version's entry into its GitHub release.

## 1.0.1

The top bar wraps instead of squeezing its parts. From 48rem the menu keeps room for a link
(12rem) beside the brand and scrolls when crowded; with less room the bar wraps, and the brand
and its note never shrink on a shared row. The bar's end wraps too, and a long user name is cut
with an ellipsis, its full text in `title`. The menu always carries `data-scroll`, docked or
not. `layout_audit` also flags a box that scrolls on purpose narrower than its narrowest item,
and reads an overlap only in the part of a text that shows, not in the part a scrolling or
clipping box hides.

## 1.0.0

The first release: the shared UI kit, its components, tags, `render()`, the standalone engine,
the JS module, the `--ui-*` tokens and the named themes.

### Final parameter names

Projects that used the branch before 1.0.0 rename these (the old names are refused):

| Component | Before | 1.0.0 |
| --- | --- | --- |
| `table` | `numeric=` (labels) | `numeric_columns=` |
| `table` | `primary=` (label) | `primary_column=` (one column) |
| `table` | `code=` (labels) | `code_columns=` |
| `field` | `rows=` (height of a text area) | `height=` |
| `truncate` | `lines=` | `max_lines=` |
| `pagination` | `pages=` | `page_count=` |
| `tab` | `current=` (flag) | `active=` |
| `button_group` | `submit=` (flag) | `submits=` |
| `group` | `action=` (ac-ui output) | `bulk_action=` |
| `form`, `inline_edit`, `button` | `hidden={...}` (hidden fields) | `hidden_fields={...}`; `hidden=True` is the HTML attribute |

Also gone: the `ac_tone` template filter (tones are set by each component's `tone=`) and
`ac_ui.assets.HTMX_CONFIG` (use `assets.htmx_config()`). `cell` keeps its own `numeric=`,
`primary=` and `code=` flags.
