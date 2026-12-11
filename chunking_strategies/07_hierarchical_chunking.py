"""
Simple Hierarchical (Parent-Child) Chunking Example
Creates larger parent chunks for full context and smaller child chunks
for precise matching, linked by `parent_id`.
Run: python chunking_strategies/07_hierarchical_chunking.py
"""

SECTIONS = [
    {
        "parent_id": "p_security",
        "text": (
            "All customer data is encrypted at rest using AES-256 and in transit using TLS 1.3. "
            "Customer-managed encryption keys (CMEK) are available on Enterprise accounts. "
            "Access logs are immutable and streamed to your SIEM."
        ),
    },
    {
        "parent_id": "p_backups",
        "text": (
            "Automated daily snapshots run at 02:00 UTC and are stored across two regions. "
            "Point-in-time recovery supports up to a 14-day retention window."
        ),
    },
]


def build_hierarchy(sections: list[dict], child_words: int = 7) -> dict:
    parents = {s["parent_id"]: s["text"] for s in sections}
    children = []

    for s in sections:
        words = s["text"].split()
        for i in range(0, len(words), child_words):
            children.append({
                "child_id": f"{s['parent_id']}_ch_{len(children)}",
                "parent_id": s["parent_id"],
                "child_text": " ".join(words[i : i + child_words]),
            })

    return {"parents": parents, "children": children}


if __name__ == "__main__":
    data = build_hierarchy(SECTIONS, child_words=7)
    print("Parents:", data["parents"])
    print("Children:")
    for ch in data["children"]:
        print(" ", ch)
