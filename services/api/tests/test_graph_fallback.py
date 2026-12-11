"""If Neo4j drops after the graph was loaded, phrase matching still answers from memory."""

from briefready.graph import BundledGraph, load_graph_data
from briefready.neo4j_graph import Neo4jGraph


class _DeadDriver:
    def execute_query(self, *args, **kwargs):
        raise ConnectionError("neo4j is down")


def test_vector_match_falls_back_when_neo4j_drops():
    g = Neo4jGraph.__new__(Neo4jGraph)
    g.driver, g.database, g.data = _DeadDriver(), None, load_graph_data()
    phrase = "menu changes every week, we edit it ourselves"
    got = g.match_decisions(phrase, "website", k=3)
    assert got == BundledGraph().match_decisions(phrase, "website", k=3)
    assert got[0][0] == "cms"
