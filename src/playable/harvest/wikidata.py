"""Wikidata core harvester: works, derivative works (remasters/remakes/ports) and their releases.

Seed set: every QID in the other harvesters' works.csv, our 40-game test set, and a top-up of well-known pre-2010
games taken from enwiki "List of best-selling ... video games" pages. For each seed we read the entity JSON
(wbgetentities, 50 per request) and find derivative items in both directions through P144 (based on), P4969
(derivative work) and P5059 (modified version of). The backward links come from WDQS SPARQL (paced, 200 seeds a query), falling back to
CirrusSearch `haswbstatement`.

Outputs (data/sources/wikidata/): works.csv, derived.csv, releases.csv, release_of.csv, runs_on.csv, report.md.

    python -m playable.harvest.wikidata
"""
from __future__ import annotations

import csv
import json
import re
import time
from collections import Counter
from pathlib import Path

import requests
import yaml

from . import common
from .common import ROOT, SOURCES, write_csv

WD_API = "https://www.wikidata.org/w/api.php"
WP_API = "https://en.wikipedia.org/w/api.php"
HARVESTER = "wikidata"

# P31 classes
VIDEO_GAME = "Q7889"
COMPILATION = "Q16070115"  # video game compilation (checked on wikidata.org, Dec 6 2026)
REMASTER = "Q65963104"     # video game remaster

# Extra P400 values that mean one of our platforms (each checked on wikidata.org, Dec 6 2026). The primary QID per
# platform lives in data/curated/platforms.yaml.
PLATFORM_ALIASES = {
    "Q64513817": "xboxseries",  # Xbox Series X
    "Q98967383": "xboxseries",  # Xbox Series S
    "Q113726751": "arcade",     # arcade game (coin-operated machine)
}

# Our 40-game test set (docs/ideas/deep-playable-today.md §1/§3), as enwiki titles.
TEST_SET = [
    "Metal Gear Solid 3: Snake Eater", "Fable (2004 video game)", "Red Dead Redemption", "F-Zero GX",
    "Super Mario Sunshine", "Teenage Mutant Ninja Turtles: Turtles in Time", "Quake II", "Mega Man 2",
    "Super Mario Bros.", "Halo: Combat Evolved", "GoldenEye 007 (1997 video game)", "Banjo-Kazooie",
    "Mass Effect (video game)", "Final Fantasy X", "Day of the Tentacle", "Pokémon Red and Blue",
    "The Legend of Zelda: The Wind Waker", "Soulcalibur II", "Sonic the Hedgehog (1991 video game)",
    "Street Fighter II", "Super Metroid", "The Legend of Zelda: Ocarina of Time", "Super Mario 64",
    "Final Fantasy VII", "Crash Bandicoot (video game)", "Spyro the Dragon (video game)", "Grim Fandango",
    "Half-Life (video game)", "Deus Ex (video game)", "Doom (1993 video game)", "StarCraft (video game)",
    "Shenmue (video game)", "Jet Set Radio", "Gears of War (video game)", "Perfect Dark", "Silent Hill 2",
    "Ico", "Shadow of the Colossus", "Metroid Prime (video game)", "Kingdom Hearts (video game)",
    "Psychonauts", "Onimusha: Dawn of Dreams", "Legacy of Kain: Soul Reaver 2", "Sonic Adventure 2",
    "Fable II", "Halo 2",
]

BEST_SELLER_LISTS = [
    "List of best-selling Nintendo Entertainment System video games",
    "List of best-selling Super Nintendo Entertainment System video games",
    "List of best-selling Nintendo 64 video games",
    "List of best-selling GameCube video games",
    "List of best-selling Wii video games",
    "List of best-selling Game Boy video games",
    "List of best-selling Game Boy Advance video games",
    "List of best-selling Nintendo DS video games",
    "List of best-selling PlayStation video games",
    "List of best-selling PlayStation 2 video games",
    "List of best-selling PlayStation 3 video games",
    "List of best-selling PlayStation Portable video games",
    "List of best-selling Xbox video games",
    "List of best-selling Xbox 360 video games",
    "List of best-selling Sega Genesis video games",
    "List of best-selling Dreamcast video games",
    "List of best-selling PC games",
]
TOPUP_TARGET = 300
TOPUP_MAX_YEAR = 2009

