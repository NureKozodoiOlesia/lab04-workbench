"""Модель пропонує, програма вирішує."""

from .errors import DecisionError

# дія: (обов'язкові аргументи, необов'язкові)
ALLOWED_ACTIONS: dict[str, tuple[set[str], set[str]]] = {
    "search_knowledge": ({"query"}, {"tag"}),
    "read_note": ({"path"}, set()),
    "write_note": ({"title", "content"}, set()),
    "finish": ({"answer"}, set()),
}


def validate_decision(decision: dict) -> None:
    action = decision.get("action")
    if not isinstance(action, str) or action not in ALLOWED_ACTIONS:
        raise DecisionError(f"unknown action: {action!r}")
    arguments = decision.get("arguments")
    if not isinstance(arguments, dict):
        raise DecisionError("arguments must be a JSON object")

    required, optional = ALLOWED_ACTIONS[action]
    if missing := required - arguments.keys():
        raise DecisionError(f"missing arguments for {action}: {sorted(missing)}")
    if extra := arguments.keys() - required - optional:
        raise DecisionError(f"unexpected arguments for {action}: {sorted(extra)}")
    for key, value in arguments.items():
        if value is None and key in optional:
            continue
        if not isinstance(value, str) or not value.strip():
            raise DecisionError(f"argument {key!r} must be a non-empty string")
