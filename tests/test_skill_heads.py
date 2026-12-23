from pathlib import Path, PurePath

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


@pytest.mark.parametrize(
    ("skill", "file", "is_called_for"),
    [
        ("ac-python", "src/shop/cart.py", True),
        ("ac-python", "README.md", False),
        ("ac-django", "manage.py", True),
        ("ac-django", "shop/models.py", True),
        ("ac-django", "shop/migrations/0002_price.py", True),
        ("ac-django", "scripts/build.py", False),
    ],
)
def test_the_files_that_call_for_a_skill(skill: str, file: str, *, is_called_for: bool) -> None:
    _, head, _ = (ROOT / skill / "SKILL.md").read_text(encoding="utf-8").split("---\n", 2)

    paths = yaml.safe_load(head)["paths"]

    assert any(PurePath(file).full_match(pattern) for pattern in paths) is is_called_for