HEADERS = {
    "works.csv": ["work", "title", "year", "orig_platforms", "mobygames_id", "source"],
    "releases.csv": ["release", "title", "kind", "year", "source"],
    "release_of.csv": ["release", "work", "via", "source"],
    "derived.csv": ["work", "from_work", "kind", "source"],
    "runs_on.csv": ["release", "platform", "mode", "from", "until", "source"],
    "sells.csv": ["store", "release", "from", "until", "source"],
}


# --------------------------------------------------------------------------------------------- HTTP (patient)
def patient(fn, *args, **kwargs):
    """Call a common.* fetcher, waiting out 429s (the Wikimedia edge limit is shared by our parallel harvesters)."""
    for attempt in range(30):
        try:
            return fn(*args, **kwargs)
        except requests.HTTPError as e:
            r = e.response
            if r is not None and r.status_code in (429, 502, 503, 504):
                wait = r.headers.get("retry-after")
                time.sleep(max(20, int(wait) + 2 if wait and wait.isdigit() else 30))
                continue
            raise
        except requests.ConnectionError:
            time.sleep(30)
    raise RuntimeError(f"gave up after repeated 429s: {fn.__name__} {args[:1]}")


def wd(params: dict) -> dict:
    return patient(common.get, WD_API, {**params, "format": "json"}, min_interval=1.5)


def wp(params: dict) -> dict:
    return patient(common.get, WP_API, {**params, "format": "json", "formatversion": "2"}, min_interval=1.0)


_ENT: dict[str, dict] = {}
# Compact per-QID store (only the fields the harvesters read), so a run whose batches differ from an earlier run's
# does not refetch. Seeded once from the raw wbgetentities responses already in data/raw/http/.
COMPACT_FILE = common.RAW / "wikidata" / "entities.jsonl"
KEEP_PROPS = ("P31", "P400", "P577", "P144", "P4969", "P5059", "P527", "P361", "P1733", "P2725", "P12727", "P11688",
              "P179")
_compact_loaded = [False]


def _compact(e: dict) -> dict:
    claims = {}
    for p in KEEP_PROPS:
        cs = []
        for c in e.get("claims", {}).get(p, []):
            cc = {"rank": c.get("rank"), "mainsnak": {"datavalue": c["mainsnak"].get("datavalue")} if
                  c["mainsnak"].get("datavalue") else {}}
            if p == "P577" and c.get("qualifiers", {}).get("P400"):
                cc["qualifiers"] = {"P400": [{"datavalue": q.get("datavalue")} for q in c["qualifiers"]["P400"]
                                             if q.get("datavalue")]}
            cs.append(cc)
        if cs:
            claims[p] = cs
    return {"id": e.get("id"), "labels": e.get("labels", {}), "descriptions": e.get("descriptions", {}),
            "sitelinks": e.get("sitelinks", {}), "claims": claims}


def _load_compact() -> None:
    if _compact_loaded[0]:
        return
    _compact_loaded[0] = True
    if not COMPACT_FILE.exists():
        COMPACT_FILE.parent.mkdir(parents=True, exist_ok=True)
        with COMPACT_FILE.open("w", encoding="utf-8") as out:
            for path in (common.RAW / "http").glob("*"):
                with path.open(encoding="utf-8") as f:
                    if f.read(11) != '{"entities"':
                        continue
                try:
                    d = json.loads(path.read_text(encoding="utf-8"))
                except ValueError:
                    continue
                for e in d.get("entities", {}).values():
                    # only full fetches made by this module (they ask for descriptions)
                    if "missing" not in e and "descriptions" in e and "claims" in e:
                        out.write(json.dumps(_compact(e), ensure_ascii=False) + "\n")
    with COMPACT_FILE.open(encoding="utf-8") as f:
        for line in f:
            e = json.loads(line)
            _ENT.setdefault(e["id"], e)


