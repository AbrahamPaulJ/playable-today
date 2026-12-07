"""Tests on the real store (data/playable.rl, or $PLAYABLE_STORE): title search and the demo flips.

Skipped when the store is absent. CI rebuilds the store from the committed CSVs and runs these against it.
"""
import datetime as dt
import json
import os
from pathlib import Path

import pytest
import relate

from playable.cli import find, routes, unlocks

ROOT = Path(__file__).resolve().parents[1]
STORE = Path(os.environ.get("PLAYABLE_STORE", ROOT / "data" / "playable.rl"))
pytestmark = pytest.mark.skipif(not STORE.exists(), reason=f"no store at {STORE}")


@pytest.fixture(scope="module")
def conn():
    c = relate.connect(str(STORE), read_only=True)
    yield c
    c.close()


@pytest.mark.parametrize("typed, want", [
    ("Super Mario Sunshine", "Super Mario Sunshine"),
    ("super mario sunshine", "Super Mario Sunshine"),
    ("Metal Gear Solid 3", "Metal Gear Solid 3: Snake Eater"),     # the original, not Subsistence
    ("Snake Eater", "Metal Gear Solid 3: Snake Eater"),
    ("halo", "Halo: Combat Evolved"),                              # the original, not Halo 2
    ("Pokemon Red", "Pokémon Red"),                                # accents folded
    ("turtles in time", "Teenage Mutant Ninja Turtles: Turtles in Time"),
    ("zelda ocarina", "The Legend of Zelda: Ocarina of Time"),
])
def test_search_finds_the_game_meant(conn, typed, want):
    hits = find(conn, typed)
    assert hits and hits[0]["how"] in ("exact", "words") and hits[0]["title"] == want


# A sequel that does not exist (every notable game is in the graph since the coverage source), and a misspelling.
@pytest.mark.parametrize("typed", ["Panzer Dragoon Saga II", "symphony of the nite"])
def test_search_never_answers_for_a_guess(conn, typed):
    hits = find(conn, typed)
    assert not hits or hits[0]["how"] == "fuzzy"


CASES = json.loads((ROOT / "web" / "test" / "cases.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("case", CASES, ids=[c["name"] for c in CASES])
def test_demo_flips(conn, case):
    q = (ROOT / "queries" / "routes.cypher").read_text(encoding="utf-8")
    rows = conn.execute(q, {"work": case["work"], "owned": case["owned"], "asof": case["asof"]}).fetchall()
    assert sorted(f"{r['how']} | {r['release']} | {r['device']}" for r in rows) == sorted(case["expect"])


def test_f_zero_gx_on_switch_1_suggests_a_switch_2(conn):
    sugg = dict(unlocks(conn, "Q1940315", ["switch", "nso-expansion"], dt.date(2026, 12, 7)))
    assert "switch2" in sugg


def test_purchase_advice_keeps_pairs_beside_singles(conn):
    """Tuff E Nuff on a PC: Antstream alone opens a route, and so does a Switch with Nintendo Switch Online (the
    NSO SNES library). Both are shown, singles first; a pair whose half alone opens a route (PS5 + Antstream) is not."""
    sugg = unlocks(conn, "Q5968677", ["pc"], dt.date(2026, 12, 7))
    keys = [k for k, _ in sugg]
    assert keys[0] == "antstream"
    assert "switch+nso" in keys and "switch2+nso" in keys
    assert not any("antstream" in k for k in keys if "+" in k)
    assert keys.index("switch+nso") < keys.index("switch+nso-expansion"), "the lower tier first"
    assert all("+" not in a or "+" in b for a, b in zip(keys, keys[1:])), "singles before pairs"


def test_every_route_cites_its_hops(conn):
    for case in CASES:
        for r in routes(conn, case["work"], case["owned"], dt.date.fromisoformat(case["asof"])):
            assert r["sources"] and all(r["sources"]), (case["name"], r["how"], r["release"])


def test_purchases_query_is_generated_from_routes():
    import subprocess
    import sys
    r = subprocess.run([sys.executable, "-I", str(ROOT / "tools" / "gen_queries.py"), "--check"], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout


def test_my_list_one_statement(conn):
    from playable.cli import my_list
    games = ["Q639955", "Q1940315", "Q2297364", "Q276217"]  # Sunshine, F-Zero GX, Turtles in Time, Halo CE
    res = my_list(conn, games, ["switch", "nso-expansion"], dt.date(2026, 12, 7))
    assert "Q2297364" in res["already"]  # the Cowabunga Collection is on Switch
    top = res["ranked"][0]
    assert top["buy"] == "switch2" and set(top["opens"]) == {"Q639955", "Q1940315"}


@pytest.mark.parametrize("path", sorted((ROOT / "queries" / "saved").glob("*.cypher")), ids=lambda p: p.stem)
def test_saved_query_runs(conn, path):
    import re
    text = path.read_text(encoding="utf-8")
    params = json.loads(re.search(r"// params: (\{.*\})", text).group(1))
    assert re.search(r"// title: .+", text)
    conn.execute(text, params).fetchall()


def test_graph_query_holds_every_route(conn):
    """queries/graph.cypher (the page's graph view) returns every node each demo route passes through."""
    g = (ROOT / "queries" / "graph.cypher").read_text(encoding="utf-8")
    q = (ROOT / "queries" / "routes.cypher").read_text(encoding="utf-8")
    for case in CASES:
        seen = set()
        for r in conn.execute(g, {"work": case["work"]}).fetchall():
            for end in ("a", "b"):
                if r[end] is not None:
                    p = r[end]
                    seen.add((r[f"{end}_label"], p.get("title") or p.get("name")))
                    seen.add((r[f"{end}_label"], p.get("key") or p.get("id")))
        for row in conn.execute(q, {"work": case["work"], "owned": case["owned"], "asof": case["asof"]}).fetchall():
            want = [("Work", t) for t in row["chain"]] + [("Release", row["release"]), ("Platform", row["device_id"])]
            if row["via_id"]:
                want.append(("Service" if row["how"] == "subscription" else "Store", row["via_id"]))
            missing = [w for w in want if w not in seen]
            assert not missing, (case["name"], row["how"], missing)
