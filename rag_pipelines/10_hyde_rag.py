"""
Simple HyDE-style RAG Example
Generates a hypothetical answer passage first, then matches that hypothetical
answer's vocabulary/terms against real stored passages.
Run: python rag_pipelines/10_hyde_rag.py
"""

import re

CORPUS = [
    "To roll back a Kubernetes deployment, run 'kubectl rollout undo deployment/<name>' and check rollout status.",
    "Horizontal Pod Autoscaler scales replicas based on CPU or custom metrics thresholds.",
    "ConfigMaps store non-confidential configuration key-value pairs separate from container images.",
]


def tokens(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", text.lower()))


class SimpleHyDERAG:
    def __init__(self, corpus: list[str]):
        self.corpus = corpus

    def generate_hypothetical_doc(self, query: str) -> str:
        # In production, ask an LLM to write a short hypothetical answer to `query`.
        q_l = query.lower()
        if "rollback" in q_l or "undo" in q_l or "bad release" in q_l:
            return "To revert a bad deployment release, run a rollout undo command on the deployment and inspect status."
        return f"A detailed guide explaining {query} with step-by-step commands and best practices."

    def ask(self, query: str) -> dict:
        hypo_doc = self.generate_hypothetical_doc(query)
        hypo_toks = tokens(hypo_doc)

        scored = []
        for doc in self.corpus:
            overlap = len(hypo_toks & tokens(doc))
            scored.append((overlap, doc))
        scored.sort(key=lambda x: x[0], reverse=True)

        best_score, best_doc = scored[0]
        return {
            "query": query,
            "hypothetical_doc": hypo_doc,
            "best_match_score": best_score,
            "retrieved_doc": best_doc,
            "answer": f"[HyDE RAG Answer] {best_doc}",
        }


if __name__ == "__main__":
    hyde = SimpleHyDERAG(CORPUS)
    res = hyde.ask("How do I recover from a broken deployment release?")
    print("Hypothetical Doc:", res["hypothetical_doc"])
    print("Retrieved Doc:", res["retrieved_doc"])
    print("Answer:", res["answer"])
