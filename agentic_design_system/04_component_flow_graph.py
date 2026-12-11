"""
Simple Component & Flow Knowledge Graph Example
Traverses relationships across tokens, components, and user flows so agents
see dependencies and affected patterns before making changes.
Run: python agentic_design_system/04_component_flow_graph.py
"""

GRAPH_EDGES = [
    ("space.card.padding", "USED_BY", "AccountCard"),
    ("color.action.primary", "USED_BY", "ConfirmButton"),
    ("ConfirmButton", "PART_OF", "CheckoutFlow"),
    ("AccountCard", "PART_OF", "BillingOverviewFlow"),
]


def query_impact(node: str) -> dict:
    direct = []
    downstream = []
    target_l = node.lower()

    for src, rel, dst in GRAPH_EDGES:
        if src.lower() == target_l:
            direct.append({"from": src, "rel": rel, "to": dst})
            for s2, r2, d2 in GRAPH_EDGES:
                if s2.lower() == dst.lower():
                    downstream.append({"from": s2, "rel": r2, "to": d2})

    return {
        "node": node,
        "direct_links": direct,
        "downstream_links": downstream,
    }


if __name__ == "__main__":
    print(query_impact("color.action.primary"))
