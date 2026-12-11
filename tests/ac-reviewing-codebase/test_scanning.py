"""Which ruff `assess` runs, and how a missing tool is reported."""

lazy from pathlib import Path

import pytest
from _cli_import import load

scanning = load("scanning")

PRECOMMIT = "repos:\n  - repo: https://github.com/astral-sh/ruff-pre-commit\n    rev: {rev}\n    hooks: []\n"


class TestPinnedRuffVersion:
    @pytest.mark.parametrize(
        "rev",
        ["v0.17.6", "'v0.17.6'", "9026c9127e153371d7a78dfcb0c45ae2046a3d10  # v0.17.6", "abc123  # frozen: v0.17.6"],
    )
    def test_reads_the_pre_commit_rev(self, tmp_path: Path, rev: str) -> None:
        (tmp_path / ".pre-commit-config.yaml").write_text(PRECOMMIT.format(rev=rev), encoding="utf-8")
        assert scanning.pinned_ruff_version(tmp_path) == "0.17.6"

    def test_falls_back_to_uv_lock(self, tmp_path: Path) -> None:
        (tmp_path / "uv.lock").write_text('[[package]]\nname = "ruff"\nversion = "0.16.1"\n', encoding="utf-8")
        assert scanning.pinned_ruff_version(tmp_path) == "0.16.1"

    def test_no_pin_is_none(self, tmp_path: Path) -> None:
        assert scanning.pinned_ruff_version(tmp_path) is None

    def test_the_pin_wins_over_path(self, tmp_path: Path) -> None:
        (tmp_path / ".pre-commit-config.yaml").write_text(PRECOMMIT.format(rev="v0.17.6"), encoding="utf-8")
        assert scanning.ruff_cmd(tmp_path) == ("uv", "tool", "run", "ruff@0.17.6")


def test_a_missing_tool_is_a_failed_run_not_a_crash(tmp_path: Path) -> None:
    result = scanning.run_tool(["no-such-tool-for-this-test"], cwd=tmp_path)
    assert result.returncode == 127
    assert "not found" in result.stderr
