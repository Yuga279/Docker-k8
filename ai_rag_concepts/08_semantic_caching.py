"""
Simple Semantic Caching Example
Caches prior (query, response) entries and reuses a cached answer when a new
query has high lexical/token similarity to a previously seen query.
Run: python ai_rag_concepts/08_semantic_caching.py
"""

import re


def tokens(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", text.lower()))


def jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


class SimpleSemanticCache:
    def __init__(self, threshold: float = 0.5):
        self.threshold = threshold
        self.entries: list[dict] = []

    def lookup(self, query: str) -> dict | None:
        q_toks = tokens(query)
        best_sim = 0.0
        best_entry = None
        for entry in self.entries:
            sim = jaccard(q_toks, tokens(entry["query"]))
            if sim > best_sim:
                best_sim = sim
                best_entry = entry
        if best_entry and best_sim >= self.threshold:
            return {"cache_hit": True, "similarity": round(best_sim, 3), "response": best_entry["response"]}
        return None

    def store(self, query: str, response: str) -> None:
        self.entries.append({"query": query, "response": response})


if __name__ == "__main__":
    cache = SimpleSemanticCache(threshold=0.45)
    q1 = "How do I cancel my monthly subscription?"
    cache.store(q1, "Go to Billing -> Manage Plan -> Cancel Subscription.")

    print("Exact/similar query:", cache.lookup("How can I cancel my monthly subscription?"))
    print("Unrelated query:", cache.lookup("What are the supported webhook events?"))
