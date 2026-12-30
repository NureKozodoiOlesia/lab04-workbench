"""Збирає робоче місце: справжнє або демонстраційне."""

from pathlib import Path

from .config import demo_mode
from .journal import Journal
from .service import Workbench


def build_workbench() -> Workbench:
    if demo_mode():
        from .demo import DemoLlm, demo_decide, demo_tools

        folder = Path("demo_data")
        tools = demo_tools(folder)
        journal = Journal(folder / "demo.db")
        return Workbench(tools, DemoLlm(model="demo"), journal, "demo", demo_decide)

    from app.agent import gemini
    from kb.indexer import index_vault
    from kb.tools import build_tools

    tools = build_tools()
    index_vault(tools.vault, tools.store)  # підхопити зміни в нотатках
    return Workbench(tools, gemini(), Journal(Path("workbench.db")), "gemini")
