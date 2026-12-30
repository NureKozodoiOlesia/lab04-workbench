"""Моделі ембедингів: Gemini для роботи, заглушка для тестів."""

import hashlib
import math
import re
import time

from google import genai
from google.genai import errors, types


def normalize(vector: list[float]) -> list[float]:
    norm = math.sqrt(sum(x * x for x in vector)) or 1.0
    return [x / norm for x in vector]


class GeminiEmbedder:
    def __init__(self, model: str = "gemini-embedding-001", dim: int = 768):
        self.model, self.dim = model, dim
        self.name = f"{model}:{dim}"
        self.calls = 0
        self._client = None

    def _request(self, texts: list[str], task: str | None) -> list[list[float]]:
        self._client = self._client or genai.Client()
        config = types.EmbedContentConfig(
            task_type=task, output_dimensionality=self.dim
        )
        delay = 10
        for attempt in range(5):
            self.calls += 1
            try:
                response = self._client.models.embed_content(
                    model=self.model,
                    contents=[
                        types.Content(parts=[types.Part(text=t)]) for t in texts
                    ],
                    config=config,
                )
                return [normalize(list(e.values)) for e in response.embeddings]
            except errors.APIError as exc:
                if exc.code not in (429, 500, 503, 504) or attempt == 4:
                    raise
                print(f" embeddings {exc.code}, повтор через {delay} с")
                time.sleep(delay)
                delay *= 2

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        vectors = []
        for i in range(0, len(texts), 50):
            vectors += self._request(texts[i : i + 50], "RETRIEVAL_DOCUMENT")
        return vectors

    def embed_query(self, text: str) -> list[float]:
        return self._request([text], "RETRIEVAL_QUERY")[0]


class Gemini2Embedder(GeminiEmbedder):
    """gemini-embedding-2 не має task_type, тип задачі пишуть у тексті."""

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [
            self._request([f"title: none | text: {t}"], None)[0] for t in texts
        ]

    def embed_query(self, text: str) -> list[float]:
        return self._request([f"task: search result | query: {text}"], None)[0]


class MiniLMEmbedder:
    """Стандартна модель Chroma all-MiniLM-L6-v2, працює локально."""

    name = "all-MiniLM-L6-v2"

    def __init__(self):
        from chromadb.utils.embedding_functions import DefaultEmbeddingFunction

        self.function = DefaultEmbeddingFunction()
        self.calls = 0

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [[float(x) for x in v] for v in self.function(texts)]

    def embed_query(self, text: str) -> list[float]:
        return self.embed_documents([text])[0]


class HashEmbedder:
    """Вектор із триграм символів. Лише для тестів без мережі."""

    def __init__(self, dim: int = 512):
        self.dim = dim
        self.name = f"hash-trigram:{dim}"
        self.calls = 0

    def _vector(self, text: str) -> list[float]:
        vector = [0.0] * self.dim
        for word in re.findall(r"\w+", text.lower()):
            padded = f"#{word}#"
            for i in range(len(padded) - 2):
                digest = hashlib.md5(padded[i : i + 3].encode()).digest()
                vector[int.from_bytes(digest[:4], "little") % self.dim] += 1
        return normalize(vector)

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        self.calls += 1
        return [self._vector(t) for t in texts]

    def embed_query(self, text: str) -> list[float]:
        self.calls += 1
        return self._vector(text)
