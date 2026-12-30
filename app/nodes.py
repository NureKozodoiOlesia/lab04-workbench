"""Детерміновані вузли графа: перевірки і маршрути без LLM."""

from google.adk import Context, Event

from .catalog import KNOWN

MAX_DRAFTS = 3  # скільки разів планувальник може переробити план
MAX_SMELL_TRIES = 2
MAX_CODE_CHARS = 8000


def as_text(node_input) -> str:
    # перше повідомлення графа приходить як types.Content
    if hasattr(node_input, "parts"):
        return "".join(p.text or "" for p in node_input.parts or [])
    return str(node_input or "")


def number_lines(code: str) -> str:
    return "\n".join(f"{i}: {line}" for i, line in enumerate(code.splitlines(), 1))


def check_input(code: str) -> str | None:
    if len(code) > MAX_CODE_CHARS:
        return f"Код довший за {MAX_CODE_CHARS} символів, надішліть один клас."
    if "class " not in code and "record " not in code:
        return "Надішліть текст Java-класу."
    if code.count("{") != code.count("}"):
        return "У коді не збігаються фігурні дужки, клас надіслано не повністю."
    return None


def smell_issues(report: dict, lines: int) -> list[str]:
    smells = report.get("smells") or []
    if not smells:
        return ["Не знайдено жодного запаху."]
    issues = [
        f"{s.get('id')}: рядка {s.get('line')} немає у коді з {lines} рядків."
        for s in smells
        if not 1 <= s.get("line", 0) <= lines
    ]
    ids = [s.get("id") for s in smells]
    if len(ids) != len(set(ids)):
        issues.append("Ідентифікатори запахів повторюються.")
    return issues


def plan_issues(plan: dict, smells: dict) -> list[str]:
    steps = plan.get("steps") or []
    if not steps:
        return ["План порожній."]
    ids = {s.get("id") for s in smells.get("smells", [])}
    issues = []
    for step in steps:
        if step.get("technique", "").lower() not in KNOWN:
            issues.append(
                f"Крок {step.get('order')}: прийому "
                f"'{step.get('technique')}' немає в каталозі."
            )
        if step.get("smell_id") not in ids:
            issues.append(
                f"Крок {step.get('order')}: запаху {step.get('smell_id')} немає."
            )
    covered = {s.get("smell_id") for s in steps}
    issues += [f"Запах {i} не має кроку." for i in sorted(ids - covered)]
    if [s.get("order") for s in steps] != list(range(1, len(steps) + 1)):
        issues.append("Кроки мають бути пронумеровані підряд з 1.")
    return issues


def intake(ctx: Context, node_input) -> Event:
    code = as_text(node_input).strip()
    ctx.state.update(
        {
            "drafts": 0,
            "smell_tries": 0,
            "feedback": "",
            "smell_feedback": "",
            "context": "",
        }
    )
    if error := check_input(code):
        return Event(route="reject", output=error)
    ctx.state["code"] = number_lines(code)
    ctx.state["code_lines"] = len(code.splitlines())
    return Event(route="ok", output=code)


def smell_check(ctx: Context, node_input) -> Event:
    ctx.state["smell_tries"] = ctx.state.get("smell_tries", 0) + 1
    issues = smell_issues(node_input or {}, ctx.state["code_lines"])
    if issues and ctx.state["smell_tries"] < MAX_SMELL_TRIES:
        ctx.state["smell_feedback"] = " ".join(issues)
        return Event(route="fix", output=issues)
    ctx.state["smell_issues"] = issues
    return Event(route="ok", output=node_input)


def make_context_node(search):
    """Вузол бази знань: для кожного запаху шукає нотатки перед плануванням."""

    def kb_context(ctx: Context, node_input) -> Event:
        smells = (ctx.state.get("smells") or {}).get("smells", [])
        found = []
        for name in sorted({s.get("name", "") for s in smells} - {""})[:4]:
            text = search(f"Як усунути запах коду {name}?")
            if not text.startswith("NOT_FOUND"):
                found.append(text)
        ctx.state["context"] = "\n".join(found)
        return Event(output=node_input)

    return kb_context


def plan_check(ctx: Context, node_input) -> Event:
    ctx.state["drafts"] = ctx.state.get("drafts", 0) + 1
    issues = plan_issues(node_input or {}, ctx.state.get("smells") or {})
    if issues and ctx.state["drafts"] < MAX_DRAFTS:
        ctx.state["feedback"] = "Виправ план: " + " ".join(issues)
        return Event(route="fix", output=issues)
    ctx.state["plan_issues"] = issues
    return Event(route="ok", output=node_input)


def gate(ctx: Context, node_input) -> Event:
    verdict = node_input or {}
    if verdict.get("decision") == "APPROVE":
        ctx.state["stop_reason"] = "approved"
        return Event(route="publish", output=verdict)
    if ctx.state.get("drafts", 0) >= MAX_DRAFTS:
        ctx.state["stop_reason"] = "max_drafts"
        return Event(route="publish", output=verdict)
    ctx.state["feedback"] = "; ".join(verdict.get("comments", []))
    return Event(route="revise", output=verdict)


def render_report(state: dict) -> str:
    smells = (state.get("smells") or {}).get("smells", [])
    steps = (state.get("plan") or {}).get("steps", [])
    risks = (state.get("risks") or {}).get("risks", [])
    tests = (state.get("tests") or {}).get("tests", [])
    verdict = state.get("verdict") or {}
    lines = ["# План рефакторингу", "", "## Запахи коду"]
    lines += [
        f"- {s['id']}. **{s['name']}**, рядок {s['line']}: {s['reason']}"
        for s in smells
    ]
    lines += ["", "## Тести до змін", *[f"- {t}" for t in tests]]
    lines += ["", "## Кроки"]
    lines += [
        f"- [ ] {s['order']}. **{s['technique']}** ({s['smell_id']}): {s['action']}"
        for s in steps
    ]
    lines += ["", "## Ризики"]
    lines += [f"- Крок {r['step']} ({r['level']}): {r['description']}" for r in risks]
    lines += [
        "",
        "## Рішення",
        f"{verdict.get('decision', '?')} після {state.get('drafts', 0)} чернеток "
        f"(причина зупинки: {state.get('stop_reason', '?')}).",
    ]
    if verdict.get("decision") == "REVISE":
        lines += ["", "Невиконані зауваження:"]
        lines += [f"- {c}" for c in verdict.get("comments", [])]
    issues = (state.get("smell_issues") or []) + (state.get("plan_issues") or [])
    if issues:
        lines += ["", "Порушення перевірок:", *[f"- {i}" for i in issues]]
    return "\n".join(lines)


def publish(ctx: Context, node_input) -> Event:
    report = render_report(ctx.state.to_dict())
    ctx.state["report"] = report
    return Event(message=report, output=report)


def reject(node_input) -> Event:
    return Event(message=f"Запит відхилено: {node_input}", output=None)
