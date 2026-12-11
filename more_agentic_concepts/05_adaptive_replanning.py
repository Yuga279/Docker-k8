"""
Simple Adaptive Re-Planning Example
Starts with a small initial plan, executes a step, and dynamically revises
the remaining plan when a tool observation reveals a new requirement.
Run: python more_agentic_concepts/05_adaptive_replanning.py
"""


def run_adaptive_plan() -> dict:
    remaining_steps = ["check_service_health", "close_ticket"]
    completed = []
    replanned = False

    while remaining_steps:
        step = remaining_steps.pop(0)
        if step == "check_service_health":
            obs = "Degraded: disk usage at 94%"
            completed.append((step, obs))
            if "94%" in obs and not replanned:
                remaining_steps = ["prune_old_logs", "recheck_service_health", "close_ticket"]
                replanned = True
        elif step == "prune_old_logs":
            completed.append((step, "Cleared 18GB of rotated logs"))
        elif step == "recheck_service_health":
            completed.append((step, "Healthy: disk usage at 58%"))
        elif step == "close_ticket":
            completed.append((step, "Ticket resolved and closed"))

    return {"replanned": replanned, "completed": completed}


if __name__ == "__main__":
    res = run_adaptive_plan()
    print("Replanned:", res["replanned"])
    for item in res["completed"]:
        print(" ", item)
