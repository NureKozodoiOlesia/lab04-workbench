"""Цикл Observe -> Reason -> Validate -> Act -> Update -> Evaluate."""

import time
from collections.abc import Callable

from kb.tools import KnowledgeTools

from .budget import CallBudget
from .errors import BudgetExceeded, DecisionError
from .reasoning import get_decision
from .state import AgentState
from .validator import validate_decision

# Три пошуки, читання нотатки і finish це 5 кроків, ще 3 на переформулювання
# запиту та виправлення помилок.
MAX_STEPS = 8
MAX_LLM_CALLS = 11
MAX_ACTIONS = 6
# довге спостереження обрізається, щоб не витрачати токени
MAX_OBSERVATION_CHARS = 6000


def execute_action(
    decision: dict, state: AgentState, tools: KnowledgeTools
) -> str | None:
    """Диспетчер: перевірене рішення -> виклик методу бази знань."""
    action, args = decision["action"], decision["arguments"]
    if action == "finish":
        state.final_answer = args["answer"]
        state.finished = True
        state.stop_reason = "finish"
        return None
    state.actions += 1
    if action == "search_knowledge":
        return tools.search_knowledge(args["query"], args.get("tag"))
    if action == "read_note":
        return tools.read_note(args["path"])
    if action == "write_note":
        return tools.write_note(args["title"], args["content"])
    raise DecisionError(f"no handler for action {action!r}")


def stop(state: AgentState, reason: str, message: str) -> None:
    state.finished = True
    state.stop_reason = reason
    state.final_answer = f"Агент зупинився: {message}."


def print_step(record: dict) -> None:
    print(f"\nSTEP {record['step']}")
    print(f" ACTION: {record['action']} {record['arguments'] or ''}")
    if record["decision_summary"]:
        print(f" DECISION: {record['decision_summary']}")
    if record["observation"] is not None:
        first = record["observation"].splitlines()[0][:110]
        print(f" OBSERVATION: {first} ({len(record['observation'])} chars)")


def run_agent(
    goal: str,
    tools: KnowledgeTools,
    decide: Callable = get_decision,
    max_steps: int = MAX_STEPS,
    max_llm_calls: int = MAX_LLM_CALLS,
    max_actions: int = MAX_ACTIONS,
) -> AgentState:
    state = AgentState(goal=goal)
    budget = CallBudget(max_llm_calls)

    while not state.finished:
        # EVALUATE: ліміти перевіряються до нового запиту до моделі
        if state.step >= max_steps:
            stop(state, "max_steps", f"вичерпано ліміт кроків ({max_steps})")
            break

        state.step += 1
        decision = None
        started = time.perf_counter()
        record = {"step": state.step}
        try:
            decision = decide(
                state.goal, state.observations, state.step, max_steps, budget
            )
            validate_decision(decision)
            if decision["action"] != "finish" and state.actions >= max_actions:
                stop(state, "max_actions", f"вичерпано ліміт дій ({max_actions})")
                break
            observation = execute_action(decision, state, tools)
            if observation and len(observation) > MAX_OBSERVATION_CHARS:
                observation = observation[:MAX_OBSERVATION_CHARS] + "\n[...truncated]"
            record.update(
                action=decision["action"],
                arguments=decision["arguments"],
                decision_summary=decision.get("decision_summary", ""),
            )
        except BudgetExceeded as exc:
            stop(state, "max_llm_calls", f"вичерпано ліміт запитів ({exc})")
            break
        except DecisionError as exc:
            # помилка стає спостереженням, модель може виправитися
            observation = f"ERROR: {exc}"
            record.update(
                action="rejected",
                arguments=None,
                decision_summary="",
                rejected=decision,
            )

        record["observation"] = observation
        record["seconds"] = round(time.perf_counter() - started, 2)
        state.trace.append(record)
        if observation is not None:
            state.observations.append(observation)
        print_step(record)

    state.llm_calls = budget.used
    state.tokens = budget.tokens
    return state
