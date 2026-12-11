"""
Simple Plan-and-Execute Pattern Example
Separates upfront task planning into ordered steps from step-by-step execution
and result aggregation.
Run: python agentic_ai_patterns/02_plan_and_execute.py
"""


def make_plan(task: str) -> list[str]:
    return [
        f"Collect requirements for: {task}",
        "Draft lightweight implementation outline",
        "Check edge cases and write summary",
    ]


def execute_step(step_description: str) -> str:
    return f"[Completed] {step_description}"


def plan_and_execute(task: str) -> dict:
    plan = make_plan(task)
    results = [execute_step(s) for s in plan]
    return {
        "task": task,
        "plan": plan,
        "execution_log": results,
        "summary": " | ".join(results),
    }


if __name__ == "__main__":
    out = plan_and_execute("Build a webhook retry worker")
    print("Plan:", out["plan"])
    print("Summary:", out["summary"])
