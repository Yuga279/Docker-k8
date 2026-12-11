"""
Simple ReAct (Reason + Act) Pattern Example
Demonstrates a step-by-step Thought -> Action -> Observation loop
until enough evidence is gathered to form a final answer.
Run: python agentic_ai_patterns/01_react_pattern.py
"""

KB = {
    "deployment_window": "Standard releases run between 02:00 UTC and 04:00 UTC on Tuesdays.",
    "rollback_sla": "Automated rollback triggers if error rate exceeds 2% for 3 minutes.",
}


def run_tool(tool_name: str, arg: str) -> str:
    if tool_name == "kb_lookup":
        for k, v in KB.items():
            if any(w in arg.lower() for w in k.split("_")):
                return v
        return "No matching KB entry found."
    return f"Unknown tool: {tool_name}"


class ReActAgent:
    def __init__(self, max_steps: int = 4):
        self.max_steps = max_steps

    def solve(self, goal: str) -> dict:
        steps = []
        notes = []

        for step_num in range(1, self.max_steps + 1):
            combined = " ".join(notes).lower()

            if "deployment window" not in combined:
                thought = "I need to check the standard release window first."
                action = ("kb_lookup", "deployment_window")
                obs = run_tool(*action)
                notes.append(obs)
                steps.append({"step": step_num, "thought": thought, "action": action, "observation": obs})
                continue

            if "rollback" not in combined:
                thought = "Now I should check the automated rollback condition."
                action = ("kb_lookup", "rollback_sla")
                obs = run_tool(*action)
                notes.append(obs)
                steps.append({"step": step_num, "thought": thought, "action": action, "observation": obs})
                continue

            break

        return {
            "goal": goal,
            "steps": steps,
            "final_answer": " ".join(notes),
        }


if __name__ == "__main__":
    agent = ReActAgent()
    res = agent.solve("When do releases happen and when does auto-rollback trigger?")
    for s in res["steps"]:
        print(s)
    print("Final Answer:", res["final_answer"])
