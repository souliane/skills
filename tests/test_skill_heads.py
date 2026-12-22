from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
SKILLS = sorted(path.parent.name for path in ROOT.glob("ac-*/SKILL.md"))


@pytest.mark.parametrize("skill", SKILLS)
def test_the_head_is_valid_yaml_and_names_its_folder(skill: str) -> None:
    _, head, _ = (ROOT / skill / "SKILL.md").read_text(encoding="utf-8").split("---\n", 2)

    fields = yaml.safe_load(head)

    assert fields["name"] == skill
    assert fields["description"].strip()
