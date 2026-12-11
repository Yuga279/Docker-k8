"""
Simple Semantic Chunking Example
Groups consecutive sentences while topic/vocabulary similarity stays high,
and starts a new chunk when a sharp topic shift is detected.
Run: python chunking_strategies/04_semantic_chunking.py
"""

import re

DOC_TEXT = (
    "Invoices are generated on the first day of every billing cycle. "
    "Payment methods include corporate credit cards and ACH transfers. "
    "Overdue invoices trigger an automated payment reminder after seven days. "
    "Kubernetes pods run containers inside worker nodes. "
    "Liveness probes restart unhealthy containers automatically."
)


def content_words(sentence: str) -> set[str]:
    words = set(re.findall(r"[a-z0-9]+", sentence.lower()))
    stop = {"the", "a", "an", "and", "or", "is", "are", "on", "in", "of", "to", "for", "with", "after"}
    return words - stop


def jaccard_similarity(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def semantic_chunks(text: str, similarity_threshold: float = 0.08) -> list[dict]:
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s.strip()]
    if not sentences:
        return []

    chunks = []
    current_group = [sentences[0]]
    prev_words = content_words(sentences[0])

    for sent in sentences[1:]:
        curr_words = content_words(sent)
        sim = jaccard_similarity(prev_words, curr_words)
        if sim < similarity_threshold:
            chunks.append({
                "chunk_id": f"sem_{len(chunks)}",
                "text": " ".join(current_group),
            })
            current_group = [sent]
        else:
            current_group.append(sent)
        prev_words = curr_words

    chunks.append({
        "chunk_id": f"sem_{len(chunks)}",
        "text": " ".join(current_group),
    })
    return chunks


if __name__ == "__main__":
    for c in semantic_chunks(DOC_TEXT):
        print(c)
