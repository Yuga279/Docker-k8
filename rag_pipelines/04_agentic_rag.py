"""
Simple Agentic RAG Example
Demonstrates an agent loop choosing tools (docs search, pricing calculator/lookup),
inspecting observations, and deciding whether more info is needed.
Run: python rag_pipelines/04_agentic_rag.py
"""

KNOWLEDGE_BASE = {
    "starter_price": "Starter plan costs $29 per user per month.",
    "team_price": "Team plan costs $79 per user per month.",
    "annual_discount": "Annual billing gives a 20% discount on monthly rates.",
}


def search_docs(topic: str) -> str:
    topic_l = topic.lower()
    matches = [v for k, v in KNOWLEDGE_BASE.items() if any(w in topic_l for w in k.split("_") + ["plan", "price", "discount"])]
    return " | ".join(matches) if matches else "No matching doc found."


def calculate_annual_cost(monthly_rate: float, seats: int, discount_pct: float = 20.0) -> str:
    discounted_monthly = monthly_rate * (1.0 - discount_pct / 100.0)
    annual_total = discounted_monthly * 12 * seats
    return f"{seats} seats at ${discounted_monthly:.2f}/mo (after {discount_pct:.0f}% off) = ${annual_total:.2f}/year."


class SimpleAgenticRAG:
    def __init__(self, max_steps: int = 4):
        self.max_steps = max_steps

    def run(self, user_query: str) -> dict:
        trace = []
        collected_facts = []

        for step in range(1, self.max_steps + 1):
            joined_facts = " ".join(collected_facts).lower()

            # Step 1: Retrieve pricing & discount policy from docs
            if "starter plan costs" not in joined_facts or "annual billing" not in joined_facts:
                obs = search_docs(user_query)
                collected_facts.append(obs)
                trace.append({"step": step, "tool": "search_docs", "input": user_query, "observation": obs})
                continue

            # Step 2: Run calculation tool once pricing facts are available
            if "12 seats" in user_query.lower() and "starter" in user_query.lower():
                obs = calculate_annual_cost(monthly_rate=29.0, seats=12, discount_pct=20.0)
                collected_facts.append(obs)
                trace.append({"step": step, "tool": "calculate_annual_cost", "input": "29.0, 12 seats, 20% off", "observation": obs})
                break

            break

        final_answer = " ".join(collected_facts)
        return {"query": user_query, "trace": trace, "answer": f"[Agentic RAG Answer] {final_answer}"}


if __name__ == "__main__":
    agent = SimpleAgenticRAG()
    result = agent.run("What would 12 seats on the Starter plan cost per year with annual billing?")
    print("Query:", result["query"])
    for t in result["trace"]:
        print("Step:", t)
    print("Final Answer:", result["answer"])
