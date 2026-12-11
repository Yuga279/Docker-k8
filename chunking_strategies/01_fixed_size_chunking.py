"""
Simple Fixed-Size Chunking Example
Splits text into fixed-length word/token windows with optional overlap.
Run: python chunking_strategies/01_fixed_size_chunking.py
"""

SAMPLE_TEXT = (
    "Retrieval-Augmented Generation grounds language model answers in external documents. "
    "Chunking breaks long documents into smaller pieces before indexing. "
    "Overlap helps preserve context across chunk boundaries when a sentence spans two windows."
)


def fixed_size_chunks(text: str, size: int = 12, overlap: int = 3) -> list[dict]:
    words = text.split()
    if not words:
        return []
    step = max(1, size - overlap)
    chunks = []
    idx = 0
    for start in range(0, len(words), step):
        end = min(len(words), start + size)
        chunks.append({
            "chunk_id": f"fixed_{idx}",
            "start_word": start,
            "end_word": end,
            "text": " ".join(words[start:end]),
        })
        idx += 1
        if end >= len(words):
            break
    return chunks


if __name__ == "__main__":
    out = fixed_size_chunks(SAMPLE_TEXT, size=12, overlap=3)
    for c in out:
        print(c)
