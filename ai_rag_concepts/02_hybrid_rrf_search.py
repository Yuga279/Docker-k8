"""
Simple Hybrid Search + Reciprocal Rank Fusion (RRF) Example
Combines keyword (lexical) ranking and dense/tag (semantic-like) ranking
using RRF score = sum(1 / (k + rank)).
Run: python ai_rag_concepts/02_hybrid_rrf_search.py
"""

import re

DOCS = [
    {"id": "doc_a", "text": "OAuth2 PKCE flow prevents authorization code interception in public clients.", "tags": ["auth", "security", "oauth"]},
    {"id": "doc_b", "text": "Refresh tokens rotate on use and expire after 14 days of inactivity.", "tags": ["auth", "tokens", "session"]},
    {"id": "doc_c", "text": "Index vacuuming reclaims dead tuples and improves sequential scan speed.", "tags": ["database", "postgres", "tuning"]},
]


def tokens(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", text.lower()))


def lexical_rank(query: str, docs: list[dict]) -> list[str]:
    q_toks = tokens(query)
    scored = [(len(q_toks & tokens(d["text"])), d["id"]) for d in docs]
    scored.sort(key=lambda x: x[0], reverse=True)
    return [doc_id for _, doc_id in scored]


def semantic_tag_rank(query: str, docs: list[dict]) -> list[str]:
    q_toks = tokens(query)
    scored = [(len(q_toks & set(d["tags"])), d["id"]) for d in docs]
    scored.sort(key=lambda x: x[0], reverse=True)
    return [doc_id for _, doc_id in scored]


def rrf_fuse(rankings: list[list[str]], k: int = 60) -> list[dict]:
    scores: dict[str, float] = {}
    for ranking in rankings:
        for rank_idx, doc_id in enumerate(ranking, start=1):
            scores[doc_id] = scores.get(doc_id, 0.0) + 1.0 / (k + rank_idx)

    merged = sorted(scores.items(), key=lambda x: x[1], reverse=True)
    return [{"doc_id": doc_id, "rrf_score": round(sc, 5)} for doc_id, sc in merged]


if __name__ == "__main__":
    q = "oauth refresh token security"
    lex = lexical_rank(q, DOCS)
    sem = semantic_tag_rank(q, DOCS)
    fused = rrf_fuse([lex, sem], k=60)
    print("Lexical ranking:", lex)
    print("Tag/semantic ranking:", sem)
    print("Fused RRF results:", fused)
