import os

import pytest

# Tests run deterministically in rules-only mode with the bundled graph.
os.environ["BRIEFREADY_DISABLE_AI"] = "1"
os.environ.pop("NEO4J_URI", None)


@pytest.fixture(scope="session")
def graph():
    from briefready.graph import BundledGraph

    return BundledGraph()
