"""Seed Neo4j with the BriefReady decision graph and its vector index.

    cd services/api
    NEO4J_URI=bolt://localhost:7687 NEO4J_PASSWORD=... python ../../graph/seed.py

Works with AuraDB Free or a local Neo4j 5.x (Community is fine). It replaces the
ProjectType / Decision / Milestone / Question nodes with the contents of
``services/api/data/decision-graph.yaml``, then checks that a phrase lookup
through the vector index lands on the expected decision.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "services" / "api"))

from briefready.graph import load_graph_data  # noqa: E402
from briefready.neo4j_graph import Neo4jGraph, _driver, seed  # noqa: E402


def main() -> int:
    driver = _driver()
    counts = seed(driver, load_graph_data())
    print("seeded:", ", ".join(f"{k}={v}" for k, v in counts.items()))
    g = Neo4jGraph(driver)
    for phrase, expected in [("menu changes every week, we edit it ourselves", "cms"),
                             ("who signs off the final design", "approver")]:
        got = g.match_decisions(phrase, "website", k=3)
        mark = "ok " if expected in [k for k, _ in got] else "MISS"
        print(f"{mark} {phrase!r} -> {[(k, round(s, 2)) for k, s in got]}")
    driver.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
