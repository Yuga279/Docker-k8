"""
Simple Evaluator-Optimizer Loop Example
An optimizer proposes an output and an evaluator scores it against explicit rules,
looping with targeted feedback until it passes or hits max_rounds.
Run: python more_agentic_concepts/03_evaluator_optimizer_loop.py
"""


def optimize(attempt: int, feedback: str | None) -> str:
    if attempt == 1:
        return "Retry failed requests."
    return "Retry failed requests with exponential backoff and a max cap of 3 retries."


def evaluate(candidate: str) -> tuple[bool, str | None]:
    has_backoff = "backoff" in candidate.lower()
    has_cap = "max" in candidate.lower() or "cap" in candidate.lower()
    if has_backoff and has_cap:
        return True, None
    return False, "Specify backoff strategy and a maximum retry cap."


def run_evaluator_optimizer(max_rounds: int = 3) -> dict:
    feedback = None
    for rnd in range(1, max_rounds + 1):
        out = optimize(rnd, feedback)
        passed, feedback = evaluate(out)
        if passed:
            return {"passed": True, "rounds": rnd, "final_output": out}
    return {"passed": False, "rounds": max_rounds, "final_output": out, "last_feedback": feedback}


if __name__ == "__main__":
    print(run_evaluator_optimizer())
