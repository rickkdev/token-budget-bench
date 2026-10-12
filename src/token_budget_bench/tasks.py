import json
from .models import Task


def builtin_tasks() -> list[Task]:
    noise = "\n".join(
        f"# unrelated inventory record {i}: archived warehouse items" for i in range(40)
    )
    return [
        Task(
            "summary",
            "summary",
            "What does invoice_total compute? Reply with the docstring.",
            'def invoice_total(prices):\n    """Sum invoice prices."""\n    return sum(prices)\n'
            + noise,
            "Sum invoice prices.",
        ),
        Task(
            "bug",
            "bug",
            "Which function divides by zero? Reply with its name.",
            "def broken_average(items):\n    return sum(items) / 0\n\n" + noise,
            "broken_average",
        ),
        Task(
            "extract",
            "json",
            "Extract customer and plan as a JSON object.",
            "Customer: Ada\nPlan: pro\n" + noise,
            '{"customer":"Ada","plan":"pro"}',
        ),
        Task(
            "triage",
            "triage",
            "Return the support priority from the incident policy.",
            "Incident: checkout unavailable\nPolicy: checkout unavailable => critical\n" + noise,
            "critical",
        ),
    ]


def score(task: Task, answer: str) -> bool:
    if task.kind == "json":
        try:
            return json.loads(answer) == json.loads(task.expected)
        except (ValueError, TypeError):
            return False
    return answer.strip().casefold() == task.expected.strip().casefold()
