"""queries/changed-since.cypher (one statement, generated from routes.cypher) gives the per-game route query's answer.

Skipped without the real store. About 20 s.
"""
import json
import os
import sys
from pathlib import Path

import pytest
import relate

ROOT = Path(__file__).resolve().parents[1]
STORE = Path(os.environ.get("PLAYABLE_STORE", ROOT / "data" / "playable.rl"))
pytestmark = pytest.mark.skipif(not STORE.exists(), reason=f"no store at {STORE}")
sys.path.insert(0, str(ROOT / "tools"))
import changed_since as cs  # noqa: E402

from playable.eval import owner  # noqa: E402

UNCHECKED = "buy (listing not checked)"


@pytest.fixture(scope="module")
def conn():
    c = relate.connect(str(STORE), read_only=True)
    yield c
    c.close()


def test_one_statement_equals_the_route_query_game_by_game(conn):
    p = cs.params()
    works = sorted(cs.survey_works(conn))[:300]
    q = (ROOT / "queries" / "routes.cypher").read_text(encoding="utf-8")

    def playable(w, asof):
        return any(not x["how"].startswith("your copy") and x["how"] != UNCHECKED
                   for x in conn.execute(q, {"work": w, "owned": owner(asof), "asof": asof}).fetchall())

    by_game = {}
    for w in works:
        a, b = playable(w, p["then"]), playable(w, p["now"])
        if a != b:
            by_game[w] = "lost" if a else "came back"
    assert by_game, "the sample should contain changes"
    assert {r["work"]: r["change"] for r in cs.run(conn, works)} == by_game


def test_came_back_equals_the_evaluation(conn):
    sw = cs.survey_works(conn)
    back = {(r["work"], s) for r in cs.run(conn, sorted(sw)) if r["change"] == "came back"
            for s, lab in sw[r["work"]] if lab == "N"}
    res = json.loads((ROOT / "eval" / "results.json").read_text(encoding="utf-8"))
    assert back == {(x["work"], x["sheet"]) for x in res["came_back_since_survey"]}
