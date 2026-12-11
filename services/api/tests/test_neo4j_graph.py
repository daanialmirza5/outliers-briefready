"""Neo4j decision graph: same answers as the bundled YAML.

Runs only when NEO4J_TEST_URI and NEO4J_TEST_PASSWORD point at a disposable
database (the test re-seeds it). Skipped in CI and on machines without Neo4j.
"""

import os

import pytest

from briefready.graph import BundledGraph, load_graph_data
from briefready.pipeline import analyze

URI, PASSWORD = os.getenv("NEO4J_TEST_URI"), os.getenv("NEO4J_TEST_PASSWORD")
pytestmark = pytest.mark.skipif(not (URI and PASSWORD), reason="set NEO4J_TEST_URI and NEO4J_TEST_PASSWORD to run")


@pytest.fixture(scope="module")
def neo():
    from neo4j import GraphDatabase

    from briefready.neo4j_graph import Neo4jGraph, seed

    driver = GraphDatabase.driver(URI, auth=(os.getenv("NEO4J_TEST_USERNAME", "neo4j"), PASSWORD))
    counts = seed(driver, load_graph_data())
    assert counts["types"] == 6 and counts["decisions"] > 10 and counts["requires"] > counts["decisions"]
    yield Neo4jGraph(driver)
    driver.close()


def test_packs_round_trip_exactly(neo):
    bundled = BundledGraph()
    for t in bundled.all_types():
        assert [d.key for d in neo.pack(t.key)] == [d.key for d in bundled.pack(t.key)]
        assert neo.project_type(t.key) == t
    for d in bundled.data.decisions.values():
        assert neo.decision(d.key) == bundled.decision(d.key)


def test_vector_index_finds_the_decision_for_a_phrase(neo):
    keys = [k for k, _ in neo.match_decisions("menu changes every week, we edit it ourselves", "website", k=3)]
    assert "cms" in keys
    bundled = [k for k, _ in BundledGraph().match_decisions("menu changes every week, we edit it ourselves", "website", k=3)]
    assert keys[0] == bundled[0]


def test_a_brief_from_neo4j_matches_the_bundled_one(neo):
    text = "Need a modern website for my cafe quickly, budget is flexible"
    a, b = analyze(text, graph=neo), analyze(text, graph=BundledGraph())
    assert a.meta.graph_source == "neo4j"
    assert a.brief.markdown == b.brief.markdown
    assert [q.field for q in a.questions] == [q.field for q in b.questions]
