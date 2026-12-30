"""Журнал запусків у SQLite."""

import csv
import io
import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path

COLUMNS = (
    "created",
    "kind",
    "mode",
    "request",
    "seconds",
    "llm_calls",
    "input_tokens",
    "output_tokens",
    "cost_usd",
    "drafts",
    "stop_reason",
    "unconfirmed_citations",
    "rating",
)


class Journal:
    def __init__(self, path: Path):
        self.path = path
        with self._connect() as db, db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS runs (id INTEGER PRIMARY KEY, "
                f"{', '.join(COLUMNS)})"
            )

    def _connect(self):
        return closing(sqlite3.connect(self.path))

    def add(self, **values) -> int:
        values.setdefault("created", datetime.now().isoformat(timespec="seconds"))
        names = [c for c in COLUMNS if c in values]
        with self._connect() as db, db:
            cursor = db.execute(
                f"INSERT INTO runs ({', '.join(names)}) "
                f"VALUES ({', '.join('?' * len(names))})",
                [values[c] for c in names],
            )
            return cursor.lastrowid

    def rate(self, run_id: int, rating: int) -> None:
        with self._connect() as db, db:
            db.execute("UPDATE runs SET rating = ? WHERE id = ?", (rating, run_id))

    def rows(self) -> list[dict]:
        with self._connect() as db:
            db.row_factory = sqlite3.Row
            return [dict(r) for r in db.execute("SELECT * FROM runs ORDER BY id")]

    def to_csv(self) -> str:
        out = io.StringIO()
        writer = csv.DictWriter(out, fieldnames=("id", *COLUMNS))
        writer.writeheader()
        writer.writerows(self.rows())
        return out.getvalue()


def summary(rows: list[dict]) -> dict:
    """P95 часу, частка вичерпаних лімітів, цитати, вартість, оцінки."""
    if not rows:
        return {}
    times = sorted(r["seconds"] for r in rows)
    team = [r for r in rows if r["kind"] == "team"]
    rated = [r["rating"] for r in rows if r["rating"] is not None]
    return {
        "runs": len(rows),
        "p95_seconds": times[max(0, -(-95 * len(times) // 100) - 1)],
        "max_drafts_share": (
            round(sum(r["stop_reason"] == "max_drafts" for r in team) / len(team), 2)
            if team
            else None
        ),
        "unconfirmed_citations": sum(r["unconfirmed_citations"] or 0 for r in rows),
        "cost_usd": round(sum(r["cost_usd"] or 0 for r in rows), 5),
        "positive_share": round(sum(rated) / len(rated), 2) if rated else None,
    }
