"""Оцінка SUS. uv run python -m eval.sus usability/sus.csv"""

import csv
import sys


def sus_score(answers: list[int]) -> float:
    if len(answers) != 10 or not all(1 <= a <= 5 for a in answers):
        raise ValueError("потрібно 10 відповідей від 1 до 5")
    # непарні твердження позитивні, парні негативні
    total = sum(a - 1 if i % 2 == 0 else 5 - a for i, a in enumerate(answers))
    return total * 2.5


def main() -> None:
    scores = []
    with open(sys.argv[1], encoding="utf-8") as file:
        for row in csv.DictReader(file):
            answers = [row[f"q{i}"].strip() for i in range(1, 11)]
            if not all(answers):
                print(f"{row['participant']}: анкету не заповнено")
                continue
            scores.append(sus_score([int(a) for a in answers]))
            print(f"{row['participant']}: {scores[-1]}")
    if scores:
        print(f"середнє: {sum(scores) / len(scores):.1f} (n = {len(scores)})")


if __name__ == "__main__":
    main()
