# Contributor Guidelines

## Repo Structure

```text
ac-*/SKILL.md          Skill definitions
ac-*/references/       Skill-specific reference docs (one level deep)
ac-*/scripts/          Skill-specific scripts
ac-*/package/          A skill's installable Python package (a uv workspace member)
scripts/               Shared repo-level scripts and hooks
tests/                 Tests for scripts
```

## Skill Files

- `SKILL.md` is the entry point. Keep it focused on workflow and rules.
- Move detailed content to `references/` — one level deep only.
- Set `metadata.version` manually and bump it when a skill changes materially; there is no automation that manages it.
- Skill naming: gerund form with `ac-` prefix (e.g., `ac-editing-acroforms`, `ac-adopting-ruff`). Domain skills keep plain names (`ac-django`, `ac-python`).

## Python Scripts

All scripts must follow these conventions:

1. **uv shebang:** `#!/usr/bin/env -S uv run --script`
2. **Inline metadata:** `# /// script` block with `dependencies` list (even if empty)
3. **Typer for CLI:** `typer>=0.12` in inline deps — no raw `sys.argv` or `argparse`
4. **Type annotations:** `ty-check` runs on all files — use `str | None` not `Optional[str]`
5. **4-space indentation** everywhere (matches `.editorconfig`)
6. **Make executable:** `chmod +x` the script file
7. **One exit mechanism per entry-point style.** A Typer command body (and anything it
   calls) ends on `raise typer.Exit(<code>)`; a plain `main() -> int` hook ends on
   `raise SystemExit(main(...))` under `if __name__ == "__main__"`. Never a bare
   `sys.exit()` inside command code, and never `SystemExit("a message")` — a string
   raise makes every failure exit 1, so a caller cannot tell a malformed spec from a
   failed check. Give each failure class its own code (see
   `ac-editing-acroforms/scripts/acroform_errors.py`).

**One runnable entry point per skill.** A skill's `scripts/cli.py` owns the Typer app
and the whole command surface. Sibling modules hold command bodies but declare no app
of their own and run nothing on import, so there is exactly one thing to document and
exactly one thing to keep working. Only the entry point needs the shebang, the inline
metadata, and the executable bit — and every doc line that tells the reader to
execute a script (`./<skill>/scripts/cli.py ...`) must name one
(`tests/test_documented_scripts.py` enforces it).

## Testing

- Run: `uv run pytest`
- Pre-commit: `prek run --all-files`
- Frontmatter validation: `uv run ac-reviewing-codebase/scripts/cli.py check`

### Coverage floor

`uv run pytest` measures coverage over every shipped script and fails below
`[tool.coverage.report] fail_under`. It is a **ratchet**: it is the number the
suite actually measured, and it only ever goes up. When a change measures
higher, raise it in the same commit; never lower it to make a red run green, and
never drop a path out of `[tool.coverage.run] source` — a module with no test at
all belongs in the denominator at 0%.

Running a subset (`uv run pytest tests/ac-adopting-ruff`) measures only what that
subset touched and will trip the floor. Pass `--no-cov` for subset runs; the
floor is a property of the whole suite.

## Skill Design Principles

- **Default to maximum security.** When a skill presents options with security implications (server hardening, auth methods, sandboxing, encryption), always present the most secure option as the default. If a security measure doesn't fit the user's situation (e.g., RAM constraints, no use case), explicitly explain why you're suggesting to disable it, what risk the user accepts, and how to re-enable it later. Never silently omit a security feature or present security as opt-in.
- **Don't assume — ask.** When a recommendation depends on user intent that hasn't been gathered yet, ask the question first. Never base advice on an assumption about what the user will or won't do.
- **Don't guess — research.** When a skill references third-party UIs, APIs, or configuration (e.g., API key permissions, provider dashboards), web-search for the current state before advising. Third-party interfaces change frequently. If a skill caches a snapshot, mark it with a date and warn it may be stale.
- **Automate, but ask before GUI.** When a step can be automated (install, open a URL, run a command), do it instead of printing instructions. But always ask permission before opening GUI windows, browsers, or App Store pages — these are disruptive and the user may not be ready.
- **Never leak secrets or personal data — in terminal output OR skill files.** Use single-quoted heredocs (`<< 'EOF'`) so shell variables aren't expanded in the output. Never use interactive commands that echo secrets character by character (e.g., `paste-token`). Never print API keys, tokens, or passwords — not even partially. **Never put real IPs, phone numbers, hostnames, usernames, or account-specific data in skill files** — use `<placeholder>` templates instead. Personal data belongs in agent memory/config, not in skills (which may be public repos).

