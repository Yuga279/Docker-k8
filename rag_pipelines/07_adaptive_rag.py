"""
Simple Adaptive RAG Example
Routes queries by estimated complexity:
- 'direct' (no retrieval needed)
- 'single_hop' (simple lookup)
- 'multi_hop' (combines multiple facts across items)
Run: python rag_pipelines/07_adaptive_rag.py
"""

FACTS = [
    "Project Apollo launched in v2.0 and runs on Kubernetes.",
    "Kubernetes cluster 'prod-us-east' hosts Project Apollo.",
    "Cluster 'prod-us-east' has an on-call escalation policy of 15 minutes.",
]


class AdaptiveRAG:
    def __init__(self, facts: list[str]):
        self.facts = facts

    def classify_complexity(self, query: str) -> str:
        q = query.lower()
        if any(w in q for w in ["define ", "what is rag", "hello", "hi"]):
            return "direct"
        if any(w in q for w in ["and", "which cluster", "escalation", "connected", "relationship"]):
            return "multi_hop"
        return "single_hop"

    def ask(self, query: str) -> dict:
        mode = self.classify_complexity(query)

        if mode == "direct":
            return {
                "query": query,
                "complexity": mode,
                "answer": "[Adaptive RAG - Direct] RAG combines information retrieval with text generation to ground answers in external sources.",
            }

        if mode == "single_hop":
            hit = self.facts[0]
            return {
                "query": query,
                "complexity": mode,
                "facts_used": [hit],
                "answer": f"[Adaptive RAG - Single-Hop] {hit}",
            }

        # Multi-hop: chain related facts
        chain = self.facts
        return {
            "query": query,
            "complexity": mode,
            "facts_used": chain,
            "answer": "[Adaptive RAG - Multi-Hop] " + " -> ".join(chain),
        }


if __name__ == "__main__":
    arag = AdaptiveRAG(FACTS)
    print(arag.ask("What is RAG?"))
    print(arag.ask("Which version launched Project Apollo?"))
    print(arag.ask("Which cluster runs Project Apollo and what is its escalation time?"))
