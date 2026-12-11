"""playable: every legal way to play an old game on what you own.

    playable "Super Mario Sunshine" --own switch2,nso-expansion
    playable "Super Mario Sunshine" --own switch --asof 2020-12-01
    playable "Turtles in Time" --own ps5 --json
    playable ids                                   # the platform, service and store ids you can pass to --own
    playable what-if --delist eshop-switch "Super Mario 3D All-Stars" --asof 2020-12-01   # what one delisting erases

When nothing you own works, it says which single purchases (a console or a subscription tier) would open a route, and
which console + subscription pairs would where neither half alone does.
"""
from __future__ import annotations

import argparse
import re
import unicodedata
from collections import Counter
import datetime as dt
import json
import textwrap
import os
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


def stores() -> dict:
    """The store ids (steam, eshop-switch, ...): where a listing is, for `playable what-if --delist`."""
    return yaml.safe_load((CURATED / "services.yaml").read_text(encoding="utf-8"))["stores"]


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


# The survey sheets that ask about one platform's version (playable.eval): where a "yes" is often another version.
SHEET = {"gb": "Game Boy", "gbc": "Game Boy Color", "gba": "Game Boy Advance", "c64": "Commodore 64"}


def versions(conn, work: str) -> list[dict]:
    """The platforms the game came out on natively (queries/versions.cypher): originals first."""
    return conn.execute((QUERIES / "versions.cypher").read_text(encoding="utf-8"), {"work": work}).fetchall()


def version_note(vs: list[dict]) -> str:
    """A note when the game had versions on more than one platform: a route can be a different version than the one
    you remember. Where the survey replay measured it (eval/results.json), the note gives the rate."""
    if len(vs) < 2:
        return ""
    orig = [v["name"] for v in vs if v["original"]]
    ports = [v["name"] for v in vs if not v["original"]]
    text = ("Versions: " + ", ".join(orig) + (" (original)" if orig else "")
            + ("; " if orig and ports else "") + (("ports: " if orig else "") + ", ".join(ports) if ports else "")
            + ". A route can be any version of the game, not only the one you remember.")
    res = ROOT / "eval" / "results.json"
    if res.exists():
        sheets = json.loads(res.read_text(encoding="utf-8")).get("by_sheet", {})
        rates = [f"{SHEET[v['platform']]} {sheets[SHEET[v['platform']]]['graph']['precision']:.0%}"
                 for v in vs if v["platform"] in SHEET and SHEET[v["platform"]] in sheets]
        if rates:
            text += (" When our 2023 replay was asked about one platform's version, a yes was right: "
                     + ", ".join(rates) + " (eval/report.md).")
    return text


def related(conn, work: str) -> list[dict]:
    """Remakes, sequels and games based on this one: not the same game, so never a route (queries/related.cypher)."""
    return conn.execute((QUERIES / "related.cypher").read_text(encoding="utf-8"), {"work": work}).fetchall()


def purchases(conn, works: list[str], owned: list[str], asof: dt.date) -> dict[str, list[tuple[str, int]]]:
    """For each game, each set of purchases that would open a route ("" = already playable) and how many it opens.

    One statement for the whole list (queries/purchases.cypher, generated from routes.cypher): the route walk with
    every current console and every subscription tier counted as owned, grouped in Cypher by what each route needs
    beyond what you own now.
    """
    plats, svcs = ids()
    buyable = [k for k, v in svcs.items() if not v.get("included_in")]  # sub-catalogues come with a tier
    every = sorted({k for k, v in plats.items() if v.get("current")} | set(buyable) | set(owned))
    out: dict[str, list[tuple[str, int]]] = {w: [] for w in works}
    rows = conn.execute((QUERIES / "purchases.cypher").read_text(encoding="utf-8"),
                        {"works": works, "owned": every, "have": owned, "asof": asof}).fetchall()
    for r in rows:
        out[r["work"]].append(("+".join(sorted(r["need"], key=lambda k: (k in svcs, k))), r["routes"]))
    return out


