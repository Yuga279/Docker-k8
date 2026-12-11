"""
Enterprise Human-in-the-Loop (HITL) Approval Gate Example
Separates read/analysis steps from high-impact mutations (ERP updates,
access grants, refunds) and pauses for explicit human approval.
Run: python enterprise_agent_patterns/03_hitl_approval_gate.py
"""

HIGH_IMPACT_ACTIONS = {"approve_refund", "grant_admin_role", "post_erp_journal"}


def process_action(action: str, payload: dict, approval_status: str = "pending") -> dict:
    is_high_impact = action in HIGH_IMPACT_ACTIONS or payload.get("amount_usd", 0) >= 500

    if not is_high_impact:
        return {"status": "completed", "action": action, "payload": payload, "audit": "auto_executed"}

    if approval_status == "approved":
        return {"status": "completed", "action": action, "payload": payload, "audit": "human_approved"}

    if approval_status == "rejected":
        return {"status": "blocked", "action": action, "payload": payload, "audit": "human_rejected"}

    return {
        "status": "awaiting_approval",
        "action": action,
        "payload": payload,
        "next_step": "Route to designated approver with full context and audit ID.",
    }


if __name__ == "__main__":
    print("1. Low-risk read/draft:", process_action("draft_ticket_reply", {"ticket_id": "INC-101"}))
    print("2. High-impact paused:", process_action("post_erp_journal", {"amount_usd": 1200, "vendor": "CloudCorp"}))
    print("3. High-impact approved:", process_action("post_erp_journal", {"amount_usd": 1200, "vendor": "CloudCorp"}, "approved"))