def entities(qids) -> dict[str, dict]:
    """Entity JSON (labels, descriptions, claims, enwiki sitelink), memoised; batches of 50, each cached on disk."""
    _load_compact()
    need = sorted({q for q in qids if q and q not in _ENT}, key=lambda q: int(q[1:]))
    with COMPACT_FILE.open("a", encoding="utf-8") as out:
        for i in range(0, len(need), 50):
            batch = need[i:i + 50]
            d = wd({"action": "wbgetentities", "ids": "|".join(batch),
                    "props": "labels|descriptions|claims|sitelinks", "languages": "en|mul", "sitefilter": "enwiki"})
            for q, e in d.get("entities", {}).items():
                if "missing" in e:
                    continue
                _ENT[q] = e
                out.write(json.dumps(_compact(e), ensure_ascii=False) + "\n")
                if e.get("id") and e["id"] != q:  # redirect
                    _ENT[e["id"]] = e
    return {q: _ENT[q] for q in qids if q in _ENT}


def search_statements(expr: str, limit: int = 500) -> list[str]:
    """QIDs matching a CirrusSearch haswbstatement expression (paged)."""
    out, offset = [], 0
    while True:
        d = wd({"action": "query", "list": "search", "srsearch": expr, "srlimit": min(limit, 500),
                "sroffset": offset, "srnamespace": 0, "srprop": ""})
        if "error" in d:
            raise ValueError(f"search error for {expr[:80]}: {d['error'].get('info')}")
        out += [x["title"] for x in d["query"]["search"]]
        cont = d.get("continue", {}).get("sroffset")
        if not cont or len(out) >= limit:
            return out
        offset = cont


def sparql(query: str) -> list[dict]:
    """WDQS SELECT, paced at one query a minute (its outage rule) and cached like every other GET."""
    d = patient(common.get, "https://query.wikidata.org/sparql", {"query": query, "format": "json"},
                min_interval=60.0)
    return d["results"]["bindings"]


BACKLINK_FILE = common.RAW / "wikidata" / "backlinks.json"
MAX_EXPR = 280  # CirrusSearch refuses queries over 300 characters


def backlinks_many(qids, props=("P144", "P5059", "P4969", "P527")) -> dict[str, list[str]]:
    """For each QID, the items that point at it through any of `props`.

    Several QIDs share one paced search (`haswbstatement:P144=Q1|P527=Q1|P144=Q2|...`); the hits are then read
    (entity JSON, cached) to see which QID each one points at. Results persist in data/raw/wikidata/backlinks.json."""
    key = ",".join(props)
    store = json.loads(BACKLINK_FILE.read_text(encoding="utf-8")) if BACKLINK_FILE.exists() else {}
    done = store.setdefault(key, {})
    need = [q for q in dict.fromkeys(qids) if q not in done]
    chunks, cur = [], []
    for q in need:
        trial = cur + [q]
        if len("haswbstatement:" + "|".join(f"{p}={x}" for x in trial for p in props)) > MAX_EXPR and cur:
            chunks.append(cur)
            cur = [q]
        else:
            cur = trial
    if cur:
        chunks.append(cur)
    sparql_ok = True
    for i in range(0, len(need), 200):  # one paced WDQS query per 200 QIDs; CirrusSearch below is the fallback
        part = need[i:i + 200]
        try:
            rows = sparql("SELECT ?item ?seed WHERE { VALUES ?seed { " + " ".join(f"wd:{q}" for q in part) +
                          " } VALUES ?p { " + " ".join(f"wdt:{p}" for p in props) + " } ?item ?p ?seed }")
        except Exception as e:  # noqa: BLE001 - WDQS is flaky; fall back to CirrusSearch
            print(f"  WDQS failed ({e}); falling back to CirrusSearch", flush=True)
            sparql_ok = False
            break
        for q in part:
            done[q] = []
        for r in rows:
            item, seed = r["item"]["value"].rsplit("/", 1)[-1], r["seed"]["value"].rsplit("/", 1)[-1]
            if re.fullmatch(r"Q\d+", item) and item not in done[seed]:
                done[seed].append(item)
        BACKLINK_FILE.parent.mkdir(parents=True, exist_ok=True)
        BACKLINK_FILE.write_text(json.dumps(store, sort_keys=True), encoding="utf-8")
        print(f"  backlinks (WDQS) {min(i + 200, len(need))}/{len(need)}", flush=True)
    if sparql_ok:
        chunks = []
    for i, chunk in enumerate(chunks):
        hits = search_statements("haswbstatement:" + "|".join(f"{p}={x}" for x in chunk for p in props), limit=5000)
        ents = entities(hits)
        for q in chunk:
            done[q] = [h for h in hits if h in ents and any(q in claim_ids(ents[h], p) for p in props)]
        if i % 20 == 19 or i == len(chunks) - 1:
            BACKLINK_FILE.parent.mkdir(parents=True, exist_ok=True)
            BACKLINK_FILE.write_text(json.dumps(store, sort_keys=True), encoding="utf-8")
            print(f"  backlinks {i + 1}/{len(chunks)} searches", flush=True)
    return {q: done.get(q, []) for q in qids}


