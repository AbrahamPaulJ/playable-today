"""The nightly live update: one transaction against a copy of the real store (skipped when the store is absent)."""
import csv
import datetime as dt
import os
import shutil
from pathlib import Path

import pytest
import relate

from playable.cli import routes
from playable.live import XBOX, apply

ROOT = Path(__file__).resolve().parents[1]
STORE = Path(os.environ.get("PLAYABLE_STORE", ROOT / "data" / "playable.rl"))
pytestmark = pytest.mark.skipif(not STORE.exists(), reason=f"no store at {STORE}")
DAY = dt.date(2026, 12, 8)
COWABUNGA_XBOX = None


def copy(tmp_path):
    store = tmp_path / "store.rl"
    shutil.copy(STORE, store)
    xbox = tmp_path / "xbox"
    shutil.copytree(XBOX, xbox)
    return store, xbox


def offers(xbox):
    with (xbox / "offers.csv").open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def write(xbox, rows):
    with (xbox / "offers.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def test_a_day_with_one_join_and_one_leave(tmp_path):
    store, xbox = copy(tmp_path)
    rows = offers(xbox)
    leaving = next(r for r in rows if r["service"] == "gamepass-ultimate" and not r["until"])
    rows = [r for r in rows if r is not leaving]
    # Turtles in Time's Cowabunga Collection joins Game Pass Ultimate (made up for the test).
    rows.append({"service": "gamepass-ultimate", "release": "Q111186763", "from": DAY.isoformat(), "until": "",
                 "source": "test"})
    write(xbox, rows)
    out = apply(store, DAY, xbox=xbox)
    assert (out["joined"], out["left"]) == (1, 1)
    c = relate.connect(str(store), read_only=True)
    try:
        r = routes(c, "Q2297364", ["xboxseries", "gamepass-ultimate"], DAY)
        assert any(x["how"] == "subscription" for x in r), "the new offer is a route the same day"
        assert not routes(c, "Q2297364", ["xboxseries", "gamepass-ultimate"], DAY - dt.timedelta(days=1)) or \
            all(x["how"] != "subscription" for x in routes(c, "Q2297364", ["xboxseries", "gamepass-ultimate"],
                                                             DAY - dt.timedelta(days=1)))
        left = c.execute("MATCH (:Service {id: 'gamepass-ultimate'})-[o:OFFERS]->(:Release {key: $k}) "
                         "RETURN o.until AS u", {"k": leaving["release"]}).fetchall()
        assert any(x["u"] == DAY for x in left), "the leaving offer is closed, not deleted"
        assert c.execute("MATCH (f:FeedRun) RETURN f.joined AS j, f.left AS l").fetchall() == [{"j": 1, "l": 1}]
    finally:
        c.close()


def test_a_broken_feed_is_refused_and_nothing_changes(tmp_path):
    store, xbox = copy(tmp_path)
    write(xbox, [r for r in offers(xbox) if r["service"] != "gamepass-ultimate" or r["until"]])  # Ultimate "emptied"
    before = store.read_bytes()
    out = apply(store, DAY, xbox=xbox)
    assert "refused" in out
    assert store.read_bytes() == before
