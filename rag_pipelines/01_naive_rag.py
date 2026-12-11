"""
Simple Naive RAG Example
Flow: Sample docs -> chunking -> keyword/TF-IDF similarity search -> mock LLM answer.
Run: python rag_pipelines/01_naive_rag.py
"""

import math
import re
from collections import Counter

DOCUMENTS = [
    {"id": "doc1", "text": "Refunds are processed within 5 to 7 business days after the returned item is inspected."},
    {"id": "doc2", "text": "Standard shipping takes 3 to 5 business days across domestic locations."},
    {"id": "doc3", "text": "Two-factor authentication can be enabled under Security Settings in your account profile."},
    {"id": "doc4", "text": "Enterprise plans include dedicated support, custom SLAs, and SSO integration."},
]


def tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def chunk_text(text: str, chunk_size: int = 12, overlap: int = 3) -> list[str]:
    words = text.split()
    if len(words) <= chunk_size:
        return [text]
    chunks = []
    step = max(1, chunk_size - overlap)
    for i in range(0, len(words), step):
        chunk = " ".join(words[i : i + chunk_size])
        chunks.append(chunk)
        if i + chunk_size >= len(words):
            break
    return chunks


def cosine_sim(counter_a: Counter, counter_b: Counter) -> float:
    common = set(counter_a.keys()) & set(counter_b.keys())
    dot = sum(counter_a[k] * counter_b[k] for k in common)
    norm_a = math.sqrt(sum(v * v for v in counter_a.values()))
    norm_b = math.sqrt(sum(v * v for v in counter_b.values()))
    return dot / (norm_a * norm_b) if norm_a and norm_b else 0.0


class NaiveRAG:
    def __init__(self, docs: list[dict]):
        self.chunks = []
        for d in docs:
            for idx, ch in enumerate(chunk_text(d["text"])):
                self.chunks.append({
                    "doc_id": d["id"],
                    "chunk_id": f"{d['id']}_c{idx}",
                    "text": ch,
                    "vec": Counter(tokenize(ch)),
                })

    def retrieve(self, query: str, top_k: int = 2) -> list[dict]:
        q_vec = Counter(tokenize(query))
        scored = []
        for item in self.chunks:
            score = cosine_sim(q_vec, item["vec"])
            scored.append((score, item))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [item | {"score": round(score, 3)} for score, item in scored[:top_k]]

    def generate(self, query: str, context_chunks: list[dict]) -> str:
        # Swap this mock generator for a real LLM API call (OpenAI, Gemini, Anthropic, etc.)
        joined_context = " ".join(c["text"] for c in context_chunks)
        return f"[Mock Answer based on context] Question: '{query}' -> {joined_context}"

    def ask(self, query: str, top_k: int = 2) -> dict:
        retrieved = self.retrieve(query, top_k=top_k)
        answer = self.generate(query, retrieved)
        return {"query": query, "retrieved": retrieved, "answer": answer}


if __name__ == "__main__":
    rag = NaiveRAG(DOCUMENTS)
    res = rag.ask("How long does a refund take?")
    print("Query:", res["query"])
    print("Retrieved:", res["retrieved"])
    print("Answer:", res["answer"])
