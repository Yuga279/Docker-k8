"""
Simple Multi-Agent Handoffs Example
Passes a structured state dictionary across three specialized roles:
Researcher -> Verifier -> Writer.
Run: python ai_rag_concepts/11_multi_agent_handoffs.py
"""


def researcher_agent(state: dict) -> dict:
    state["notes"] = [
        "pgvector supports HNSW and IVFFlat indexes.",
        "HNSW generally offers faster queries with higher memory usage.",
    ]
    return state


def verifier_agent(state: dict) -> dict:
    state["verified_notes"] = [n for n in state["notes"] if "pgvector" in n or "HNSW" in n]
    state["approved"] = len(state["verified_notes"]) == len(state["notes"])
    return state


def writer_agent(state: dict) -> dict:
    if not state.get("approved"):
        state["final_response"] = "Could not verify all research notes."
        return state
    state["final_response"] = (
        f"Topic: {state['topic']} | Summary: " + " ".join(state["verified_notes"])
    )
    return state


if __name__ == "__main__":
    state = {"topic": "pgvector HNSW vs IVFFlat"}
    state = researcher_agent(state)
    state = verifier_agent(state)
    state = writer_agent(state)
    print(state["final_response"])
