"""Векторний індекс у Chroma. Ембединги передаємо явно."""

from dataclasses import dataclass

import chromadb

from .chunker import Chunk


class EmbedderMismatch(RuntimeError):
    """Колекцію побудовано іншою моделлю ембедингів."""


@dataclass
class Hit:
    path: str
    title: str
    heading: str
    text: str
    distance: float  # косинусна відстань


def make_client(path, host: str | None = None):
    if host:
        name, _, port = host.partition(":")
        return chromadb.HttpClient(host=name, port=int(port or 8000))
    return chromadb.PersistentClient(path=str(path))


class KnowledgeStore:
    def __init__(self, embedder, client, collection: str = "obsidian_kb"):
        self.embedder = embedder
        self.client = client
        self.col = client.get_or_create_collection(
            name=collection,
            embedding_function=None,
            configuration={"hnsw": {"space": "cosine"}},
            metadata={"embedder": embedder.name},
        )
        built_with = (self.col.metadata or {}).get("embedder")
        if built_with != embedder.name:
            raise EmbedderMismatch(
                f"collection '{collection}' was built with {built_with}, "
                f"current embedder is {embedder.name}; rebuild the index"
            )

    def count(self) -> int:
        return self.col.count()

    def indexed_hashes(self) -> dict[str, str]:
        data = self.col.get(include=["metadatas"])
        return {m["path"]: m["note_hash"] for m in data["metadatas"]}

    def delete_note(self, path: str) -> None:
        self.col.delete(where={"path": path})

    def replace_note(
        self, chunks: list[Chunk], note_hash: str, tags: list[str]
    ) -> None:
        # спершу ембединги, щоб при помилці API старі фрагменти лишилися
        vectors = self.embedder.embed_documents([c.embed_text for c in chunks])
        self.delete_note(chunks[0].path)
        metadatas = []
        for c in chunks:
            meta = {
                "path": c.path,
                "title": c.title,
                "heading": c.heading,
                "note_hash": note_hash,
            }
            if tags:  # порожній список Chroma не приймає
                meta["tags"] = tags
            metadatas.append(meta)
        self.col.upsert(
            ids=[c.id for c in chunks],
            embeddings=vectors,
            documents=[c.text for c in chunks],
            metadatas=metadatas,
        )

    def search(self, query: str, k: int = 4, tag: str | None = None) -> list[Hit]:
        if self.count() == 0:
            return []
        result = self.col.query(
            query_embeddings=[self.embedder.embed_query(query)],
            n_results=min(k, self.count()),
            where={"tags": {"$contains": tag}} if tag else None,
            include=["documents", "metadatas", "distances"],
        )
        rows = zip(
            result["documents"][0],
            result["metadatas"][0],
            result["distances"][0],
        )
        return [
            Hit(m["path"], m["title"], m["heading"], doc, float(d))
            for doc, m, d in rows
        ]
