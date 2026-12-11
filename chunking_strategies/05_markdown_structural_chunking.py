"""
Simple Markdown / Structure-Aware Chunking Example
Splits a Markdown document by headings (#, ##) and attaches header path
metadata so each chunk keeps its section context.
Run: python chunking_strategies/05_markdown_structural_chunking.py
"""

MARKDOWN_DOC = """# Product Guide

## Authentication
Use API keys in the `Authorization: Bearer <token>` header.
Rotate keys every 90 days for security.

## Rate Limits
Free tier allows 60 requests per minute.
Burst traffic above the limit returns HTTP 429.
"""


def markdown_chunks(md_text: str) -> list[dict]:
    h1 = ""
    h2 = ""
    buffer: list[str] = []
    chunks: list[dict] = []

    def flush():
        if buffer:
            body = "".join(buffer).strip()
            if body:
                chunks.append({
                    "chunk_id": f"md_{len(chunks)}",
                    "h1": h1,
                    "h2": h2,
                    "text": body,
                })
            buffer.clear()

    for line in md_text.splitlines():
        if line.startswith("# "):
            flush()
            h1 = line[2:].strip()
            h2 = ""
        elif line.startswith("## "):
            flush()
            h2 = line[3:].strip()
        else:
            buffer.append(line)

    flush()
    return chunks


if __name__ == "__main__":
    for c in markdown_chunks(MARKDOWN_DOC):
        print(c)
