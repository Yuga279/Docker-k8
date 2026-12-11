"""
Simple Query Transformations Example
Demonstrates three common query rewrite patterns before retrieval:
1. Multi-query expansion (phrasal variations)
2. Step-back abstraction (broader concept query)
3. Sub-question decomposition (splitting multi-part questions)
Run: python ai_rag_concepts/01_query_transformations.py
"""


def multi_query_expand(query: str) -> list[str]:
    return [
        query,
        f"How to configure and use: {query}",
        f"Best practices and troubleshooting for {query}",
    ]


def step_back_query(query: str) -> str:
    q_l = query.lower()
    if "429" in q_l or "rate limit" in q_l or "retry" in q_l:
        return "What are API rate limiting, backoff, and retry strategies?"
    return f"What are the core principles behind {query}?"


def decompose_sub_questions(query: str) -> list[str]:
    if " and " in query.lower():
        parts = [p.strip(" ?.") + "?" for p in query.lower().split(" and ") if p.strip()]
        return parts
    return [query]


if __name__ == "__main__":
    sample = "How do I handle HTTP 429 rate limits and exponential backoff in Python?"
    print("Original:", sample)
    print("Multi-Query:", multi_query_expand(sample))
    print("Step-Back:", step_back_query(sample))
    print("Sub-Questions:", decompose_sub_questions(sample))
