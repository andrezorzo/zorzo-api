"""AC6: the committed stream contract is the one the event models generate, and covers every F01 event."""

import json

import jsonschema
import pytest
from rag_core.events import sse_schema

from tests.contract.sse import SCHEMA_PATH, schema

# Written out from LLD "Stream events" and the spec's API contract, not derived from the models.
F01_EVENTS = {
    "stage",
    "guard",
    "retrieval",
    "model",
    "token",
    "claim",
    "usage",
    "blocked",
    "degraded",
    "error",
    "done",
}
F04_EVENTS = {"tool"}  # F04-T01: the tool step's calls


def test_committed_schema_matches_the_event_models() -> None:
    committed = json.loads(SCHEMA_PATH.read_text())
    assert committed == sse_schema(), "regenerate with: uv run python -m rag_core.events"


def test_schema_covers_every_event() -> None:
    committed = json.loads(SCHEMA_PATH.read_text())
    defs = committed["$defs"]
    names = {
        defs[ref["$ref"].rsplit("/", 1)[1]]["properties"]["event"]["const"] for ref in committed["oneOf"]
    }
    assert names == F01_EVENTS | F04_EVENTS


# -- F04-T02: a claim's tool sources ----------------------------------------------------------------------

OLD_CLAIM = {
    "i": 0,
    "text": "He built it.",
    "sources": [3],
    "verdict": "supported",
}  # recorded before F04-T02
TOOL_SOURCE = {"id": "tool:list_projects:", "tool": "list_projects", "argument": None, "url": None}


def test_a_claims_tool_sources_are_optional_and_closed() -> None:
    defs = json.loads(SCHEMA_PATH.read_text())["$defs"]
    assert "tool_sources" in defs["Claim"]["properties"] and "tool_sources" not in defs["Claim"]["required"]
    assert defs["ToolSource"]["required"] == ["id", "tool", "argument", "url"]
    assert defs["ToolSource"]["additionalProperties"] is False
    jsonschema.validate({"event": "claim", "data": OLD_CLAIM}, schema())
    claim = {**OLD_CLAIM, "sources": [], "tool_sources": [TOOL_SOURCE]}
    jsonschema.validate({"event": "claim", "data": claim}, schema())
    extra = {**OLD_CLAIM, "tool_sources": [{**TOOL_SOURCE, "title": "Projects"}]}
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate({"event": "claim", "data": extra}, schema())


# -- F02-T12 AC1: the hit's similarity and excerpt ----------------------------------------------------------

OLD_HIT = {"id": 3, "title": "FAQ", "score": 0.5}  # a hit recorded before F02-T12


def _retrieval(hit: dict[str, object]) -> dict[str, object]:
    return {"event": "retrieval", "data": {"hits": [hit], "corpus_version": 1}}


def test_the_hits_similarity_and_excerpt_are_optional() -> None:
    hit = json.loads(SCHEMA_PATH.read_text())["$defs"]["Hit"]
    assert {"similarity", "excerpt"} <= set(hit["properties"])
    assert {"similarity", "excerpt"}.isdisjoint(hit["required"])
    assert hit["additionalProperties"] is False
    full = {**OLD_HIT, "similarity": 0.61, "excerpt": "On AWS he has used Lambda..."}
    jsonschema.validate(_retrieval(full), schema())
    jsonschema.validate(_retrieval({**full, "similarity": None}), schema())  # found by full text only


def test_a_hit_recorded_before_them_still_validates() -> None:
    jsonschema.validate(_retrieval(OLD_HIT), schema())
