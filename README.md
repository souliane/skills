# skills

Skill-Driven Development

## Available Skills

<!-- BEGIN SKILLS -->
| Skill | Version | Description |
| --- | --- | --- |
| `ac-adopting-ruff` | 0.1.1 | Use when adopting ruff as the sole Python linter and formatter for a project, replacing black, isort, flake8, or pylint, with either progressive per-rule enforcement or changed-files-only gradual adoption. Also use to pay back ruff tech debt — shrinking accumulated `per-file-ignores` via session-sized, one-file-or-one-rule-at-a-time cleanup — on phrasing like "pay back ruff tech debt", "clean up ruff ignores", or "reduce per-file-ignores" (ask first if the user only says "pay back tech debt" without mentioning ruff). |
| `ac-django` | 0.5.0 | Django guidelines for Django 6.1 with a trailing Django 5.2 LTS section and optional DRF. Fat Models doctrine with migrations, transactions, security, testing, and tooling |
| `ac-editing-acroforms` | 0.1.1 | Inspects, patches, verifies, or diffs AcroForm-based PDF templates — especially when widget geometry, content streams, or filled-output alignment need deterministic scriptable fixes |
| `ac-generating-slides` | 0.0.2 | Generates presentation slides from Markdown using Marp |
| `ac-openclaw` | 0.0.3 | Install, configure, and maintain OpenClaw (personal AI assistant) on a VPS or local machine |
| `ac-pi-roam-plugins` | 0.1.0 | Use when building, changing or reviewing a plugin for Pi Roam (@earendil-works/pi-roam). Sends you to Pi Roam's own guide, and adds what it doesn't say - what Pi Roam lacks, so that you don't search for it, traps that types and tests don't show, and how to review a plugin, with small tests that prove a fault. Not for using Pi Roam without writing code. |
| `ac-python` | 0.4.0 | Generic Python coding guidelines covering style, typing, OOP design, testing, and tooling |
| `ac-reviewing-codebase` | 0.10.0 | Unified codebase review — audits skill quality, code health, infrastructure alignment, and cross-consistency across a portfolio of repos. Runs deterministic metrics (ruff, coverage, complexity, TODOs, dependency staleness) and LLM-driven architectural judgment. Also handles delivery status, commit squashing, infrastructure harmonization, and boilerplate backporting |
| `ac-scaffolding-skill-repos` | 0.1.0 | Scaffold a new AI agent skill repository or update an existing one to align with current best practices |
| `ac-ui` | 1.0.1 | One shared UI kit for server-rendered web apps and dashboards — daisyUI 5 on Tailwind CSS v4, prebuilt into one CSS file, with Django template tags (also usable from FastAPI through a standalone engine), a small vanilla JS module and optional SVG charts. No Node, no CDN and no build step in the project. Covers an app shell, page heads, sections, tabs, buttons, confirmations, toasts, notices, badges, forms and a Django form renderer, sign-in with a one-time code, filters, data tables that become cards on phones, key figures, amounts, object cards, a one-item-at-a-time review deck that never moves by itself, charts with their tables, logs, timelines and health lists, in light and dark, and keeps the reader's state through HTMX morph swaps |
| `ac-writing-blog-posts` | 0.4.1 | Write blog articles and generate social media posts to promote them |
| `ac-writing-readmes` | 0.0.1 | Use when creating or rewriting a README for an open-source project that needs a clearer purpose, quick start, technical design, architecture, scope, project status, or contributor path. |
<!-- END SKILLS -->

## Installation

```bash
npx skills add https://github.com/souliane/skills --skill '*' -g -y
```

To install into multiple agent runtimes at once:

```bash
npx skills add https://github.com/souliane/skills --skill '*' -g -y --agent claude-code codex cursor github-copilot
```
