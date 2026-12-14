"""CI scans every push and pull request with the shared deny-list action from skill-repo-boilerplate."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORKFLOW = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
PRE_COMMIT = (ROOT / ".pre-commit-config.yaml").read_text(encoding="utf-8")


def test_the_lint_job_runs_the_shared_action_with_the_secret() -> None:
    assert re.search(r"uses: souliane/skill-repo-boilerplate/\.github/actions/denylist-scan@[0-9a-f]{40}", WORKFLOW)
    assert "denylist: ${{ secrets.DENYLIST }}" in WORKFLOW


def test_the_action_and_the_hooks_use_the_same_boilerplate_commit() -> None:
    action = re.search(r"denylist-scan@([0-9a-f]{40})", WORKFLOW)
    hooks = re.search(r"skill-repo-boilerplate\n\s*rev: ([0-9a-f]{40})", PRE_COMMIT)
    assert action
    assert hooks
    assert action.group(1) == hooks.group(1)


def test_the_checkout_keeps_history_for_the_base() -> None:
    assert "fetch-depth: 0" in WORKFLOW


def test_banned_terms_is_not_in_preks_skip_list() -> None:
    skipped = re.findall(r"^\s*SKIP:\s*(.+)$", WORKFLOW, re.MULTILINE)
    assert not any("banned-terms" in line for line in skipped)
