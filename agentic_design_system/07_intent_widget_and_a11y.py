"""
Simple Intent-Matched Widget & Accessibility Contract Example
Selects an appropriate UI widget pattern based on user query intent and
attaches accessibility/operable requirements (labels, roles, live status).
Run: python agentic_design_system/07_intent_widget_and_a11y.py
"""

WIDGET_REGISTRY = {
    "comparison": {
        "widget": "ComparisonTable",
        "a11y": ["Use semantic table headers (th/scope)", "Ensure keyboard-scrollable container"],
    },
    "action_confirmation": {
        "widget": "ConfirmationDialog",
        "a11y": ["Trap focus while open", "Provide explicit Cancel and Confirm labels", "Support Escape to close"],
    },
    "status_feed": {
        "widget": "StatusTimeline",
        "a11y": ["Use aria-live='polite' for non-urgent updates", "Do not rely on color alone for status"],
    },
}


def select_widget_for_intent(intent: str) -> dict:
    spec = WIDGET_REGISTRY.get(intent, WIDGET_REGISTRY["status_feed"])
    return {
        "intent": intent,
        "selected_widget": spec["widget"],
        "accessibility_requirements": spec["a11y"],
    }


if __name__ == "__main__":
    print(select_widget_for_intent("comparison"))
    print(select_widget_for_intent("action_confirmation"))
