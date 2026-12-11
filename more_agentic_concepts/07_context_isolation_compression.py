"""
Simple Context Isolation & Compression Example
Isolates sub-agent inputs so unrelated conversation noise isn't passed along,
and compresses verbose notes to key bullet facts.
Run: python more_agentic_concepts/07_context_isolation_compression.py
"""


def compress_notes(verbose_notes: list[str], max_items: int = 2) -> list[str]:
    return [n.strip() for n in verbose_notes[-max_items:]]


def sub_agent_task(isolated_topic: str, compressed_facts: list[str]) -> str:
    return f"Sub-agent [{isolated_topic}] using {len(compressed_facts)} facts: " + "; ".join(compressed_facts)


if __name__ == "__main__":
    noisy_session_history = [
        "User asked about lunch spots nearby.",
        "Chatted about weekend movies.",
        "Target DB is PostgreSQL 16 on AWS RDS.",
        "Read replicas are enabled in ap-south-1.",
    ]
    facts = compress_notes(noisy_session_history, max_items=2)
    print(sub_agent_task("capacity_check", facts))
