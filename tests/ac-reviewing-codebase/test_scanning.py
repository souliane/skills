"""Which ruff `assess` runs, and how a missing tool is reported."""

import subprocess
from unittest.mock import patch
lazy from pathlib import Path

import pytest
from _cli_import import load

scanning = load("scanning")
metrics = load("codebase_metrics")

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


class TestRuffLaunch:
    @pytest.mark.parametrize(("rev", "package"), [("v0.17.6", "ruff@0.17.6"), (None, "ruff")])
    def test_runs_uv_with_its_defaults_from_outside_the_repo(
        self, tmp_path: Path, rev: str | None, package: str
    ) -> None:
        if rev is not None:
            (tmp_path / ".pre-commit-config.yaml").write_text(PRECOMMIT.format(rev=rev))
        (tmp_path / "uv.toml").write_text('[[index]]\nurl = "https://example.invalid/simple"\ndefault = true\n')

        completed = subprocess.CompletedProcess(args=[], returncode=0, stdout="", stderr="")
        with (
            patch.object(scanning.shutil, "which", return_value=None),
            patch.object(subprocess, "run", return_value=completed) as run,
        ):
            assert metrics.run_ruff(tmp_path) == metrics.RuffRun()

        run.assert_called_once()
        args = run.call_args.args[0]
        assert args[0] == "uv"
        assert "--no-config" in args[: args.index(package)]
        assert Path(args[-1]) == tmp_path.resolve()
        assert not run.call_args.kwargs["cwd"].resolve().is_relative_to(tmp_path.resolve())

    def test_preserves_ruff_target_inference_from_the_repo(self, tmp_path: Path) -> None:
        (tmp_path / ".pre-commit-config.yaml").write_text(PRECOMMIT.format(rev="v0.17.6"))
        (tmp_path / "pyproject.toml").write_text(
            '[project]\nname = "example"\nversion = "0.1.0"\nrequires-python = ">=3.13"\n'
        )
        (tmp_path / "app.py").write_text("raise PythonFinalizationError\n")

        assert metrics.run_ruff(tmp_path) == metrics.RuffRun()


def test_a_missing_tool_is_a_failed_run_not_a_crash(tmp_path: Path) -> None:
    result = scanning.run_tool(["no-such-tool-for-this-test"], cwd=tmp_path)
    assert result.returncode == 127
    assert "not found" in result.stderr
