"""
Simple Agentic / Proposition Chunking Example
Breaks compound sentences into standalone atomic propositions (facts)
so each retrieved unit is self-contained.
Run: python chunking_strategies/08_agentic_proposition_chunking.py
"""

COMPOUND_SENTENCES = [
    "Maya leads the Data Platform team, and her team maintains the feature store.",
    "The feature store serves low-latency embeddings, while batch jobs refresh daily.",
]


def extract_propositions(sentences: list[str]) -> list[dict]:
    # In production, an LLM/agent decomposes complex sentences into atomic facts.
    props = []
    for s in sentences:
        # Split on coordinating conjunctions like ', and ' or ', while '
        parts = [p.strip(" .") + "." for p in s.replace(", while ", ", and ").split(", and ")]
        for p in parts:
            props.append({
                "prop_id": f"prop_{len(props)}",
                "source_sentence": s,
                "proposition": p,
            })
    return props


if __name__ == "__main__":
    for item in extract_propositions(COMPOUND_SENTENCES):
        print(item)
