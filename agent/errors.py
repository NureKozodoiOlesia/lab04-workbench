class DecisionError(Exception):
    """Рішення моделі неможливо виконати: хибний JSON, невідома дія чи аргументи."""


class BudgetExceeded(Exception):
    """Вичерпано ліміт звернень до моделі."""
