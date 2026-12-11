"""
Simple ReWOO (Reasoning Without Observation) Example
Plans all tool calls upfront using #E1, #E2 placeholders, executes them,
and substitutes results into a final synthesis step.
Run: python more_agentic_concepts/04_rewoo_pattern.py
"""

MOCK_DATA = {
    "plan_price": "$49/month per workspace",
    "sso_availability": "SAML SSO is included on the Business plan.",
}


def call_tool(spec: str) -> str:
    if "pricing" in spec:
        return MOCK_DATA["plan_price"]
    if "sso" in spec:
        return MOCK_DATA["sso_availability"]
    return "Unknown lookup"


def run_rewoo(question: str) -> dict:
    plan = [
        {"id": "#E1", "tool": "lookup_pricing"},
        {"id": "#E2", "tool": "lookup_sso"},
    ]
    evidence = {step["id"]: call_tool(step["tool"]) for step in plan}
    final_answer = f"For '{question}': Pricing is {evidence['#E1']}. Also, {evidence['#E2']}"
    return {"plan": plan, "evidence": evidence, "answer": final_answer}


if __name__ == "__main__":
    print(run_rewoo("What is the price and is SSO included?"))
