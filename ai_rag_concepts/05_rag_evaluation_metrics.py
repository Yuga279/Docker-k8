"""
Simple RAG Evaluation Metrics Example
Computes lightweight heuristic scores for:
- Context Precision: share of retrieved chunks that are relevant
- Context Recall: share of expected ground-truth facts covered by retrieved chunks
- Faithfulness: share of answer claims supported by retrieved context
Run: python ai_rag_concepts/05_rag_evaluation_metrics.py
"""

import re


def tokens(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", text.lower()))


def evaluate_rag_sample(
    retrieved_chunks: list[str],
    ground_truth_facts: list[str],
    generated_answer: str,
) -> dict:
    # 1. Context Precision: chunk shares at least 2 words with any ground-truth fact
    gt_union = set().union(*(tokens(f) for f in ground_truth_facts)) if ground_truth_facts else set()
    relevant_chunks = sum(1 for c in retrieved_chunks if len(tokens(c) & gt_union) >= 2)
    context_precision = relevant_chunks / max(1, len(retrieved_chunks))

    # 2. Context Recall: ground-truth fact shares at least 2 words with retrieved context
    ctx_union = set().union(*(tokens(c) for c in retrieved_chunks)) if retrieved_chunks else set()
    covered_facts = sum(1 for f in ground_truth_facts if len(tokens(f) & ctx_union) >= 2)
    context_recall = covered_facts / max(1, len(ground_truth_facts))

    # 3. Faithfulness: sentences in answer whose content words appear in retrieved context
    sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", generated_answer) if s.strip()]
    supported_sents = 0
    for s in sents:
        content = {w for w in tokens(s) if len(w) > 4}
        if not content or len(content & ctx_union) / len(content) >= 0.6:
            supported_sents += 1
    faithfulness = supported_sents / max(1, len(sents))

    return {
        "context_precision": round(context_precision, 3),
        "context_recall": round(context_recall, 3),
        "faithfulness": round(faithfulness, 3),
    }


if __name__ == "__main__":
    metrics = evaluate_rag_sample(
        retrieved_chunks=[
            "Backups run every night at 01:00 UTC and are stored in object storage.",
            "Office snacks are restocked every Tuesday.",
        ],
        ground_truth_facts=[
            "Daily backups run at 01:00 UTC.",
            "Backups are stored in object storage.",
        ],
        generated_answer="Daily backups run at 01:00 UTC in object storage. They are guaranteed to never fail.",
    )
    print("Evaluation metrics:", metrics)