def qids_for_titles(titles: list[str]) -> dict[str, str]:
    return patient(common.qids_for_titles, titles)


def wikitext(title: str) -> tuple[str, int] | None:
    try:
        return patient(common.wikitext, title)
    except (KeyError, IndexError):
        return None


# --------------------------------------------------------------------------------------------- claim helpers
def _rank_ok(c):
    return c.get("rank") != "deprecated"


def claim_ids(e: dict, prop: str) -> list[str]:
    out = []
    for c in e.get("claims", {}).get(prop, []):
        v = c["mainsnak"].get("datavalue", {}).get("value")
        if _rank_ok(c) and isinstance(v, dict) and "id" in v:
            out.append(v["id"])
    return out


def claim_strs(e: dict, prop: str) -> list[str]:
    out = []
    for c in e.get("claims", {}).get(prop, []):
        v = c["mainsnak"].get("datavalue", {}).get("value")
        if _rank_ok(c) and isinstance(v, str):
            out.append(v)
    return out


def label(e: dict) -> str:
    lab = e.get("labels", {})
    return (lab.get("en") or lab.get("mul") or {}).get("value", "")


def description(e: dict) -> str:
    return e.get("descriptions", {}).get("en", {}).get("value", "")


def enwiki_title(e: dict) -> str | None:
    return e.get("sitelinks", {}).get("enwiki", {}).get("title")


def pub_dates(e: dict) -> list[tuple[str, int, list[str]]]:
    """P577 values as (YYYY-MM-DD or partial, precision, [platform QIDs from P400 qualifiers])."""
    out = []
    for c in e.get("claims", {}).get("P577", []):
        v = c["mainsnak"].get("datavalue", {}).get("value")
        if not _rank_ok(c) or not isinstance(v, dict) or "time" not in v:
            continue
        t, prec = v["time"], v.get("precision", 9)
        m = re.match(r"([+-])(\d+)-(\d\d)-(\d\d)", t)
        if not m or m.group(1) == "-":
            continue
        y, mo, d = m.group(2).zfill(4), m.group(3), m.group(4)
        date = f"{y}-{mo}-{d}" if prec >= 11 else (f"{y}-{mo}" if prec == 10 else y)
        plats = [q["datavalue"]["value"]["id"] for q in c.get("qualifiers", {}).get("P400", [])
                 if q.get("datavalue")]
        out.append((date, prec, plats))
    return out


def year(e: dict) -> str:
    ys = [int(d[:4]) for d, prec, _ in pub_dates(e) if prec >= 9]
    return str(min(ys)) if ys else ""


# --------------------------------------------------------------------------------------------- platforms
def platform_map() -> dict[str, str]:
    data = yaml.safe_load((ROOT / "data" / "curated" / "platforms.yaml").read_text(encoding="utf-8"))
    m = {v["qid"]: k for k, v in data["platforms"].items() if v.get("qid")}
    for q, k in PLATFORM_ALIASES.items():
        m.setdefault(q, k)
    return m


def current_platforms() -> set[str]:
    data = yaml.safe_load((ROOT / "data" / "curated" / "platforms.yaml").read_text(encoding="utf-8"))
    return {k for k, v in data["platforms"].items() if v.get("current")}


def platforms_of(e: dict, pmap: dict[str, str]) -> list[str]:
    seen = []
    for q in claim_ids(e, "P400"):
        p = pmap.get(q)
        if p and p not in seen:
            seen.append(p)
    return seen


def platform_first_dates(e: dict, pmap: dict[str, str]) -> dict[str, str]:
    """Earliest day-precision P577 per our platform, where P577 carries a P400 qualifier."""
    out: dict[str, str] = {}
    for date, prec, plats in pub_dates(e):
        if prec < 11:
            continue
        for q in plats:
            p = pmap.get(q)
            if p and (p not in out or date < out[p]):
                out[p] = date
    return out


