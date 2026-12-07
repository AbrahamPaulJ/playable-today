"""The MCP server's tools on the fixture graph (no subprocess: Server.handle is the whole protocol)."""
import json

import pytest

from playable.build import build
from playable.mcp import Server

from test_routes import ROOT, SUNSHINE


@pytest.fixture(scope="module")
def srv(tmp_path_factory):
    store = tmp_path_factory.mktemp("mcp") / "fixture.rl"
    build(store, ROOT / "tests" / "fixtures" / "sources")
    return Server(store)


def call(srv, name, **args):
    r = srv.handle({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": name, "arguments": args}})
    return r["result"]


def test_lists_read_only_tools(srv):
    tools = srv.handle({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})["result"]["tools"]
    assert {t["name"] for t in tools} == {"find_game", "ways_to_play", "what_to_buy", "what_opens_my_list", "what_if_delisted", "list_ids"}
    assert all(t["annotations"]["readOnlyHint"] for t in tools)


def test_ways_to_play_by_title_and_date(srv):
    res = json.loads(call(srv, "ways_to_play", game="Super Mario Sunshine", own=["switch", "nso-expansion"],
                          asof="2020-12-01")["content"][0]["text"])
    assert res["game"]["key"] == SUNSHINE
    assert [(r["how"], r["release"]) for r in res["routes"]] == [("buy", "Super Mario 3D All-Stars")]


def test_what_to_buy_suggests_switch_2(srv):
    res = json.loads(call(srv, "what_to_buy", game=SUNSHINE, own=["switch", "nso-expansion"],
                          asof="2026-12-07")["content"][0]["text"])
    assert ["switch2"] in [p["buy"] for p in res["purchases"]]


def test_bad_ids_are_tool_errors_not_crashes(srv):
    r = call(srv, "ways_to_play", game=SUNSHINE, own=["gameboy"])
    assert r["isError"] and "list_ids" in r["content"][0]["text"]
