"""
Simple Layered & Path-Scoped Context Example
Loads always-on system rules, matches path-scoped overrides (e.g., checkout vs
marketing pages), and avoids dumping unrelated rules into the agent's window.
Run: python agentic_design_system/03_layered_scoped_context.py
"""

ALWAYS_ON_RULES = [
    "Use semantic design tokens only; never hardcode raw hex colors.",
    "Ensure keyboard focus indicators and clear labels on interactive controls.",
]

PATH_SCOPED_RULES = {
    "src/checkout/": [
        "Show clear price and refund terms before submit actions.",
        "Require explicit confirmation on payment or subscription changes.",
    ],
    "src/docs/": [
        "Keep headings hierarchical (h1 -> h2 -> h3) and include copyable code snippets.",
    ],
}


def assemble_agent_context(target_path: str) -> dict:
    matched_scoped = []
    for prefix, rules in PATH_SCOPED_RULES.items():
        if target_path.startswith(prefix):
            matched_scoped.extend(rules)

    return {
        "target_path": target_path,
        "always_on": ALWAYS_ON_RULES,
        "path_scoped": matched_scoped,
    }


if __name__ == "__main__":
    print("Checkout context:", assemble_agent_context("src/checkout/PaymentSummary.tsx"))
    print("Docs context:", assemble_agent_context("src/docs/ApiGuide.tsx"))
