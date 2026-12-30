"""Читання сховища Obsidian: властивості, теги, вікі-посилання."""

import hashlib
import re
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import frontmatter

# [[Нотатка]], [[Нотатка|підпис]], [[Нотатка#Розділ|підпис]]
WIKILINK = re.compile(r"\[\[([^\]|#]+)(?:#([^\]|]*))?(?:\|([^\]]+))?\]\]")


@dataclass
class Note:
    path: str
    title: str
    body: str
    tags: list[str]
    links: list[str]
    content_hash: str


def strip_wikilinks(text: str) -> str:
    return WIKILINK.sub(lambda m: (m.group(3) or m.group(1)).strip(), text)


def is_hidden(relative: Path) -> bool:
    """Службові теки (.obsidian, _templates) до бази не потрапляють."""
    return any(part.startswith((".", "_")) for part in relative.parts)


def parse_note(vault: Path, file: Path) -> Note:
    raw = file.read_text(encoding="utf-8")
    post = frontmatter.loads(raw)
    tags = post.get("tags") or []
    if isinstance(tags, str):
        tags = tags.split(",")
    # службове попередження про чернетку не є змістом нотатки
    body = "\n".join(
        line for line in post.content.splitlines() if not line.startswith("> ")
    )
    return Note(
        path=file.relative_to(vault).as_posix(),
        title=file.stem,
        body=body,
        tags=[str(t).strip().lstrip("#") for t in tags if str(t).strip()],
        links=sorted({m.group(1).strip() for m in WIKILINK.finditer(body)}),
        content_hash=hashlib.sha256(raw.encode()).hexdigest(),
    )


def iter_notes(vault: Path) -> Iterator[Note]:
    for file in sorted(vault.rglob("*.md")):
        if not is_hidden(file.relative_to(vault)):
            yield parse_note(vault, file)


def resolve_note_path(vault: Path, name: str) -> Path:
    """Шлях або назва нотатки від моделі -> файл усередині сховища."""
    vault = vault.resolve()
    clean = name.strip().strip("[]").split("#")[0].split("|")[0]
    if not clean.endswith(".md"):
        clean += ".md"
    target = (vault / clean).resolve()
    if not target.is_relative_to(vault):
        raise ValueError(f"path outside the vault: {name!r}")
    if target.is_file() and not is_hidden(target.relative_to(vault)):
        return target
    stem = Path(clean).stem.lower()
    for file in vault.rglob("*.md"):
        if file.stem.lower() == stem and not is_hidden(file.relative_to(vault)):
            return file
    raise FileNotFoundError(name)
