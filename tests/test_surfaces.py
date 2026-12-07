"""The CLI's error paths and the MCP server over real stdio, on the real store (skipped when it is absent)."""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
STORE = Path(os.environ.get("PLAYABLE_STORE", ROOT / "data" / "playable.rl"))
pytestmark = pytest.mark.skipif(not STORE.exists(), reason=f"no store at {STORE}")
ENV = {**os.environ, "PYTHONIOENCODING": "utf-8"}


def cli(*args):
    return subprocess.run([sys.executable, "-m", "playable.cli", *args, "--store", str(STORE)], capture_output=True,
                          text=True, encoding="utf-8", env=ENV, timeout=300)


def test_bad_date_is_a_message_not_a_traceback():
    r = cli("Halo", "--own", "pc", "--asof", "2020-13-45")
    assert r.returncode == 2 and "--asof must be a date" in r.stderr and "Traceback" not in r.stderr


def test_unknown_id_is_named():
    r = cli("Halo", "--own", "gameboy-pocket")
    assert r.returncode == 2 and "gameboy-pocket" in r.stderr


def test_no_match_offers_suggestions_instead_of_an_answer():
    r = cli("Panzer Dragoon Saga II", "--own", "pc")  # no such game (Panzer Dragoon Saga itself is in the graph)
    assert r.returncode == 1 and "Did you mean" in r.stderr and "you own" not in r.stdout


def test_before_release_says_so():
    r = cli("Halo", "--own", "pc", "--asof", "1990-01-01")
    assert r.returncode == 0 and "Not released yet" in r.stdout


def test_json_output_is_json():
    r = cli("Super Mario Sunshine", "--own", "switch2,nso-expansion", "--json")
    d = json.loads(r.stdout)
    assert d["game"]["key"] == "Q639955" and d["routes"] and "related" in d


def test_mcp_over_stdio():
    msgs = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize",
         "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "pytest", "version": "0"}}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
         "params": {"name": "ways_to_play", "arguments": {"game": "Turtles in Time", "own": ["ps5"]}}},
        {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "find_game", "arguments": {}}},
        {"jsonrpc": "2.0", "id": 5, "method": "tools/call", "params": {"name": "nope", "arguments": {}}},
    ]
    p = subprocess.run([sys.executable, "-m", "playable.mcp", "--store", str(STORE)], capture_output=True, text=True,
                       encoding="utf-8", env=ENV, timeout=300, input="\n".join(json.dumps(m) for m in msgs) + "\n")
    out = {d["id"]: d for d in map(json.loads, p.stdout.splitlines())}
    assert out[1]["result"]["serverInfo"]["name"] == "playable-today"
    assert {t["name"] for t in out[2]["result"]["tools"]} == {"find_game", "ways_to_play", "what_to_buy", "what_opens_my_list", "what_if_delisted", "list_ids"}
    turtles = json.loads(out[3]["result"]["content"][0]["text"])
    assert turtles["routes"] and all(r["in_compilation"] for r in turtles["routes"])
    assert out[4]["result"]["isError"] and "title" in out[4]["result"]["content"][0]["text"]
    assert out[5]["error"]["code"] == -32602
