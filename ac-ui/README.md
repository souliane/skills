# ac-ui

A small UI kit I use to give my web projects one calm look. It is
[daisyUI 5](https://daisyui.com) on Tailwind CSS v4, compiled once here into
one CSS file, plus Django template tags for each component (usable from
FastAPI through a standalone engine), a small JavaScript module and optional
SVG charts. A project installs the Python package and gets files only: no
Node, no Tailwind build, no CDN.

The rules, the component list and the install steps are in
[SKILL.md](SKILL.md).

## What it looks like

All screenshots come from the catalogue (`./ac-ui/scripts/cli.py catalogue`),
rendered from the package with made-up "Acme" data. CI takes them on every
push to `main` and publishes them on the `screenshots` branch, so they follow
the current version (rendered with Linux fonts) without living in the main
tree.

| Laptop, light | Laptop, dark |
| --- | --- |
| ![Overview with key figures, badges and notices, light theme](https://raw.githubusercontent.com/souliane/skills/screenshots/ac-ui/assets/screenshots/overview-laptop-light.png) | ![Overview with key figures, badges and notices, dark theme](https://raw.githubusercontent.com/souliane/skills/screenshots/ac-ui/assets/screenshots/overview-laptop-dark.png) |
| ![Buttons, a disabled button with its reason, choices and tabs](https://raw.githubusercontent.com/souliane/skills/screenshots/ac-ui/assets/screenshots/actions-laptop-light.png) | ![A form with an upload and chips, and a one-time code sign-in, dark theme](https://raw.githubusercontent.com/souliane/skills/screenshots/ac-ui/assets/screenshots/forms-laptop-dark.png) |
| ![Filters and a sortable table of orders with amounts](https://raw.githubusercontent.com/souliane/skills/screenshots/ac-ui/assets/screenshots/data-laptop-light.png) | ![Line, range, bar and composition charts, dark theme](https://raw.githubusercontent.com/souliane/skills/screenshots/ac-ui/assets/screenshots/charts-laptop-dark.png) |
| ![Line, range, bar and composition charts, light theme](https://raw.githubusercontent.com/souliane/skills/screenshots/ac-ui/assets/screenshots/charts-laptop-light.png) | ![Steps, meters, a timeline, health rows, pages and a log](https://raw.githubusercontent.com/souliane/skills/screenshots/ac-ui/assets/screenshots/progress-laptop-light.png) |
| ![Object cards, a board, settings and a document](https://raw.githubusercontent.com/souliane/skills/screenshots/ac-ui/assets/screenshots/objects-laptop-light.png) | ![The review deck on item 5 of 8](https://raw.githubusercontent.com/souliane/skills/screenshots/ac-ui/assets/screenshots/deck-laptop-light.png) |

| Phone, light | Phone, dark | Table as cards | Review deck |
| --- | --- | --- | --- |
| ![Overview on a phone, light theme](https://raw.githubusercontent.com/souliane/skills/screenshots/ac-ui/assets/screenshots/overview-phone-light.png) | ![Overview on a phone, dark theme](https://raw.githubusercontent.com/souliane/skills/screenshots/ac-ui/assets/screenshots/overview-phone-dark.png) | ![Orders as cards on a phone](https://raw.githubusercontent.com/souliane/skills/screenshots/ac-ui/assets/screenshots/data-phone-light.png) | ![The review deck on a phone, dark theme](https://raw.githubusercontent.com/souliane/skills/screenshots/ac-ui/assets/screenshots/deck-phone-dark.png) |

| One-time code | Progress, dark |
| --- | --- |
| ![Sign-in with a one-time code on a phone](https://raw.githubusercontent.com/souliane/skills/screenshots/ac-ui/assets/screenshots/sign-in-phone-light.png) | ![Steps, meters and a timeline on a phone, dark theme](https://raw.githubusercontent.com/souliane/skills/screenshots/ac-ui/assets/screenshots/progress-phone-dark.png) |

Named themes (`ink`, the default, is shown above); a project picks one with
`{% ac_ui_head theme="navy" %}`:

| Theme | Laptop, light | Laptop, dark | Phone, light | Phone, dark |
| --- | --- | --- | --- | --- |
| `navy` | ![Navy theme: a navy band and a teal accent, laptop, light](https://raw.githubusercontent.com/souliane/skills/screenshots/ac-ui/assets/screenshots/theme-navy-laptop-light.png) | ![Navy theme: a navy band and a teal accent, laptop, dark](https://raw.githubusercontent.com/souliane/skills/screenshots/ac-ui/assets/screenshots/theme-navy-laptop-dark.png) | ![Navy theme: a navy band and a teal accent, phone, light](https://raw.githubusercontent.com/souliane/skills/screenshots/ac-ui/assets/screenshots/theme-navy-phone-light.png) | ![Navy theme: a navy band and a teal accent, phone, dark](https://raw.githubusercontent.com/souliane/skills/screenshots/ac-ui/assets/screenshots/theme-navy-phone-dark.png) |
| `forest` | ![Forest theme: a deep green with a warm neutral, laptop, light](https://raw.githubusercontent.com/souliane/skills/screenshots/ac-ui/assets/screenshots/theme-forest-laptop-light.png) | ![Forest theme: a deep green with a warm neutral, laptop, dark](https://raw.githubusercontent.com/souliane/skills/screenshots/ac-ui/assets/screenshots/theme-forest-laptop-dark.png) | ![Forest theme: a deep green with a warm neutral, phone, light](https://raw.githubusercontent.com/souliane/skills/screenshots/ac-ui/assets/screenshots/theme-forest-phone-light.png) | ![Forest theme: a deep green with a warm neutral, phone, dark](https://raw.githubusercontent.com/souliane/skills/screenshots/ac-ui/assets/screenshots/theme-forest-phone-dark.png) |
| `sand` | ![Sand theme: a warm sand with a terracotta accent, laptop, light](https://raw.githubusercontent.com/souliane/skills/screenshots/ac-ui/assets/screenshots/theme-sand-laptop-light.png) | ![Sand theme: a warm sand with a terracotta accent, laptop, dark](https://raw.githubusercontent.com/souliane/skills/screenshots/ac-ui/assets/screenshots/theme-sand-laptop-dark.png) | ![Sand theme: a warm sand with a terracotta accent, phone, light](https://raw.githubusercontent.com/souliane/skills/screenshots/ac-ui/assets/screenshots/theme-sand-phone-light.png) | ![Sand theme: a warm sand with a terracotta accent, phone, dark](https://raw.githubusercontent.com/souliane/skills/screenshots/ac-ui/assets/screenshots/theme-sand-phone-dark.png) |

Tabs: link tabs, and radio tabs with their panel below:

| Laptop | Phone |
| --- | --- |
| ![Link tabs and radio tabs with a card in the panel](https://raw.githubusercontent.com/souliane/skills/screenshots/ac-ui/assets/screenshots/tabs-laptop-light.png) | ![The same tabs on a phone, the panel below the tabs](https://raw.githubusercontent.com/souliane/skills/screenshots/ac-ui/assets/screenshots/tabs-phone-light.png) |

Diagrams, drawn by mermaid where the page loads it (the catalogue's diagrams page does):

| Laptop, light | Phone, dark |
| --- | --- |
| ![A flowchart and a state diagram drawn in the theme colours](https://raw.githubusercontent.com/souliane/skills/screenshots/ac-ui/assets/screenshots/diagrams-laptop-light.png) | ![The diagrams on a phone, dark theme](https://raw.githubusercontent.com/souliane/skills/screenshots/ac-ui/assets/screenshots/diagrams-phone-dark.png) |

## Using it in a project

```toml
dependencies = ["ac-ui @ https://github.com/souliane/skills/releases/download/ac-ui-v1.0.0/ac_ui-1.0.0-py3-none-any.whl"]
```

```django
{% load ac_ui %}
{% ac_ui_head %}
{% ac_badge "Paid" tone="ok" %}
{% ac_table "Order|Customer|Total" numeric_columns="Total" %}...{% endac_table %}
```

Django, FastAPI, HTMX, theming and the Content Security Policy:
[references/adopting.md](references/adopting.md).

## Tests and screenshots

```bash
uv run pytest tests/ac-ui --no-cov
```

runs the unit tests: one template per component, the same HTML from the tag,
`ac_ui.render()` and the standalone engine, the rules (a status needs a word,
no inline handlers), text shown as text, Django forms, the asset views, the build, the
single home of the theme values and the size budget. The end-to-end tests
open the catalogue in headless Chromium at 375x812 and 1440x900, in light
and dark, run a layout audit, check the deck, confirmations, the theme,
toasts, errors, sorting and a page polled through HTMX, and block any request
to another host:

```bash
uv run --with playwright==1.66.0 pytest tests/ac-ui/test_e2e.py --no-cov -m e2e
```

Chromium has to be installed once (`uvx playwright@1.66.0 install chromium`).
With `AC_UI_WRITE_SCREENSHOTS=1` they also write the screenshots above into
`ac-ui/assets/screenshots/`, which git ignores.