# Launch year of each platform (North America/Japan, whichever came first): a platform launched after a game's first
# release cannot be one of its original platforms.
LAUNCH = {"nes": 1983, "snes": 1990, "n64": 1996, "gamecube": 2001, "wii": 2006, "wiiu": 2012, "switch": 2017,
          "switch2": 2025, "gb": 1989, "gbc": 1998, "gba": 2001, "ds": 2004, "3ds": 2011, "virtualboy": 1995,
          "ps1": 1994, "ps2": 2000, "ps3": 2006, "ps4": 2013, "ps5": 2020, "psp": 2004, "vita": 2011, "xbox": 2001,
          "xbox360": 2005, "xboxone": 2013, "xboxseries": 2020, "pc": 1985, "mac": 1984, "linux": 1991,
          "genesis": 1988, "mastersystem": 1985, "saturn": 1994, "dreamcast": 1998, "gamegear": 1990, "arcade": 1971,
          "c64": 1982, "dos": 1981}


def original_platforms(e: dict, pmap: dict[str, str]) -> list[str]:
    """Best guess at the platforms of the first release.

    Wikidata folds later ports into the original item's P400 (Red Dead Redemption lists PS4 and Switch), so: take the
    earliest P577 year; a platform is original if its own platform-qualified date is in that year, or if it has no
    qualified date, an unqualified date exists in that year, and the platform had launched by then. If nothing
    qualifies, every mapped P400 platform is returned."""
    plats = platforms_of(e, pmap)
    dates = [(int(d[:4]), [pmap.get(q) for q in ps]) for d, prec, ps in pub_dates(e) if prec >= 9]
    if not dates:
        return plats
    first = min(y for y, _ in dates)
    qualified: dict[str, int] = {}
    for y, ps in dates:
        for p in ps:
            if p:
                qualified[p] = min(y, qualified.get(p, y))
    unqualified_first = any(y == first and not ps for y, ps in dates)
    orig = [p for p in plats if qualified.get(p) == first or
            (p not in qualified and unqualified_first and LAUNCH.get(p, 0) <= first)]
    return orig or plats


# --------------------------------------------------------------------------------------------- classification
_CLASS_LABELS: dict[str, str] = {}


def class_labels(qids) -> dict[str, str]:
    need = [q for q in set(qids) if q not in _CLASS_LABELS]
    for q, e in entities(need).items():
        _CLASS_LABELS[q] = label(e).lower()
    for q in need:
        _CLASS_LABELS.setdefault(q, "")
    return {q: _CLASS_LABELS.get(q, "") for q in qids}


_NOT_GAME = ("series", "franchise", "character", "console", "engine", "genre", "soundtrack", "platform", "system",
             "award", "company", "developer", "publisher", "magazine", "film", "novel", "television", "album",
             "expansion", "downloadable content", "mod ", "tournament", "website", "board game", "card game",
             "tabletop", "role-playing game system")


def is_video_game(e: dict) -> bool:
    p31 = claim_ids(e, "P31")
    if VIDEO_GAME in p31 or REMASTER in p31:
        return True
    labs = class_labels(p31)
    return any("video game" in l and not any(b in l for b in _NOT_GAME) for l in labs.values())


def is_compilation(e: dict) -> bool:
    p31 = claim_ids(e, "P31")
    if COMPILATION in p31:
        return True
    return any("compilation" in l and "series" not in l for l in class_labels(p31).values())


def derivative_kind(e: dict, original: dict | None = None) -> str:
    """remaster / remake / port from the derivative item's own P31 classes, then its English description, then its
    title ("Remastered", "HD", or the same title as the original released later = remake); else "derivative"."""
    labs = " ".join(class_labels(claim_ids(e, "P31")).values())
    for text in (labs, description(e).lower()):
        for kind in ("remaster", "remake", "port"):
            if re.search(rf"\b{kind}", text):
                return kind
    title = label(e)
    if re.search(r"\bremaster(ed)?\b|\bHD\b", title, re.I):
        return "remaster"
    if original is not None:
        norm = lambda t: re.sub(r"[^a-z0-9]+", "", t.lower())
        y1, y0 = year(e), year(original)
        if norm(title) == norm(label(original)) and y1 and y0 and int(y1) > int(y0) + 2:
            return "remake"
    return "derivative"


