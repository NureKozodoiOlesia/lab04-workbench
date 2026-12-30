"""Параметри бази знань, значення беруться з .env."""

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class KBConfig:
    vault: Path
    chroma_path: Path
    collection: str
    embed_model: str
    embed_dim: int
    chunk_chars: int
    top_k: int
    max_distance: float
    chroma_host: str | None


def load_config() -> KBConfig:
    vault = Path(os.environ["OBSIDIAN_VAULT"]).expanduser().resolve()
    if not vault.is_dir():
        raise RuntimeError(f"Сховище не знайдено: {vault}")
    return KBConfig(
        vault=vault,
        chroma_path=Path(os.getenv("CHROMA_PATH", "./chroma_data")).resolve(),
        collection=os.getenv("KB_COLLECTION", "obsidian_kb"),
        embed_model=os.getenv("EMBED_MODEL", "gemini-embedding-001"),
        embed_dim=int(os.getenv("EMBED_DIM", "768")),
        chunk_chars=int(os.getenv("CHUNK_CHARS", "1000")),
        top_k=int(os.getenv("KB_TOP_K", "4")),
        max_distance=float(os.getenv("KB_MAX_DISTANCE", "0.45")),
        chroma_host=os.getenv("CHROMA_HOST") or None,
    )
