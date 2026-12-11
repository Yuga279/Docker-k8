"""
Simple Procedural Memory Example
Stores reusable behavioral rules/playbooks ("procedures") and applies matching
rules automatically during future task execution.
Run: python more_agentic_concepts/06_procedural_memory.py
"""


class ProceduralMemoryStore:
    def __init__(self):
        self.rules: list[dict] = []

    def add_rule(self, trigger_keyword: str, instruction: str) -> None:
        self.rules.append({"when": trigger_keyword.lower(), "do": instruction})

    def get_applicable_rules(self, task: str) -> list[str]:
        t = task.lower()
        return [r["do"] for r in self.rules if r["when"] in t]


def run_with_procedures(task: str, store: ProceduralMemoryStore) -> dict:
    applicable = store.get_applicable_rules(task)
    formatted_rules = " | ".join(applicable) if applicable else "Standard formatting"
    return {
        "task": task,
        "applied_rules": applicable,
        "output": f"[Rules: {formatted_rules}] Completed task: {task}",
    }


if __name__ == "__main__":
    proc = ProceduralMemoryStore()
    proc.add_rule("sql", "Always include a LIMIT clause and avoid SELECT * in production queries.")
    proc.add_rule("api", "Include idempotency key guidance for write endpoints.")
    print(run_with_procedures("Write a SQL query to inspect recent orders", proc))
