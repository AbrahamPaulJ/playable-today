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
        # Only this run's record: once public, the nightly workflow adds real FeedRun nodes to the committed store.
        assert c.execute("MATCH (f:FeedRun) WHERE f.at = date($d) RETURN f.joined AS j, f.left AS l",
                         {"d": DAY.isoformat()}).fetchall() == [{"j": 1, "l": 1}]
    finally:
        c.close()


def test_a_broken_feed_is_refused_and_nothing_changes(tmp_path):
    store, xbox = copy(tmp_path)
    write(xbox, [r for r in offers(xbox) if r["service"] != "gamepass-ultimate" or r["until"]])  # Ultimate "emptied"
    before = store.read_bytes()
    out = apply(store, DAY, xbox=xbox)
    assert "refused" in out
    assert store.read_bytes() == before


def append(path, row):
    with path.open(encoding="utf-8", newline="") as f:
        fields = next(csv.reader(f))
    with path.open("a", encoding="utf-8", newline="") as f:
        csv.DictWriter(f, fieldnames=fields).writerow(row)


def test_a_release_the_store_has_never_seen_passes_the_graph_type(tmp_path):
    """A join for a new release writes Work, Release, RELEASE_OF and RUNS_ON too: all of it under the graph type."""
    store, xbox = copy(tmp_path)
    rel, work = "Qnew@xboxseries", "Qnew"
    append(xbox / "releases.csv", {"release": rel, "title": "New Game", "kind": "original", "year": "2026", "source": "test"})
    append(xbox / "release_of.csv", {"release": rel, "work": work, "via": "direct", "source": "test"})
    append(xbox / "runs_on.csv", {"release": rel, "platform": "xboxseries", "mode": "native", "from": "", "until": "",
                                  "source": "test"})
    append(xbox / "works.csv", {"work": work, "title": "New Game", "year": "2026", "orig_platforms": "xboxseries",
                                "mobygames_id": "", "source": "test"})
    rows = offers(xbox) + [{"service": "gamepass-ultimate", "release": rel, "from": DAY.isoformat(), "until": "",
                            "source": "test"}]
    write(xbox, rows)
    out = apply(store, DAY, xbox=xbox)
    assert out["joined"] == 1 and out["new_releases"] == 1
    c = relate.connect(str(store), read_only=True)
    try:
        r = routes(c, work, ["xboxseries", "gamepass-ultimate"], DAY)
        assert "subscription" in [x["how"] for x in r]
        w = c.execute("MATCH (w:Work {key: $k}) RETURN w.title AS t", {"k": work}).fetchall()
        assert w == [{"t": "New Game"}]
    finally:
        c.close()


def test_a_failure_mid_update_rolls_everything_back(tmp_path, monkeypatch):
    """The joins and leaves are one transaction: if the last statement fails, the earlier ones are not kept."""
    import playable.live as live
    store, xbox = copy(tmp_path)
    rows = offers(xbox)
    rows.append({"service": "gamepass-ultimate", "release": "Q111186763", "from": DAY.isoformat(), "until": "",
                 "source": "test"})
    write(xbox, rows)
    real = relate.connect

    class FailsAtFeedRun:
        def __init__(self, *a, **k):
            self.c = real(*a, **k)

        def __getattr__(self, name):
            return getattr(self.c, name)

        def __setattr__(self, name, value):
            if name == "c":
                object.__setattr__(self, name, value)
            else:
                setattr(self.c, name, value)

        def execute(self, q, *a):
            if "FeedRun" in q:
                raise RuntimeError("simulated failure on the last statement")
            return self.c.execute(q, *a)

    monkeypatch.setattr(live.relate, "connect", FailsAtFeedRun)
    with pytest.raises(RuntimeError, match="simulated"):
        apply(store, DAY, xbox=xbox)
    monkeypatch.setattr(live.relate, "connect", real)
    c = relate.connect(str(store), read_only=True)
    try:
        n = c.execute("MATCH (:Service {id: 'gamepass-ultimate'})-[o:OFFERS]->(:Release {key: 'Q111186763'}) "
                      "RETURN count(o) AS n").fetchall()
        assert n == [{"n": 0}], "the join written before the failure was rolled back"
    finally:
        c.close()
