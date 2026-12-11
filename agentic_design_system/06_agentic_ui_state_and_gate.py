"""
Simple Agentic UI State & Approval Gate Example
Models structured UI state for an agentic interface: what the agent understood,
active step status, and a consequence gate for high-impact actions.
Run: python agentic_design_system/06_agentic_ui_state_and_gate.py
"""


def build_agent_ui_state(goal: str, steps: list[dict], pending_action: dict | None = None) -> dict:
    approval_gate = None
    if pending_action and pending_action.get("high_impact"):
        approval_gate = {
            "status": "awaiting_user_approval",
            "action": pending_action["action"],
            "scope": pending_action.get("scope", "unspecified"),
            "consequence": pending_action.get("consequence", "Modifies live state"),
            "choices": ["approve", "reject"],
        }

    return {
        "understood_goal": goal,
        "step_ledger": steps,
        "approval_gate": approval_gate,
    }


if __name__ == "__main__":
    ui_state = build_agent_ui_state(
        goal="Update primary button token and publish release notes",
        steps=[
            {"id": "s1", "label": "Resolve semantic token", "status": "done"},
            {"id": "s2", "label": "Validate component props", "status": "done"},
            {"id": "s3", "label": "Publish npm design-system package", "status": "waiting_approval"},
        ],
        pending_action={
            "action": "publish_package@2.4.0",
            "scope": "@acme/ui-tokens",
            "consequence": "Publishes new version to registry for downstream apps",
            "high_impact": True,
        },
    )
    print(ui_state)