# --------------------------------------------------------------------------------------------- seeds
def other_harvester_qids(name: str = "works.csv", column: str = "work") -> set[str]:
    out = set()
    for path in SOURCES.glob(f"*/{name}"):
        if path.parent.name == HARVESTER:
            continue
        with path.open(encoding="utf-8") as f:
            for row in csv.DictReader(f):
                w = (row.get(column) or "").strip()
                if re.fullmatch(r"Q\d+", w):
                    out.add(w)
    return out


_ITALIC_LINK = re.compile(r"''\s*\[\[([^\]|#]+)(?:#[^\]|]*)?(?:\|[^\]]*)?\]\]")


def best_seller_titles(stats: Counter) -> list[list[str]]:
    """Per list page, the games in table order (first italic wikilink of each table row)."""
    per_list = []
    for page in BEST_SELLER_LISTS:
        got = wikitext(page)
        if not got:
            stats["topup list missing"] += 1
            continue
        text, _rev = got
        titles = []
        for row in re.split(r"\n\|-", text):
            m = _ITALIC_LINK.search(row)
            if m:
                t = m.group(1).strip()
                if t and t not in titles:
                    titles.append(t)
        stats["topup lists read"] += 1
        per_list.append(titles)
    return per_list


def topup_seeds(stats: Counter) -> list[str]:
    per_list = best_seller_titles(stats)
    allt = sorted({t for ts in per_list for t in ts})
    tq = qids_for_titles(allt)
    stats["topup titles read"] = len(allt)
    stats["topup titles without QID"] = sum(1 for t in allt if t not in tq)
    ents = entities(sorted(set(tq.values())))
    ok_lists = []
    for ts in per_list:
        keep = []
        for t in ts:
            q = tq.get(t)
            e = ents.get(q) if q else None
            if not e or not is_video_game(e):
                continue
            y = year(e)
            if y and int(y) <= TOPUP_MAX_YEAR:
                keep.append(q)
        ok_lists.append(keep)
    chosen: list[str] = []
    i = 0
    while len(chosen) < TOPUP_TARGET and any(i < len(l) for l in ok_lists):  # round-robin across platforms
        for l in ok_lists:
            if i < len(l) and l[i] not in chosen and len(chosen) < TOPUP_TARGET:
                chosen.append(l[i])
        i += 1
    return chosen


def seed_set(stats: Counter) -> tuple[list[str], dict[str, str]]:
    """All seed QIDs, plus the test-set title -> QID map."""
    seeds: dict[str, None] = {}
    test = qids_for_titles(TEST_SET)
    stats["test set titles"] = len(TEST_SET)
    stats["test set titles without QID"] = sum(1 for t in TEST_SET if t not in test)
    for t in TEST_SET:
        if t in test:
            seeds[test[t]] = None
    other = other_harvester_qids()
    stats["seeds from other harvesters"] = len(other)
    for q in sorted(other, key=lambda q: int(q[1:])):
        seeds[q] = None
    top = topup_seeds(stats)
    stats["top-up seeds"] = len(top)
    for q in top:
        seeds[q] = None
    return list(seeds), {t: test[t] for t in TEST_SET if t in test}


# --------------------------------------------------------------------------------------------- neighbours
def backlinks(q: str) -> list[str]:
    """Items that point at q through P144, P5059, P4969 or P527."""
    return backlinks_many([q])[q]


