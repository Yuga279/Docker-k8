"""
Simple Advanced RAG Example
Adds: Query expansion/synonyms, Hybrid scoring (term overlap + phrase bonus), and Re-ranking.
Run: python rag_pipelines/02_advanced_rag.py
"""

import re

DOCUMENTS = [
    {"id": "d1", "text": "To reset your password, click 'Forgot Password' on the login screen and follow the email link."},
    {"id": "d2", "text": "If you locked yourself out of your account, security verification may take up to 24 hours."},
    {"id": "d3", "text": "Invoices are issued on the 1st of every month and downloadable from Billing."},
    {"id": "d4", "text": "API rate limits are 120 requests per minute on the Pro tier."},
]

SYNONYMS = {
    "password": ["passcode", "login", "credentials"],
    "reset": ["change", "recover", "forgot"],
    "billing": ["invoice", "payment", "subscription"],
}


def tokens(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", text.lower()))


class AdvancedRAG:
    def __init__(self, docs: list[dict]):
        self.docs = docs

    def expand_query(self, query: str) -> list[str]:
        expanded = [query]
        q_tokens = tokens(query)
        added_terms = []
        for t in q_tokens:
            if t in SYNONYMS:
                added_terms.extend(SYNONYMS[t])
        if added_terms:
            expanded.append(f"{query} {' '.join(added_terms)}")
        return expanded

    def hybrid_retrieve(self, queries: list[str], top_k: int = 3) -> list[dict]:
        candidates = {}
        for q in queries:
            q_toks = tokens(q)
            q_lower = q.lower().strip()
            for doc in self.docs:
                d_toks = tokens(doc["text"])
                overlap = len(q_toks & d_toks)
                # Lightweight phrase/substring bonus to simulate hybrid lexical + semantic signals
                phrase_bonus = 1.5 if any(w in doc["text"].lower() for w in q_lower.split() if len(w) > 4) else 0.0
                score = overlap + phrase_bonus
                prev = candidates.get(doc["id"], 0.0)
                candidates[doc["id"]] = max(prev, score)

        doc_map = {d["id"]: d for d in self.docs}
        ranked = sorted(candidates.items(), key=lambda x: x[1], reverse=True)[:top_k]
        return [doc_map[doc_id] | {"initial_score": round(sc, 2)} for doc_id, sc in ranked]

    def rerank(self, query: str, docs: list[dict]) -> list[dict]:
        # Simulates a cross-encoder / re-ranker scoring query-to-passage relevance more closely
        q_toks = tokens(query)
        reranked = []
        for d in docs:
            d_toks = tokens(d["text"])
            exact_hits = len(q_toks & d_toks)
            coverage = exact_hits / max(1, len(q_toks))
            rerank_score = round(d["initial_score"] * 0.5 + coverage * 3.0, 3)
            reranked.append(d | {"rerank_score": rerank_score})
        reranked.sort(key=lambda x: x["rerank_score"], reverse=True)
        return reranked

    def ask(self, query: str) -> dict:
        expanded_queries = self.expand_query(query)
        initial_docs = self.hybrid_retrieve(expanded_queries, top_k=3)
        final_docs = self.rerank(query, initial_docs)
        top_doc = final_docs[0]["text"] if final_docs else "No relevant document found."
        return {
            "query": query,
            "expanded_queries": expanded_queries,
            "reranked_docs": final_docs,
            "answer": f"[Advanced RAG Answer] {top_doc}",
        }


if __name__ == "__main__":
    rag = AdvancedRAG(DOCUMENTS)
    out = rag.ask("I forgot my password and need to reset it")
    print("Expanded queries:", out["expanded_queries"])
    print("Reranked docs:", out["reranked_docs"])
    print("Answer:", out["answer"])
