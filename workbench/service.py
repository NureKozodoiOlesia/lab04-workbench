"""Сервісний шар. Інтерфейс Streamlit викликає лише ці методи."""

import asyncio
import re
import time
from collections.abc import Callable
from urllib.parse import quote

from google.adk.runners import InMemoryRunner
from google.genai import types

from agent.loop import run_agent
from app.agent import build_workflow
from eval.citations import CITATION, check_citations

from .config import PRICE_INPUT, PRICE_OUTPUT
from .journal import Journal

SOURCE_PATH = re.compile(r'source="\[\[([^\]]+)\]\]" path="([^"]+)"')


def cost(input_tokens: int, output_tokens: int) -> float:
    return (input_tokens * PRICE_INPUT + output_tokens * PRICE_OUTPUT) / 1e6


class Workbench:
    def __init__(self, tools, model, journal: Journal, mode: str, decide=None):
        self.tools, self.model, self.journal = tools, model, journal
        self.mode, self.decide = mode, decide

    def obsidian_uri(self, path: str) -> str:
        return f"obsidian://open?vault={quote(self.tools.vault.name)}&file={quote(path)}"

    def ask(self, question: str, on_step: Callable | None = None) -> dict:
        """Чат з базою знань: відповідь, трасування і джерела."""
        started = time.perf_counter()
        extra = {"decide": self.decide} if self.decide else {}
        state = run_agent(question, self.tools, **extra)
        for record in state.trace:
            if on_step:
                on_step(record)
        observations = [r["observation"] for r in state.trace]
        check = check_citations(state.final_answer, observations)
        found = {
            source: path
            for text in observations
            for source, path in SOURCE_PATH.findall(text or "")
        }
        cited = CITATION.findall(state.final_answer or "")
        sources = [
            {"name": c, "uri": self.obsidian_uri(found[c])}
            for c in dict.fromkeys(cited)
            if c in found
        ]
        run_id = self.journal.add(
            kind="chat",
            mode=self.mode,
            request=question,
            seconds=round(time.perf_counter() - started, 2),
            llm_calls=state.llm_calls,
            input_tokens=state.tokens,
            output_tokens=0,
            cost_usd=cost(state.tokens, 0),
            stop_reason=state.stop_reason,
            unconfirmed_citations=len(check["invalid"]),
        )
        return {
            "answer": state.final_answer,
            "sources": sources,
            "unconfirmed": check["invalid"],
            "run_id": run_id,
        }

    def run_team(self, code: str, on_event: Callable | None = None) -> dict:
        return asyncio.run(self._run_team(code, on_event))

    async def _run_team(self, code: str, on_event) -> dict:
        workflow = build_workflow(self.model, self.tools.search_knowledge)
        runner = InMemoryRunner(agent=workflow, app_name="workbench")
        session = await runner.session_service.create_session(
            app_name="workbench", user_id="dev"
        )
        calls, tokens_in, tokens_out, message_text = 0, 0, 0, ""
        started = time.perf_counter()
        message = types.Content(role="user", parts=[types.Part(text=code)])
        async for event in runner.run_async(
            user_id="dev", session_id=session.id, new_message=message
        ):
            node = (event.node_info.path or "") if event.node_info else ""
            node = node.split("/")[-1]
            if event.author != workflow.name and event.author != "user":
                calls += 1
            if usage := event.usage_metadata:
                tokens_in += usage.prompt_token_count or 0
                tokens_out += (usage.candidates_token_count or 0) + (
                    usage.thoughts_token_count or 0
                )
            if event.content and event.content.parts:
                message_text = "".join(p.text or "" for p in event.content.parts)
            if on_event and node:
                route = event.actions.route if event.actions else None
                on_event(node, route)
        session = await runner.session_service.get_session(
            app_name="workbench", user_id="dev", session_id=session.id
        )
        state = dict(session.state)
        run_id = self.journal.add(
            kind="team",
            mode=self.mode,
            request=code.strip().splitlines()[0][:80] if code.strip() else "",
            seconds=round(time.perf_counter() - started, 2),
            llm_calls=calls,
            input_tokens=tokens_in,
            output_tokens=tokens_out,
            cost_usd=cost(tokens_in, tokens_out),
            drafts=state.get("drafts"),
            stop_reason=state.get("stop_reason", "rejected"),
        )
        return {
            "state": state,
            "message": message_text,
            "run_id": run_id,
            "ok": "report" in state,
        }

    def save_to_inbox(self, title: str, content: str, confirmed: bool) -> str:
        """Запис у сховище лише після підтвердження і без перезапису."""
        if not confirmed:
            return "DENIED: немає підтвердження користувача."
        clean = re.sub(r"[^\w\- ]", "", title).strip() or "План"
        inbox = self.tools.vault / "Inbox"
        name, number = clean, 2
        while (inbox / f"{name}.md").exists():
            name, number = f"{clean} {number}", number + 1
        return self.tools.write_note(name, content, confirm=lambda _: "y")
