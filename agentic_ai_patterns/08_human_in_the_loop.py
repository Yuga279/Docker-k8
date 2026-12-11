"""
Simple Human-in-the-Loop (HITL) Pattern Example
Pauses execution when an action crosses a risk or cost threshold,
waits for explicit human approval, and only then runs the action.
Run: python agentic_ai_patterns/08_human_in_the_loop.py
"""


def propose_action(action_type: str, amount_usd: float) -> dict:
    requires_approval = amount_usd > 100 or action_type in {"delete_cluster", "send_external_email"}
    return {
        "action_type": action_type,
        "amount_usd": amount_usd,
        "requires_approval": requires_approval,
    }


def execute_with_hitl(action_type: str, amount_usd: float, human_decision: str | None = None) -> dict:
    proposal = propose_action(action_type, amount_usd)
    if not proposal["requires_approval"]:
        return {"status": "executed", "detail": f"Auto-ran {action_type} (${amount_usd})."}

    if human_decision == "approve":
        return {"status": "executed", "detail": f"Approved & ran {action_type} (${amount_usd})."}
    if human_decision == "reject":
        return {"status": "rejected", "detail": f"Rejected {action_type} (${amount_usd})."}

    return {
        "status": "paused_for_approval",
        "proposal": proposal,
        "prompt": f"Approve '{action_type}' for ${amount_usd}? (approve/reject)",
    }


if __name__ == "__main__":
    print("1. Low-risk:", execute_with_hitl("refresh_cache", 0))
    print("2. High-risk paused:", execute_with_hitl("refund_customer", 250))
    print("3. High-risk approved:", execute_with_hitl("refund_customer", 250, human_decision="approve"))
