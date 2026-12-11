"""promptfoo prompt function: builds the exact messages the API sends to the AI.

Importing the real SYSTEM prompt and user-prompt builder means this suite tests
the prompt that ships, not a copy of it.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from briefready.ai_extract import SYSTEM, _user_prompt  # noqa: E402
from briefready.graph import classify, get_graph  # noqa: E402
from briefready.pii import mask  # noqa: E402


def extraction_prompt(context: dict) -> str:
    request = context["vars"]["request"]
    graph = get_graph()
    masked = mask(request).text
    return json.dumps([
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": _user_prompt(masked, graph, classify(request, graph), None)},
    ])
