"""What one delisting would erase (playable/whatif.py): right answers, and nothing written anywhere."""
import datetime as dt
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import relate

from playable.build import build
from playable.cli import routes
from playable.mcp import Server
from playable.whatif import delist

ROOT = Path(__file__).resolve().parents[1]
STORE = Path(os.environ.get("PLAYABLE_STORE", ROOT / "data" / "playable.rl"))
real = pytest.mark.skipif(not STORE.exists(), reason=f"no store at {STORE}")
SUNSHINE = "Q639955"


def fingerprint(p: Path):
    return hashlib.sha256(p.read_bytes()).hexdigest(), p.stat().st_mtime_ns, p.stat().st_size


@pytest.fixture(scope="module")
def fixture_store(tmp_path_factory):
    out = tmp_path_factory.mktemp("whatif") / "fixture.rl"
    build(out, ROOT / "tests" / "fixtures" / "sources")
    return out


def test_fixture_delisting_3d_all_stars_erases_sunshine(fixture_store):
    before = fingerprint(fixture_store)
    res = delist(fixture_store, "eshop-switch", "Super Mario 3D All-Stars", dt.date(2020, 12, 1))
    assert res["edges_closed"] == 1 and res["rolled_back"]
    assert SUNSHINE in [g["key"] for g in res["loses_every_route"]]
    assert fingerprint(fixture_store) == before


def test_errors_name_the_problem(fixture_store):
    with pytest.raises(ValueError, match="unknown store or service"):
        delist(fixture_store, "nope", "Super Mario 3D All-Stars", dt.date(2020, 12, 1))
    with pytest.raises(ValueError, match="does not list or offer"):  # delisted on March 31, 2021
        delist(fixture_store, "eshop-switch", "Super Mario 3D All-Stars", dt.date(2022, 1, 1))


def test_read_only_refuses_the_write_at_the_statement(fixture_store):
    """Relate 1.6.0 (relatedb/relate#1389, fixed by PR #1437): a read-only handle refuses the write itself, not only the
    commit, so a what-if cannot run on a read-only open; it runs on a writable handle and rolls back."""
    before = fingerprint(fixture_store)
    c = relate.connect(str(fixture_store), read_only=True)
    c.autocommit = False
    try:
        with pytest.raises(Exception, match="WriteOnReadOnlyAccessDatabase"):
            c.execute("MATCH (:Store {id: 'eshop-switch'})-[s:SELLS]->(:Release {key: 'Q_3DAS'}) "
                      "SET s.until = date('2020-12-01')").fetchall()
    finally:
        c.rollback()
        c.close()
    assert fingerprint(fixture_store) == before


def test_writable_open_rollback_and_close_leave_the_file_unchanged(fixture_store):
    """Relate 1.6.0 (relatedb/relate#1390, fixed by PR #1411): closing with nothing committed skips the checkpoint, so
    a writable what-if on the committed store leaves its bytes and mtime as they were."""
    before = fingerprint(fixture_store)
    c = relate.connect(str(fixture_store))
    c.autocommit = False
    try:
        assert c.execute("MATCH (:Store {id: 'eshop-switch'})-[s:SELLS]->(:Release {key: 'Q_3DAS'}) "
                         "SET s.until = date('2020-12-01') RETURN count(s) AS n").fetchall() == [{"n": 1}]
    finally:
        c.rollback()
        c.close()
    assert fingerprint(fixture_store) == before
    assert sorted(x.name for x in fixture_store.parent.iterdir()) == [fixture_store.name], "no sidecar files left"


def test_both_paths_give_the_same_answer(fixture_store):
    before = fingerprint(fixture_store)
    a = delist(fixture_store, "eshop-switch", "Super Mario 3D All-Stars", dt.date(2020, 12, 1))
    b = delist(fixture_store, "eshop-switch", "Super Mario 3D All-Stars", dt.date(2020, 12, 1), copy=True)
    assert (a["ran_on"], b["ran_on"]) == ("store itself", "temporary writable copy")
    assert a["store_unchanged"] and b["store_unchanged"]
    strip = lambda r: {k: v for k, v in r.items() if k != "ran_on"}
    assert strip(a) == strip(b)
    assert fingerprint(fixture_store) == before


def test_the_transaction_sees_its_write_and_the_rollback_undoes_it(fixture_store, tmp_path):
    copy = tmp_path / "copy.rl"
    shutil.copy(fixture_store, copy)
    c = relate.connect(str(copy))
    c.autocommit = False
    try:
        d = dt.date(2020, 12, 1)
        assert routes(c, SUNSHINE, ["switch"], d)
        c.execute("MATCH (:Store {id: 'eshop-switch'})-[s:SELLS]->(:Release {key: 'Q_3DAS'}) SET s.until = $d",
                  {"d": d}).fetchall()
        assert routes(c, SUNSHINE, ["switch"], d) == [], "inside the transaction the listing is gone"
        c.rollback()
        assert routes(c, SUNSHINE, ["switch"], d), "after the rollback it is back"
    finally:
        c.close()


def test_mcp_tool(fixture_store):
    srv = Server(fixture_store)
    r = srv.handle({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {
        "name": "what_if_delisted",
        "arguments": {"where": "eshop-switch", "release": "Super Mario 3D All-Stars", "asof": "2020-12-01"}}})
    res = json.loads(r["result"]["content"][0]["text"])
    assert SUNSHINE in [g["key"] for g in res["loses_every_route"]]
    bad = srv.handle({"jsonrpc": "2.0", "id": 2, "method": "tools/call",
                      "params": {"name": "what_if_delisted", "arguments": {"where": "steam"}}})
    assert bad["result"]["isError"]


@real
def test_real_store_3d_all_stars_in_december_2020():
    """History: Super Mario 3D All-Stars was the only way to play three Mario games until it left the eShop."""
    before = fingerprint(STORE)
    res = delist(STORE, "eshop-switch", "Super Mario 3D All-Stars", dt.date(2020, 12, 1))
    lost = {g["title"] for g in res["loses_every_route"]}
    assert {"Super Mario 64", "Super Mario Sunshine", "Super Mario Galaxy"} <= lost
    assert fingerprint(STORE) == before, "the committed store's bytes and mtime are unchanged"


@real
def test_real_store_game_pass_dropping_mcc_keeps_halo_playable():
    before = fingerprint(STORE)
    res = delist(STORE, "gamepass-ultimate", "Halo: The Master Chief Collection", dt.date(2026, 12, 7))
    assert res["edges_closed"] >= 2  # the PC and the Xbox release
    assert not res["loses_every_route"]
    halo = next(g for g in res["keeps_other_routes"] if g["key"] == "Q276217")
    assert any(r["how"] == "buy" for r in halo["routes_after"])
    assert fingerprint(STORE) == before


@real
def test_cli_what_if():
    before = fingerprint(STORE)
    r = subprocess.run([sys.executable, "-m", "playable.cli", "what-if", "--delist", "eshop-switch",
                        "Super Mario 3D All-Stars", "--asof", "2020-12-01", "--store", str(STORE)],
                       capture_output=True, text=True, encoding="utf-8", timeout=300,
                       env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    assert r.returncode == 0, r.stderr
    assert "Games that would lose every legal route (4)" in r.stdout and "Super Mario Sunshine" in r.stdout
    assert fingerprint(STORE) == before
