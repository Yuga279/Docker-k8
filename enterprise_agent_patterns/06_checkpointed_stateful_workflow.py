"""
Enterprise Checkpointed Stateful Workflow Example
Persists step checkpoints so long-running or interrupted workflows resume
from the last completed step rather than re-running earlier steps.
Run: python enterprise_agent_patterns/06_checkpointed_stateful_workflow.py
"""


class StatefulWorkflowStore:
    def __init__(self):
        self.checkpoints: list[dict] = []

    def execute(self, fail_on_step: int | None = None, resume: bool = False) -> dict:
        steps = ["verify_entitlement", "provision_license", "notify_owner"]
        start = len(self.checkpoints) if resume else 0
        state = dict(self.checkpoints[-1]["state"]) if (resume and self.checkpoints) else {"completed_steps": []}

        for idx in range(start, len(steps)):
            step_name = steps[idx]
            if fail_on_step == idx + 1:
                return {
                    "status": "paused_on_error",
                    "failed_at": step_name,
                    "checkpoints_saved": len(self.checkpoints),
                }
            state["completed_steps"].append(step_name)
            self.checkpoints.append({"step": idx + 1, "name": step_name, "state": dict(state)})

        return {"status": "completed", "final_state": state, "checkpoints_saved": len(self.checkpoints)}


if __name__ == "__main__":
    wf = StatefulWorkflowStore()
    print("Attempt 1:", wf.execute(fail_on_step=2))
    print("Attempt 2 (resume):", wf.execute(fail_on_step=None, resume=True))
