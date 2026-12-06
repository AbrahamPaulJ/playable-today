"""playable: every legal way to play an old game on what you own.

    playable "Super Mario Sunshine" --own switch2,nso-expansion
    playable "Super Mario Sunshine" --own switch --asof 2020-12-01
    playable "Turtles in Time" --own ps5 --json
    playable ids                                   # the platform, service and store ids you can pass to --own

When nothing you own works, it tries each single purchase (a console or a subscription) and says which ones would.
"""
from __future__ import annotations

import argparse
from collections import Counter
import datetime as dt
import json
import sys
from pathlib import Path

import relate
import yaml

ROOT = Path(__file__).resolve().parents[2]
STORE = ROOT / "data" / "playable.rl"
QUERIES = ROOT / "queries"
CURATED = ROOT / "data" / "curated"

FIND = """MATCH (w:Work) SEARCH w IN (FULLTEXT INDEX work_title FOR $q LIMIT 8) SCORE AS s
RETURN w.key AS key, w.title AS title, w.year AS year, s ORDER BY s DESC"""


def ids() -> tuple[dict, dict]:
    p = yaml.safe_load((CURATED / "platforms.yaml").read_text(encoding="utf-8"))["platforms"]
    s = yaml.safe_load((CURATED / "services.yaml").read_text(encoding="utf-8"))
    return p, s["services"]


def find(conn, text: str) -> list[dict]:
    exact = conn.execute("MATCH (w:Work) WHERE toLower(w.title) = toLower($t) RETURN w.key AS key, w.title AS title, "
                         "w.year AS year, 1.0 AS s", {"t": text}).fetchall()
    if exact:
        return exact
    terms = " ".join(f"{t}~" if len(t) > 4 else t for t in text.replace(":", " ").split())
    return conn.execute(FIND, {"q": terms}).fetchall()


ORDER = {"subscription": 0, "buy": 1, "your copy (backward compatible)": 2, "buy (listing not checked)": 3}


def routes(conn, work: str, owned: list[str], asof: dt.date) -> list[dict]:
    """Every route, one per (how, where, device, release), keeping the shortest chain; checked routes first."""
    q = (QUERIES / "routes.cypher").read_text(encoding="utf-8")
    best: dict[tuple, dict] = {}
    for r in conn.execute(q, {"work": work, "owned": owned, "asof": asof}).fetchall():
        k = (r["how"], r["via"], r["device"], r["release"])
        if k not in best or len(r["chain"]) < len(best[k]["chain"]):
            best[k] = r
    return sorted(best.values(), key=lambda r: (ORDER.get(r["how"], 9), len(r["chain"]), r["via"], r["release"]))


def needs(r: dict, owned: set[str]) -> frozenset[str] | None:
    """What you would have to buy for this route: its device, plus its subscription tier. None for a disc you own."""
    if r["how"].startswith("your copy"):
        return None
    need = {r["device_id"]} | ({r["via_id"]} if r["how"] == "subscription" else set())
    return frozenset(need - owned)


def unlocks(conn, work: str, owned: list[str], asof: dt.date) -> list[tuple[str, int]]:
    """The purchases that would open a route: single purchases (a console or a subscription tier) if any, else pairs.

    One run of the route query with every current console and every subscription tier owned; each route then says
    what it needs (its device and, for a subscription, its tier) beyond what you already own.
    """
    plats, svcs = ids()
    buyable = [k for k, v in svcs.items() if not v.get("included_in")]  # sub-catalogues come with a tier
    every = sorted({k for k, v in plats.items() if v.get("current")} | set(buyable) | set(owned))
    have = set(owned)
    counts: Counter = Counter()
    for r in routes(conn, work, every, asof):
        need = needs(r, have)
        if need:
            counts["+".join(sorted(need, key=lambda k: (k in svcs, k)))] += 1
    singles = [(k, n) for k, n in counts.items() if "+" not in k]
    return sorted(singles or counts.items(), key=lambda x: (-x[1], x[0]))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="playable", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("game", help="a game title (fuzzy), a Wikidata QID, or 'ids'")
    ap.add_argument("--own", default="", help="comma-separated platform and service ids (see: playable ids)")
    ap.add_argument("--asof", default=None, help="YYYY-MM-DD; default today")
    ap.add_argument("--store", type=Path, default=STORE)
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    a = ap.parse_args(argv)

    plats, svcs = ids()
    if a.game == "ids":
        print("platforms:", ", ".join(plats))
        print("services: ", ", ".join(svcs))
        return 0
    owned = [x.strip() for x in a.own.split(",") if x.strip()]
    unknown = [x for x in owned if x not in plats and x not in svcs]
    if unknown:
        print(f"unknown id(s): {', '.join(unknown)} (run: playable ids)", file=sys.stderr)
        return 2
    asof = dt.date.fromisoformat(a.asof) if a.asof else dt.date.today()
    if not a.store.exists():
        print(f"no store at {a.store}; build it with: python -m playable.build", file=sys.stderr)
        return 2

    conn = relate.connect(str(a.store), read_only=True)  # reads only: other readers may share the store
    if a.game.startswith("Q") and a.game[1:].isdigit():
        hits = conn.execute("MATCH (w:Work {key: $k}) RETURN w.key AS key, w.title AS title, w.year AS year",
                            {"k": a.game}).fetchall()
    else:
        hits = find(conn, a.game)
    if not hits:
        print(f"no game matching {a.game!r}", file=sys.stderr)
        return 1
    game = hits[0]
    rows = routes(conn, game["key"], owned, asof)
    extra = [] if rows else unlocks(conn, game["key"], owned, asof)

    if a.json:
        print(json.dumps({"game": game, "owned": owned, "asof": asof.isoformat(), "routes": rows,
                          "would_unlock": [{"buy": k, "routes": n} for k, n in extra],
                          "other_matches": hits[1:4]}, default=str, indent=2))
        return 0

    names = {**{k: v["name"] for k, v in plats.items()}, **{k: v["name"] for k, v in svcs.items()}}
    year = f" ({game['year']})" if game.get("year") else ""
    print(f"{game['title']}{year}  [{game['key']}]")
    print(f"you own: {', '.join(names[o] for o in owned) or 'nothing listed'}   as of {asof}")
    if len(hits) > 1:
        print("  (also matched: " + "; ".join(h["title"] for h in hits[1:4]) + ")")
    print()
    if not rows:
        print("No legal route on what you own.")
        if extra:
            print("Purchases that would open a route:")
            for k, n in extra[:6]:
                label = " + ".join(names.get(x, x) for x in k.split("+"))
                print(f"  + {label}  ({n} route{'s' if n > 1 else ''})")
        return 0
    for i, r in enumerate(rows, 1):
        print(f"{i}. {r['how']}: {r['via']}  on {r['device']}")
        print(f"     {describe_chain(r)}")
        print("     sources: " + " | ".join(str(s) for s in r["sources"] if s))
    return 0


def describe_chain(r: dict) -> str:
    """Halo: Combat Evolved -> included in Halo: The Master Chief Collection -> released as ... (Xbox One)."""
    out = r["chain"][0]
    for title, kind in zip(r["chain"][1:], r["chain_kinds"]):
        out += f" -> included in {title}" if kind == "compilation" else f" -> {title} ({kind or 'derived'})"
    return out + f" -> released as {r['release']}"


if __name__ == "__main__":
    sys.exit(main())
