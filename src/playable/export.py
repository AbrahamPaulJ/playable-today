"""Export the Relate store as JSON for the browser (Relate's WASM build runs in memory and cannot open a .rl file).

    python -I -m playable.export                  # data/playable.rl -> web/public/graph.json

The page replays this file into an in-memory Relate database with the same CREATE statements (web/src/load.js),
then runs the same queries/*.cypher files. Dates travel as 'YYYY-MM-DD' strings and are turned back into dates on load.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

import relate

ROOT = Path(__file__).resolve().parents[2]


def plain(v):
    if isinstance(v, (dt.date, dt.datetime)):
        return v.isoformat()[:10]
    return v


def export(store: Path) -> dict:
    c = relate.connect(str(store))
    q = lambda s: c.execute(s).fetchall()
    out = {
        "generated": dt.date.today().isoformat(),
        "platforms": q("MATCH (n:Platform) RETURN n.id AS id, n.name AS name, n.current AS current, n.released AS released ORDER BY id"),
        "services": q("MATCH (n:Service) RETURN n.id AS id, n.name AS name, n.source AS source ORDER BY id"),
        "stores": q("MATCH (n:Store) RETURN n.id AS id, n.name AS name ORDER BY id"),
        "works": q("MATCH (n:Work) RETURN n.key AS key, n.title AS title, n.year AS year ORDER BY key"),
        "releases": q("MATCH (n:Release) RETURN n.key AS key, n.title AS title, n.kind AS kind, n.year AS year ORDER BY key"),
        "rels": {
            "PLAYS": q("MATCH (a:Platform)-[r:PLAYS]->(b:Platform) RETURN a.id AS a, b.id AS b, r.source AS source"),
            "SERVICE_ON": q("MATCH (a:Service)-[:ON]->(b:Platform) RETURN a.id AS a, b.id AS b"),
            "STORE_ON": q("MATCH (a:Store)-[:ON]->(b:Platform) RETURN a.id AS a, b.id AS b"),
            "INCLUDES_TIER": q("MATCH (a:Service)-[:INCLUDES_TIER]->(b:Service) RETURN a.id AS a, b.id AS b"),
            "RELEASE_OF": q("MATCH (a:Release)-[r:RELEASE_OF]->(b:Work) RETURN a.key AS a, b.key AS b, r.via AS via, r.source AS source"),
            "DERIVED_FROM": q("MATCH (a:Work)-[r:DERIVED_FROM]->(b:Work) RETURN a.key AS a, b.key AS b, r.kind AS kind, r.source AS source"),
            "RUNS_ON": q("MATCH (a:Release)-[r:RUNS_ON]->(b:Platform) RETURN a.key AS a, b.id AS b, r.mode AS mode, "
                         "r.from AS from, r.until AS until, r.source AS source"),
            "OFFERS": q("MATCH (a:Service)-[r:OFFERS]->(b:Release) RETURN a.id AS a, b.key AS b, r.from AS from, "
                        "r.until AS until, r.source AS source"),
            "SELLS": q("MATCH (a:Store)-[r:SELLS]->(b:Release) RETURN a.id AS a, b.key AS b, r.from AS from, "
                       "r.until AS until, r.source AS source"),
            "SHOP_FOR": q("MATCH (a:Store)-[:SHOP_FOR]->(b:Platform) RETURN a.id AS a, b.id AS b"),
            "NOT_LISTED": q("MATCH (a:Store)-[r:NOT_LISTED]->(b:Release) RETURN a.id AS a, b.key AS b, r.checked AS checked"),
        },
    }
    c.close()
    for rows in [out["platforms"], out["works"], out["releases"], *out["rels"].values()]:
        for r in rows:
            for k, v in r.items():
                r[k] = plain(v)
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--store", type=Path, default=ROOT / "data" / "playable.rl")
    ap.add_argument("--out", type=Path, default=ROOT / "web" / "public" / "graph.json")
    a = ap.parse_args(argv)
    data = export(a.store)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(data, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
    n = len(data["works"]) + len(data["releases"])
    e = sum(len(v) for v in data["rels"].values())
    print(f"{a.out}: {n} nodes, {e} relationships, {a.out.stat().st_size / 1e6:.1f} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