def derived_edges(seeds: list[str], extra: list[str], stats: Counter) -> list[tuple[str, str, str]]:
    """(derivative, original, how) edges among video games: both directions around each seed, forward claims only
    for the extra works (compilation parts and other harvesters' release_of works)."""
    edges: set[tuple[str, str, str]] = set()
    seed_ents = entities(list(dict.fromkeys(seeds + extra)))
    back = backlinks_many(seeds)
    every = set(seeds)
    for q, e in seed_ents.items():
        every.update(claim_ids(e, "P4969") + claim_ids(e, "P144") + claim_ids(e, "P5059"))
        every.update(back.get(q, []))
    ents = entities(sorted(every))
    for q, e in seed_ents.items():
        for d in claim_ids(e, "P4969"):
            edges.add((d, q, "P4969"))
        for o in claim_ids(e, "P144"):
            edges.add((q, o, "P144"))
        for o in claim_ids(e, "P5059"):
            edges.add((q, o, "P5059"))
        for b in back.get(q, []):
            be = ents.get(b)
            if not be:
                continue
            if q in claim_ids(be, "P144"):
                edges.add((b, q, "P144"))
            if q in claim_ids(be, "P5059"):
                edges.add((b, q, "P5059"))
            if q in claim_ids(be, "P4969"):
                edges.add((q, b, "P4969"))
    out = []
    for d, o, how in sorted(edges):
        de, oe = ents.get(d), ents.get(o)
        if d == o or not de or not oe:
            stats["derived skipped: missing item"] += 1
        elif not is_video_game(de) or not is_video_game(oe):
            stats["derived skipped: not both video games"] += 1
        elif is_compilation(de) or is_compilation(oe):
            stats["derived skipped: compilation (handled by compilations.py)"] += 1
        else:
            out.append((d, o, how))
    return out


# --------------------------------------------------------------------------------------------- main
def harvest() -> dict:
    stats: Counter = Counter()
    pmap = platform_map()
    seeds, test = seed_set(stats)
    extra = sorted(other_harvester_qids("release_of.csv") - set(seeds), key=lambda q: int(q[1:]))
    stats["extra works from other harvesters' release_of.csv (forward claims only)"] = len(extra)
    print(f"seeds: {len(seeds)}, extra: {len(extra)}", flush=True)
    edges = derived_edges(seeds, extra, stats)

    works: dict[str, dict] = {}
    derived_rows, releases, release_of, runs_on = [], {}, [], []
    deriv_kind: dict[str, str] = {}
    for d, o, how in edges:
        kind = derivative_kind(_ENT[d], _ENT.get(o))
        derived_rows.append({"work": d, "from_work": o, "kind": kind, "source": d if how != "P4969" else o})
        if kind in ("remaster", "remake"):
            deriv_kind[d] = kind
    # de-duplicate derived rows (the same pair can be stated through two properties)
    seen, uniq = set(), []
    for r in derived_rows:
        k = (r["work"], r["from_work"])
        if k not in seen:
            seen.add(k)
            uniq.append(r)
    derived_rows = uniq

    all_works = list(dict.fromkeys(seeds + extra + [r["work"] for r in derived_rows] + [r["from_work"] for r in derived_rows]))
    ents = entities(all_works)
    for q in all_works:
        e = ents.get(q)
        if not e:
            stats["works skipped: missing item"] += 1
            continue
        if not is_video_game(e) or is_compilation(e):
            stats["works skipped: not a single video game"] += 1
            continue
        title = label(e)
        if not title:
            stats["works skipped: no en/mul label"] += 1
            continue
        moby = claim_strs(e, "P11688")
        orig = original_platforms(e, pmap)
        works[q] = {"work": q, "title": title, "year": year(e), "orig_platforms": ";".join(orig),
                    "mobygames_id": moby[0] if moby else "", "source": q}
        dates = platform_first_dates(e, pmap)
        plats = platforms_of(e, pmap)
        if q in deriv_kind:  # a remaster/remake is its own product: release key = its QID
            releases[q] = {"release": q, "title": title, "kind": deriv_kind[q], "year": year(e), "source": q}
            release_of.append({"release": q, "work": q, "via": "direct", "source": q})
            for p in plats:
                runs_on.append({"release": q, "platform": p, "mode": "native", "from": dates.get(p, ""),
                                "until": "", "source": q})
        else:  # original and ports folded into P400: <work>@<platform>
            for p in plats:
                rk = f"{q}@{p}"
                kind = "original" if p in orig else "port"
                y = dates.get(p, "")[:4] or (works[q]["year"] if kind == "original" else "")
                releases[rk] = {"release": rk, "title": title, "kind": kind, "year": y, "source": q}
                release_of.append({"release": rk, "work": q, "via": "direct", "source": q})
                runs_on.append({"release": rk, "platform": p, "mode": "native", "from": dates.get(p, ""),
                                "until": "", "source": q})
        if not plats:
            stats["works without a mapped P400 platform"] += 1
    derived_rows = [r for r in derived_rows if r["work"] in works and r["from_work"] in works]

    write_csv(HARVESTER, "works.csv", HEADERS["works.csv"], list(works.values()))
    write_csv(HARVESTER, "derived.csv", HEADERS["derived.csv"], derived_rows)
    write_csv(HARVESTER, "releases.csv", HEADERS["releases.csv"], list(releases.values()))
    write_csv(HARVESTER, "release_of.csv", HEADERS["release_of.csv"], release_of)
    write_csv(HARVESTER, "runs_on.csv", HEADERS["runs_on.csv"], runs_on)

    counts = {"works.csv": len(works), "derived.csv": len(derived_rows), "releases.csv": len(releases),
              "release_of.csv": len(release_of), "runs_on.csv": len(runs_on)}
    kinds = Counter(r["kind"] for r in derived_rows)
    rkinds = Counter(r["kind"] for r in releases.values())
    checks = must_pass(works, derived_rows, test)
    write_report(stats, counts, kinds, rkinds, checks, len(seeds))
    return {"counts": counts, "checks": checks, "stats": stats}


