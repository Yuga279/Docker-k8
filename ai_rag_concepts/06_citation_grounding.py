"""
Simple Citation & Attribution Grounding Example
Matches each output sentence against source chunks and attaches inline
source citations like [src_1] so answers remain traceable.
Run: python ai_rag_concepts/06_citation_grounding.py
"""

import re

SOURCES = [
    {"id": "src_1", "text": "Refunds are issued to the original payment method within 7 business days."},
    {"id": "src_2", "text": "Digital gift cards and final-sale clearance items are non-refundable."},
]


def tokens(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", text.lower()))


def cite_answer(draft_sentences: list[str], sources: list[dict]) -> dict:
    cited_lines = []
    source_toks = {s["id"]: tokens(s["text"]) for s in sources}

    for sent in draft_sentences:
        s_toks = {t for t in tokens(sent) if len(t) > 3}
        matched_ids = [
            sid for sid, stoks in source_toks.items()
            if len(s_toks & stoks) >= 2
        ]
        tag = f" [{', '.join(matched_ids)}]" if matched_ids else " [unverified]"
        cited_lines.append(sent.strip() + tag)

    return {
        "cited_answer": " ".join(cited_lines),
        "sources": sources,
    }


if __name__ == "__main__":
    draft = [
        "Refunds go back to your original payment method within 7 business days.",
        "Clearance items and digital gift cards cannot be refunded.",
    ]
    print(cite_answer(draft, SOURCES))
