"""
Simple Checkpointing & Replayable Execution Example
Saves state snapshots after each step so a workflow can resume from the
last completed checkpoint instead of restarting from scratch.
Run: python more_agentic_concepts/08_checkpointing_replay.py
"""


class CheckpointRunner:
    def __init__(self):
        self.checkpoints: list[dict] = []

    def run(self, fail_at_step: int | None = None, resume: bool = False) -> dict:
        steps = ["fetch_records", "transform_records", "publish_report"]
        start_idx = len(self.checkpoints) if resume else 0
        state = dict(self.checkpoints[-1]["state"]) if (resume and self.checkpoints) else {"step_count": 0}

        for idx in range(start_idx, len(steps)):
            step_name = steps[idx]
            if fail_at_step == idx + 1:
                return {"status": "failed", "failed_step": step_name, "saved_checkpoints": len(self.checkpoints)}
            state["step_count"] += 1
            state["last_completed"] = step_name
            self.checkpoints.append({"step_index": idx, "step": step_name, "state": dict(state)})

        return {"status": "completed", "final_state": state, "saved_checkpoints": len(self.checkpoints)}


if __name__ == "__main__":
    runner = CheckpointRunner()
    print("Run 1 (fails at step 2):", runner.run(fail_at_step=2))
    print("Run 2 (resumes from checkpoint):", runner.run(fail_at_step=None, resume=True))