def tier_depth(svcs: dict, k: str) -> int:
    """How many lower tiers a subscription includes (Game Pass Ultimate 2, Premium 1, Essential 0): the cheaper of two
    tiers that open the same routes is listed first."""
    lower = (svcs.get(k) or {}).get("includes") or []
    return sum(1 + tier_depth(svcs, x) for x in lower)


def rank_purchases(counts: dict[str, int], svcs: dict) -> list[tuple[str, int]]:
    """Singles before pairs (one purchase, not two); then most routes; then the lower tier; then by id."""
    return sorted(counts.items(), key=lambda x: (x[0].count("+"), -x[1],
                                                 sum(tier_depth(svcs, k) for k in x[0].split("+")), x[0]))


def unlocks(conn, work: str, owned: list[str], asof: dt.date) -> list[tuple[str, int]]:
    """The purchases that would open a route: each single purchase (a console or a subscription tier), then each
    console + tier pair where neither half alone opens one (purchases.cypher drops the others), singles first."""
    counts: Counter = Counter()
    for need, n in purchases(conn, [work], owned, asof)[work]:
        if need:
            counts[need] += n
    return rank_purchases(counts, ids()[1])


def my_list(conn, works: list[str], owned: list[str], asof: dt.date) -> dict:
    """Which one purchase opens the most of a list of games: already playable, still locked, and each single purchase
    with the games it would open (most first). One query for the whole list."""
    already, locked, opens = [], [], {}
    for work, opts in purchases(conn, works, owned, asof).items():
        if any(need == "" for need, _ in opts):
            already.append(work)
            continue
        locked.append(work)
        for need, _ in opts:
            if need and "+" not in need:
                opens.setdefault(need, []).append(work)
    ranked = sorted(({"buy": k, "opens": v} for k, v in opens.items()), key=lambda x: (-len(x["opens"]), x["buy"]))
    return {"already": already, "locked": locked, "ranked": ranked}


