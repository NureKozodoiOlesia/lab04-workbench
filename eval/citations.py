"""Чи веде кожне [[посилання]] на джерело, яке агент справді отримав.

uv run python -m eval.citations traces/trace_....json
"""

import json
import re
import sys
from pathlib import Path

CITATION = re.compile(r"\[\[([^\]]+)\]\]")
SOURCE = re.compile(r'source="\[\[([^\]]+)\]\]"')


def check_citations(answer: str, observations: list[str]) -> dict:
    cited = CITATION.findall(answer or "")
    sources = {s for obs in observations for s in SOURCE.findall(obs or "")}
    titles = {s.split("#")[0] for s in sources}
    # посилання з розділом має збігатися повністю, без розділу досить назви
    valid = [c for c in cited if c in sources or ("#" not in c and c in titles)]
    return {
        "cited": len(cited),
        "valid": len(valid),
        "invalid": sorted(set(cited) - set(valid)),
        "grounded": bool(cited) and len(valid) == len(cited),
    }


def main() -> None:
    data = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    observations = [r["observation"] for r in data["trace"]]
    result = check_citations(data["final_answer"], observations)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
