"""
Simple Hierarchical (Supervisor -> Workers) Pattern Example
A supervisor agent assigns sub-tasks to specialized worker functions
and aggregates their outputs into a final response.
Run: python agentic_ai_patterns/07_supervisor_worker_pattern.py
"""


def docs_worker(query: str) -> str:
    return f"[DocsWorker] Found setup steps for '{query}'."


def security_worker(query: str) -> str:
    return f"[SecurityWorker] Verified auth & least-privilege rules for '{query}'."


class SupervisorAgent:
    def __init__(self):
        self.workers = {
            "docs": docs_worker,
            "security": security_worker,
        }

    def handle_task(self, task: str) -> dict:
        assigned = ["docs", "security"]
        worker_outputs = {}
        for role in assigned:
            worker_outputs[role] = self.workers[role](task)

        return {
            "task": task,
            "assigned_workers": assigned,
            "outputs": worker_outputs,
            "final_report": " || ".join(worker_outputs.values()),
        }


if __name__ == "__main__":
    sup = SupervisorAgent()
    res = sup.handle_task("SSO onboarding")
    print(res["final_report"])
