"""Each coding rule in ac-python / ac-django is defined once; other places point at it.

This pins the defining sentences verbatim, so it catches copies, not paraphrases.
"""

from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILL_DIRS = ("ac-python", "ac-django")

# The defining sentence of each rule, and the one file allowed to hold it.
DEFINITIONS = {
    "Behaviour that coordinates several objects is a method on the object": "ac-python/references/oop-and-design.md",
    "| workflow across models, one model owns the others |": "ac-django/SKILL.md",
    "No ports-and-adapters layer by default.": "ac-python/references/oop-and-design.md",
    "**state changes that carry a rule**": "ac-django/SKILL.md",
}


def _holders(phrase: str) -> list[str]:
    return sorted(
        path.relative_to(REPO_ROOT).as_posix()
        for skill in SKILL_DIRS
        for path in (REPO_ROOT / skill).rglob("*.md")
        if phrase in path.read_text(encoding="utf-8")
    )


@pytest.mark.parametrize(("phrase", "home"), DEFINITIONS.items())
def test_rule_is_defined_only_in_its_home(phrase: str, home: str) -> None:
    assert _holders(phrase) == [home]
