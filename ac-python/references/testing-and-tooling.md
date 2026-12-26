# Testing and Tooling

## Testing

### Test structure mirrors `src`

```text
src/mypackage/api.py           → tests/test_api.py
src/mypackage/models.py        → tests/test_models.py
src/mypackage/utils/parser.py  → tests/utils/test_parser.py
```

### Test class mirrors the subject, test name states the behaviour

```python
# tests/test_api.py
class TestAssetService:
    def test_average_percent_weights_by_amount(self) -> None: ...
    def test_average_percent_is_zero_without_assets(self) -> None: ...
```

The class is named after the class or module under test. The method says what should happen and when, not just which method is called.

### Use `build_...` factories for test data

```python
class TestInvoice:
    def test_total_sums_line_items(self) -> None:
        invoice = Invoice(
            lines=[
                build_line_item(price=Decimal("10.00"), qty=2),
                build_line_item(price=Decimal("5.00"), qty=1),
            ]
        )
        assert invoice.total == Decimal("25.00")
```

### Standard pytest plugins

| Plugin | Purpose |
| --- | --- |
| `inline-snapshot` | Expected values written into the test or a file; third-party systems (below) |
| `pytest-clarity` | Clearer assertion failure diffs |
| `pytest-cov` | Coverage reporting |
| `pytest-randomly` | Randomise test order (catches order-dependence) |
| `pytest-watcher` | File-watch mode (`ptw`) |
| `pytest-xdist` | Parallel test execution (`-n auto` for CPU-bound, `-n logical` for I/O-bound) |

### Third-party systems: record, replay, compare

```bash
uv add --dev "inline-snapshot[dirty-equals]"
```

```toml
[tool.pytest.ini_options]
addopts = ["-m", "not live"]
markers = ["live: calls the real third-party system"]
```

```python
# tests/test_weather.py
import json
import os
from pathlib import Path

import httpx
import pytest
from inline_snapshot import external_file, snapshot

from weather import tomorrow

RECORDED = Path(__file__).parent / "recorded" / "forecast.json"


def scrubbed(body: dict) -> dict:
    return body | {"account": "REDACTED", "generated_at": "REDACTED"}


class TestForecastContract:
    @pytest.mark.live
    def test_real_service_still_answers_like_the_recording(self) -> None:
        with httpx.Client(base_url=os.environ["WEATHER_URL"]) as client:
            body = client.get("/forecast", params={"city": "Lyon", "days": 1}).raise_for_status().json()

        assert scrubbed(body) == external_file(RECORDED)


class TestTomorrow:
    def test_reads_sky_and_high_from_the_recorded_answer(self) -> None:
        sent = []

        def stand_in(request: httpx.Request) -> httpx.Response:
            sent.append((request.method, request.url.path, dict(request.url.params)))
            return httpx.Response(200, json=json.loads(RECORDED.read_text()))

        with httpx.Client(transport=httpx.MockTransport(stand_in), base_url="https://weather.invalid") as client:
            assert tomorrow(client, "Lyon") == "sunny, 21 degrees"

        assert sent == snapshot([("GET", "/forecast", {"city": "Lyon", "days": "1"})])
```

```bash
uv run pytest -m live --inline-snapshot=create   # first recording
uv run pytest -m live                            # does the real system still match it?
uv run pytest -m live --inline-snapshot=review   # it changed: read the diff, then accept
uv run pytest                                    # stand-in tests, no network
```

- In CI nothing is rewritten and a mismatch fails the test. Run the `live` tests on a schedule or before a release, where the credentials are.
- After a refresh, run the stand-in tests: they read the new recording, so code that no longer matches it fails there.
- `create` and `fix` don't run under `pytest-xdist`: add `-n0`.
- Values that change on every call (IDs, timestamps): replace them in `scrubbed()`. Inside `snapshot()`, use `dirty-equals` (`IsStr`, `IsNow()`), which inline-snapshot leaves as written.

### Mock scoping

