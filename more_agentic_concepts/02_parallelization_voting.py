"""
Simple Parallelization (Sectioning & Voting) Example
1. Sectioning: runs independent sub-checks in parallel and combines them.
2. Voting: runs multiple candidate checks and picks the majority answer.
Run: python more_agentic_concepts/02_parallelization_voting.py
"""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor


def check_latency() -> str:
    return "latency_ok (p95=110ms)"


def check_error_rate() -> str:
    return "errors_ok (0.1%)"


def run_sectioned_checks() -> dict:
    with ThreadPoolExecutor(max_workers=2) as pool:
        f_lat = pool.submit(check_latency)
        f_err = pool.submit(check_error_rate)
        return {"latency": f_lat.result(), "errors": f_err.result()}


def vote_on_classification(votes: list[str]) -> dict:
    counts = Counter(votes)
    winner, count = counts.most_common(1)[0]
    return {"winner": winner, "votes": dict(counts), "confidence": round(count / len(votes), 2)}


if __name__ == "__main__":
    print("Sectioned checks:", run_sectioned_checks())
    print("Majority vote:", vote_on_classification(["billing", "billing", "tech_support"]))
