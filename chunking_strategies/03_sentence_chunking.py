"""
Simple Sentence-Based Chunking Example
Splits text into sentences and groups up to `max_sentences` per chunk
with `sentence_overlap` sentences carried over.
Run: python chunking_strategies/03_sentence_chunking.py
"""

import re

SAMPLE_TEXT = (
    "Vector databases store embeddings for fast similarity search. "
    "Lexical search matches exact keywords and identifiers. "
    "Hybrid retrieval often combines both signals. "
    "Re-ranking then orders top candidates by relevance."
)


def split_sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+", text.strip())
    return [p.strip() for p in parts if p.strip()]


def sentence_chunks(text: str, max_sentences: int = 2, overlap_sentences: int = 1) -> list[dict]:
    sents = split_sentences(text)
    if not sents:
        return []
    step = max(1, max_sentences - overlap_sentences)
    chunks = []
    idx = 0
    for start in range(0, len(sents), step):
        end = min(len(sents), start + max_sentences)
        chunks.append({
            "chunk_id": f"sent_{idx}",
            "sentence_range": f"{start}..{end - 1}",
            "text": " ".join(sents[start:end]),
        })
        idx += 1
        if end >= len(sents):
            break
    return chunks


if __name__ == "__main__":
    for c in sentence_chunks(SAMPLE_TEXT, max_sentences=2, overlap_sentences=1):
        print(c)
