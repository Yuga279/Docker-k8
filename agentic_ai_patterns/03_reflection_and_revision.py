"""
Simple Reflection (Draft -> Critique -> Revise) Pattern Example
Generates an initial draft, critiques it against quality criteria,
and revises the output before returning it.
Run: python agentic_ai_patterns/03_reflection_and_revision.py
"""


def generate_draft(topic: str) -> str:
    return f"Use caching for {topic}. It makes things faster."


def critique_draft(draft: str) -> list[str]:
    issues = []
    if "faster" in draft.lower() and "ttl" not in draft.lower() and "invalidat" not in draft.lower():
        issues.append("Missing cache invalidation / TTL guidance and concrete benefit.")
    if len(draft.split()) < 15:
        issues.append("Explanation is too brief; add actionable detail.")
    return issues


def revise_draft(draft: str, critique: list[str]) -> str:
    if not critique:
        return draft
    return (
        f"{draft} Specifically, cache read-heavy lookups with a clear TTL and invalidation rule "
        f"to reduce database load while keeping data fresh."
    )


def run_with_reflection(topic: str, max_revisions: int = 2) -> dict:
    draft = generate_draft(topic)
    history = [{"round": 0, "draft": draft, "critique": []}]

    for r in range(1, max_revisions + 1):
        issues = critique_draft(draft)
        history[-1]["critique"] = issues
        if not issues:
            break
        draft = revise_draft(draft, issues)
        history.append({"round": r, "draft": draft, "critique": []})

    return {"topic": topic, "final_output": draft, "history": history}


if __name__ == "__main__":
    res = run_with_reflection("API response caching")
    print("Final Output:", res["final_output"])
    print("Rounds:", len(res["history"]))
