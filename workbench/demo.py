"""Демонстраційний режим: підмінні моделі, вигадане сховище, без ключа."""

import json
from collections.abc import AsyncGenerator
from pathlib import Path

import chromadb
from google.adk.models.base_llm import BaseLlm
from google.adk.models.llm_request import LlmRequest
from google.adk.models.llm_response import LlmResponse
from google.genai import types

from kb.embedder import HashEmbedder
from kb.indexer import index_vault
from kb.store import KnowledgeStore
from kb.tools import KnowledgeTools

NOTE = """---
tags: [demo]
source: "демонстраційні дані"
---
# Long Method

## Чим усувають

Long Method усувають прийомом Extract Method: фрагмент виносять в окрему функцію.
"""

REPLIES = {
    "code smell detector": {
        "smells": [
            {"id": "S1", "name": "Long Method", "line": 2, "reason": "демо"}
        ]
    },
    "refactoring planner": {
        "steps": [
            {
                "order": 1,
                "technique": "Extract Method",
                "smell_id": "S1",
                "action": "Винести обчислення в окремий метод.",
            }
        ]
    },
    "risk assessor": {"risks": [{"step": 1, "level": "low", "description": "демо"}]},
    "test advisor": {"tests": ["порожній вхід повертає 0"]},
    "tech lead": {"decision": "APPROVE", "comments": []},
}


class DemoLlm(BaseLlm):
    replies: dict[str, dict] = REPLIES

    async def generate_content_async(
        self, llm_request: LlmRequest, stream: bool = False
    ) -> AsyncGenerator[LlmResponse, None]:
        instruction = str(llm_request.config.system_instruction or "")
        reply = next(v for k, v in self.replies.items() if k in instruction)
        text = json.dumps(reply, ensure_ascii=False)
        yield LlmResponse(
            content=types.Content(role="model", parts=[types.Part(text=text)])
        )


def demo_decide(goal, observations, step, max_steps, budget) -> dict:
    budget.spend()
    if not observations:
        return {"action": "search_knowledge", "arguments": {"query": goal}}
    answer = (
        "Демо: Long Method усувають прийомом Extract Method "
        "[[Long Method#Чим усувають]]."
    )
    return {"action": "finish", "arguments": {"answer": answer}}


def demo_tools(folder: Path) -> KnowledgeTools:
    vault = folder / "demo-vault"
    vault.mkdir(parents=True, exist_ok=True)
    note = vault / "Long Method.md"
    if not note.exists():
        note.write_text(NOTE, encoding="utf-8")
    client = chromadb.PersistentClient(path=str(folder / "chroma"))
    store = KnowledgeStore(HashEmbedder(), client, "demo_kb")
    index_vault(vault, store)
    return KnowledgeTools(store, vault, top_k=3, max_distance=1.0)
