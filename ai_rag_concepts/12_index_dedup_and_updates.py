"""
Simple Index Deduplication & Incremental Upsert Example
Uses SHA-256 content hashes to skip unchanged documents, update modified ones,
and track deleted IDs cleanly.
Run: python ai_rag_concepts/12_index_dedup_and_updates.py
"""

import hashlib


def content_hash(text: str) -> str:
    return hashlib.sha256(text.strip().encode("utf-8")).hexdigest()[:12]


class SimpleIncrementalIndex:
    def __init__(self):
        self.store: dict[str, dict] = {}

    def sync(self, incoming_docs: list[dict], deleted_ids: list[str] | None = None) -> dict:
        deleted_ids = deleted_ids or []
        report = {"inserted": [], "updated": [], "skipped": [], "deleted": []}

        for doc_id in deleted_ids:
            if doc_id in self.store:
                del self.store[doc_id]
                report["deleted"].append(doc_id)

        for doc in incoming_docs:
            did = doc["id"]
            h = content_hash(doc["text"])
            if did not in self.store:
                self.store[did] = {"hash": h, "text": doc["text"]}
                report["inserted"].append(did)
            elif self.store[did]["hash"] != h:
                self.store[did] = {"hash": h, "text": doc["text"]}
                report["updated"].append(did)
            else:
                report["skipped"].append(did)

        return report


if __name__ == "__main__":
    idx = SimpleIncrementalIndex()
    print("Batch 1:", idx.sync([
        {"id": "d1", "text": "Version 1 policy text."},
        {"id": "d2", "text": "Static FAQ entry."},
    ]))
    print("Batch 2:", idx.sync(
        [
            {"id": "d1", "text": "Version 2 updated policy text."},
            {"id": "d2", "text": "Static FAQ entry."},
            {"id": "d3", "text": "New onboarding guide."},
        ],
        deleted_ids=["d2"],
    ))
