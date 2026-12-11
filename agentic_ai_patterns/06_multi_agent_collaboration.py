"""
Simple Multi-Agent Collaboration Pattern Example
Coordinates distinct specialist agents (Planner, Coder, Reviewer)
around a shared task state.
Run: python agentic_ai_patterns/06_multi_agent_collaboration.py
"""


def planner_agent(state: dict) -> dict:
    state["spec"] = f"Implement safe retry helper for '{state['feature']}' with max 3 attempts."
    return state


def coder_agent(state: dict) -> dict:
    state["snippet"] = (
        "def retry_call(fn, attempts=3):
"
        "    for i in range(attempts):
"
        "        try:
"
        "            return fn()
"
        "        except Exception:
"
        "            if i == attempts - 1:
"
        "                raise"
    )
    return state


def reviewer_agent(state: dict) -> dict:
    has_limit = "attempts" in state.get("snippet", "")
    raises_at_end = "raise" in state.get("snippet", "")
    state["review_passed"] = has_limit and raises_at_end
    state["review_notes"] = "Looks good: bounded retries and re-raises final exception." if state["review_passed"] else "Needs rework."
    return state


if __name__ == "__main__":
    state = {"feature": "external payment lookup"}
    for fn in (planner_agent, coder_agent, reviewer_agent):
        state = fn(state)
    print("Spec:", state["spec"])
    print("Review:", state["review_notes"])
    print("Code:
" + state["snippet"])
