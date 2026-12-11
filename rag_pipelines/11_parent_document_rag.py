"""
Simple Parent-Document (Small-to-Big) RAG Example
Matches small child chunks for precision, then returns the larger parent section
so the generator gets full surrounding context.
Run: python rag_pipelines/11_parent_document_rag.py
"""

import re

PARENT_SECTIONS = [
    {
        "parent_id": "sec_1",
        "title": "Data Retention & Deletion",
        "text": (
            "Audit logs are retained for 365 days in hot storage and archived for 7 years. "
            "When a workspace is deleted, customer data is purged from active databases within 14 days, "
            "and encrypted backups expire automatically after 30 days."
        ),
    },
    {
        "parent_id": "sec_2",
        "title": "SSO & SCIM Provisioning",
        "text": (
            "SAML 2.0 and OIDC single sign-on are supported on Enterprise plans. "
            "SCIM provisioning automatically deactivates departing employees when removed from your IdP."
        ),
    },
]


def tokens(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", text.lower()))


class ParentDocumentRAG:
    def __init__(self, sections: list[dict], child_window: int = 8):
        self.parent_map = {s["parent_id"]: s for s in sections}
        self.child_chunks = []

        for sec in sections:
            words = sec["text"].split()
            for i in range(0, len(words), child_window):
                child_txt = " ".join(words[i : i + child_window])
                self.child_chunks.append({
                    "parent_id": sec["parent_id"],
                    "child_text": child_txt,
                })

    def ask(self, query: str) -> dict:
        q_toks = tokens(query)
        best_child = max(
            self.child_chunks,
            key=lambda c: len(q_toks & tokens(c["child_text"])),
        )
        parent = self.parent_map[best_child["parent_id"]]
        return {
            "query": query,
            "matched_child_chunk": best_child["child_text"],
            "returned_parent_section": parent["text"],
            "answer": f"[Parent-Document RAG | {parent['title']}] {parent['text']}",
        }


if __name__ == "__main__":
    p_rag = ParentDocumentRAG(PARENT_SECTIONS, child_window=8)
    res = p_rag.ask("How many days until deleted workspace data is purged?")
    print("Matched Child Chunk:", res["matched_child_chunk"])
    print("Returned Parent Section:", res["returned_parent_section"])
    print("Answer:", res["answer"])
