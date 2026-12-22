#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.15"
# dependencies = ["typer>=0.12"]
# ///
"""Whether what this skill says still fits the Pi Roam installed here."""

import json
import re
from pathlib import Path
from typing import Annotated

import typer

SKILL = Path(__file__).resolve().parents[1]
PACKAGE = "node_modules/@earendil-works/pi-roam"
DOCS = re.compile(r"https://github\.com/earendil-works/pi/blob/v[\d.]+/apps/roam/(docs/[\w./-]+\.md)(?:#([\w-]+))?")
CHECKED = re.compile(r"Checked against Pi Roam (\d+\.\d+\.\d+)")
# Names in the prose that are Pi Roam's: `ThingsList`, `Meter`, `makeWorkspace`. A word such as `summary` is too common.
NAME = re.compile(r"`<?([A-Z]\w*[a-z]\w*|[a-z]+[A-Z]\w*)\b[^`]*`")
IMPORT = re.compile(r"import (?:type )?\{([^}]*)\} from \"@earendil-works/pi-roam(/[\w/-]+)\"")
PATH = re.compile(r"`(/v1[\w/-]*)`")
KIND = re.compile(r"`\"(pi\.[\w.-]+)\"[^`]*`")
# Of JavaScript, of React, or an example's own.
NOT_PI_ROAM = {
    *("Array", "Input", "Intl", "RelativeTimeFormat", "Temporal", "ZonedDateTime", "timingSafeEqual"),
    *("Please", "clientWidth", "ownSession", "scrollWidth"),
}

app = typer.Typer(add_completion=False, no_args_is_help=True, help=__doc__)


@app.callback()
def _main() -> None:
    """Keep `check` a command of its own."""


@app.command()
def check(
    package: Annotated[Path | None, typer.Option(help="The folder of the installed Pi Roam.")] = None,
) -> None:
    """Say which imports, names, kinds and headings used here are gone. Exit 1 then, 2 when Pi Roam isn't there.

    How something behaves, and what a method takes, it can't tell.
    """
    root = package or _installed()
    if root is None or not (root / "package.json").is_file():
        typer.echo("Pi Roam isn't installed here: run it in a plugin's folder, or say --package", err=True)
        raise typer.Exit(2)
    texts = {file.relative_to(SKILL).as_posix(): file.read_text(encoding="utf-8") for file in _pages()}
    checked = CHECKED.search(texts["SKILL.md"])
    installed = json.loads((root / "package.json").read_text(encoding="utf-8"))["version"]
    typer.echo(f"Pi Roam {installed} is installed; this skill was checked against {checked[1] if checked else '?'}.")
    gone = [
        *_names_gone(texts, root),
        *_entries_gone(texts, root),
        *_kinds_gone(texts, root),
        *_headings_gone(texts, root),
    ]
    for line in gone:
        typer.echo(f"  gone: {line}")
    if gone:
        raise typer.Exit(1)
    typer.echo("The imports, names, kinds and headings used here are there. How they behave wasn't looked at.")


def _pages() -> list[Path]:
    return [SKILL / "SKILL.md", *sorted((SKILL / "references").glob("*.md"))]


def _installed() -> Path | None:
    here = Path.cwd()
    return next((folder / PACKAGE for folder in [here, *here.parents] if (folder / PACKAGE).is_dir()), None)


def _names_gone(texts: dict[str, str], root: Path) -> list[str]:
    """The names of the prose, and those the code imports, that no declaration of Pi Roam or of its libraries has."""
    declared: set[str] = set()
    for folder in (root / "dist", *(root.parent / each for each in ("chord", "elanor-react", "pi-env", "pi-durable"))):
        for file in folder.rglob("*.d.ts"):
            declared.update(re.findall(r"[A-Za-z]\w+", file.read_text(encoding="utf-8")))
    gone = []
    for page, text in texts.items():
        prose = set(NAME.findall(re.sub(r"```[\s\S]*?```", "", text))) - NOT_PI_ROAM
        imported = {
            name for names, _ in IMPORT.findall(text) for name in re.findall(r"(?:type )?(\w+)(?: as \w+)?,?", names)
        }
        gone += [f"`{name}` ({page})" for name in sorted((prose | imported) - declared)]
    return gone


def _entries_gone(texts: dict[str, str], root: Path) -> list[str]:
    """The entry points, such as `/v1/server`, that the package doesn't export."""
    exports = json.loads((root / "package.json").read_text(encoding="utf-8"))["exports"]
    return [
        f"{entry} ({page})"
        for page, text in texts.items()
        for entry in sorted({*PATH.findall(text), *(path for _, path in IMPORT.findall(text))})
        if not _is_exported(f".{entry}", exports, root)
    ]


def _is_exported(entry: str, exports: dict[str, dict[str, str]], root: Path) -> bool:
    """By its name, or by a pattern such as `./v1/*` whose file is there. The longest pattern counts, as in Node."""
    if entry in exports:
        return True
    fitting = [key for key in exports if key.endswith("*") and entry.startswith(key[:-1])]
    if not fitting:
        return False
    pattern = max(fitting, key=len)
    return (root / exports[pattern]["types"].replace("*", entry.removeprefix(pattern[:-1]))).is_file()


def _kinds_gone(texts: dict[str, str], root: Path) -> list[str]:
    """The kinds named by their text that no built-in plugin's README knows."""
    known = "\n".join(file.read_text(encoding="utf-8") for file in root.glob("plugins/*/README.md"))
    return [
        f'"{kind}" ({page})'
        for page, text in texts.items()
        for kind in sorted(set(KIND.findall(text)))
        if not re.search(rf"{re.escape(kind)}(?![\w-])", known)
    ]


def _headings_gone(texts: dict[str, str], root: Path) -> list[str]:
    """The linked documents, and headings in them, that the installed docs don't have."""
    gone = []
    for page, text in texts.items():
        for path, anchor in DOCS.findall(text):
            file = root / path
            if not file.is_file():
                gone.append(f"{path} ({page})")
            elif anchor and anchor not in _anchors(file.read_text(encoding="utf-8")):
                gone.append(f"{path}#{anchor} ({page})")
    return gone


def _anchors(markdown: str) -> set[str]:
    """The headings, as GitHub writes them into an address."""
    prose = re.sub(r"```[\s\S]*?```", "", markdown)
    titles = re.findall(r"^#{1,6} +(.+?) *$", prose, re.MULTILINE)
    return {re.sub(r"[^\w\- ]", "", title.lower()).replace(" ", "-") for title in titles}


if __name__ == "__main__":
    app()
