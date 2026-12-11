"""
Simple Planning & Tool Orchestration Example
Builds a short plan, executes safe steps automatically, and pauses at
high-impact actions requiring human-in-the-loop approval.
Run: python ai_rag_concepts/10_planning_and_orchestration.py
"""


def run_planned_workflow(goal: str, approved_high_risk: bool = False) -> dict:
    plan = [
        {"step": 1, "action": "fetch_error_logs", "risk": "low"},
        {"step": 2, "action": "draft_rollback_plan", "risk": "low"},
        {"step": 3, "action": "restart_production_service", "risk": "high"},
    ]

    executed = []
    blocked = []

    for item in plan:
        if item["risk"] == "high" and not approved_high_risk:
            blocked.append(item)
            continue
        executed.append(f"Executed {item['action']} for goal: '{goal}'")

    return {
        "goal": goal,
        "executed": executed,
        "awaiting_approval": blocked,
    }


if __name__ == "__main__":
    print("Without approval:", run_planned_workflow("Recover checkout API"))
    print("With approval:", run_planned_workflow("Recover checkout API", approved_high_risk=True))
