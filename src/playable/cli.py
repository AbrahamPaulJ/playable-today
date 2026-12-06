"""playable: every legal way to play an old game on what you own.

    playable "Super Mario Sunshine" --own switch2,nso-expansion
    playable "Super Mario Sunshine" --own switch --asof 2020-12-01
    playable "Turtles in Time" --own ps5 --json
    playable ids                                   # the platform, service and store ids you can pass to --own

When nothing you own works, it tries each single purchase (a console or a subscription) and says which ones would.
"""
from __future__ import annotations

import argparse
import re
import unicodedata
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


OPS = {"and", "or", "not", "to"}


def _norm(t: str) -> str:
    t = unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode().lower()
    return " ".join(re.sub(r"[^a-z0-9']+", " ", t).split())


_TITLES: dict[int, list[dict]] = {}


def _titles(conn) -> list[dict]:
    if id(conn) not in _TITLES:
        _TITLES[id(conn)] = conn.execute("MATCH (w:Work) RETURN w.key AS key, w.title AS title, w.year AS year, "
                                         "1.0 AS s").fetchall()
    return _TITLES[id(conn)]


def find(conn, text: str) -> list[dict]:
    """Games for a typed title, best first, each with `how`: exact | words | fuzzy.

    The same policy as the page (web/src/worker.js `search`): an exact title wins; then full-text where every word
    must match (the last word as a prefix), titles starting with what was typed first; fuzzy matches (`term~`) only
    as suggestions. Callers answer only for `exact` or `words` hits and offer `fuzzy` ones as "did you mean".
    """
    text = text.strip()
    if not text:
        return []
    out, seen = [], set()

    def add(rows, how):
        for r in rows:
            if r["key"] not in seen:
                seen.add(r["key"])
                out.append({**r, "how": how})

    add(conn.execute("MATCH (w:Work) WHERE toLower(w.title) = toLower($t) RETURN w.key AS key, w.title AS title, "
                     "w.year AS year, 1.0 AS s", {"t": text}).fetchall(), "exact")
    q = _norm(text)
    if not out:  # same title up to accents and punctuation ("Pokemon Red" is "Pokémon Red")
        add(sorted((r for r in _titles(conn) if _norm(r["title"]) == q), key=lambda r: r["year"] or 9999), "exact")
    words = [w for w in re.sub(r"[^\w']+", " ", text.lower()).split() if w not in OPS]
    if words:
        typing = " AND ".join(w + ("*" if i == len(words) - 1 else "") for i, w in enumerate(words))
        try:
            hits = conn.execute(FIND, {"q": typing}).fetchall()
        except Exception:  # a term the full-text parser refuses
            hits = []
        # Titles that start with what was typed first, and among those the original (earliest) before its sequels
        # and re-releases: "halo" is Halo: Combat Evolved, "metal gear solid 3" is Snake Eater, not Subsistence.
        hits.sort(key=lambda r: (not _norm(r["title"]).startswith(q), r["year"] or 9999, len(r["title"]), -r["s"]))
        add(hits, "words")
        if len(out) < 3:
            fuzzy = " ".join(f"{w}~" if len(w) > 4 else w for w in words)
            try:
                add(conn.execute(FIND, {"q": fuzzy}).fetchall(), "fuzzy")
            except Exception:
                pass
    return out[:8]


ORDER = {"subscription": 0, "buy": 1, "your copy (backward compatible)": 2, "your copy (on its own console)": 2,
         "buy (listing not checked)": 3}


def routes(conn, work: str, owned: list[str], asof: dt.date) -> list[dict]:
    """Every route, one per (how, where, device, release), keeping the shortest chain; checked routes first."""
    q = (QUERIES / "routes.cypher").read_text(encoding="utf-8")
    best: dict[tuple, dict] = {}
    for r in conn.execute(q, {"work": work, "owned": owned, "asof": asof}).fetchall():
        k = (r["how"], r["via"], r["device"], r["release"])
        if k not in best or len(r["chain"]) < len(best[k]["chain"]):
            best[k] = r
    return sorted(best.values(), key=lambda r: (ORDER.get(r["how"], 9), len(r["chain"]), r["via"], r["release"]))


