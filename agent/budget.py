from .errors import BudgetExceeded


class CallBudget:
    """Рахує всі запити до моделі, зокрема повторні після 429 чи 503."""

    def __init__(self, limit: int):
        self.limit = limit
        self.used = 0
        self.tokens = 0

    def spend(self) -> None:
        if self.used >= self.limit:
            raise BudgetExceeded(f"MAX_LLM_CALLS = {self.limit}")
        self.used += 1
