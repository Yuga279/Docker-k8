"""
Simple Corrective RAG (CRAG) Example
Flow: Retrieve local docs -> grade relevance -> if low relevance, trigger fallback/web search -> generate.
Run: python rag_pipelines/05_corrective_rag.py
"""

import re

LOCAL_DOCS = [
    "Python 3.12 introduced improved error messages and f-string syntax enhancements.",
    "SQLite is embedded in Python's standard library via the sqlite3 module.",
]

MOCK_WEB_RESULTS = {
    "timezone": "In Python 3.9+, use zoneinfo.ZoneInfo('Asia/Kolkata') for IANA timezone handling.",
    "async": "Use asyncio.TaskGroup (added in Python 3.11) to run concurrent tasks cleanly.",
}


def tokens(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", text.lower()))


class CorrectiveRAG:
    def __init__(self, local_docs: list[str], web_index: dict[str, str]):
        self.local_docs = local_docs
        self.web_index = web_index

    def retrieve_local(self, query: str) -> list[str]:
        q_toks = tokens(query)
        scored = []
        for doc in self.local_docs:
            overlap = len(q_toks & tokens(doc))
            scored.append((overlap, doc))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [doc for score, doc in scored if score > 0]

    def grade_relevance(self, query: str, docs: list[str]) -> str:
        # Returns 'CORRECT', 'AMBIGUOUS', or 'INCORRECT'
        if not docs:
            return "INCORRECT"
        q_toks = tokens(query)
        best_ratio = max(len(q_toks & tokens(d)) / max(1, len(q_toks)) for d in docs)
        if best_ratio >= 0.35:
            return "CORRECT"
        if best_ratio >= 0.15:
            return "AMBIGUOUS"
        return "INCORRECT"

    def fallback_web_search(self, query: str) -> list[str]:
        q_toks = tokens(query)
        hits = [val for key, val in self.web_index.items() if key in q_toks or any(key in w for w in q_toks)]
        return hits or [f"No live web result found for '{query}'."]

    def ask(self, query: str) -> dict:
        local_hits = self.retrieve_local(query)
        grade = self.grade_relevance(query, local_hits)

        if grade == "CORRECT":
            used_docs = local_hits
            source_used = "local_kb"
        elif grade == "AMBIGUOUS":
            used_docs = local_hits + self.fallback_web_search(query)
            source_used = "local_kb + fallback_web"
        else:
            used_docs = self.fallback_web_search(query)
            source_used = "fallback_web"

        answer = f"[CRAG | grade={grade} | source={source_used}] " + " ".join(used_docs)
        return {
            "query": query,
            "local_hits": local_hits,
            "grade": grade,
            "source_used": source_used,
            "answer": answer,
        }


if __name__ == "__main__":
    crag = CorrectiveRAG(LOCAL_DOCS, MOCK_WEB_RESULTS)
    print(crag.ask("Tell me about SQLite in Python"))
    print(crag.ask("How do I handle Asia/Kolkata timezone in Python?"))
