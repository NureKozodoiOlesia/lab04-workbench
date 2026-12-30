"""Дії агента над базою знань. Повертають рядки-спостереження."""

from datetime import date
from pathlib import Path

from .vault import parse_note, resolve_note_path, strip_wikilinks

NOT_FOUND = "NOT_FOUND"


class KnowledgeTools:
    def __init__(self, store, vault: Path, top_k: int = 4, max_distance=0.45):
        self.store, self.vault = store, vault
        self.top_k, self.max_distance = top_k, max_distance

    def search_knowledge(self, query: str, tag: str | None = None) -> str:
        hits = self.store.search(query, self.top_k, tag)
        near = [h for h in hits if h.distance <= self.max_distance]
        if not near:
            best = f"{hits[0].distance:.3f}" if hits else "n/a"
            return (
                f"{NOT_FOUND}: no notes closer than {self.max_distance} "
                f"for query '{query}' (best distance: {best})."
            )
        # теги <fragment> відділяють дані нотаток від інструкцій агента
        return "\n".join(
            f'<fragment source="[[{h.title}#{h.heading}]]" path="{h.path}" '
            f'distance="{h.distance:.3f}">\n{strip_wikilinks(h.text)}\n</fragment>'
            for h in near
        )

    def read_note(self, path: str) -> str:
        try:
            file = resolve_note_path(self.vault, path)
        except ValueError as exc:
            return f"ERROR: {exc}"
        except FileNotFoundError:
            return f"{NOT_FOUND}: note '{path}' does not exist."
        note = parse_note(self.vault, file)
        text = strip_wikilinks(note.body).strip()
        if len(text) > 4000:
            text = text[:4000] + "\n[...truncated]"
        return (
            f'<note source="[[{note.title}]]" path="{note.path}" '
            f'links="{", ".join(note.links)}">\n{text}\n</note>'
        )

    def write_note(self, title: str, content: str, confirm=input) -> str:
        """Створює нотатку лише в Inbox/ і лише після згоди людини."""
        inbox = (self.vault / "Inbox").resolve()
        target = (inbox / f"{title.strip()}.md").resolve()
        if target.parent != inbox or not title.strip():
            return f"ERROR: a note can be created only in Inbox/, got {title!r}"
        if target.exists():
            return f"ERROR: note '{title}' already exists."
        print(f"\nАгент хоче створити Inbox/{target.name}:\n{content}\n")
        if confirm("Створити? [y/N] ").strip().lower() != "y":
            return "DENIED: the user did not allow writing the note."
        inbox.mkdir(exist_ok=True)
        head = (
            f"---\ntags: [inbox]\nsource: \"агент\"\n"
            f"updated: {date.today()}\n---\n\n"
        )
        target.write_text(head + content + "\n", encoding="utf-8")
        return f"OK: created Inbox/{target.name}"


def build_tools() -> KnowledgeTools:
    from .config import load_config
    from .embedder import GeminiEmbedder
    from .store import KnowledgeStore, make_client

    cfg = load_config()
    store = KnowledgeStore(
        GeminiEmbedder(cfg.embed_model, cfg.embed_dim),
        make_client(cfg.chroma_path, cfg.chroma_host),
        cfg.collection,
    )
    return KnowledgeTools(store, cfg.vault, cfg.top_k, cfg.max_distance)
