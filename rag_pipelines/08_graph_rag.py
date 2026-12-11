"""
Simple Graph RAG Example
Builds a tiny entity-relation graph (subject, relation, object) and traverses
connected entities to answer relational/multi-hop questions.
Run: python rag_pipelines/08_graph_rag.py
"""

TRIPLES = [
    ("Alice", "LEADS", "Search Team"),
    ("Search Team", "OWNS", "Vector Index Service"),
    ("Vector Index Service", "DEPENDS_ON", "pgvector"),
    ("Bob", "MAINTAINS", "pgvector"),
]


class SimpleGraphRAG:
    def __init__(self, triples: list[tuple[str, str, str]]):
        self.triples = triples

    def find_connected(self, seed_entity: str, hops: int = 2) -> list[tuple[str, str, str]]:
        visited_entities = {seed_entity.lower()}
        matched_edges = []

        for _ in range(hops):
            new_entities = set()
            for subj, rel, obj in self.triples:
                s_l, o_l = subj.lower(), obj.lower()
                if s_l in visited_entities or o_l in visited_entities:
                    edge = (subj, rel, obj)
                    if edge not in matched_edges:
                        matched_edges.append(edge)
                    new_entities.add(s_l)
                    new_entities.add(o_l)
            visited_entities |= new_entities

        return matched_edges

    def ask(self, query: str, seed_entity: str = "Alice") -> dict:
        edges = self.find_connected(seed_entity, hops=2)
        formatted = [f"{s} -[{r}]-> {o}" for s, r, o in edges]
        return {
            "query": query,
            "seed_entity": seed_entity,
            "graph_paths": formatted,
            "answer": "[Graph RAG Answer] " + " | ".join(formatted),
        }


if __name__ == "__main__":
    grag = SimpleGraphRAG(TRIPLES)
    res = grag.ask("What database does Alice's team's service depend on and who maintains it?", seed_entity="Alice")
    print("Query:", res["query"])
    print("Paths:", "
  ".join(res["graph_paths"]))
    print("Answer:", res["answer"])
