"""Тести без звернень до API: демонстраційні моделі та тимчасова тека."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from workbench.demo import DemoLlm, demo_decide, demo_tools
from workbench.exporter import plan_markdown
from workbench.journal import Journal, summary
from workbench.service import Workbench

CODE = "class A {\n  int f(int x) {\n    return x * 7;\n  }\n}"
UI = str(Path(__file__).parent.parent / "ui.py")


@pytest.fixture
def wb(tmp_path):
    return Workbench(
        demo_tools(tmp_path),
        DemoLlm(model="demo"),
        Journal(tmp_path / "j.db"),
        "demo",
        demo_decide,
    )


def test_exporter_marks_done_steps():
    state = {
        "plan": {
            "steps": [
                {"order": 1, "technique": "Extract Method", "smell_id": "S1",
                 "action": "a"}
            ]
        }
    }
    assert "- [x] 1." in plan_markdown(state, {1})
    assert "- [ ] 1." in plan_markdown(state)


def test_journal_rating_and_csv(tmp_path):
    journal = Journal(tmp_path / "j.db")
    run_id = journal.add(kind="team", seconds=2.0, stop_reason="max_drafts")
    journal.rate(run_id, 1)
    result = summary(journal.rows())
    assert result["max_drafts_share"] == 1.0 and result["positive_share"] == 1.0
    assert journal.to_csv().startswith("id,created,kind")


def test_knowledge_context_reaches_planner(wb):
    result = wb.run_team(CODE)
    assert "Extract Method" in result["state"]["context"]


def test_reviewers_and_lead_are_required(wb):
    nodes = []
    wb.run_team(CODE, lambda node, route: nodes.append(node.split("@")[0]))
    assert {"risk_assessor", "test_advisor", "tech_lead"} <= set(nodes)


def test_chat_returns_sources(wb):
    result = wb.ask("Як усунути Long Method?")
    assert result["sources"][0]["uri"].startswith("obsidian://open?vault=demo-vault")
    assert result["unconfirmed"] == []


def test_save_needs_confirmation_and_never_overwrites(wb):
    inbox = wb.tools.vault / "Inbox"
    assert wb.save_to_inbox("План", "текст", False).startswith("DENIED")
    assert not inbox.exists()
    wb.save_to_inbox("План", "перший", True)
    wb.save_to_inbox("План", "другий", True)
    assert "перший" in (inbox / "План.md").read_text(encoding="utf-8")
    assert (inbox / "План 2.md").exists()


def app_test(tmp_path, monkeypatch) -> AppTest:
    monkeypatch.setenv("DEMO", "1")
    monkeypatch.chdir(tmp_path)
    import streamlit

    streamlit.cache_resource.clear()
    return AppTest.from_file(UI, default_timeout=60).run()


def test_ui_has_three_tabs(tmp_path, monkeypatch):
    at = app_test(tmp_path, monkeypatch)
    assert [t.label for t in at.tabs] == [
        "База знань",
        "Команда агентів",
        "Історія і метрики",
    ]


def test_ui_chat(tmp_path, monkeypatch):
    at = app_test(tmp_path, monkeypatch)
    at.text_input(key="question").set_value("Як усунути Long Method?")
    at.button[0].click().run()
    assert any("Extract Method" in m.value for m in at.markdown)


def test_ui_team_run_and_human_in_the_loop(tmp_path, monkeypatch):
    at = app_test(tmp_path, monkeypatch)
    at.text_area(key="code").set_value(CODE)
    at.button(key="run_team").click().run()
    assert at.button(key="save").disabled
    consent = next(c for c in at.checkbox if "дозволяю" in c.label)
    consent.check().run()
    at.button(key="save").click().run()
    assert any("OK: created" in s.value for s in at.success)


def test_ui_reports_missing_settings(monkeypatch, tmp_path):
    monkeypatch.delenv("DEMO", raising=False)
    monkeypatch.setenv("GEMINI_API_KEY", "")
    monkeypatch.chdir(tmp_path)
    at = AppTest.from_file(UI, default_timeout=60).run()
    assert "GEMINI_API_KEY" in at.error[0].value