def related(conn, work: str) -> list[dict]:
    """Remakes, sequels and games based on this one: not the same game, so never a route (queries/related.cypher)."""
    return conn.execute((QUERIES / "related.cypher").read_text(encoding="utf-8"), {"work": work}).fetchall()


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
    for stream in (sys.stdout, sys.stderr):  # titles are Unicode; a Windows console or pipe may not be
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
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
    try:
        asof = dt.date.fromisoformat(a.asof) if a.asof else dt.date.today()
    except ValueError:
        print(f"--asof must be a date like 2020-12-01, not {a.asof!r}", file=sys.stderr)
        return 2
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
    if hits[0].get("how") == "fuzzy":  # never answer for a guess
        print(f"no game titled {a.game!r} in the graph. Did you mean:", file=sys.stderr)
        for h in hits[:5]:
            print(f"  {h['title']} ({h.get('year') or '?'})  [{h['key']}]", file=sys.stderr)
        return 1
    game = hits[0]
    rows = routes(conn, game["key"], owned, asof)
    extra = [] if rows else unlocks(conn, game["key"], owned, asof)
    rel = related(conn, game["key"])

    if a.json:
        print(json.dumps({"game": game, "owned": owned, "asof": asof.isoformat(), "routes": rows,
                          "would_unlock": [{"buy": k, "routes": n} for k, n in extra], "related": rel,
                          "other_matches": hits[1:4]}, default=str, indent=2))
        return 0

    names = {**{k: v["name"] for k, v in plats.items()}, **{k: v["name"] for k, v in svcs.items()}}
    year = f" ({game['year']})" if game.get("year") else ""
    print(f"{game['title']}{year}  [{game['key']}]")
    print(f"you own: {', '.join(names[o] for o in owned) or 'nothing listed'}   as of {asof}")
    if len(hits) > 1:
        also = [h["title"] for h in hits[1:] if h.get("how") != "fuzzy"][:3]
        if also:
            print("  (also matched: " + "; ".join(also) + ")")
    print()
    if not rows and game.get("year") and asof.year < game["year"]:
        print(f"Not released yet as of {asof} (first released {game['year']}).")
        return 0
    if not rows:
        print("No legal route on what you own.")
        print_related(rel)
        if extra:
            print("Purchases that would open a route:")
            for k, n in extra[:6]:
                label = " + ".join(names.get(x, x) for x in k.split("+"))
                print(f"  + {label}  ({n} route{'s' if n > 1 else ''})")
        return 0
    for i, r in enumerate(rows, 1):
        print(f"{i}. {r['how']}: {r['via']}  on {r['device']}")
        print(f"     {describe_chain(r)}")
        print("     sources: " + " | ".join(source_url(s) for s in r["sources"] if s))
    print_related(rel)
    return 0


def print_related(rel: list[dict]) -> None:
    if rel:
        print("Not the same game, but related: " + "; ".join(
            f"{x['title']} ({x['kind']}{', ' + str(x['year']) if x.get('year') else ''})" for x in rel[:5]))


def source_url(s) -> str:
    """A bare Wikidata QID becomes its URL, so every source printed is clickable."""
    s = str(s)
    return f"https://www.wikidata.org/wiki/{s}" if re.fullmatch(r"Q\d+", s) else s


def describe_chain(r: dict) -> str:
    """Halo: Combat Evolved -> included in Halo: The Master Chief Collection -> released as ... (Xbox One)."""
    out = r["chain"][0]
    for title, kind in zip(r["chain"][1:], r["chain_kinds"]):
        label = "edition" if kind in ("remake", "derivative") else (kind or "derived")  # same-game links only
        out += f" -> included in {title}" if kind == "compilation" else f" -> {title} ({label})"
    return out + f" -> released as {r['release']}"


if __name__ == "__main__":
    sys.exit(main())
