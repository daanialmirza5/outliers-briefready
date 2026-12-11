"""The decision graph served from Neo4j.

Graph shape (seeded from ``data/decision-graph.yaml`` by ``graph/seed.py``)::

    (:ProjectType)-[:REQUIRES {order}]->(:Decision)
    (:Decision)-[:DEPENDS_ON]->(:Decision)
    (:Decision)-[:BLOCKS]->(:Milestone)
    (:Decision)-[:ASKED_BY]->(:Question {tone, text})

``Decision.embedding`` carries a native vector index (``decision_embedding``),
which ``match_decisions`` queries to map a client phrase to the closest decision
in the project's pack (GraphRAG). The structure is read once and cached; the
vector search runs in Neo4j on every call.
"""

from __future__ import annotations

import logging
import os
from functools import lru_cache
from typing import Literal

from .embed import DIM, cosine, embed
from .graph import Decision, GraphData, ProjectType

log = logging.getLogger(__name__)
INDEX = "decision_embedding"
TONES = ("friendly", "formal", "hinglish")


def _driver():
    from neo4j import GraphDatabase

    uri = os.environ["NEO4J_URI"]
    auth = (os.getenv("NEO4J_USERNAME", "neo4j"), os.environ["NEO4J_PASSWORD"])
    driver = GraphDatabase.driver(uri, auth=auth, connection_timeout=4.0, max_transaction_retry_time=4.0)
    driver.verify_connectivity()
    return driver


def seed(driver, data: GraphData, database: str | None = None) -> dict[str, int]:
    """Replace the graph with the bundled data. Idempotent."""
    q = lambda cypher, **p: driver.execute_query(cypher, p, database_=database)  # noqa: E731
    q("MATCH (n) WHERE n:ProjectType OR n:Decision OR n:Milestone OR n:Question DETACH DELETE n")
    for stmt in (
        "CREATE CONSTRAINT decision_key IF NOT EXISTS FOR (d:Decision) REQUIRE d.key IS UNIQUE",
        "CREATE CONSTRAINT type_key IF NOT EXISTS FOR (t:ProjectType) REQUIRE t.key IS UNIQUE",
        "CREATE CONSTRAINT milestone_key IF NOT EXISTS FOR (m:Milestone) REQUIRE m.key IS UNIQUE",
        f"CREATE VECTOR INDEX {INDEX} IF NOT EXISTS FOR (d:Decision) ON d.embedding "
        f"OPTIONS {{indexConfig: {{`vector.dimensions`: {DIM}, `vector.similarity_function`: 'cosine'}}}}",
    ):
        q(stmt)
    decisions = [
        {"key": d.key, "label": d.label, "why": d.why, "impact": d.impact, "deliverable": d.deliverable,
         "synonyms": list(d.synonyms), "embedding": data.vectors.get(d.key) or embed(" ".join([d.label, *d.synonyms])),
         "questions": [{"tone": t, "text": d.questions[t]} for t in TONES if t in d.questions],
         "depends_on": list(d.depends_on), "blocks": list(d.blocks), "options": list(d.options), "multi": d.multi}
        for d in data.decisions.values()
    ]
    q("""
        UNWIND $rows AS r
        CREATE (d:Decision {key: r.key, label: r.label, why: r.why, impact: r.impact, deliverable: r.deliverable,
                            synonyms: r.synonyms, options: r.options, multi: r.multi})
        WITH d, r
        CALL db.create.setNodeVectorProperty(d, 'embedding', r.embedding)
        FOREACH (qq IN r.questions | CREATE (d)-[:ASKED_BY]->(:Question {tone: qq.tone, text: qq.text}))
        FOREACH (i IN range(0, size(r.blocks) - 1) |
            MERGE (ms:Milestone {key: r.blocks[i]}) CREATE (d)-[:BLOCKS {order: i}]->(ms))
    """, rows=decisions)
    q("""
        UNWIND $rows AS r
        MATCH (d:Decision {key: r.key})
        UNWIND range(0, size(r.depends_on) - 1) AS i
        MATCH (x:Decision {key: r.depends_on[i]})
        CREATE (d)-[:DEPENDS_ON {order: i}]->(x)
    """, rows=decisions)
    types = [
        {"key": t.key, "label": t.label, "keywords": list(t.keywords), "pack": t.pack, "decisions": data.packs[t.pack]}
        for t in data.types.values()
    ]
    q("""
        UNWIND $rows AS r
        CREATE (t:ProjectType {key: r.key, label: r.label, keywords: r.keywords, pack: r.pack})
        WITH t, r
        UNWIND range(0, size(r.decisions) - 1) AS i
        MATCH (d:Decision {key: r.decisions[i]})
        CREATE (t)-[:REQUIRES {order: i}]->(d)
    """, rows=types)
    q("CALL db.awaitIndexes(30)")
    recs, _, _ = q("""
        RETURN COUNT { (:ProjectType) } AS types, COUNT { (:Decision) } AS decisions,
               COUNT { ()-[:REQUIRES]->() } AS requires, COUNT { ()-[:DEPENDS_ON]->() } AS depends_on,
               COUNT { (:Question) } AS questions, COUNT { (:Milestone) } AS milestones
    """)
    return dict(recs[0])


