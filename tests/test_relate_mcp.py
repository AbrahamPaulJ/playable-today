"""Relate's own MCP server (`relate serve --mcp stdio --read-only`) on our store, driven over real stdio.

Skipped when the relate CLI or the store is missing. tools/relate_mcp_session.py is the session; its transcript is
docs/relate-mcp-transcript.md.
"""
import json
import os
import re
import sys
from pathlib import Path

import pytest
import relate

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from relate_mcp_session import DOC, relate_bin, run, transcript  # noqa: E402

STORE = Path(os.environ.get("PLAYABLE_STORE", ROOT / "data" / "playable.rl"))
pytestmark = [pytest.mark.skipif(not relate_bin(), reason="no relate CLI"),
              pytest.mark.skipif(not STORE.exists(), reason=f"no store at {STORE}")]


@pytest.fixture(scope="module")
def session():
    return run(STORE)


def rows(resp):
    return json.loads(resp["result"]["content"][0]["text"])["rows"]


def test_relate_mcp_serves_read_only_tools(session):
    (_, _, init), (_, _, tools) = session[0], session[1]
    assert init["result"]["serverInfo"]["name"] == "relate-mcp"
    names = {t["name"]: t for t in tools["result"]["tools"]}
    assert {"read_cypher", "get_schema"} <= set(names)
    assert all(t["annotations"]["readOnlyHint"] for t in names.values())


def test_get_schema_sees_our_labels(session):
    schema = json.loads(session[2][2]["result"]["content"][0]["text"])
    assert {"Work", "Release", "Platform", "Service", "Store"} <= set(schema)
    assert "DERIVED_FROM" in schema["Work"]["relationships"]


def test_saved_queries_answer_exactly_as_relate_db_does(session):
    """Relate's MCP read tool and the Python library give the same rows for our saved queries."""
    c = relate.connect(str(STORE), read_only=True)
    try:
        for title, req, resp in session:
            m = re.match(r"Saved query `queries/saved/(.+)`", title)
            if not m:
                continue
            args = req["params"]["arguments"]
            want = json.loads(json.dumps(c.execute(args["statement"], args["parameters"]).fetchall(), default=str))
            assert rows(resp) == want, m.group(1)
    finally:
        c.close()


def test_a_known_answer(session):
    tiers = {r["tier"]: r["games"] for title, _, resp in session if "tiers-by-catalogue" in title for r in rows(resp)}
    assert tiers["Xbox Game Pass Ultimate"] > tiers["Xbox Game Pass Premium"] > tiers["Xbox Game Pass Essential"] > 0
    spec = next(rows(resp)[0]["specification"] for title, _, resp in session if "graph-type" in title)
    assert "IS KEY" in spec and "(:`Release` =>)-[:`RELEASE_OF` =>" in spec


@pytest.mark.skipif(STORE != ROOT / "data" / "playable.rl", reason="the transcript is of the committed store")
def test_the_transcript_matches_a_fresh_run(session):
    """Every step but get_schema, whose node counts the nightly live update changes (its labels are checked above);
    the saved queries in the session are all as of a fixed date, which later joins and leaves do not change."""
    def steps(text):
        return [part for part in text.split("\n## ") if '"name": "get_schema"' not in part]
    assert steps(DOC.read_text(encoding="utf-8")) == steps(transcript(session)), \
        "rerun: python tools/relate_mcp_session.py --write"
