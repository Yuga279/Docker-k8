"""
Simple Multimodal RAG Example
Indexes items across modalities ('text', 'table', 'image_caption') and retrieves
the most relevant modality items for a query.
Run: python rag_pipelines/09_multimodal_rag.py
"""

import re

MULTIMODAL_ITEMS = [
    {
        "id": "m1",
        "modality": "text",
        "content": "The battery pack maintains over 85% capacity after 1,000 charge cycles at 25C.",
    },
    {
        "id": "m2",
        "modality": "table",
        "content": "Temperature vs Charge Speed | 0C: 0.2C max | 25C: 1.5C fast charge | 45C: 0.5C derated",
    },
    {
        "id": "m3",
        "modality": "image_caption",
        "content": "Diagram showing thermal cutout sensor placed near the positive busbar and cell core.",
    },
]


def tokens(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", text.lower()))


class SimpleMultimodalRAG:
    def __init__(self, items: list[dict]):
        self.items = items

    def retrieve(self, query: str, top_k: int = 2) -> list[dict]:
        q_toks = tokens(query)
        scored = []
        for item in self.items:
            score = len(q_toks & tokens(item["content"]))
            scored.append((score, item))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [item | {"score": sc} for sc, item in scored[:top_k]]

    def ask(self, query: str) -> dict:
        hits = self.retrieve(query, top_k=2)
        summary = "; ".join(f"[{h['modality']}] {h['content']}" for h in hits)
        return {
            "query": query,
            "retrieved_items": hits,
            "answer": f"[Multimodal RAG Answer] {summary}",
        }


if __name__ == "__main__":
    mm_rag = SimpleMultimodalRAG(MULTIMODAL_ITEMS)
    res = mm_rag.ask("What is the fast charge rate at 25C and where is the thermal sensor?")
    for item in res["retrieved_items"]:
        print(item)
    print("Answer:", res["answer"])