**Prefer `patch.object` over string-based `patch` (Non-Negotiable).** `patch.object(module, "attr")` names the module as a real import, so a rename or move shows up in the type checker, in the editor's rename and in grep; a dotted string is only checked when the test runs, and goes stale silently in docs and helpers.

```python
import mypackage.cli as cli_mod

# WRONG — a string path that the type checker and renames do not see
with patch("mypackage.cli.shutil.which", return_value=None):
    ...

# RIGHT — a checked reference to the module
with patch.object(cli_mod.shutil, "which", return_value=None):
    ...
```

Import the module under test at the top of the test file, then use `patch.object(module, "attr")`. For subprocess mocking: `patch.object(my_mod.subprocess, "run")`.

When `patch.object` won't work (use string `patch` instead):

- `patch("django.setup")` — patching a third-party module's own function, not an attribute on your code
- `patch.dict(...)` — different API entirely

The general rule still applies: patch where the name is **looked up**, not where it is **defined**. See [unittest.mock — where to patch](https://docs.python.org/3/library/unittest.mock.html#where-to-patch).

### Magic values in tests are fine

In test files, ruff rule `PLR2004` (magic value comparisons) and `S101` (assert usage) are suppressed — direct literals and `assert` are idiomatic in tests.

Private member access (`SLF001`) is also suppressed in tests for white-box testing.

---

## Tooling

### Package manager: `uv`

```bash
uv init            # create project
uv add <pkg>       # add dependency
uv add --dev <pkg> # add dev dependency
uv run <cmd>       # run in project venv
uv sync            # sync venv with lockfile
```

Always commit `uv.lock`. Never commit `.venv/`. Set `add-bounds = "major"` under `[tool.uv]` so `uv add` writes upper-bounded constraints (e.g. `>=2.1,<3`) instead of an open-ended floor.

### Linting and formatting: `ruff`

`ruff` handles both linting (`ruff check`) and formatting (`ruff format`).

Standard `pyproject.toml` configuration:

```toml
[tool.ruff]
target-version = "py315"
line-length = 120
fix = true
lint.select = ["ALL"]
lint.ignore = [
  "CPY001",  # missing-copyright-notice
  "D100", "D101", "D102", "D103", "D104", "D105", "D106", "D107",  # no docstrings
  "D203",    # one-blank-line-before-class (conflicts with D211)
  "D213",    # multi-line-summary-second-line (conflicts with D212)
  "DOC201", "DOC402", "DOC501",  # docstring content (docstrings are optional)
  "INP001",  # implicit-namespace-package (scripts are not packages)
  "ISC002",  # multi-line-implicit-string-concatenation
  "PLW1514", # unspecified-encoding: UTF-8 is the default on 3.15 (PEP 686)
  "RUF201",  # rule-codes-in-selectors (preview): this config lists rule codes
]
# Formatter-conflicting rules — must be disabled when using ruff format.
# https://docs.astral.sh/ruff/formatter/#conflicting-lint-rules
lint.extend-ignore = [
  "COM812", "COM819",
  "D206", "D300",
  "E111", "E114", "E117",
  "ISC001",
  "Q000", "Q001", "Q002", "Q003", "Q004",
  "W191",
]
lint.per-file-ignores."tests/**/*.py" = [
  "PLC1901",  # compare-to-empty-string
  "PLC2701",  # import-private-name
  "PLR0904",  # too-many-public-methods
  "PLR2004",  # magic value comparisons
  "PLR6301",  # no-self-use
  "S101",     # assert statements
  "S108",     # hardcoded-temp-file
  "S404",     # suspicious-subprocess-import (tests mock subprocess)
  "SLF001",   # private member access
]
lint.flake8-implicit-str-concat.allow-multiline = false
lint.flake8-tidy-imports.banned-api."__future__.annotations" = { msg = "Use X | Y syntax" }
lint.fixable = ["ALL"]
lint.unfixable = ["F401", "RUF100"]  # removals: review them, never auto-apply
lint.pylint.max-args = 5
lint.pylint.max-bool-expr = 5
lint.pylint.max-branches = 12
lint.pylint.max-locals = 15
lint.pylint.max-nested-blocks = 5
lint.pylint.max-returns = 6
lint.pylint.max-statements = 50
lint.preview = true
```

### Linter/type-checker suppression discipline (Non-Negotiable)

**Fix the issue, don't suppress it.** `# noqa`, `# ty: ignore`, and per-file ignores exist for *legitimate* cases, not convenience. A suppression added to save time creates technical debt that compounds silently.

**Legitimate suppressions:**

- **False positives:** The linter flags something that is actually correct (e.g., `S603` on subprocess calls in test helpers that only run `git`).
- **Framework constraints:** The code must follow a pattern the linter can't understand (e.g., `PLC0415` for imports inside pytest fixtures that need deferred loading).
- **Per-file ignores for test idioms:** `PLR2004` (magic values), `S101` (assert), `SLF001` (private access) are correctly suppressed in test files — tests legitimately use these patterns.

**Illegitimate suppressions (fix these instead):**

- Suppressing type errors because you didn't bother writing correct annotations.
- Suppressing complexity warnings (`C901`, `PLR0912`) instead of refactoring.
- Suppressing security warnings (`S`) in production code without justification.
- Global or per-file suppression of a rule that only fires on 1-2 lines — use inline `# noqa` instead.

**Every `# noqa` and `# ty: ignore` must include the rule code** (`# noqa: S603`, `# ty: ignore[invalid-assignment]`, not a bare `# noqa`). Bare suppressions hide what's being silenced and stop ruff's `RUF100` and ty's `unused-ignore-comment` from catching stale suppressions.

### Ruff safety: auto-fix

**Destructive auto-fix:** Never run `ruff check` with `fix = true` for rules that **remove** code (e.g., RUF100 removes noqa comments, F401 removes imports). Always preview with `--no-fix` first, verify the removals are safe, then apply selectively.

### Type checking: `ty`

Use `ty`, Astral's type checker:

```toml
[tool.ty]
environment = { python-version = "3.15" }
terminal = { error-on-warning = true }

[tool.ty.rules]
division-by-zero = "error"
no-matching-overload = "error"
possibly-unresolved-reference = "error"
unused-ignore-comment = "error"
```

Django projects use ty with `django-stubs` (see `ac-django`).

### Pre-commit: `prek`

`prek` is a faster drop-in replacement for `pre-commit`. Install once:

```bash
uv tool install prek
```

Standard `.pre-commit-config.yaml` hook set (organized by phase):

```yaml
# Hook order only: pin every repo with a `rev:` (`prek autoupdate --freeze`).
repos:
  # Phase 1 - Init
  - repo: https://github.com/astral-sh/uv-pre-commit
    hooks: [{ id: uv-lock }, { id: uv-sync, args: ["--locked", "--all-packages"] }]
  # Phase 2 - Formatters
  - repo: https://github.com/astral-sh/ruff-pre-commit
    hooks: [{ id: ruff-format }]
  - repo: https://github.com/pre-commit/pre-commit-hooks
    hooks: [{ id: end-of-file-fixer }, { id: trailing-whitespace }, { id: mixed-line-ending, args: [--fix=lf] }]
  - repo: https://github.com/DavidAnson/markdownlint-cli2
    hooks: [{ id: markdownlint-cli2, args: [--fix] }]
  - repo: https://github.com/tox-dev/pyproject-fmt
    hooks: [{ id: pyproject-fmt, files: ^pyproject\.toml$ }]
  - repo: https://github.com/pappasam/toml-sort
    hooks: [{ id: toml-sort-fix, exclude: ^(pyproject\.toml|uv\.lock)$ }]
  # Phase 3 - Fast syntax
  - repo: https://github.com/pre-commit/pre-commit-hooks
    hooks: [{ id: check-added-large-files }, { id: check-json }, { id: check-merge-conflict }, { id: check-toml }, { id: check-yaml }]
  # Phase 4 - Linters
  - repo: https://github.com/astral-sh/ruff-pre-commit
    hooks: [{ id: ruff-check, args: [--fix] }]
  - repo: https://github.com/pre-commit/pygrep-hooks
    hooks: [{ id: rst-backticks }, { id: rst-directive-colons }, { id: rst-inline-touching-normal }, { id: text-unicode-replacement-char }]
  - repo: https://github.com/codespell-project/codespell
    hooks: [{ id: codespell, args: [--write-changes] }]
  - repo: https://github.com/editorconfig-checker/editorconfig-checker.python
    hooks: [{ id: editorconfig-checker }]
  # Phase 5 - Type check
  # (local hook: uv run ty check)
  # Phase 6 - Security & custom
  - repo: https://github.com/gitleaks/gitleaks
    hooks: [{ id: gitleaks }]
  # Phase 7 - Slow (safety, pytest)
  # (local hooks: safety, pytest)
  # Phase 8 - Commit-msg
  - repo: https://github.com/compilerla/conventional-pre-commit
    hooks: [{ id: conventional-pre-commit, stages: [commit-msg], args: [--verbose] }]
```

### Quality gate (run after every change)

```bash
uv run prek run --all-files   # linting, formatting, type checks, codespell, ...
uv run pytest                  # full test suite
```

### CLI tooling: `typer`

**Rule: all Python scripts with CLI input MUST use typer + uv shebang + uv inline metadata.**

In standalone scripts, never use raw `sys.argv` parsing or `argparse`; Django management commands follow `ac-django`. Use `typer` — it derives the CLI from type-annotated function signatures and provides automatic `--help`, validation, and tab completion for free.

#### Required boilerplate

Every script must start with the uv shebang and inline metadata block:

```python
#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.15"
# dependencies = [
#   "typer>=0.29",
# ]
# ///

from typing import Annotated

import typer

app = typer.Typer(add_completion=False)


@app.command()
def main(
    name: Annotated[str, typer.Argument(help="Required positional arg")],
    *,
    verbose: Annotated[bool, typer.Option("--verbose", help="Enable verbose output")] = False,
) -> None: ...


if __name__ == "__main__":
    app()
```

Key conventions:

- Always use `add_completion=False` (our scripts don't need shell completion).
- Declare parameters with `Annotated[..., typer.Argument()]` for positional args and `Annotated[..., typer.Option()]` for flags; booleans are keyword-only (ruff B008, FBT).
- Keep the core logic in a separate function; the `@app.command()` function just parses args and calls it.
- Use `sys.exit(return_code)` for exit codes — cleaner than `raise typer.Exit()` when the core function returns an int.
- For passthrough args (e.g. pytest flags), use `context_settings={"allow_extra_args": True, "ignore_unknown_options": True}` and read `ctx.args`.
- Add extra dependencies (e.g. `pyyaml>=6.0`, `requests>=2.31`) to the metadata block as needed.
- **Table output: use `rich.Table`** (already a transitive dependency of `typer`). Never hand-format tables with f-string padding or manual column alignment — `rich.Table` handles alignment, borders, and terminal width automatically.

### Module borders: `tach`

[Tach](https://github.com/tach-org/tach) says which package may use which, from the first commit on. It reads the lazy imports of Python 3.15 too.

```toml
# tach.toml
exact = true                         # an edge nobody uses any more goes
forbid_circular_dependencies = true
root_module = "forbid"               # a new package has to be named here
source_roots = [ "src" ]

[[modules]]
depends_on = [ "myproject.ledger" ]
path = "myproject.billing"

[[modules]]
depends_on = [ ]
path = "myproject.ledger"

[[interfaces]]                       # the one door: what others may use of it
expose = [ "Entry", "post_entry" ]
from = [ "myproject.ledger" ]
```

- `uv run tach sync` writes today's edges down, `uv run tach check` runs as a commit hook and in CI.
- Existing circles: list them, let the list only get shorter, then forbid them.
- Never `tach show --web`: it uploads the module graph.
