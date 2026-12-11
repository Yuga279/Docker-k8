"""
Simple Modular RAG Example
Shows interchangeable modules and query routing across distinct sources:
- 'policy_store' for refunds/shipping/policies
- 'metrics_store' for numeric KPIs/benchmarks
- 'fallback_web_mock' for general/unmatched queries
Run: python rag_pipelines/03_modular_rag.py
"""

POLICY_DOCS = [
    "Items can be returned within 30 days of delivery in original condition.",
    "Free express shipping applies to orders above $100.",
]

METRICS_DOCS = [
    "Q3 2026 average API latency was 142ms with 99.95% uptime.",
    "Active monthly workspaces grew 18% quarter-over-quarter.",
]


class PolicyRetriever:
    name = "policy_store"

    def search(self, query: str) -> list[str]:
        q = query.lower()
        hits = [p for p in POLICY_DOCS if any(k in q for k in ["return", "refund", "shipping", "order", "30 days"])]
        return hits or POLICY_DOCS[:1]


class MetricsRetriever:
    name = "metrics_store"

    def search(self, query: str) -> list[str]:
        q = query.lower()
        hits = [m for m in METRICS_DOCS if any(k in q for k in ["latency", "uptime", "metric", "q3", "growth", "api"])]
        return hits or METRICS_DOCS[:1]


class FallbackWebRetriever:
    name = "fallback_web_mock"

    def search(self, query: str) -> list[str]:
        return [f"Simulated external result for '{query}': check official documentation or support portal."]


class ModularRAG:
    def __init__(self, policy_r, metrics_r, fallback_r):
        self.policy_r = policy_r
        self.metrics_r = metrics_r
        self.fallback_r = fallback_r

    def route(self, query: str):
        q = query.lower()
        if any(w in q for w in ["latency", "uptime", "q3", "metric", "growth"]):
            return self.metrics_r
        if any(w in q for w in ["return", "refund", "shipping", "order"]):
            return self.policy_r
        return self.fallback_r

    def ask(self, query: str) -> dict:
        chosen_module = self.route(query)
        contexts = chosen_module.search(query)
        answer = f"[{chosen_module.name}] " + " ".join(contexts)
        return {
            "query": query,
            "routed_to": chosen_module.name,
            "contexts": contexts,
            "answer": answer,
        }


if __name__ == "__main__":
    pipeline = ModularRAG(PolicyRetriever(), MetricsRetriever(), FallbackWebRetriever())
    for q in [
        "What is the return window for orders?",
        "What was Q3 API latency and uptime?",
        "How do I configure custom webhooks?",
    ]:
        res = pipeline.ask(q)
        print(res)
