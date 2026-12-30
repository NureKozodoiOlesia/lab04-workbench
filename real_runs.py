"""Справжні запуски через сервісний шар. Оцінки ставить людина в інтерфейсі."""

import time
from pathlib import Path

from workbench.exporter import plan_markdown
from workbench.factory import build_workbench

QUESTIONS = [
    "Яке обмеження цикломатичної складності пропонував Маккейб?",
    "Який рефакторинг усуває Feature Envy?",
    "Чим відрізняються принципи SRP та ISP?",
    "Як позбутися однакових груп параметрів?",
    "Що перевіряє Quality Gate?",
    "Як налаштувати Docker Compose?",
]
SAMPLES = sorted(Path("samples").glob("*.java"))


def main() -> None:
    wb = build_workbench()
    for question in QUESTIONS:
        result = wb.ask(question)
        print(f"\nQ: {question}\nA: {result['answer']}")
        time.sleep(15)
    Path("results/plans").mkdir(parents=True, exist_ok=True)
    for file in SAMPLES:
        result = wb.run_team(file.read_text(encoding="utf-8"))
        print(f"\n{file.name}: {result['state'].get('stop_reason')}")
        if result["ok"]:
            path = Path("results/plans") / f"{file.stem}.md"
            path.write_text(plan_markdown(result["state"]), encoding="utf-8")
        time.sleep(30)
    Path("results/runs.csv").write_text(wb.journal.to_csv(), encoding="utf-8")


if __name__ == "__main__":
    main()