def load(driver, database: str | None = None) -> GraphData:
    """Read the whole graph back into the same structure the bundled YAML produces."""
    q = lambda cypher, **p: driver.execute_query(cypher, p, database_=database)[0]  # noqa: E731
    decisions: dict[str, Decision] = {}
    vectors: dict[str, list[float]] = {}
    ordered = lambda pairs: tuple(k for _, k in sorted(pairs))  # noqa: E731
    for r in q("""
        MATCH (d:Decision)
        RETURN d {.*} AS d,
               [(d)-[x:DEPENDS_ON]->(o:Decision) | [x.order, o.key]] AS deps,
               [(d)-[x:BLOCKS]->(m:Milestone) | [x.order, m.key]] AS blocks,
               [(d)-[:ASKED_BY]->(qn:Question) | {tone: qn.tone, text: qn.text}] AS qs
    """):
        d = r["d"]
        decisions[d["key"]] = Decision(
            key=d["key"], label=d["label"], why=d["why"], impact=int(d["impact"]),
            questions={t: x["text"] for t in TONES for x in r["qs"] if x["tone"] == t},
            depends_on=ordered(r["deps"]), blocks=ordered(r["blocks"]), deliverable=d.get("deliverable"),
            synonyms=tuple(d.get("synonyms") or ()), options=tuple(d.get("options") or ()), multi=bool(d.get("multi")),
        )
        vectors[d["key"]] = list(d.get("embedding") or [])
    types: dict[str, ProjectType] = {}
    packs: dict[str, list[str]] = {}
    for r in q("""
        MATCH (t:ProjectType)-[req:REQUIRES]->(d:Decision)
        WITH t, d ORDER BY req.order
        RETURN t {.*} AS t, collect(d.key) AS keys
    """):
        t = r["t"]
        types[t["key"]] = ProjectType(key=t["key"], label=t["label"], keywords=tuple(t["keywords"]), pack=t["pack"])
        packs.setdefault(t["pack"], list(r["keys"]))
    if "general" not in types:
        raise RuntimeError("Neo4j graph is not seeded (no 'general' project type); run graph/seed.py")
    return GraphData(types=types, decisions=decisions, packs=packs, vectors=vectors)


class Neo4jGraph:
    source: Literal["neo4j", "bundled"] = "neo4j"

    def __init__(self, driver, database: str | None = None):
        self.driver, self.database = driver, database
        self.data = load(driver, database)

    def project_type(self, key: str) -> ProjectType:
        return self.data.types.get(key) or self.data.types["general"]

    def all_types(self) -> list[ProjectType]:
        return list(self.data.types.values())

    def pack(self, type_key: str) -> list[Decision]:
        return [self.data.decisions[k] for k in self.data.packs[self.project_type(type_key).pack]]

    def decision(self, key: str) -> Decision | None:
        return self.data.decisions.get(key)

    def dependents(self, key: str, type_key: str) -> int:
        return sum(1 for d in self.pack(type_key) if key in d.depends_on)

    def match_decisions(self, phrase: str, type_key: str, k: int = 3) -> list[tuple[str, float]]:
        """GraphRAG lookup: the vector index finds the nearest decisions, filtered to this project's pack."""
        q = embed(phrase)
        try:
            recs, _, _ = self.driver.execute_query(
                f"""
                CALL db.index.vector.queryNodes('{INDEX}', $n, $vec) YIELD node, score
                MATCH (:ProjectType {{key: $type}})-[:REQUIRES]->(node)
                RETURN node.key AS key, score ORDER BY score DESC LIMIT $k
                """,
                {"n": len(self.data.decisions), "vec": q, "type": self.project_type(type_key).key, "k": k},
                database_=self.database,
            )
        except Exception as exc:  # Neo4j went away after the structure was cached
            log.warning("Neo4j vector query failed, matching in memory: %s", exc)
            scored = (
                (d.key, cosine(q, self.data.vectors.get(d.key) or embed(" ".join([d.label, *d.synonyms]))))
                for d in self.pack(type_key)
            )
            return sorted(scored, key=lambda t: -t[1])[:k]
        # Neo4j reports cosine similarity as (1 + cos) / 2; return plain cosine like the bundled graph
        return [(r["key"], 2.0 * float(r["score"]) - 1.0) for r in recs]


@lru_cache(maxsize=1)
def get_neo4j_graph() -> Neo4jGraph:
    return Neo4jGraph(_driver(), os.getenv("NEO4J_DATABASE") or None)
