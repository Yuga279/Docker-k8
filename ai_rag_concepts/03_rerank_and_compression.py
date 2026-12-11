"""
Simple Re-Ranking & Context Compression Example
Re-scores candidate passages against the query and filters out sentences
that do not share key query terms before building the LLM prompt.
Run: python ai_rag_concepts/03_rerank_and_compression.py
"""

import re

CANDIDATES = [
    {
        "id": "c1",
        "text": (
            "Welcome to the engineering handbook. "
            "Read-replicas offload analytical queries from the primary database. "
            "Cafeteria menus update every Monday morning."
        ),
    },
    {
        "id": "c2",
        "text": (
            "Connection pooling reuses open database connections to reduce handshake overhead. "
            "Set pool_max_size based on available memory and worker count."
        ),
    },
]


def tokens(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9_]+", text.lower()))


def rerank_and_compress(query: str, candidates: list[dict]) -> list[dict]:
    q_toks = {t for t in tokens(query) if len(t) > 2}
    results = []

    for item in candidates:
        sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", item["text"]) if s.strip()]
        kept_sentences = []
        passage_hits = 0

        for s in sentences:
            s_toks = tokens(s)
            hits = len(q_toks & s_toks)
            passage_hits += hits
            if hits > 0:
                kept_sentences.append(s)

        compressed = " ".join(kept_sentences) if kept_sentences else item["text"]
        results.append({
            "id": item["id"],
            "score": passage_hits,
            "compressed_context": compressed,
        })

    results.sort(key=lambda x: x["score"], reverse=True)
    return results


if __name__ == "__main__":
    out = rerank_and_compress("How does connection pooling reduce database overhead?", CANDIDATES)
    for r in out:
        print(r)