def must_pass(works, derived_rows, test) -> list[tuple[str, bool, str]]:
    out = []
    q2 = test.get("Quake II")
    hits = [r for r in derived_rows if r["from_work"] == q2]
    rem = [r for r in hits if works.get(r["work"], {}).get("year", "") >= "2023"]
    out.append(("Quake II -> 2023 remaster derived edge", bool(rem),
                "; ".join(f"{r['work']} {works[r['work']]['title']} ({works[r['work']]['year']}, {r['kind']})"
                          for r in hits) or
                "no derived rows from Quake II: Wikidata has no separate item for the 2023 Nightdive release; it is "
                "folded into Q737103 (P400 lists Switch; Steam app 2320 now sells it), so the graph reaches it as a "
                "port/store sale of the original, not as a remaster"))
    missing = [t for t in TEST_SET if t not in test]
    out.append(("test set resolved to QIDs", not missing, f"{len(test)}/{len(TEST_SET)}; missing: {missing}"))
    return out


def write_report(stats, counts, kinds, rkinds, checks, nseeds):
    lines = ["# Wikidata core harvester report", "",
             f"Run: {time.strftime('%Y-%m-%d')}. Source: Wikidata (CC0): entity JSON via wbgetentities; backward links "
             "(P144|P5059|P4969|P527) via WDQS SPARQL, paced one query a minute (CirrusSearch `haswbstatement` as "
             "fallback); seed top-up from enwiki best-seller lists.", "",
             "## Rows written", ""]
    lines += [f"- `{k}`: {v}" for k, v in counts.items()]
    lines += ["", f"Derived kinds: {dict(kinds)}", "", f"Release kinds: {dict(rkinds)}", "",
              "## Rows read and skipped", "", f"- seeds: {nseeds}"]
    lines += [f"- {k}: {v}" for k, v in sorted(stats.items())]
    lines += ["", "## Must-pass checks", ""]
    lines += [f"- [{'PASS' if ok else 'FAIL'}] {name}: {detail}" for name, ok, detail in checks]
    lines += ["", "## Notes", "",
              "- `orig_platforms` is a heuristic: platforms whose platform-qualified P577 is in the first release "
              "year, or (with an unqualified first-year date) platforms without a qualified date that had launched "
              "by then. Wikidata folds ports into the original item, so this can still over-include a platform.",
              "- Other P400 platforms become `<work>@<platform>` releases of kind `port`; remasters and remakes "
              "with their own item are releases keyed by their QID.",
              "- Derived `kind` comes from the derivative item's P31 classes, then its English description, then its "
              "title (\"Remastered\"/\"HD\" = remaster; same title as the original, 3+ years later = remake); "
              "otherwise `derivative` (spin-offs, enhanced versions, sequels stated as P144).",
              "- Derived `source` is the item that states the edge (P144/P5059 on the derivative, P4969 on the "
              "original).", ""]
    (SOURCES / HARVESTER / "report.md").write_text("\n".join(lines), encoding="utf-8", newline="\n")


def main():
    res = harvest()
    print("rows:", res["counts"])
    for name, ok, detail in res["checks"]:
        print(f"[{'PASS' if ok else 'FAIL'}] {name}: {detail}")


if __name__ == "__main__":
    main()
