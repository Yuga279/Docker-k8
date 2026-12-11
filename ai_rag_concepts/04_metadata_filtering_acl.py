"""
Simple Metadata Filtering & Access-Control Pre-Filtering Example
Filters documents by tenant, department/ACL role, and date/status
before scoring relevance so unauthorized or stale docs never leak.
Run: python ai_rag_concepts/04_metadata_filtering_acl.py
"""

CHUNKS = [
    {
        "id": "m1",
        "tenant": "acme",
        "allowed_roles": ["finance", "admin"],
        "status": "active",
        "text": "Acme Q4 budget variance was 3.2% under forecast.",
    },
    {
        "id": "m2",
        "tenant": "acme",
        "allowed_roles": ["engineering", "finance", "admin"],
        "status": "active",
        "text": "Acme staging cluster rotates TLS certificates every 30 days.",
    },
    {
        "id": "m3",
        "tenant": "other_corp",
        "allowed_roles": ["admin"],
        "status": "active",
        "text": "Other Corp confidential acquisition memo.",
    },
    {
        "id": "m4",
        "tenant": "acme",
        "allowed_roles": ["engineering"],
        "status": "archived",
        "text": "Deprecated v1 webhook signing instructions.",
    },
]


def retrieve_with_acl(chunks: list[dict], tenant: str, user_roles: list[str]) -> list[dict]:
    role_set = set(user_roles)
    allowed = [
        c for c in chunks
        if c["tenant"] == tenant
        and c["status"] == "active"
        and bool(role_set & set(c["allowed_roles"]))
    ]
    return allowed


if __name__ == "__main__":
    eng_docs = retrieve_with_acl(CHUNKS, tenant="acme", user_roles=["engineering"])
    print("Engineering user sees:", eng_docs)