## Information Boundaries

- Generic/framework skills (`ac-django`, `ac-python`) must **not** contain project-specific or proprietary details.
- Project-specific skills (in overlay repos) may reference their project freely but must not leak into generic skills.

## Version policy (`ac-python`, `ac-django`)

Maintainer rules for keeping the two language skills on one current line. `tests/test_version_policy.py` enforces the phrasing.

### `ac-python`

`ac-python` documents **one** Python line: the current one. Keep it that way when
you update it.

- **Main path = the current feature release.** Today that is Python **3.15**. When
  3.16 ships, the main path moves to it in the same edit.
- **Unmarked prose means the current line, and there is no marker form.** Python
  ships features only in a feature release, and the main path always *is* the
  current feature release — so nothing in it can post-date the line, and a version
  suffix would have nothing to qualify. (This is where the sibling `ac-django`
  policy differs: Django adds features *within* a line, so it needs version
  markers; Python does not.) Do not write "On Python 3.X+, ..." or "if you are on
  3.13" in the main path — a conditional in the main path is the defect this rule
  exists to stop.
- **Older lines get one trailing section each, at the end of `SKILL.md`**, and
  nothing anywhere else — the reference files carry the current line only and get
  no trailing section of their own. Today that is `## Previous line: Python 3.14`.
  It carries the diff a reader on that version needs: what is missing, what to
  use instead, and what to change on upgrade.
- **Research order when refreshing.** `https://docs.python.org/3/whatsnew/` and
  the library reference first. Then the sources already cited under Canonical
  Sources. Blogs and newsletters last, briefly, for what the docs do not cover.
- **Rotation.** Each October a new line ships: re-base unmarked prose on it,
  replace the trailing section with the line being retired.

### `ac-django`

`ac-django` documents **one** Django line: the current one. Keep it that way when
you update it.

- **Main path = the current feature release.** Today that is Django **6.1**. When
  a newer feature release lands, the main path moves to it in the same edit.
- **Unmarked prose means the first release of the current line** — Django **6.0**.
  Anything the line gained *after* that carries a `(6.1+)` marker placed right
  after the API or feature it qualifies: `` `QuerySet.fetch_mode()` (6.1+) ``. One
  form only. Do not write "Django X.Y+ adds", "new in X.Y", "as of X.Y", or a
  `### Django X.Y note` heading — the marker is the whole convention, and it is
  only useful if it is the only one.
- **Older lines get one trailing section each, at the end of `SKILL.md`**, and
  nothing anywhere else — the reference files carry the current line only and get
  no trailing section of their own. Today that is
  `## Previous line: Django 5.2 LTS`. It carries the diff a reader on that
  version needs: what is missing, what to use instead, and what to change on
  upgrade. A version note interrupting the main path is a defect — move it down.
- **Research order when refreshing.** Release notes and official docs first
  (`docs.djangoproject.com/en/<version>/releases/<version>/` and the topic
  pages they link). Then the authors already cited under the skill's Canonical Sources. Blogs
  and newsletters last, briefly, for what the docs do not cover.
- **Rotation.** When Django releases the next line, the current trailing section
  is replaced by the line being retired, unmarked prose is re-based on the new
  line's first release, and markers below that release are dropped. Django 6.2 is
  the last release under the `A.B` scheme; the next feature releases are Django
  2028 and 2029. "Current line" then means the newest such release, and the same
  rules apply unchanged.

## Trigger QA (release gate)

Before shipping changes to `ac-python` or `ac-django`, check activation with these prompts. If a skill under- or over-triggers, tighten its `description` cues.

### `ac-python`

- Should trigger:
  - "Write a CLI script that processes CSV files."
  - "Review this Python class for design issues."
  - "Set up testing for this Python microservice."
- Should NOT trigger:
  - "Set up git worktrees for a ticket."
  - "Implement project delivery workflow."
  - "Create a Notion research summary."

### `ac-django`

- Should trigger:
  - "Add a Django model field and migration."
  - "Review this DRF serializer and queryset for performance issues."
  - "Fix this Django transaction/on_commit bug."
- Should NOT trigger:
  - "Set up git worktrees for a ticket."
  - "Implement project delivery workflow and create an MR."
  - "Create a Notion research summary."
