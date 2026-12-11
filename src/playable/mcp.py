"""Playable Today as an MCP server (stdio), for Claude Code, Claude Desktop or any MCP host.

    python -m playable.mcp [--store data/playable.rl]

Read-only by construction: it opens the Relate store read-only and only runs the project's read queries (the what-if
writes only inside a rolled-back transaction on a temporary copy). Tools:

- find_game(title)                     -> candidate games (Wikidata QIDs) for a title, fuzzy
- ways_to_play(game, own, asof?)       -> every route on what you own, each a path through the graph with sources
- what_to_buy(game, own, asof?)        -> when nothing you own works: the purchases (singles, then pairs) that would open a route
- what_opens_my_list(games, own, asof?) -> which games you can already play, and which one purchase opens most of the rest
- what_if_delisted(where, release, asof?) -> which games one delisting would erase (a rolled-back transaction on a
                                          temporary copy; the store is never written)
- list_ids()                           -> the platform and service ids `own` accepts

No dependencies beyond the project's own (newline-delimited JSON-RPC 2.0, MCP protocol 2025-06-18). Relate's own
`relate serve --mcp stdio --read-only` also works on the store for ad-hoc Cypher (get_schema, read_cypher), and since
Relate 1.6.0 its read tool runs the route query too (its CALL subquery was refused by 1.5.0: relatedb/relate#1343,
fixed by PR #1434). These domain tools are the shorter way in for agents: one call per question, typed arguments.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

import relate

from playable.cli import STORE, find, ids, my_list, related, routes, stores, unlocks, version_note, versions

PROTOCOL = "2025-06-18"
OWN = {"type": "array", "items": {"type": "string"},
       "description": "platform and service ids you own, e.g. ['switch2', 'nso-expansion'] (see list_ids)"}
ASOF = {"type": "string", "description": "YYYY-MM-DD; default today. Past dates replay what was true then."}
GAME = {"type": "string", "description": "a Wikidata QID from find_game (e.g. Q639955) or a title"}
TOOLS = [
    {"name": "find_game", "description": "Find games by title (fuzzy). Returns Wikidata QIDs to pass to the other tools.",
     "inputSchema": {"type": "object", "properties": {"title": {"type": "string"}}, "required": ["title"]},
     "annotations": {"readOnlyHint": True}},
    {"name": "ways_to_play",
     "description": "Every legal way to play a game on the consoles and subscriptions you own, as of a date: buy it "
                    "(also inside a compilation, remaster or port), a subscription tier that includes it, or your own "
                    "copy through backward compatibility. Each route is a path through the graph with a source per hop. "
                    "'buy (listing not checked)' means we have no store data for that console release: say so.",
     "inputSchema": {"type": "object", "properties": {"game": GAME, "own": OWN, "asof": ASOF}, "required": ["game", "own"]},
     "annotations": {"readOnlyHint": True}},
    {"name": "what_to_buy",
     "description": "When nothing you own plays a game: each single purchase (a console or a subscription tier), and "
                    "each console + subscription pair where neither half alone opens a route, that would open at least "
                    "one route, with the number of routes. Singles first, then most routes, then the lower tier.",
     "inputSchema": {"type": "object", "properties": {"game": GAME, "own": OWN, "asof": ASOF}, "required": ["game", "own"]},
     "annotations": {"readOnlyHint": True}},
    {"name": "what_opens_my_list",
     "description": "For a list of games: which are already playable on what you own, and each single purchase (a "
                    "console or a subscription tier) with the games it would open, most first. One graph query for "
                    "the whole list.",
     "inputSchema": {"type": "object", "properties": {"games": {"type": "array", "items": GAME}, "own": OWN, "asof": ASOF},
                     "required": ["games", "own"]},
     "annotations": {"readOnlyHint": True}},
    {"name": "what_if_delisted",
     "description": "What one delisting would erase: closes one store listing (where = a store id such as steam, "
                    "eshop-switch, ps-store, ms-store, gog) or one subscription offer (where = a service id such as "
                    "gamepass-ultimate) as of a date, re-runs the route query for every game that release carries "
                    "(compilation contents, remasters, ports), and reports which games would lose every legal route and "
                    "which keep others. Runs in one Relate transaction on a temporary copy of the store and is rolled "
                    "back: nothing is changed.",
     "inputSchema": {"type": "object", "properties": {
         "where": {"type": "string", "description": "a store or service id (see list_ids)"},
         "release": {"type": "string", "description": "a release key or its title, e.g. 'Super Mario 3D All-Stars'"},
         "asof": ASOF}, "required": ["where", "release"]},
     "annotations": {"readOnlyHint": True}},
    {"name": "list_ids", "description": "The platform and service ids accepted in `own`, and the store ids (for "
                                       "what_if_delisted).",
     "inputSchema": {"type": "object", "properties": {}}, "annotations": {"readOnlyHint": True}},
]


class Server:
    def __init__(self, store: Path):
        self.store = store
        self.conn = relate.connect(str(store), read_only=True)
        self.plats, self.svcs = ids()

    def resolve(self, game: str) -> dict | None:
        if game.startswith("Q") and game[1:].isdigit():
            hit = self.conn.execute("MATCH (w:Work {key: $k}) RETURN w.key AS key, w.title AS title, w.year AS year",
                                    {"k": game}).fetchall()
        else:
            hit = find(self.conn, game)
            if hit and hit[0].get("how") == "fuzzy":  # never answer for a guess
                raise ValueError(f"no game titled {game!r}; did you mean: "
                                 + "; ".join(f"{h['title']} ({h['key']})" for h in hit[:5]))
        return hit[0] if hit else None

    def args(self, a: dict) -> tuple[dict, list[str], dt.date]:
        game = self.resolve(str(a.get("game", "")))
        if not game:
            raise ValueError(f"no game matching {a.get('game')!r}; try find_game")
        return (game, *self.args_own(a))

    def args_own(self, a: dict) -> tuple[list[str], dt.date]:
        own = [str(x) for x in a.get("own") or []]
        bad = [x for x in own if x not in self.plats and x not in self.svcs]
        if bad:
            raise ValueError(f"unknown id(s) {bad}; see list_ids")
        asof = dt.date.fromisoformat(a["asof"]) if a.get("asof") else dt.date.today()
        return own, asof

    def call(self, name: str, a: dict):
        if name == "list_ids":
            return {"platforms": {k: v["name"] for k, v in self.plats.items()},
                    "services": {k: v["name"] for k, v in self.svcs.items()},
                    "stores": {k: v["name"] for k, v in stores().items()}}
        if name == "find_game":
            if not a.get("title"):
                raise ValueError("missing argument: title")
            return find(self.conn, str(a["title"]))
        if name == "ways_to_play":
            game, own, asof = self.args(a)
            rows = routes(self.conn, game["key"], own, asof)
            vs = versions(self.conn, game["key"])
            return {"game": game, "own": own, "asof": asof.isoformat(), "routes": rows,
                    "versions": vs, "version_note": version_note(vs),
                    "related_not_same_game": related(self.conn, game["key"])}
        if name == "what_to_buy":
            game, own, asof = self.args(a)
            return {"game": game, "own": own, "asof": asof.isoformat(),
                    "purchases": [{"buy": k.split("+"), "routes": n} for k, n in unlocks(self.conn, game["key"], own, asof)]}
        if name == "what_if_delisted":
            from playable.whatif import delist
            if not a.get("where") or not a.get("release"):
                raise ValueError("missing argument: where and release are required")
            asof = dt.date.fromisoformat(a["asof"]) if a.get("asof") else dt.date.today()
            return delist(self.store, str(a["where"]), str(a["release"]), asof, copy=True)  # never the store itself
        if name == "what_opens_my_list":
            if not a.get("games"):
                raise ValueError("missing argument: games")
            own, asof = self.args_own(a)
            games, skipped = {}, []
            for g in a["games"]:
                try:
                    hit = self.resolve(str(g))
                except ValueError:
                    hit = None
                if hit:
                    games[hit["key"]] = hit
                else:
                    skipped.append(g)
            res = my_list(self.conn, list(games), own, asof)
            return {"own": own, "asof": asof.isoformat(), "games": games, "skipped": skipped, **res}
        raise LookupError(name)

    def handle(self, m: dict) -> dict | None:
        mid, method = m.get("id"), m.get("method")
        if mid is None:  # a notification
            return None
        if method == "initialize":
            res = {"protocolVersion": PROTOCOL, "capabilities": {"tools": {}},
                   "serverInfo": {"name": "playable-today", "version": "0.1.0"}}
        elif method == "ping":
            res = {}
        elif method == "tools/list":
            res = {"tools": TOOLS}
        elif method == "tools/call":
            p = m.get("params") or {}
            try:
                out = self.call(p.get("name", ""), p.get("arguments") or {})
                res = {"content": [{"type": "text", "text": json.dumps(out, default=str, ensure_ascii=False)}]}
            except LookupError as e:
                if isinstance(e, KeyError):  # a required argument is missing
                    res = {"content": [{"type": "text", "text": f"missing argument: {e}"}], "isError": True}
                    return {"jsonrpc": "2.0", "id": mid, "result": res}
                return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32602, "message": f"unknown tool {e}"}}
            except Exception as e:  # tool errors go back to the model, not the transport
                res = {"content": [{"type": "text", "text": str(e)}], "isError": True}
        else:
            return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": f"method not found: {method}"}}
        return {"jsonrpc": "2.0", "id": mid, "result": res}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--store", type=Path, default=STORE)
    a = ap.parse_args(argv)
    srv = Server(a.store)
    out = sys.stdout
    for line in sys.stdin:
        if not line.strip():
            continue
        try:
            reply = srv.handle(json.loads(line))
        except json.JSONDecodeError:
            reply = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "parse error"}}
        if reply is not None:
            out.write(json.dumps(reply, default=str, ensure_ascii=False) + "\n")
            out.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())
