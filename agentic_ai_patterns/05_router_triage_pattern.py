"""
Simple Router / Triage Pattern Example
Inspects incoming requests and routes them to specialized handlers
(billing, technical_support, or general_info).
Run: python agentic_ai_patterns/05_router_triage_pattern.py
"""


def route_request(message: str) -> str:
    m = message.lower()
    if any(w in m for w in ["invoice", "refund", "charge", "subscription", "plan"]):
        return "billing_handler"
    if any(w in m for w in ["error", "bug", "timeout", "500", "api", "token"]):
        return "tech_support_handler"
    return "general_handler"


def handle_message(message: str) -> dict:
    handler = route_request(message)
    responses = {
        "billing_handler": "Routed to Billing: Check your latest invoice under Account -> Billing.",
        "tech_support_handler": "Routed to Tech Support: Please share request ID and timestamp.",
        "general_handler": "Routed to General Help: Browse our getting-started guide.",
    }
    return {"message": message, "handler": handler, "reply": responses[handler]}


if __name__ == "__main__":
    sample_queries = [
        "I need a refund for last month's subscription charge",
        "Getting a 500 timeout error on the search API",
        "Where can I read the product overview?",
    ]
    for q in sample_queries:
        print(handle_message(q))
