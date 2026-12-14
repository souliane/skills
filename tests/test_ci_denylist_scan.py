"""CI scans every push and pull request with the deny-list, and never silences the scan instead."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORKFLOW = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")


def test_the_lint_job_runs_the_banned_terms_hook_over_the_range() -> None:
    assert "run banned-terms --from-ref" in WORKFLOW
    assert "DENYLIST: ${{ secrets.DENYLIST }}" in WORKFLOW


def test_the_checkout_keeps_history_for_the_merge_base() -> None:
    assert "fetch-depth: 0" in WORKFLOW


def test_a_missing_secret_fails_outside_forks_and_bots() -> None:
    assert "exit 1" in WORKFLOW.split("Deny-list scan", 1)[1]


def test_banned_terms_is_not_in_preks_skip_list() -> None:
    skipped = re.findall(r"^\s*SKIP:\s*(.+)$", WORKFLOW, re.MULTILINE)
    assert not any("banned-terms" in line for line in skipped)
