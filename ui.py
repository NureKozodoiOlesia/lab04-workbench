"""Робоче місце розробника: uv run streamlit run ui.py"""

import streamlit as st

from workbench.config import RUN_LIMIT, demo_mode, missing_settings
from workbench.exporter import plan_markdown
from workbench.factory import build_workbench
from workbench.journal import summary

STAGES = {
    "intake": "перевірка коду",
    "smell_detector": "пошук запахів коду",
    "smell_check": "перевірка знайдених запахів",
    "kb_context": "пошук у базі знань",
    "refactoring_planner": "складання плану",
    "plan_check": "перевірка плану",
    "risk_assessor": "оцінка ризиків",
    "test_advisor": "підбір тестів",
    "reviews": "збір оцінок",
    "tech_lead": "рецензія плану",
    "gate": "рішення про доопрацювання",
    "publish": "оформлення результату",
    "reject": "відхилення запиту",
}

st.set_page_config(page_title="Робоче місце рефакторингу", layout="wide")
st.title("Робоче місце: рефакторинг Java-класу")

if missing := missing_settings():
    st.error("Немає налаштувань: " + ", ".join(missing) + ". Заповніть файл .env.")
    st.stop()
if demo_mode():
    st.info("Демонстраційний режим: відповіді підмінні, ключ не використовується.")


@st.cache_resource
def workbench():
    return build_workbench()


wb = workbench()
st.session_state.setdefault("runs", 0)


def allowed() -> bool:
    if st.session_state.runs >= RUN_LIMIT:
        st.warning(f"Вичерпано ліміт {RUN_LIMIT} запусків за сесію.")
        return False
    st.session_state.runs += 1
    return True


def rating(run_id: int) -> None:
    choice = st.radio(
        "Оцінка результату",
        ["не оцінено", "корисно", "не корисно"],
        horizontal=True,
        key=f"rate_{run_id}",
    )
    if choice != "не оцінено":
        wb.journal.rate(run_id, int(choice == "корисно"))


chat_tab, team_tab, history_tab = st.tabs(
    ["База знань", "Команда агентів", "Історія і метрики"]
)

with chat_tab, st.form("chat"):
    question = st.text_input("Питання до бази знань", key="question")
    if st.form_submit_button("Запитати") and question.strip() and allowed():
        try:
            with st.status("Агент шукає в нотатках...") as status:
                st.session_state.answer = wb.ask(
                    question,
                    lambda r: status.write(f"{r['step']}. {r['action']}"),
                )
                status.update(label="Готово", state="complete")
        except Exception as exc:
            st.error(f"Запит не виконано: {exc}")

if chat := st.session_state.get("answer"):
    with chat_tab:
        st.markdown(chat["answer"])
        if chat["sources"]:
            st.subheader("Нотатки-джерела")
            st.caption("Натисніть назву, щоб відкрити нотатку в Obsidian.")
        for source in chat["sources"]:
            st.markdown(f"- [{source['name']}]({source['uri']})")
        if chat["unconfirmed"]:
            st.warning("Непідтверджені посилання: " + ", ".join(chat["unconfirmed"]))
        rating(chat["run_id"])

with team_tab:
    st.caption(
        "Вставте код Java-класу або завантажте файл, потім натисніть «Скласти план»."
    )
    upload = st.file_uploader("Файл .java", type=["java"])
    typed = st.text_area("або текст класу", height=250, key="code")
    code = upload.getvalue().decode("utf-8", "replace") if upload else typed
    if st.button("Скласти план", key="run_team") and code.strip() and allowed():
        try:
            with st.status(
                "Команда працює, це може тривати до хвилини...", expanded=True
            ) as status:

                def show_stage(node: str, route: str | None) -> None:
                    name = STAGES.get(node.split("@")[0], node)
                    status.write(f"Виконано: {name}")
                    status.update(label=f"Команда працює... виконано: {name}")

                st.session_state.team = wb.run_team(code, show_stage)
                status.update(label="Готово", state="complete")
        except Exception as exc:
            st.error(f"Запуск не виконано: {exc}")

    if team := st.session_state.get("team"):
        if not team["ok"]:
            st.warning(team["message"])
        else:
            state = team["state"]
            st.subheader("Позначте виконані кроки")
            done = {
                s["order"]
                for s in state.get("plan", {}).get("steps", [])
                if st.checkbox(
                    f"{s['order']}. {s['technique']}: {s['action']}",
                    key=f"step_{team['run_id']}_{s['order']}",
                )
            }
            total = len(state.get("plan", {}).get("steps", []))
            st.caption(f"Позначено виконаними: {len(done)} з {total}")
            plan = plan_markdown(state, done)
            with st.expander("Перегляд плану", expanded=True):
                st.markdown(plan)
            st.download_button("Завантажити план .md", plan, "refactoring-plan.md")
            confirmed = st.checkbox("Я переглянув(ла) план і дозволяю запис у сховище")
            if st.button("Зберегти в Inbox", disabled=not confirmed, key="save"):
                st.success(wb.save_to_inbox("План рефакторингу", plan, confirmed))
            rating(team["run_id"])

with history_tab:
    rows = wb.journal.rows()
    if not rows:
        st.write("Запусків ще не було.")
    else:
        st.json(summary(rows))
        st.dataframe(rows, hide_index=True)
        st.download_button("Експорт CSV", wb.journal.to_csv(), "runs.csv")
