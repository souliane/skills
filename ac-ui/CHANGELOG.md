# Changelog

ac-ui follows [semantic versioning](https://semver.org/): what 1.x promises is listed in
SKILL.md § Versioning. The release job copies a version's entry into its GitHub release.

## 1.0.1

From 48rem, when the top bar's menu has more links than fit on one row, the menu scrolls and
the brand, its note and the bar's end keep their width. The menu always carries `data-scroll`,
docked or not, so `layout_audit` reads its scrolling as intended.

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
