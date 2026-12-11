"""
Simple Self-RAG Example
Demonstrates reflection steps:
1. [Retrieve?] Decide if retrieval is needed (skip for simple greetings/math).
2. [IsRel] Filter retrieved passages for relevance.
3. [IsSup] Check whether the draft answer is supported by the evidence.
Run: python rag_pipelines/06_self_rag.py
"""

import re

PASSAGES = [
    "PostgreSQL supports JSONB indexing with GIN indexes for fast key-value lookups.",
    "Vacuuming in PostgreSQL reclaims storage space occupied by dead tuples.",
]


def tokens(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", text.lower()))


class SelfRAG:
    def __init__(self, passages: list[str]):
        self.passages = passages

    def needs_retrieval(self, query: str) -> bool:
        q = query.strip().lower()
        trivial = ["hi", "hello", "hey", "thanks", "thank you"]
        return q not in trivial and len(q.split()) > 2

    def retrieve_and_filter(self, query: str) -> list[str]:
        q_toks = tokens(query)
        relevant = []
        for p in self.passages:
            # [IsRel] check: at least one meaningful shared token
            if len(q_toks & tokens(p)) >= 1:
                relevant.append(p)
        return relevant

    def draft_answer(self, query: str, evidence: list[str]) -> str:
        if not evidence:
            return "I don't have enough verified context to answer that reliably."
        return " ".join(evidence)

    def is_supported(self, answer: str, evidence: list[str]) -> bool:
        # [IsSup] check: verify key content words from answer appear in evidence
        ev_toks = tokens(" ".join(evidence))
        ans_toks = [t for t in tokens(answer) if len(t) > 4]
        if not ans_toks:
            return True
        overlap_ratio = sum(1 for t in ans_toks if t in ev_toks) / len(ans_toks)
        return overlap_ratio >= 0.7

    def ask(self, query: str) -> dict:
        if not self.needs_retrieval(query):
            return {
                "query": query,
                "retrieve_decision": "NO_RETRIEVAL",
                "answer": "[Self-RAG] Hello! How can I help you today?",
            }

        evidence = self.retrieve_and_filter(query)
        draft = self.draft_answer(query, evidence)
        supported = self.is_supported(draft, evidence)

        final_text = draft if supported else "Draft lacked sufficient grounding in retrieved passages."
        return {
            "query": query,
            "retrieve_decision": "RETRIEVE",
            "evidence": evidence,
            "is_supported": supported,
            "answer": f"[Self-RAG | supported={supported}] {final_text}",
        }


if __name__ == "__main__":
    srag = SelfRAG(PASSAGES)
    print(srag.ask("Hello"))
    print(srag.ask("How does PostgreSQL index JSONB data?"))
