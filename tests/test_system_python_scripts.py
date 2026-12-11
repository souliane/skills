"""Scripts with a `#!/usr/bin/env python3` shebang run under the consumer's own Python.

The repo targets the newest Python, and ruff rewrites code to its syntax. These scripts are
pinned lower through `[tool.ruff] per-file-target-version`, the one list of them; this test
fails when a new one is missing from it or uses syntax its pinned version cannot parse.
"""

import ast
import fnmatch
import tomllib
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
SHEBANG = "#!/usr/bin/env python3"


def _pinned_globs() -> dict[str, tuple[int, int]]:
    config = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    pins = config["tool"]["ruff"]["per-file-target-version"]
    return {glob: (3, int(version.removeprefix("py3"))) for glob, version in pins.items()}


def _system_python_scripts() -> list[str]:
    candidates = (
        path
        for path in REPO_ROOT.rglob("*.py")
        if not any(part.startswith(".") for part in path.relative_to(REPO_ROOT).parts)
    )
    return sorted(
        path.relative_to(REPO_ROOT).as_posix()
        for path in candidates
        if path.read_text(encoding="utf-8").startswith(SHEBANG)
    )


def _lazy_import_lines(tree: ast.Module) -> list[int]:
    return [
        node.lineno
        for node in ast.walk(tree)
        if isinstance(node, ast.Import | ast.ImportFrom) and getattr(node, "is_lazy", False)
    ]


def test_the_scan_finds_the_known_scripts() -> None:
    assert "ac-django/rules/pyproject_complexity.py" in _system_python_scripts()


def test_the_checks_detect_newer_syntax() -> None:
    assert _lazy_import_lines(ast.parse("lazy import json\n")) == [1]
    with pytest.raises(SyntaxError):
        ast.parse("try:\n    pass\nexcept ValueError, KeyError:\n    pass\n", feature_version=(3, 13))


@pytest.mark.parametrize("path", _system_python_scripts())
def test_parses_on_its_pinned_python(path: str) -> None:
    versions = [version for glob, version in _pinned_globs().items() if fnmatch.fnmatch(path, glob)]
    assert versions, f"{path} runs under the system python3: add it to per-file-target-version"
    tree = ast.parse((REPO_ROOT / path).read_text(encoding="utf-8"), feature_version=versions[0])
    assert not _lazy_import_lines(tree), f"{path}: lazy import needs Python 3.15"
