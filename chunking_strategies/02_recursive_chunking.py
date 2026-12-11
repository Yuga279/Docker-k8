"""
Simple Recursive Chunking Example
Tries larger structural separators first (paragraphs -> sentences -> words),
falling back to smaller separators only when a piece exceeds max_chars.
Run: python chunking_strategies/02_recursive_chunking.py
"""

SAMPLE_DOC = """Overview
RAG pipelines rely on clean retrieval. Poor chunking often causes missing context.

Details
Fixed windows can split a sentence in half. Recursive splitters respect natural boundaries first, such as blank lines and sentence endings, before splitting by words or characters."""


def recursive_split(text: str, separators: list[str] | None = None, max_chars: int = 90) -> list[str]:
    if separators is None:
        separators = ["", "", ". ", " "]

    text = text.strip()
    if not text:
        return []
    if len(text) <= max_chars or not separators:
        return [text]

    sep = separators[0]
    rest_seps = separators[1:]

    if sep not in text:
        return recursive_split(text, rest_seps, max_chars)

    parts = text.split(sep)
    chunks: list[str] = []
    current = ""

    for part in parts:
        piece = part.strip()
        if not piece:
            continue
        candidate = f"{current}{sep if current else ''}{piece}"
        if len(candidate) <= max_chars:
            current = candidate
        else:
            if current:
                chunks.append(current)
                current = ""
            if len(piece) <= max_chars:
                current = piece
            else:
                chunks.extend(recursive_split(piece, rest_seps, max_chars))

    if current:
        chunks.append(current)
    return chunks


if __name__ == "__main__":
    for i, ch in enumerate(recursive_split(SAMPLE_DOC, max_chars=95)):
        print(f"rec_{i}: {ch!r}")
