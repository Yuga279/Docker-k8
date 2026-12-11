"""
Enterprise Orchestrator-Workers Pattern Example
An orchestrator breaks a cross-functional request into subtasks, delegates to
specialized workers (policy check, system lookup, summary), and aggregates results.
Run: python enterprise_agent_patterns/02_orchestrator_workers.py
"""


def policy_worker(topic: str) -> str:
    return f"Policy check passed for '{topic}': requires manager sign-off above $500."


def data_worker(topic: str) -> str:
    return f"System lookup for '{topic}': current request total is $750."


def orchestrate_request(goal: str) -> dict:
    subtasks = [
        {"worker": "data_worker", "result": data_worker(goal)},
        {"worker": "policy_worker", "result": policy_worker(goal)},
    ]
    summary = " | ".join(s["result"] for s in subtasks)
    return {
        "goal": goal,
        "subtasks": subtasks,
        "final_decision": f"Action required before completion: {summary}",
    }


if __name__ == "__main__":
    out = orchestrate_request("Software license renewal")
    for st in out["subtasks"]:
        print(" ", st)
    print("Summary:", out["final_decision"])
