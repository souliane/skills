"""Write references/components.md from the component registry: one home for each component's API.

Each component's tag, whether it is a block, its parameters with their defaults, and its
docstring, grouped by the module that defines it. ``cli.py docs`` writes the file;
``cli.py docs --check`` (and a test) fails when it is out of date.
"""

import inspect
import re
from pathlib import Path
from typing import TYPE_CHECKING

import uicatalogue

if TYPE_CHECKING:
    from ac_ui.registry import Component

SKILL_DIR = Path(__file__).resolve().parents[1]
REFERENCE = SKILL_DIR / "references" / "components.md"
HEADER = """\
# Components

Generated from the component registry by `./ac-ui/scripts/cli.py docs`; do not edit by hand.
Every component is a Django tag (`{% ac_<name> ... %}`, a block ends with `{% endac_<name> %}`)
and `ac_ui.render("<name>", ...)`. Extra keyword arguments, where a component takes them, pass
through the attribute allow-list (`hx_*`, `aria_*`, `data_*` and a few plain names).
"""


def _annotation(param: inspect.Parameter) -> str:
    if param.annotation is inspect.Parameter.empty:
        return ""
    text = param.annotation if isinstance(param.annotation, str) else inspect.formatannotation(param.annotation)
    return re.sub(r"\b(collections\.abc|typing)\.", "", text)


def _default(param: inspect.Parameter) -> str:
    if param.kind is param.VAR_KEYWORD:
        return "attributes"
    if param.default is inspect.Parameter.empty:
        return "required"
    return f"`{param.default!r}`"


def _component(component: "Component") -> list[str]:
    kind = "block" if component.block else "tag"
    lines = [f"### `{component.name}` ({kind}: `{{% {component.tag_name} %}}`)", ""]
    doc = inspect.getdoc(component.build) or ""
    if doc:
        lines += [doc, ""]
    params = [p for p in component.signature.parameters.values() if p.name != "content"]
    params = [p for p in params if p.name not in component.context_keys or p.name == "csrf_token"]
    if params:
        lines += ["| Parameter | Type | Default |", "| --- | --- | --- |"]
        for param in params:
            name = f"`**{param.name}`" if param.kind is param.VAR_KEYWORD else f"`{param.name}`"
            note = " (from the page's context)" if param.name in component.context_keys else ""
            cells = [f"{name}{note}", f"`{_annotation(param)}`".replace("``", ""), _default(param)]
            lines.append("| " + " | ".join(cell.replace("|", "\\|") for cell in cells) + " |")
        lines.append("")
    return lines


def render_reference() -> str:
    """The text of references/components.md."""
    uicatalogue.import_package()
    from ac_ui.engine import ensure_settings

    ensure_settings()
    import ac_ui.rendering  # ruff: ignore[unused-import] - registers every component
    from ac_ui.registry import REGISTRY

    by_module: dict[str, list[Component]] = {}
    for component in sorted(REGISTRY.values(), key=lambda c: c.name):
        by_module.setdefault(component.build.__module__.rsplit(".", 1)[-1], []).append(component)
    lines = [HEADER]
    for module, components in sorted(by_module.items()):
        title = (inspect.getdoc(__import__(f"ac_ui.components.{module}", fromlist=["x"])) or module).split("\n")[0]
        lines += [f"## {module.capitalize()}", "", title, ""]
        for component in components:
            lines += _component(component)
    return "\n".join(lines).rstrip("\n") + "\n"


def write_reference(path: Path = REFERENCE) -> bool:
    """Write the reference; returns whether it changed."""
    text = render_reference()
    changed = not path.is_file() or path.read_text(encoding="utf-8") != text
    if changed:
        path.write_text(text, encoding="utf-8")
    return changed