def what_if_main(argv: list[str]) -> int:
    """`playable what-if --delist <store or service> <release key or title> [--asof]`: see playable/whatif.py."""
    from playable.whatif import delist, describe
    ap = argparse.ArgumentParser(prog="playable what-if",
                                 description="What one delisting would erase: close one store listing or subscription "
                                             "offer in a transaction, re-run the routes of every game it carries, roll back.")
    ap.add_argument("--delist", nargs=2, required=True, metavar=("WHERE", "RELEASE"),
                    help="a store id (steam, eshop-switch, ps-store, ...) or a service id (gamepass-ultimate, ...), "
                         "and a release key or title")
    ap.add_argument("--asof", default=os.environ.get("PLAYABLE_ASOF"),
                    help="YYYY-MM-DD; default today ($PLAYABLE_ASOF pins it: docs/expected/ is as of 2026-12-07)")
    ap.add_argument("--store", type=Path, default=STORE)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    try:
        asof = dt.date.fromisoformat(a.asof) if a.asof else dt.date.today()
    except ValueError:
        print(f"--asof must be a date like 2020-12-01, not {a.asof!r}", file=sys.stderr)
        return 2
    try:
        res = delist(a.store, a.delist[0], a.delist[1], asof)
    except ValueError as e:
        print(str(e), file=sys.stderr)
        return 1
    print(json.dumps(res, default=str, indent=2) if a.json else describe(res))
    return 0


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):  # titles are Unicode; a Windows console or pipe may not be
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["what-if"]:
        return what_if_main(argv[1:])
    ap = argparse.ArgumentParser(prog="playable", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("game", nargs="+",
                    help="a game title or Wikidata QID, or 'ids'; several titles: which one purchase opens most of them")
    ap.add_argument("--own", default="", help="comma-separated platform and service ids (see: playable ids)")
    ap.add_argument("--asof", default=os.environ.get("PLAYABLE_ASOF"),
                    help="YYYY-MM-DD; default today ($PLAYABLE_ASOF pins it: docs/expected/ is as of 2026-12-07)")
    ap.add_argument("--store", type=Path, default=STORE)
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    a = ap.parse_args(argv)

    plats, svcs = ids()
    titles, a.game = a.game, a.game[0]
    if a.game == "ids":
        print("platforms:", ", ".join(plats))
        print("services: ", ", ".join(svcs))
        print("stores:   ", ", ".join(stores()), " (for what-if --delist)")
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
    if len(titles) > 1:
        return print_list(conn, titles, owned, asof, a.json)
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
        vs = versions(conn, game["key"])
        print(json.dumps({"game": game, "owned": owned, "asof": asof.isoformat(), "routes": rows,
                          "versions": vs, "version_note": version_note(vs),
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
        singles = [x for x in extra if "+" not in x[0]]
        pairs = [x for x in extra if "+" in x[0]]
        for head, group, cap in (("Purchases that would open a route:", singles, 6),
                                 ("Or a console and a subscription together:" if singles else
                                  "A console and a subscription together would open a route:", pairs, 4)):
            if group:
                print(head)
            for k, n in group[:cap]:
                label = " + ".join(names.get(x, x) for x in k.split("+"))
                print(f"  + {label}  ({n} route{'s' if n > 1 else ''})")
        return 0
    for i, r in enumerate(rows, 1):
        print(f"{i}. {r['how']}: {r['via']}  on {r['device']}")
        print(f"     {describe_chain(r)}")
        print("     sources: " + " | ".join(source_url(s) for s in r["sources"] if s))
    note = version_note(versions(conn, game["key"]))
    if note:
        print()
        print(textwrap.fill(note, 100))
    print_related(rel)
    return 0


def resolve(conn, title: str) -> dict | None:
    """A QID or an exact/every-word title match; None (with suggestions on stderr) rather than a guess."""
    if title.startswith("Q") and title[1:].isdigit():
        hits = conn.execute("MATCH (w:Work {key: $k}) RETURN w.key AS key, w.title AS title, w.year AS year",
                            {"k": title}).fetchall()
    else:
        hits = find(conn, title)
    if hits and hits[0].get("how") != "fuzzy":
        return hits[0]
    tip = "; ".join(h["title"] for h in hits[:3])
    print(f"skipped {title!r}: no game with that title" + (f" (did you mean: {tip})" if tip else ""), file=sys.stderr)
    return None


def print_list(conn, titles: list[str], owned: list[str], asof: dt.date, as_json: bool) -> int:
    """`playable "A" "B" "C" --own ...`: which of these you can play, and which one purchase opens the most."""
    games = {g["key"]: g for g in (resolve(conn, t) for t in titles) if g}
    if not games:
        return 1
    res = my_list(conn, list(games), owned, asof)
    if as_json:
        print(json.dumps({"owned": owned, "asof": asof.isoformat(), "games": games, **res}, default=str, indent=2))
        return 0
    plats, svcs = ids()
    names = {**{k: v["name"] for k, v in plats.items()}, **{k: v["name"] for k, v in svcs.items()}}
    t = lambda k: games[k]["title"]
    print(f"{len(res['already'])} of {len(games)} playable on what you own (as of {asof}): "
          + ("; ".join(t(k) for k in res["already"]) or "none"))
    if res["ranked"]:
        print("One more purchase, most of your list first:")
        for x in res["ranked"][:6]:
            print(f"  + {names.get(x['buy'], x['buy'])}: opens {len(x['opens'])} ({'; '.join(t(k) for k in x['opens'])})")
    rest = [k for k in res["locked"] if not any(k in x["opens"] for x in res["ranked"])]
    if rest:
        print("No single purchase opens: " + "; ".join(t(k) for k in rest))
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
