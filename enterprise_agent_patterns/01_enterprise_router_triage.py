"""
Enterprise Router / Triage Pattern Example
Classifies incoming enterprise requests (IT/access, billing/ERP, policy/KB)
and dispatches to a specialized handler with structured routing metadata.
Run: python enterprise_agent_patterns/01_enterprise_router_triage.py
"""


def route_enterprise_request(request_text: str) -> dict:
    low = request_text.lower()
    if any(k in low for k in ["invoice", "po", "vendor", "refund", "erp", "billing"]):
        route = "finance_erp_handler"
    elif any(k in low for k in ["vpn", "sso", "access", "jira", "ticket", "incident", "504"]):
        route = "it_ops_handler"
    else:
        route = "enterprise_knowledge_handler"

    return {
        "request": request_text,
        "routed_to": route,
        "response": f"[{route}] Triaged and assigned workflow for: '{request_text}'",
    }


if __name__ == "__main__":
    for sample in [
        "Vendor invoice #409 is missing a PO number in ERP",
        "Need SSO access to the staging observability dashboard",
        "What is our standard incident escalation SLA?",
    ]:
        print(route_enterprise_request(sample))
