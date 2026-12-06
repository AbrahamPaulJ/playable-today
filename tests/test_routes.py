"""The route query on a tiny hand-made graph (tests/fixtures/sources): the flips the project is about."""
import datetime as dt
from pathlib import Path

import pytest
import relate

from playable.build import build

ROOT = Path(__file__).resolve().parents[1]
QUERY = (ROOT / "queries" / "routes.cypher").read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def conn(tmp_path_factory):
    store = tmp_path_factory.mktemp("store") / "fixture.rl"
    build(store, ROOT / "tests" / "fixtures" / "sources")
    c = relate.connect(str(store), read_only=True)
    yield c
    c.close()


def routes(conn, work, owned, asof):
    rows = conn.execute(QUERY, {"work": work, "owned": owned, "asof": dt.date.fromisoformat(asof)}).fetchall()
    return [(r["how"], r["release"], r["device"]) for r in rows]


SUNSHINE, TURTLES = "Q639955", "Q2297364"


def test_sunshine_in_3d_all_stars_while_it_was_sold(conn):
    assert routes(conn, SUNSHINE, ["switch", "nso-expansion"], "2020-12-01") == [
        ("buy", "Super Mario 3D All-Stars", "Nintendo Switch")]


def test_sunshine_gone_after_3d_all_stars_was_delisted(conn):
    assert routes(conn, SUNSHINE, ["switch", "nso-expansion"], "2022-01-01") == []


def test_sunshine_back_in_gamecube_library_but_only_on_switch_2(conn):
    assert routes(conn, SUNSHINE, ["switch2", "nso-expansion"], "2026-12-07") == [
        ("subscription", "Super Mario Sunshine (Nintendo Classics)", "Nintendo Switch 2")]
    assert routes(conn, SUNSHINE, ["switch", "nso-expansion"], "2026-12-07") == []


def test_turtles_only_through_a_compilation(conn):
    rows = conn.execute(QUERY, {"work": TURTLES, "owned": ["ps5"], "asof": dt.date(2026, 12, 7)}).fetchall()
    assert [(r["how"], r["release"], r["in_compilation"]) for r in rows] == [
        ("buy", "Teenage Mutant Ninja Turtles: The Cowabunga Collection", True)]
    assert all(s for s in rows[0]["sources"]), "every hop cites a source"


def test_a_console_plays_nothing_before_it_launched(conn):
    # Switch 2 launched 2025-06-05: in Dec 2020 it cannot be the device, even though it plays Switch games.
    assert routes(conn, SUNSHINE, ["switch2"], "2020-12-01") == []
    assert routes(conn, SUNSHINE, ["switch2"], "2020-12-01") != routes(conn, SUNSHINE, ["switch"], "2020-12-01")
