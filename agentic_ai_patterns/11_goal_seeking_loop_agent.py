"""
Simple Goal-Seeking Loop Agent Pattern Example
Iterates toward a target state while enforcing a step budget and
explicit termination/stop condition so it cannot loop forever.
Run: python agentic_ai_patterns/11_goal_seeking_loop_agent.py
"""


def run_goal_loop(target_coverage: int = 80, max_iterations: int = 5) -> dict:
    coverage = 35
    trace = []

    for i in range(1, max_iterations + 1):
        if coverage >= target_coverage:
            trace.append({"iter": i, "status": "goal_reached", "coverage": coverage})
            break
        # Simulate adding unit tests each round
        gain = 20
        coverage = min(100, coverage + gain)
        trace.append({"iter": i, "action": "add_unit_tests", "new_coverage": coverage})

    return {
        "target_coverage": target_coverage,
        "final_coverage": coverage,
        "goal_met": coverage >= target_coverage,
        "trace": trace,
    }


if __name__ == "__main__":
    res = run_goal_loop(target_coverage=80, max_iterations=5)
    print("Goal met:", res["goal_met"], "| Final coverage:", res["final_coverage"])
    for t in res["trace"]:
        print(" ", t)
