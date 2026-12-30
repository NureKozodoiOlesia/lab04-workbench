"""Розбиття нотатки на фрагменти за заголовками Markdown."""

import re
from dataclasses import dataclass

from .vault import Note, strip_wikilinks

HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*$")


@dataclass
class Chunk:
    id: str
    path: str
    title: str
    heading: str
    text: str
    embed_text: str


def split_sections(body: str) -> list[tuple[str, str]]:
    """Пари (назва розділу, текст). Решітки всередині ``` не є заголовками."""
    sections: list[tuple[str, str]] = []
    heading, lines, in_code = "", [], False

    def flush():
        text = "\n".join(lines).strip()
        if text:
            sections.append((heading, text))
        lines.clear()

    for line in body.splitlines():
        if line.lstrip().startswith("```"):
            in_code = not in_code
        match = None if in_code else HEADING.match(line)
        if match:
            flush()
            heading = match.group(2) if len(match.group(1)) > 1 else ""
        else:
            lines.append(line)
    flush()
    return sections


def pack(text: str, limit: int) -> list[str]:
    """Об'єднує абзаци до limit символів, задовгий абзац ріже по пробілу."""
    paragraphs: list[str] = []
    for para in re.split(r"\n\s*\n", text):
        para = para.strip()
        while len(para) > limit:
            cut = para.rfind(" ", 0, limit)
            cut = cut if cut > 0 else limit
            paragraphs.append(para[:cut].strip())
            para = para[cut:].strip()
        if para:
            paragraphs.append(para)

    parts: list[str] = []
    for para in paragraphs:
        if parts and len(parts[-1]) + len(para) + 2 <= limit:
            parts[-1] += "\n\n" + para
        else:
            parts.append(para)
    return parts


def chunk_note(note: Note, limit: int = 1000) -> list[Chunk]:
    chunks: list[Chunk] = []
    for heading, text in split_sections(note.body):
        for part in pack(text, limit):
            name = heading or note.title
            # назва, розділ і теги дають фрагменту контекст для ембединга
            context = f"Нотатка: {note.title}\nРозділ: {name}\n"
            if note.tags:
                context += f"Теги: {', '.join(note.tags)}\n"
            chunks.append(
                Chunk(
                    id=f"{note.path}::{len(chunks)}",
                    path=note.path,
                    title=note.title,
                    heading=name,
                    text=part,
                    embed_text=context + "\n" + strip_wikilinks(part),
                )
            )
    return chunks
