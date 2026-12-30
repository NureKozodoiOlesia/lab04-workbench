"""Артефакт етапу: план рефакторингу .md з чек-листом."""

from datetime import date


def plan_markdown(state: dict, done: set[int] = frozenset()) -> str:
    smells = (state.get("smells") or {}).get("smells", [])
    steps = (state.get("plan") or {}).get("steps", [])
    risks = {r["step"]: r for r in (state.get("risks") or {}).get("risks", [])}
    tests = (state.get("tests") or {}).get("tests", [])
    lines = [
        "# План рефакторингу",
        "",
        f"Дата: {date.today():%d.%m.%Y}. Виконано кроків: "
        f"{len(done & {s['order'] for s in steps})} з {len(steps)}.",
        "",
        "## Тести до змін",
        *[f"- [ ] {t}" for t in tests],
        "",
        "## Кроки",
    ]
    for s in steps:
        mark = "x" if s["order"] in done else " "
        lines.append(
            f"- [{mark}] {s['order']}. **{s['technique']}** ({s['smell_id']}): "
            f"{s['action']}"
        )
        if risk := risks.get(s["order"]):
            lines.append(f"  - ризик {risk['level']}: {risk['description']}")
    lines += ["", "## Запахи коду"]
    lines += [
        f"- {s['id']}. **{s['name']}**, рядок {s['line']}: {s['reason']}"
        for s in smells
    ]
    return "\n".join(lines) + "\n"
