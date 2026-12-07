"""Coverage harvester: the notable games the seed-based harvesters miss, compilation contents (including contents a
later edition or update added) and remaster/port/edition links for releases on current platforms.

Why games were missing: `wikidata.py` starts from seeds (the other harvesters' QIDs, a 46-game test set and 300
pre-2010 best sellers) and only follows derivative links out of them, so a game that no store/catalogue harvester and
no best-seller list named (Chibi-Robo!, Scott Pilgrim vs. the World: The Game) never entered the graph.

Selection rule here (stated in report.md): every Wikidata item that
  1. is a video game (P31 video game, or a class whose label says "video game" and is not a series/expansion/...),
  2. has an English Wikipedia article (the notability threshold), and
  3. lists at least one platform we model in P400 (data/curated/platforms.yaml),
becomes a work, with one `<QID>@<platform>` release per modelled P400 platform, exactly as `wikidata.py` writes
them. Works already in another source's works.csv keep that source's row; a work that a later source added (a
catalogue naming a QID after the Wikidata harvest ran) gets the `<QID>@<platform>` releases it lacks.

Compilations: every compilation on a current platform (P31 compilation, or a game whose P527 lists two or more
games, or whose enwiki lead says it is a compilation/collection of two or more linked games) gets its contents from
Wikidata P527/P361 and from its enwiki article (lead sentence, then the compilations harvester's table/list parse),
each cited with an `oldid` permalink. Games that the article says a later edition or update added are written as a
dated release `<QID>+<YYYY-MM-DD>` of that compilation (RUNS_ON `from` = the date the article gives), so an as-of
question before that date does not see them.

Derived links (releases on current platforms): Wikidata P144 based on, P4969 derivative work, P8646 expansion of,
P5059 modified version of and P629 edition of, plus the enwiki lead ("is a high-definition remaster of ''X''", "is a
port of", "is a remake of", "is an enhanced version of"). Kind = remaster / port / remake / edition / compilation /
expansion / derivative; only pairs no other source already states are written. Missing current platforms (Wikidata
P400 lacks Xbox One for Final Fantasy X/X-2 HD Remaster) come from the article's infobox, with the infobox date
(no date on Switch 2 / PS5 / Xbox Series = skipped, as it is often only backward compatibility; "PC" before 1995 =
DOS, skipped).

Wrong contents in other sources (a "game" inside a compilation that Wikidata says is a mechanic or a term, plus
WRONG_HAND) are listed in wrong_contents.csv and deleted from those sources with --remove-wrong.

Store listings for the new console releases: --stores runs the msstore/psstore/eshop decision code (as editions.py
does) and writes sells.csv / not_listed.csv; --only=ms|ps|eshop lets the three stores run as parallel processes.

Network: WDQS (POST, paced, results cached under data/raw/coverage/), enwiki API (section 0 or full text, 50 pages a
request, compact cache data/raw/coverage/wp.jsonl). Nothing is written to the shared Wikidata caches.

    python -I -m playable.harvest.coverage                       # works, compilations, links (cached after a first run)
    python -I -m playable.harvest.coverage --remove-wrong        # delete wrong_contents.csv rows from other sources
    python -I -m playable.harvest.coverage --stores --only=ps    # one store's checks (cache only), per store
    python -I -m playable.harvest.coverage --stores              # write sells.csv / not_listed.csv from the caches
"""
from __future__ import annotations

import csv
import gzip
import hashlib
import json
import re
import sys
import time
import urllib.parse
from collections import Counter, defaultdict
from datetime import date

import mwparserfromhell
import requests

from . import common
from .common import SOURCES, write_csv
from .compilations import parse_article
from .wikidata import (COMPILATION, HEADERS, REMASTER, VIDEO_GAME, _NOT_GAME, derivative_kind, label,
                       original_platforms, platform_first_dates, platform_map, platforms_of, year)

H = "coverage"
RAW = common.RAW / "coverage"
CURRENT = ["switch", "switch2", "ps4", "ps5", "xboxone", "xboxseries", "pc"]
TODAY = date.today().isoformat()
WD = "https://www.wikidata.org/wiki/"
EDITION_CLASS = "Q60997816"
REMAKE_CLASS = "Q4393107"
LINK_PROPS = ["P144", "P4969", "P8646", "P5059", "P629", "P527", "P361"]

_s = requests.Session()
_s.headers["User-Agent"] = common.UA
_last = {"wdqs": 0.0, "wp": 0.0}


def log(*a):
    print(*a, flush=True)


# --------------------------------------------------------------------------------------------- HTTP
def _patient(fn):
    for attempt in range(40):
        try:
            r = fn()
        except (requests.ConnectionError, requests.Timeout) as e:
            log(f"    network: {type(e).__name__}; waiting 30 s")
            time.sleep(30)
            continue
        if r.status_code in (429, 500, 502, 503, 504):
            wait = r.headers.get("retry-after")
            wait = int(wait) + 2 if wait and wait.isdigit() else min(120, 20 + 10 * attempt)
            log(f"    HTTP {r.status_code}; waiting {wait} s")
            time.sleep(wait)
            continue
        r.raise_for_status()
        return r
    raise RuntimeError("gave up after repeated errors")


def sparql(query: str, *, gap: float = 6.0) -> list[dict]:
    """WDQS SELECT by POST; results cached by query hash (gzip JSON) under data/raw/coverage/wdqs/."""
    key = hashlib.sha1(query.encode()).hexdigest()
    path = RAW / "wdqs" / f"{key}.json.gz"
    if path.exists():
        return json.loads(gzip.decompress(path.read_bytes()))
    wait = gap - (time.monotonic() - _last["wdqs"])
    if wait > 0:
        time.sleep(wait)

    def go():
        return _s.post("https://query.wikidata.org/sparql", data={"query": query},
                       headers={"Accept": "application/sparql-results+json"}, timeout=180)
    r = _patient(go)
    _last["wdqs"] = time.monotonic()
    rows = r.json()["results"]["bindings"]
    out = [{k: v["value"].rsplit("/", 1)[-1] if v["type"] == "uri" else v["value"] for k, v in row.items()}
           for row in rows]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(gzip.compress(json.dumps(out, ensure_ascii=False).encode()))
    return out


def wp_api(params: dict) -> dict:
    wait = 1.5 - (time.monotonic() - _last["wp"])
    if wait > 0:
        time.sleep(wait)

    def go():
        return _s.get("https://en.wikipedia.org/w/api.php",
                      params={**params, "format": "json", "formatversion": "2"}, timeout=120)
    r = _patient(go)
    _last["wp"] = time.monotonic()
    return r.json()


WP_FILE = RAW / "wp.jsonl"
_WP: dict[tuple[str, str], dict] = {}


def _wp_load():
    if _WP or not WP_FILE.exists():
        return
    with WP_FILE.open(encoding="utf-8") as f:
        for line in f:
            d = json.loads(line)
            _WP[(d["mode"], d["asked"])] = d


def pages(titles: list[str], mode: str = "lead") -> dict[str, dict]:
    """asked title -> {title, rev, text, item} for existing enwiki pages; mode 'lead' = section 0, 'full' = whole page.
    Cached in data/raw/coverage/wp.jsonl (one line per asked title, missing pages too)."""
    _wp_load()
    need = [t for t in dict.fromkeys(titles) if (mode, t) not in _WP]
    per = 50 if mode == "lead" else 10
    WP_FILE.parent.mkdir(parents=True, exist_ok=True)
    with WP_FILE.open("a", encoding="utf-8", newline="\n") as out:
        for i in range(0, len(need), per):
            batch = need[i:i + per]
            params = {"action": "query", "prop": "revisions|pageprops", "rvprop": "content|ids", "rvslots": "main",
                      "ppprop": "wikibase_item", "redirects": "1", "titles": "|".join(batch)}
            if mode == "lead":
                params["rvsection"] = "0"
            got: dict[str, dict] = {}
            while True:
                d = wp_api(params)
                q = d.get("query", {})
                alias = {}
                frag = {}
                for kind in ("normalized", "redirects"):
                    for x in q.get(kind, []):
                        alias.setdefault(x["to"], []).append(x["from"])
                        for y in alias.get(x["from"], []):
                            alias[x["to"]].append(y)
                        if x.get("tofragment"):
                            frag[x["from"]] = x["tofragment"]
                            for y in alias.get(x["from"], []):
                                frag[y] = x["tofragment"]
                for p in q.get("pages", []):
                    if p.get("missing") or not p.get("revisions"):
                        continue
                    rev = p["revisions"][0]
                    rec = {"title": p["title"], "rev": rev["revid"], "text": rev["slots"]["main"].get("content", ""),
                           "item": p.get("pageprops", {}).get("wikibase_item", "")}
                    for a in [p["title"]] + alias.get(p["title"], []):
                        got[a] = {**rec, "redirected": a != p["title"], "fragment": frag.get(a, "")}
                cont = d.get("continue")
                if not cont or "rvcontinue" not in cont:
                    break
                params = {**params, **cont}
            for t in batch:
                rec = got.get(t) or {"title": "", "rev": 0, "text": "", "item": ""}
                rec = {"mode": mode, "asked": t, **rec}
                if mode == "lead":
                    rec["text"] = trim_lead(rec["text"])
                _WP[(mode, t)] = rec
                out.write(json.dumps(rec, ensure_ascii=False) + "\n")
            if i // per % 10 == 9:
                log(f"    enwiki {mode}: {i + len(batch)}/{len(need)}")
    return {t: _WP[(mode, t)] for t in titles if _WP.get((mode, t), {}).get("rev")}


def _template_end(text: str, start: int) -> int:
    depth, i = 0, start
    while i < len(text) - 1:
        two = text[i:i + 2]
        if two == "{{":
            depth += 1
            i += 2
            continue
        if two == "}}":
            depth -= 1
            i += 2
            if depth == 0:
                return i
            continue
        i += 1
    return len(text)


def trim_lead(text: str) -> str:
    """What the lead parse reads, so the cache stays small: the infobox's platforms/released fields and the first
    three paragraphs after it (references dropped)."""
    text = re.sub(r"<ref[^>/]*/>|<ref[^>]*>.*?</ref>|<!--.*?-->", "", text, flags=re.S)
    m = re.search(r"\{\{\s*Infobox (?:video game|VG)", text, re.I)
    head, rest = "", text
    if m:
        end = _template_end(text, m.start())
        box = text[m.start():end]
        keep = []
        for field in ("platforms", "released"):
            fm = re.search(r"\n\s*\|\s*" + field + r"\s*=", box)
            if fm:
                nxt = re.search(r"\n\s*\|\s*[a-z_ ]+\s*=", box[fm.end():])
                keep.append(box[fm.start():fm.end() + (nxt.start() if nxt else len(box) - fm.end() - 2)])
        head = "{{Infobox video game" + "".join(keep) + "\n}}\n"
        rest = text[end:]
    paras = [x for x in re.split(r"\n\s*\n", rest) if x.strip()]
    body = []
    for x in paras:
        body.append(x)
        if sum(1 for y in body if not y.lstrip().startswith(("{{", "[[File", "[[Image", "<!--"))) >= 3:
            break
    return head + "\n\n".join(body)


def qids_for(titles: list[str]) -> dict[str, str]:
    """enwiki title -> QID (redirects followed), cached with the page cache's 'qid' mode."""
    _wp_load()
    need = [t for t in dict.fromkeys(titles) if ("qid", t) not in _WP]
    with WP_FILE.open("a", encoding="utf-8", newline="\n") as out:
        for i in range(0, len(need), 50):
            batch = need[i:i + 50]
            d = wp_api({"action": "query", "prop": "pageprops", "ppprop": "wikibase_item", "redirects": "1",
                        "titles": "|".join(batch)})
            q = d.get("query", {})
            alias = {}
            for kind in ("normalized", "redirects"):
                for x in q.get(kind, []):
                    alias.setdefault(x["to"], []).append(x["from"])
                    for y in alias.get(x["from"], []):
                        alias[x["to"]].append(y)
            got = {}
            for p in q.get("pages", []):
                item = p.get("pageprops", {}).get("wikibase_item")
                if item:
                    for a in [p["title"]] + alias.get(p["title"], []):
                        got[a] = (item, p["title"])
            for t in batch:
                item, title = got.get(t, ("", ""))
                rec = {"mode": "qid", "asked": t, "title": title, "rev": 0, "text": "", "item": item}
                _WP[("qid", t)] = rec
                out.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return {t: _WP[("qid", t)]["item"] for t in titles if _WP.get(("qid", t), {}).get("item")}


def oldid_url(title: str, rev: int) -> str:
    return f"https://en.wikipedia.org/w/index.php?title={urllib.parse.quote(title.replace(' ', '_'))}&oldid={rev}"


# --------------------------------------------------------------------------------------------- Wikidata (WDQS)
def platform_items(pmap: dict[str, str]) -> dict[str, dict]:
    """item -> {'title': enwiki title} for every item with an enwiki article and a modelled P400 platform."""
    out: dict[str, dict] = {}
    for q, p in sorted(pmap.items(), key=lambda x: x[1]):
        rows = sparql("SELECT ?item ?title WHERE { ?item wdt:P400 wd:%s . ?a schema:about ?item; "
                      "schema:isPartOf <https://en.wikipedia.org/>; schema:name ?title . }" % q)
        for r in rows:
            out.setdefault(r["item"], {"title": r["title"]})
        log(f"  P400 {p} ({q}): {len(rows)} items with an enwiki article")
    return out


ITEM_FILE = RAW / "items.jsonl"
_ITEMS: dict[str, dict] = {}


def _ent(r: dict) -> dict:
    labels = {}
    if r.get("en"):
        labels["en"] = {"value": r["en"]}
    if r.get("mul"):
        labels["mul"] = {"value": r["mul"]}
    ent = lambda x: {"rank": "normal", "mainsnak": {"datavalue": {"value": {"id": x.rsplit("/", 1)[-1]}}}}
    return {"id": r["item"], "labels": labels,
            "descriptions": {"en": {"value": r["desc"]}} if r.get("desc") else {},
            "sitelinks": {"enwiki": {"title": r["wt"]}} if r.get("wt") else {},
            "claims": {"P31": [ent(x) for x in (r.get("cls") or "").split()],
                       "P400": [ent(x) for x in (r.get("plats") or "").split()],
                       "P577": []}}


def _add_dates(ents: dict, rows: list[dict]) -> None:
    for r in rows:
        e = ents.get(r["item"])
        if not e or not r.get("t") or r["t"].startswith("-"):
            continue
        c = {"rank": "normal", "mainsnak": {"datavalue": {"value": {"time": "+" + r["t"], "precision": int(r["prec"])}}}}
        qps = [x.rsplit("/", 1)[-1] for x in (r.get("qps") or "").split()]
        if qps:
            c["qualifiers"] = {"P400": [{"datavalue": {"value": {"id": x}}} for x in qps]}
        e["claims"]["P577"].append(c)


def _load_items() -> None:
    """Per-item cache; on first use it is rebuilt from the batch caches of earlier runs (a labels/classes result and
    the dates result fetched right after it, matched by file time)."""
    if _ITEMS:
        return
    if not ITEM_FILE.exists():
        files = sorted((RAW / "wdqs").glob("*.json.gz"), key=lambda p: p.stat().st_mtime)
        data = [json.loads(gzip.decompress(f.read_bytes())) for f in files]
        with ITEM_FILE.open("w", encoding="utf-8", newline="\n") as out:
            for k, rows in enumerate(data):
                if not rows or "cls" not in rows[0] or "plats" not in rows[0]:
                    continue
                nxt = data[k + 1] if k + 1 < len(data) else None
                ents = {r["item"]: _ent(r) for r in rows}
                if nxt is None or (nxt and ("prec" not in nxt[0] or not {r["item"] for r in nxt} <= set(ents))):
                    continue  # its dates query is not the next file: not complete
                _add_dates(ents, nxt)
                for e in ents.values():
                    out.write(json.dumps(e, ensure_ascii=False) + "\n")
    with ITEM_FILE.open(encoding="utf-8") as f:
        for line in f:
            e = json.loads(line)
            _ITEMS[e["id"]] = e


def details(items: list[str], batch: int = 600) -> dict[str, dict]:
    """Entity-shaped dicts (labels, description, enwiki sitelink, P31, P400, P577 with P400 qualifiers) from WDQS, in
    the shape wikidata.py's helpers read. Cached per item (data/raw/coverage/items.jsonl)."""
    _load_items()
    need = sorted({q for q in items if q not in _ITEMS}, key=lambda q: int(q[1:]))
    for i in range(0, len(need), batch):
        vals = " ".join(f"wd:{q}" for q in need[i:i + batch])
        rows = sparql("SELECT ?item (SAMPLE(?l) AS ?en) (SAMPLE(?ml) AS ?mul) (SAMPLE(?d) AS ?desc) (SAMPLE(?t) AS ?wt) "
                      "(GROUP_CONCAT(DISTINCT ?c) AS ?cls) (GROUP_CONCAT(DISTINCT ?p) AS ?plats) WHERE { "
                      f"VALUES ?item {{ {vals} }} "
                      "OPTIONAL { ?item rdfs:label ?l FILTER(LANG(?l) = 'en') } "
                      "OPTIONAL { ?item rdfs:label ?ml FILTER(LANG(?ml) = 'mul') } "
                      "OPTIONAL { ?item schema:description ?d FILTER(LANG(?d) = 'en') } "
                      "OPTIONAL { ?a schema:about ?item; schema:isPartOf <https://en.wikipedia.org/>; schema:name ?t } "
                      "OPTIONAL { ?item wdt:P31 ?c } OPTIONAL { ?item wdt:P400 ?p } } GROUP BY ?item")
        ents = {r["item"]: _ent(r) for r in rows}
        _add_dates(ents, sparql("SELECT ?item ?t ?prec (GROUP_CONCAT(DISTINCT ?qp) AS ?qps) WHERE { "
                                f"VALUES ?item {{ {vals} }} "
                                "?item p:P577 ?st . ?st wikibase:rank ?rk . FILTER(?rk != wikibase:DeprecatedRank) "
                                "?st psv:P577 ?tv . ?tv wikibase:timeValue ?t; wikibase:timePrecision ?prec . "
                                "OPTIONAL { ?st pq:P400 ?qp } } GROUP BY ?item ?st ?t ?prec"))
        with ITEM_FILE.open("a", encoding="utf-8", newline="\n") as out:
            for e in ents.values():
                _ITEMS[e["id"]] = e
                out.write(json.dumps(e, ensure_ascii=False) + "\n")
        log(f"  details {min(i + batch, len(need))}/{len(need)} (new)")
    return {q: json.loads(json.dumps(_ITEMS[q])) for q in items if q in _ITEMS}


LINK_FILE = RAW / "links.jsonl"


def links(items: list[str], batch: int = 1000) -> list[tuple[str, str, str]]:
    """(subject, property, object) for LINK_PROPS, where the subject or the object is in `items`. Cached per item
    (data/raw/coverage/links.jsonl), so a run with a slightly different item list does not query everything again."""
    done: dict[str, list] = {}
    if LINK_FILE.exists():
        with LINK_FILE.open(encoding="utf-8") as f:
            for line in f:
                d = json.loads(line)
                done[d["q"]] = d["rows"]
    props = " ".join(f"wdt:{p}" for p in LINK_PROPS)
    need = sorted({q for q in items if q not in done}, key=lambda q: int(q[1:]))
    for i in range(0, len(need), batch):
        part = need[i:i + batch]
        vals = " ".join(f"wd:{q}" for q in part)
        got = {q: [] for q in part}
        for direction in ("?x ?p ?o", "?o ?p ?x"):
            rows = sparql(f"SELECT ?x ?p ?o WHERE {{ VALUES ?x {{ {vals} }} VALUES ?p {{ {props} }} {direction} . "
                          "FILTER(isIRI(?o)) }")
            for r in rows:
                s, o = (r["x"], r["o"]) if direction == "?x ?p ?o" else (r["o"], r["x"])
                if re.fullmatch(r"Q\d+", s) and re.fullmatch(r"Q\d+", o) and r["x"] in got:
                    got[r["x"]].append([s, r["p"], o])
        with LINK_FILE.open("a", encoding="utf-8", newline="\n") as out:
            for q, rows in got.items():
                done[q] = rows
                out.write(json.dumps({"q": q, "rows": rows}) + "\n")
        log(f"  links {min(i + batch, len(need))}/{len(need)} (new)")
    return sorted({tuple(t) for q in items for t in done.get(q, [])})


_CLS: dict[str, str] = {}


def class_labels(qids) -> dict[str, str]:
    need = sorted({q for q in qids if q not in _CLS}, key=lambda q: int(q[1:]))
    for i in range(0, len(need), 1500):
        vals = " ".join(f"wd:{q}" for q in need[i:i + 1500])
        for r in sparql(f"SELECT ?c ?l WHERE {{ VALUES ?c {{ {vals} }} ?c rdfs:label ?l FILTER(LANG(?l) = 'en') }}"):
            _CLS[r["c"]] = r["l"].lower()
    for q in need:
        _CLS.setdefault(q, "")
    return {q: _CLS[q] for q in qids}


def p31(e: dict) -> list[str]:
    return [c["mainsnak"]["datavalue"]["value"]["id"] for c in e["claims"].get("P31", [])]


# Classes whose label says "video game" but that are not a game you can play: wikidata.py's list plus mechanics,
# terms, people and companies, hardware, unfinished projects ("parallax scrolling" is a "video game term").
NOT_GAME = tuple(_NOT_GAME) + ("developer", "publisher", "character", "genre", "distribution", "accessory",
                               "controller", "emulator", "machine", "generation", "feature", "mechanic", "term",
                               "perspective", "project", "cancelled", "unreleased", "unfinished", "non-existent",
                               "technique", "experience", "element", "concept", "level", "map")


def is_game(e: dict) -> bool:
    cs = p31(e)
    if VIDEO_GAME in cs or REMASTER in cs or REMAKE_CLASS in cs or EDITION_CLASS in cs:
        return True
    return any("video game" in l and not any(b in l for b in NOT_GAME) for l in class_labels(cs).values())


def is_comp(e: dict) -> bool:
    cs = p31(e)
    return COMPILATION in cs or any(("compilation" in l or "video game bundle" in l) and "series" not in l
                                    for l in class_labels(cs).values())


# --------------------------------------------------------------------------------------------- enwiki parsing
PLATFORM_NAMES = [  # (regex on a link target or plain name, platform id); longest first
    (r"nintendo switch 2|switch 2", "switch2"), (r"nintendo switch|\bswitch\b|\bns\b", "switch"),
    (r"playstation 5|\bps5\b", "ps5"), (r"playstation 4|\bps4\b", "ps4"),
    (r"xbox series x(?: and series s|/s|\|s| and s)?|xbox series|\bxsx\b", "xboxseries"),
    (r"xbox one|\bxone\b|\bxb1\b", "xboxone"),
    (r"microsoft windows|\bwindows\b|\bwin\b|\bpc\b", "pc"),
]


def plat_of(name: str) -> str | None:
    n = name.lower().strip()
    for rx, p in PLATFORM_NAMES:
        if re.search(rx, n):
            return p
    return None


MONTHS = "January|February|March|April|May|June|July|August|September|October|November|December"
_DATE = re.compile(rf"\b(?:({MONTHS})\s+(\d{{1,2}}),?\s+(\d{{4}})|(\d{{1,2}})\s+({MONTHS})\s+(\d{{4}}))\b")
_MONTH_YEAR = re.compile(rf"\b({MONTHS})\s+(\d{{4}})\b")


_DAY_ONLY = re.compile(rf"\b({MONTHS})\s+(\d{{1,2}})\b(?!,?\s+\d{{4}})")


def _dated(text: str) -> list[tuple[int, str]]:
    """(position, YYYY-MM-DD) for every full date in a text; a "November 8" after a full date in the same text takes
    that date's year ("released on September 26, 2024, with the latter arriving on November 8")."""
    out, last_year = [], None
    hits = sorted([(m.start(), "full", m) for m in _DATE.finditer(text)] +
                  [(m.start(), "day", m) for m in _DAY_ONLY.finditer(text)], key=lambda x: x[0])
    for pos, kind, m in hits:
        if kind == "full":
            if m.group(1):
                mo, d, y = m.group(1), m.group(2), m.group(3)
            else:
                d, mo, y = m.group(4), m.group(5), m.group(6)
            last_year = y
        elif last_year:
            mo, d, y = m.group(1), m.group(2), last_year
        else:
            continue
        out.append((pos, f"{y}-{MONTHS.split('|').index(mo) + 1:02d}-{int(d):02d}"))
    return out


def dates_in(text: str) -> list[str]:
    return [d for _, d in _dated(text)]


_RELEASE_WORD = re.compile(r"(?:releas\w*|launch\w*|available|out|arriv\w*|went live)\W+(?:\w+\W+){0,3}$", re.I)
_ANNOUNCE_WORD = re.compile(r"(?:announc\w*|reveal\w*|teas\w*|confirm\w*)\W+(?:\w+\W+){0,3}$", re.I)


def release_dates(text: str) -> list[str]:
    """Full dates in a sentence that say when something came out: those right after a release word ("released on
    June 23, 2023") if any, else every date not right after an announcement word ("announced on March 23, 2023")."""
    hits = []
    for start, d in _dated(text):
        before = text[max(0, start - 60):start]
        hits.append((d, bool(_RELEASE_WORD.search(before)), bool(_ANNOUNCE_WORD.search(before))))
    rel = [d for d, r, _ in hits if r]
    return rel or [d for d, _, a in hits if not a]


def infobox(text: str) -> mwparserfromhell.nodes.Template | None:
    code = mwparserfromhell.parse(text)
    for t in code.filter_templates(recursive=False):
        if str(t.name).strip().lower().startswith(("infobox video game", "infobox vg")):
            return t
    return None


def infobox_platforms(text: str) -> dict[str, str]:
    """Current platforms the infobox lists -> earliest date the `released` field gives for each ('' if none)."""
    ib = infobox(text)
    if ib is None or not ib.has("platforms"):
        return {}
    raw = str(ib.get("platforms").value)
    names = [m for m in re.findall(r"\[\[([^\]|]+)(?:\|([^\]]*))?\]\]", raw)]
    plats = []
    for target, shown in names:
        p = plat_of(target) or plat_of(shown or "")
        if p and p not in plats:
            plats.append(p)
    plain = re.sub(r"\[\[[^\]]*\]\]|\{\{|\}\}|ubl|plainlist|flatlist|\*|\|", ",", raw)
    for piece in plain.split(","):
        p = plat_of(piece) if len(piece.strip()) < 40 else None
        if p and p not in plats:
            plats.append(p)
    out = {p: "" for p in plats}
    if ib.has("released"):
        rel = str(ib.get("released").value)
        rel = re.sub(r"<ref[^>]*/>|<ref[^>]*>.*?</ref>", "", rel, flags=re.S)
        # Segments headed by bold or ;-headers name the platforms; the dates that follow belong to them.
        segs = re.split(r"'''([^']+)'''|^;\s*(.+)$", rel, flags=re.M)
        heads: list[str] = []
        joined = False  # the last body segment was only a separator ("'''Switch''', '''Xbox One'''{{...}}")
        for j, seg in enumerate(segs):
            if seg is None:
                continue
            if j % 3 in (1, 2):
                new = [x for x in re.split(r",|/|\band\b|&", re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", seg))]
                heads = heads + new if joined else new
                continue
            ds = dates_in(seg)
            joined = not ds and not seg.strip(" ,;/&\n\t") or bool(re.fullmatch(r"\s*(,|and|&|/)?\s*", seg))
            if not ds:
                continue
            ps = [plat_of(h) for h in heads] if heads else []
            ps = [p for p in ps if p] or (list(out) if not heads and len(re.findall(r"'''", rel)) == 0 else [])
            for p in ps:
                if p in out and (not out[p] or min(ds) < out[p]):
                    out[p] = min(ds)
    return out


def _strip(text: str) -> str:
    """Wikitext without refs, comments, files and templates (keeps links and italics)."""
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    text = re.sub(r"<ref[^>]*/>|<ref[^>]*>.*?</ref>", "", text, flags=re.S)
    code = mwparserfromhell.parse(text)
    for t in code.filter_templates(recursive=False):
        name = str(t.name).strip().lower()
        try:
            if name in ("nihongo", "nihongo foot", "nihongo2") and t.params:
                code.replace(t, str(t.params[0].value))
            elif name in ("vgy", "video game year") and t.params:
                code.replace(t, str(t.params[0].value))
            else:
                code.remove(t)
        except ValueError:
            pass
    s = str(code)
    s = re.sub(r"\[\[(?:File|Image):[^\[\]]*(?:\[\[[^\]]*\]\][^\[\]]*)*\]\]", "", s, flags=re.I)
    return s


def lead_paragraphs(text: str) -> list[str]:
    body = _strip(text)
    paras = [p.strip() for p in re.split(r"\n\s*\n", body) if p.strip() and not p.strip().startswith(("{", "|", "!", "=", "["))]
    return paras


_KIND_WORDS = [  # (regex for the noun phrase before "of", kind)
    (r"compilation|collection|bundle|anthology|compendium|trilogy|double pack|two-pack|omnibus", "compilation"),
    (r"remake|reimagining|re-imagining", "remake"),
    (r"remaster(?:ed (?:version|edition|port|re-?release))?|remastering|high[- ]definition (?:version|re-?release|port)|"
     r"hd (?:version|re-?release|port)", "remaster"),
    (r"(?:enhanced|updated|expanded|extended|improved|upgraded|definitive|director's cut|special|complete) "
     r"(?:version|edition|port|re-?release)|re-?release|director's cut", "edition"),
    (r"port|conversion", "port"),
]
_KIND_ALT = "|".join(w for w, _ in _KIND_WORDS)
_REL = re.compile(r"\b(?:is|was|are|were|serves as)\s+(?:also\s+)?(?:a|an|the)\s+((?:[\w\-'’/]+\s+){0,7}?)"
                  r"((?:[\w\-'’]+\s+)?(?:" + _KIND_ALT + r"))\s+(?:of|to|for|containing|"
                  r"that (?:includes?|contains?|compiles?|collects?|bundles?))\b", re.I)
# "It includes remakes of ...", "It contains remastered versions of ..."
_REL2 = re.compile(r"\b(?:it|the (?:game|collection|compilation|package|bundle))\s+(?:includes|contains|collects|"
                   r"compiles|bundles|features|comprises)\s+((?:[\w\-'’/]+\s+){0,4}?)"
                   r"((?:[\w\-'’]+\s+)?(?:remakes|remasters|remastered versions|ports|versions|editions))\s+of\b", re.I)
_KIND_LINK = re.compile(r"\[\[([^\]|]*)\|((?:[\w\-'’]+\s+)?(?:" + _KIND_ALT + r"|remakes|remasters|video game remake|"
                        r"video game remaster|remastered))\]\]|\[\[((?:video game )?(?:" + _KIND_ALT + r"|remaster))\]\]",
                        re.I)
_ILINK = re.compile(r"''+\s*\[\[([^\]|#]+)(?:#[^\]|]*)?(?:\|[^\]]*)?\]\]")
_ALINK = re.compile(r"\[\[([^\]|#]+)(?:#[^\]|]*)?(?:\|[^\]]*)?\]\]")
_LEAD_REMAKE = re.compile(r"\b(?:is|are|was) an? (?:[\w-]+ ){0,3}remake\b|\bremakes of\b|\bcompilation of remakes\b",
                          re.I)
_IS_COMP = re.compile(r"\b(?:is|was) an? (?:[\w\-'’&/,]+ ){0,8}?(?:video game )?(?:compilation|collection|anthology|bundle)\b(?! of (?:mini-?games|microgames|short|levels|stages|puzzles|songs))", re.I)
_NOT_REL = re.compile(r"\b(sequel|prequel|spin-?off|successor|follow-?up|spiritual|inspired|loosely|reboot)\b", re.I)
_PLURAL_KIND = {"remakes": "remake", "remasters": "remaster", "remastered versions": "remaster", "ports": "port",
                "versions": "edition", "editions": "edition"}


def lead_relations(text: str) -> list[tuple[str, list[str], str]]:
    """(kind, [linked titles], sentence) from the first two lead paragraphs: "It is a high-definition remaster of
    ''[[Final Fantasy X]]'' and ''[[Final Fantasy X-2]]''", "It is a [[Video game remake|remake]] of the [[Shadow of
    the Colossus|original game]]", "It includes [[Video game remake|remakes]] of ...". Titles are checked against
    Wikidata later (a console or a company link is dropped there)."""
    out = []
    for para in lead_paragraphs(text)[:2]:
        # a link whose shown text is the kind noun ("[[Video game remake|remake]]") counts as the plain word
        para = _KIND_LINK.sub(lambda m: m.group(2) or m.group(3), para)
        for sent in re.split(r"(?<=[.!?])\s+(?=[A-Z'\[])", para):
            m = _REL.search(sent) or _REL2.search(sent)
            if not m:
                continue
            if re.search(r"\b(?:which|that|who|whose|itself)\s*,?\s*$", sent[max(0, m.start() - 15):m.start()]):
                continue  # "..., which was an updated version of Fatal Fury 2": about another game, not this one
            noun = m.group(2).lower().strip()
            pre = (m.group(1) or "").lower()
            last = noun.split()[-1] if noun.split() else ""
            kind = _PLURAL_KIND.get(noun.split(" ", 1)[-1] if " " in noun and noun.endswith("versions") else last) \
                if m.re is _REL2 else ""
            kind = kind or next((k for w, k in _KIND_WORDS if re.search(rf"(?:{w})$", noun)), "")
            if not kind:
                continue
            if re.search(r"\bremake|\bremade|reimagin|re-imagin", sent, re.I):
                kind = "remake"  # "a compilation of remakes of ..." holds different games, not these
            if kind in ("port", "edition") and re.search(r"remaster|high-definition|\bhd\b", pre + noun):
                kind = "remaster"
            if kind != "compilation" and kind != "remake" and re.search(r"compilation|collection", pre):
                kind = "compilation"
            if _NOT_REL.search(sent[:m.end()]):
                continue
            # only the linked titles of the clause after "of", up to a relative clause or "which/developed/released"
            tail = re.split(r"\b(?:which|that was|developed by|published by|released (?:in|on|for)|originally "
                            r"(?:developed|published|released)|(?:largely |loosely )?based on|inspired by|"
                            r"in the style of)\b|,\s+(?:using|with|featuring|including|but|while|although|whereas|"
                            r"and (?:runs|uses|was|is|features|adds|includes|has|it))\b",
                            sent[m.end():])[0]
            games = [t.strip() for t in _ILINK.findall(tail)] or [t.strip() for t in _ALINK.findall(tail)]
            if games:
                out.append((kind, list(dict.fromkeys(games)), re.sub(r"\s+", " ", sent)[:300]))
    return out


_ADDED = re.compile(r"\b(add(?:s|ed|ing)?|addition|includ(?:es|ed|ing)|expand(?:s|ed)|featur(?:es|ed|ing)|"
                    r"bring(?:s|ing)?|brought|incorporat\w+)\b", re.I)
_LATER = re.compile(r"\b(update[ds]?|DLC|downloadable content|definitive edition|re-?released?|new edition|"
                    r"(?:expanded|updated|enhanced|extended|anniversary|deluxe|complete|plus) (?:edition|collection|"
                    r"version|release)|expansion|later (?:added|included)|season pass|upgrade)\b", re.I)
_ANYLINK = re.compile(r"\[\[([^\]|#]+)(?:#[^\]|]*)?(?:\|[^\]]*)?\]\]")
_NEG = re.compile(r"\b(remov\w*|delist\w*|omit\w*|exclud\w*|not includ\w*|without|cancel\w*|lack\w*)\b", re.I)
_PREV_OMIT = re.compile(r"\bpreviously\W+(?:omitted|excluded|missing|unreleased|cut)\b", re.I)
_SKIP_HEAD = re.compile(r"recept|critical|sales|legacy|reference|notes|external|see also|further|accolade|award|"
                        r"develop|production|music|soundtrack|plot|story|gameplay", re.I)


def sections(text: str) -> list[tuple[int, str, str]]:
    """(level, heading, body) for every section of the stripped article; level 0 = lead."""
    parts = re.split(r"\n(={2,6})\s*([^=\n]+?)\s*\1[ \t]*\n", "\n" + _strip(text))
    out = [(0, "(lead)", parts[0])]
    for i in range(1, len(parts) - 2, 3):
        out.append((len(parts[i]), parts[i + 1], parts[i + 2]))
    return out


def _norm_head(h: str) -> str:
    h = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", h).replace("''", "").replace("_", " ")
    return " ".join(urllib.parse.unquote(h).lower().split())


def _plain(t: str) -> str:
    """Lowercase letters and digits only, without wiki markup ("''Contra Anniversary Collection''" -> "contra...")."""
    t = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", t or "").replace("''", "")
    return re.sub(r"[^a-z0-9]+", "", t.lower())


def section_of(text: str, fragment: str) -> str | None:
    """The body of the section a redirect's #fragment points at, with its subsections."""
    want = _norm_head(fragment.replace(".27", "'").replace(".22", '"'))
    secs = sections(text)
    for i, (lvl, head, body) in enumerate(secs):
        if lvl and _norm_head(head) == want:
            out = [body]
            for lvl2, head2, body2 in secs[i + 1:]:
                if lvl2 <= lvl:
                    break
                out.append(body2)
            return "\n".join(out)
    return None


def _sentences(body: str):
    """(sentence, the sentence before it, the two sentences before it plus the last one of the paragraph before)."""
    last_para = ""
    for para in body.split("\n"):
        if not para.strip():
            continue
        sents = re.split(r"(?<=[.!?])\s+(?=[A-Z'\[])", para)
        for i, sent in enumerate(sents):
            back = sents[max(0, i - 2):i] or [last_para]
            yield sent, (sents[i - 1] if i else ""), " ".join(back)
        last_para = sents[-1]


_ADDS = re.compile(r"\b(add(?:s|ed)|addition(?:al)?|new games)\b", re.I)


def later_additions(body: str, whole: bool = True, own: str = "") -> list[tuple[str, list[str], str]]:
    """(date, [linked titles], sentence) for sentences that say a later edition or update added games.

    The date is the earliest release date in the sentence; else, when the sentence before it speaks of the later
    edition ("In September 2021, an expanded collection was announced for release on November 9, 2021 ... This updated
    version ... includes ''[[The Jungle Book (video game)|The Jungle Book]]''"), or the sentence itself says games were
    added ("The games added in 'The First Console War' are: ..."), the latest release date in the two sentences before
    it (the latest, so a game is never dated before it came). With `whole`, `body` is a whole article and
    reception/development/plot sections are skipped."""
    out = []
    secs = sections(body) if whole else [(0, "", body)]
    skip_below = None  # a section headed by another work's title ("''Capcom Arcade 2nd Stadium''") and its subsections
    for lvl, head, b in secs:
        if skip_below is not None:
            if lvl > skip_below:
                continue
            skip_below = None
        ital = re.findall(r"''+([^']+)''+", head)
        if whole and own and ital and ital[0].split()[:1] == own.split()[:1] and _plain(ital[0]) != _plain(own):
            skip_below = lvl  # a sibling or sequel named like this one
            continue
        if whole and _SKIP_HEAD.search(head) and not re.search(r"downloadable|dlc|update|edition|content", head, re.I):
            continue
        for sent, prev, back in _sentences(b):
            if not _ADDED.search(sent) or _NEG.search(_PREV_OMIT.sub('', sent)):
                continue
            ds = release_dates(sent) if _LATER.search(sent) else []
            if ds:
                d = min(ds)
            elif _LATER.search(prev) and (_LATER.search(sent) or re.match(r"(This|The|It)\b", sent)) and release_dates(prev):
                d = max(release_dates(prev))
            elif _ADDS.search(sent) and release_dates(back) and _LATER.search(back + " " + head):
                d = max(release_dates(back))
            else:
                continue
            games = [g.strip() for g in _ANYLINK.findall(sent)]
            if games:
                out.append((d, list(dict.fromkeys(games)), re.sub(r"\s+", " ", sent)[:400]))
    return out


_INCL = re.compile(r"\b(includ\w*|compil\w*|collect\w*|packag\w*|bundl\w*|contain\w*|consist\w* of|compris\w*|"
                   r"features?|featuring|appear\w* in|available in|part of)\b", re.I)
_COLL = re.compile(r"\b(compilation|collection|bundle|anthology|trilogy|package|pack)\b", re.I)


def section_contents(body: str) -> list[tuple[list[str], str]]:
    """([linked titles], sentence) for sentences of a section about a compilation that say what it includes, up to
    the first sentence about a later edition (those are read by later_additions)."""
    out = []
    for sent, prev, _ in _sentences(body):
        if _LATER.search(sent) and _ADDED.search(sent):
            continue
        if _INCL.search(sent) and _COLL.search(sent + " " + prev) and not _NEG.search(sent):
            games = [g.strip() for g in _ANYLINK.findall(sent)]
            if games:
                out.append((list(dict.fromkeys(games)), re.sub(r"\s+", " ", sent)[:400]))
    return out


COMP_LABEL = r"collection|classic|trilogy|anthology|compilation|archives|anniversary|bundle|double pack|[0-9]+-in-1"


# Compilation contents found wrong by hand (release, work, why, source); applied with --remove-wrong.
WRONG_HAND = [
    ("Q28406508", "Q3009561", "Wipeout Omega Collection holds Wipeout HD (with HD Fury) and Wipeout 2048; Wipeout Pure "
     "is not in it (its tracks were remade inside Wipeout HD)",
     "https://en.wikipedia.org/w/index.php?title=Wipeout_Omega_Collection&oldid=1373812036"),
    ("Q28406508", "Q2539345", "Wipeout Omega Collection holds Wipeout HD (with HD Fury) and Wipeout 2048; Wipeout Pulse "
     "is not in it (its tracks were remade inside Wipeout HD)",
     "https://en.wikipedia.org/w/index.php?title=Wipeout_Omega_Collection&oldid=1373812036"),
]


# --------------------------------------------------------------------------------------------- existing graph
def existing() -> dict:
    """What the other sources already have: works, release keys (and their work), derived pairs, compilation parts."""
    ex = {"works": set(), "releases": {}, "derived": set(), "includes": defaultdict(set), "runs": defaultdict(set),
          "rel_rows": {}, "release_of": defaultdict(set)}
    for path in sorted(SOURCES.glob("*/*.csv")):
        if path.parent.name == H:
            continue
        with path.open(encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
        name = path.name
        for r in rows:
            if name == "works.csv":
                ex["works"].add(r["work"])
            elif name == "releases.csv":
                ex["rel_rows"][r["release"]] = r
            elif name == "release_of.csv":
                if r["via"] == "includes":
                    ex["includes"][r["release"]].add(r["work"])
                else:
                    ex["release_of"][r["work"]].add(r["release"])
            elif name == "derived.csv":
                ex["derived"].add((r["work"], r["from_work"]))
            elif name == "runs_on.csv":
                ex["runs"][r["release"]].add(r["platform"])
    return ex


# --------------------------------------------------------------------------------------------- main
def harvest() -> dict:
    stats: Counter = Counter()
    pmap = platform_map()
    ex = existing()
    comp_keys = {k for k, r in ex["rel_rows"].items() if r.get("kind") == "compilation" and re.fullmatch(r"Q\d+", k)}
    graph_q = {q for q in ex["works"] | comp_keys if re.fullmatch(r"Q\d+", q)}
    stats["works in the graph before (QIDs)"] = len(graph_q)

    log("stage 1: items with an enwiki article per modelled platform")
    uni = platform_items(pmap)
    stats["items with an enwiki article and a modelled P400"] = len(uni)
    log("stage 2: item details")
    inc_parts = {w for ws in ex["includes"].values() for w in ws if re.fullmatch(r"Q\d+", w)}
    ents = details(list(uni) + sorted(graph_q | inc_parts))
    class_labels({c for e in ents.values() for c in p31(e)})
    log("stage 3: derivative / has-part links")
    current_items = [q for q, e in ents.items() if set(platforms_of(e, pmap)) & set(CURRENT)]
    trip = links(current_items)
    # objects/subjects we have not described yet (originals on unmodelled platforms, parts of compilations)
    more = sorted({x for s, p, o in trip for x in (s, o)} - set(ents), key=lambda q: int(q[1:]))
    ents.update(details(more))
    class_labels({c for e in ents.values() for c in p31(e)})

    # ---- works
    works, releases, release_of, runs_on, derived = {}, {}, [], [], {}
    new_works: set[str] = set()

    def add_work(q: str, why: str) -> bool:
        e = ents.get(q)
        if not e or q in graph_q or q in works:
            return q in graph_q or q in works
        if not is_game(e) or is_comp(e) or not label(e):
            return False
        orig = original_platforms(e, pmap)
        works[q] = {"work": q, "title": label(e), "year": year(e), "orig_platforms": ";".join(orig),
                    "mobygames_id": "", "source": WD + q}
        new_works.add(q)
        stats[f"new works: {why}"] += 1
        dates = platform_first_dates(e, pmap)
        for p in platforms_of(e, pmap):
            rk = f"{q}@{p}"
            kind = "original" if p in orig else "port"
            y = dates.get(p, "")[:4] or (works[q]["year"] if kind == "original" else "")
            releases[rk] = {"release": rk, "title": label(e), "kind": kind, "year": y, "source": WD + q}
            release_of.append({"release": rk, "work": q, "via": "direct", "source": WD + q})
            runs_on.append({"release": rk, "platform": p, "mode": "native", "from": dates.get(p, ""), "until": "",
                            "source": WD + q})
        return True

    for q in sorted(uni, key=lambda q: int(q[1:])):
        e = ents.get(q)
        if not e:
            stats["skipped: no details"] += 1
        elif q in graph_q:
            stats["already in the graph"] += 1
        elif is_comp(e):
            stats["compilation (contents below)"] += 1
        elif not is_game(e):
            stats["skipped: not a video game class"] += 1
        elif not label(e):
            stats["skipped: no en/mul label"] += 1
        else:
            add_work(q, "enwiki article + modelled platform")

    # Works another source added after the Wikidata harvest ran (a catalogue or store source naming a QID) have only
    # that source's release; their other Wikidata P400 platforms are added here, as wikidata.py would write them.
    for q in sorted(graph_q - comp_keys, key=lambda q: int(q[1:])):
        e = ents.get(q)
        if not e or not is_game(e) or is_comp(e) or not label(e):
            continue
        keys = ex["release_of"].get(q, set())
        have = {p for rk in keys for p in ex["runs"].get(rk, set())}
        orig = original_platforms(e, pmap)
        dates = platform_first_dates(e, pmap)
        for p in platforms_of(e, pmap):
            rk = f"{q}@{p}"
            if p in have or rk in ex["rel_rows"]:
                continue
            kind = "original" if p in orig else "port"
            y = dates.get(p, "")[:4] or (year(e) if kind == "original" else "")
            releases[rk] = {"release": rk, "title": label(e), "kind": kind, "year": y, "source": WD + q}
            release_of.append({"release": rk, "work": q, "via": "direct", "source": WD + q})
            runs_on.append({"release": rk, "platform": p, "mode": "native", "from": dates.get(p, ""), "until": "",
                            "source": WD + q})
            stats["releases added to works already in the graph (their Wikidata platforms)"] += 1

    # ---- derived links from Wikidata, for pairs where the derived work has a current-platform release
    def has_current(q: str) -> bool:
        e = ents.get(q)
        return bool(e and set(platforms_of(e, pmap)) & set(CURRENT)) or bool(
            {p for rk in ex["release_of"].get(q, ()) for p in ex["runs"].get(rk, ())} & set(CURRENT))

    def add_derived(w: str, o: str, kind: str, src: str, how: str):
        if (w, o) in derived and derived[(w, o)]["kind"] == "derivative" and kind != "derivative":
            # Wikidata's "based on" says only that they are linked; the article says how
            derived[(w, o)].update(kind=kind, source=src)
            stats[f"derived: kind from {how} replaces 'derivative'"] += 1
            return
        if w == o or (w, o) in ex["derived"] or (o, w) in ex["derived"] or (w, o) in derived:
            if (w, o) in ex["derived"] or (o, w) in ex["derived"]:
                stats[f"derived: already stated by another source ({how})"] += 1
            return
        derived[(w, o)] = {"work": w, "from_work": o, "kind": kind, "source": src}
        stats[f"derived {kind} via {how}"] += 1

    parts_wd: dict[str, list[str]] = defaultdict(list)
    for s, p, o in trip:
        if p in ("P527", "P361"):
            c, part = (s, o) if p == "P527" else (o, s)
            if part not in parts_wd[c]:
                parts_wd[c].append(part)
            continue
        d, orig = (o, s) if p == "P4969" else (s, o)
        de, oe = ents.get(d), ents.get(orig)
        if not de or not oe or not is_game(de) or not is_game(oe):
            stats[f"link skipped: not two video games ({p})"] += 1
            continue
        if is_comp(de) or is_comp(oe):
            continue  # compilations: contents below
        if not has_current(d):
            stats[f"link skipped: derived work has no current-platform release ({p})"] += 1
            continue
        if p == "P8646":
            kind = "expansion"
        elif p == "P629" or EDITION_CLASS in p31(de):
            kind = "edition"
        else:
            kind = derivative_kind(de, oe) if REMAKE_CLASS not in p31(de) else "remake"
        if not (add_work(d, "derived work of a linked game") and add_work(orig, "original of a derived work")):
            stats[f"link skipped: an end is not a single video game with a label ({p})"] += 1
            continue
        add_derived(d, orig, kind, WD + (orig if p == "P4969" else d), p)

    comp_remakes: list[tuple[str, str, str]] = []

    # ---- compilations on current platforms
    comps = set()
    for q, e in ents.items():
        if not (set(platforms_of(e, pmap)) & set(CURRENT)):
            continue
        # has-part games that are full games (P31 video game), not episodes or DLC, and not newer than the item
        games = [x for x in parts_wd.get(q, []) if x in ents and VIDEO_GAME in p31(ents[x]) and not is_comp(ents[x])
                 and not (year(ents[x]) and year(e) and year(ents[x]) > year(e))]
        if is_comp(e) or (len(games) >= 2 and is_game(e)
                          and not any("episod" in l for l in class_labels(p31(e)).values())):
            comps.add(q)
    comps |= {c for c in comp_keys if ex["runs"].get(c, set()) & set(CURRENT)}
    stats["compilations on current platforms (Wikidata class or 2+ has-part games)"] = len(comps)

    # ---- enwiki: leads of compilations and of current-platform works that look derived
    # every game in the graph or the universe that has an article: the lead names what it remasters/remakes/ports,
    # and the infobox lists platforms Wikidata lacks
    look = {}
    for q in sorted(set(uni) | graph_q, key=lambda q: int(q[1:])):
        e = ents.get(q)
        t = e and (e.get("sitelinks", {}).get("enwiki") or {}).get("title")
        if t and (is_game(e) or is_comp(e)):
            look[q] = t
    stats["enwiki leads read"] = len(look)
    log(f"stage 4: {len(look)} enwiki leads")
    leads = pages(sorted(set(look.values())), "lead")
    rel_titles = {}
    parsed = {}
    for q, t in look.items():
        pg = leads.get(t)
        if not pg or pg.get("redirected"):
            continue
        rels = lead_relations(pg["text"])
        parsed[q] = (pg, rels, infobox_platforms(pg["text"]))
        for _, gs, _ in rels:
            for g in gs:
                rel_titles[g] = None
    tq = qids_for(sorted(rel_titles))
    ents.update(details(sorted({x for x in tq.values()} - set(ents))))
    class_labels({c for e in ents.values() for c in p31(e)})

    # lead relations -> derived (single games, and every game of "a compilation of remakes of") or contents
    lead_parts: dict[str, list[tuple[str, str]]] = defaultdict(list)
    remake_comps: set[str] = set()
    for q, (pg, rels, ib) in parsed.items():
        src = oldid_url(pg["title"], pg["rev"])
        if rels and not (has_current(q) or set(ib) & set(CURRENT)):
            stats["lead relation skipped: no current-platform release"] += len(rels)
            continue
        for kind, gs, sent in rels:
            targets = [tq.get(g) for g in gs]
            targets = [x for x in dict.fromkeys(targets) if x and x != q and x in ents and is_game(ents[x])
                       and not is_comp(ents[x])]
            if not targets:
                stats["lead relation: no linked single video game"] += 1
                continue
            if kind == "remake" and q in comps:
                remake_comps.add(q)
            if kind != "remake" and (q in comps or kind == "compilation" or
                                     (kind == "remaster" and len(targets) >= 2)):
                comps.add(q)  # "a compilation of A and B", "a remaster of A and B"
                for x in targets:
                    lead_parts[q].append((x, src))
                stats["lead relation: compilation contents"] += 1
                continue
            if kind in ("edition", "port", "remaster") and q not in comps:
                targets = targets[:1]  # "an extended version of A, and runs on the engine of B": only A
            for o in targets:
                oy, qy = year(ents[o]), year(ents[q])
                if oy and qy and int(oy) > int(qy):
                    stats["lead relation skipped: the original is newer"] += 1
                    continue
                if q in comps:  # a collection of remakes: the remade games are related, not inside it
                    if add_work(o, "original (enwiki lead)"):
                        comp_remakes.append((q, o, src))
                    continue
                if not (add_work(q, "derived work (enwiki lead)") and add_work(o, "original (enwiki lead)")):
                    stats["lead relation skipped: an end is not a single video game"] += 1
                    continue
                add_derived(q, o, kind, src, "enwiki lead")

    # a compilation whose lead calls it a remake ("it is a remake of two point-and-click adventure games") holds
    # remakes: its has-part games are related to it, not inside it
    # an item Wikidata calls a plain video game whose article opens "X is a 2022 ... video game compilation developed
    # by ..." (Atari 50: The Anniversary Celebration) is a compilation too
    for q, (pg, _, _) in parsed.items():
        if q in comps or q not in ents or not is_game(ents[q]) or not has_current(q):
            continue
        first = lead_paragraphs(pg["text"])[:1]
        first = _KIND_LINK.sub(lambda m: m.group(2) or m.group(3), first[0]) if first else ""
        first = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", re.split(r"(?<=[.!?])\s+(?=[A-Z'\[])", first)[0])
        if _IS_COMP.search(first):
            comps.add(q)
            stats["compilations found from the lead's first sentence"] += 1
    for q, (pg, _, _) in parsed.items():
        if q in comps and any(_LEAD_REMAKE.search(_KIND_LINK.sub(lambda m: m.group(2) or m.group(3), x))
                              for x in lead_paragraphs(pg["text"])[:2]):
            remake_comps.add(q)

    # ---- compilation articles: whole article, or the section a redirect points at
    log("stage 5: compilations without an enwiki sitelink (labels that redirect to a section)")
    nosite = {}
    for p in CURRENT:
        for q in [k for k, v in pmap.items() if v == p]:
            for r in sparql("SELECT ?item ?l WHERE { ?item wdt:P400 wd:%s; rdfs:label ?l . FILTER(LANG(?l) = 'en') "
                            "FILTER NOT EXISTS { ?a schema:about ?item; schema:isPartOf <https://en.wikipedia.org/> } "
                            "FILTER(REGEX(?l, '%s', 'i')) }" % (q, COMP_LABEL)):
                nosite[r["item"]] = r["l"]
    stats["current-platform items without an enwiki sitelink whose label looks like a compilation"] = len(nosite)
    ents.update(details(sorted(set(nosite) - set(ents))))
    class_labels({c for e in ents.values() for c in p31(e)})
    want = {}
    for c in sorted(comps | set(nosite), key=lambda q: int(q[1:])):
        e = ents.get(c)
        if not e or (c in nosite and (not is_game(e) or c in graph_q and c not in comp_keys)):
            continue
        t = (e.get("sitelinks", {}).get("enwiki") or {}).get("title") or label(e)
        if t:
            want[c] = t
    log(f"  {len(want)} compilation titles (full text)")
    full = pages(sorted(set(want.values())), "full")
    by_target = Counter((pg["title"], pg.get("fragment", "")) for pg in (full.get(t) for t in want.values()) if pg)
    texts: dict[str, tuple[str, dict, str]] = {}  # comp -> (mode, page, body)
    for c, t in want.items():
        pg = full.get(t)
        if not pg:
            continue
        own = pg["item"] == c or (not pg.get("redirected") and c in comps and not (pg["item"] and pg["item"] in comps))
        if own:
            texts[c] = ("article", pg, pg["text"])
        elif pg.get("redirected") and (pg.get("fragment") or section_of(pg["text"], t)):
            if by_target[(pg["title"], pg["fragment"])] > 1:
                stats["section skipped: shared by several compilations (volumes)"] += 1
                continue
            # a heading named like the compilation first (redirect fragments go stale when articles are rearranged)
            body = section_of(pg["text"], t)
            if body is None and pg["fragment"]:
                # a broader section ("Later releases", "Ports"): only the sentences that name this compilation
                body = section_of(pg["text"], pg["fragment"]) or ""
                key = _plain(t)
                body = " ".join(sn for sn, _, _ in _sentences(body) if key and key in _plain(sn))
                stats["section: broader section, only sentences naming the compilation"] += 1
            if body and _COLL.search(body):
                texts[c] = ("section", pg, body)
            else:
                stats["section skipped: not found or not about a collection"] += 1
        else:
            stats["article skipped: redirect to a broader page without a section"] += 1
    stats["compilation articles read whole"] = sum(1 for m, _, _ in texts.values() if m == "article")
    stats["compilations read from a section of another article"] = sum(1 for m, _, _ in texts.values() if m == "section")
    later, sec_parts, struct = {}, {}, {}
    more_titles = {}
    for c, (mode, pg, body) in texts.items():
        later[c] = later_additions(body, whole=(mode == "article"), own=pg["title"])
        if mode == "section":
            sec_parts[c] = section_contents(body)
        elif c not in comp_keys:
            st, pr = parse_article(pg["text"])
            struct[c] = st
        for _, gs, _ in later[c]:
            more_titles.update(dict.fromkeys(gs))
        for gs, _ in sec_parts.get(c, []):
            more_titles.update(dict.fromkeys(gs))
        for g in struct.get(c, []):
            more_titles.update(dict.fromkeys(g))
    tq.update(qids_for(sorted(more_titles)))
    ents.update(details(sorted({x for x in tq.values()} - set(ents))))
    class_labels({c for e in ents.values() for c in p31(e)})

    def game_q(t: str) -> str | None:
        x = tq.get(t)
        return x if x and x in ents and is_game(ents[x]) and not is_comp(ents[x]) else None

    for c, (mode, pg, body) in texts.items():
        src = oldid_url(pg["title"], pg["rev"])
        if mode == "section":
            subj = pg["item"]
            found = []
            if subj and subj in ents and is_game(ents[subj]) and not is_comp(ents[subj]):
                found.append(subj)  # a compilation described in a game's own article contains that game
            for gs, _ in sec_parts[c]:
                found += [x for x in (game_q(g) for g in gs) if x]
            if not found:
                stats["section: no game found"] += 1
                continue
            comps.add(c)
            for x in dict.fromkeys(found):
                lead_parts[c].append((x, src))
        elif c in struct:
            for group in struct[c]:
                x = next((y for y in (game_q(g) for g in group) if y), None)
                if x:
                    lead_parts[c].append((x, src))

    # ---- compilation releases, contents and later additions
    comp_rows, comp_parts, comp_runs, additions, moved = [], [], [], [], []
    for c in sorted(comps, key=lambda q: int(q[1:])):
        e = ents.get(c)
        if not e:
            continue
        cy = year(e)
        known = ex["includes"].get(c, set())
        in_graph = c in comp_keys
        title = label(e) or (e.get("sitelinks", {}).get("enwiki") or {}).get("title", c)
        mode, pg, body = texts.get(c, ("", None, ""))
        plats_here = list(platforms_of(e, pmap))
        if mode == "section":  # Wikidata's platforms of an item without an article are often partial
            for lt in re.findall(r"\[\[([^\]|#]+)", body):
                pl = plat_of(lt)
                if pl and pl in CURRENT and pl not in plats_here and plat_of(lt) == pl and len(lt) < 30:
                    plats_here.append(pl)
        if not in_graph and c in remake_comps and (c in works or c in graph_q):
            # a collection of remakes that no source has as a compilation: it stays a game, related to the originals
            pg_c = parsed.get(c, (None,))[0]
            for x in parts_wd.get(c, []) + [x for x, _ in lead_parts.get(c, [])]:
                if x in ents and is_game(ents[x]) and not is_comp(ents[x]) and add_work(x, "original (remake collection)"):
                    add_derived(c, x, "remake", oldid_url(pg_c["title"], pg_c["rev"]) if pg_c else WD + c,
                                "enwiki lead (collection of remakes)")
            for c2, o, src in comp_remakes:
                if c2 == c:
                    add_derived(c, o, "remake", src, "enwiki lead (collection of remakes)")
            continue
        if not in_graph and c not in remake_comps:
            def ok_part(x):
                xe = ents.get(x)
                return bool(xe) and x != c and is_game(xe) and not is_comp(xe) and not (
                    year(xe) and cy and int(year(xe)) > int(cy))
            if not any(ok_part(x) for x, _ in [(x, 0) for x in parts_wd.get(c, [])] + lead_parts.get(c, [])) \
                    and not any(game_q(g) for _, gs, _ in later.get(c, []) for g in gs):
                stats["compilation skipped: no game found inside it (kept as a game)"] += 1
                continue
        if not in_graph:
            if c in works:  # a game item that turned out to be a compilation: its contents, not its own work
                del works[c]
                new_works.discard(c)
                for rk in [k for k in releases if k.startswith(c + "@")]:
                    del releases[rk]
                release_of[:] = [r for r in release_of if r["work"] != c]
                runs_on[:] = [r for r in runs_on if not r["release"].startswith(c + "@")]
                stats["game items turned compilations"] += 1
            if c in graph_q:  # a work another source has as a single game: leave it alone
                stats["compilation skipped: another source has it as a single game"] += 1
                continue
            comp_rows.append({"release": c, "title": title, "kind": "compilation", "year": cy, "source": WD + c})
            dates = platform_first_dates(e, pmap)
            wd_plats = set(platforms_of(e, pmap))
            for p in plats_here:
                comp_runs.append({"release": c, "platform": p, "mode": "native", "from": dates.get(p, ""),
                                  "until": "", "source": WD + c if p in wd_plats else oldid_url(pg["title"], pg["rev"])})
        parts = [(x, WD + c) for x in parts_wd.get(c, [])] + lead_parts.get(c, [])
        if c in remake_comps:
            for x, _ in parts:  # a collection of remakes: Wikidata's has-part lists the remade originals
                if x in ents and is_game(ents[x]) and not is_comp(ents[x]) and x not in known:
                    pg_c = parsed.get(c, (None,))[0]
                    comp_remakes.append((c, x, oldid_url(pg_c["title"], pg_c["rev"]) if pg_c else WD + c))
            parts = []
            stats["remake collection: has-part not used as contents"] += 1
        seen = set(known)
        # games the article says a later update or edition added are not launch contents (they go in the dated
        # release below), even when the article's game list shows them
        later_ids = {game_q(g) for d, gs, _ in later.get(c, []) if cy and d[:4] > cy for g in gs} - {None}
        for x, src in parts:
            xe = ents.get(x)
            if x in seen or not xe or not is_game(xe) or is_comp(xe):
                continue
            if x in later_ids and not src.startswith(WD):
                stats["part dated later by the article (in the dated release instead)"] += 1
                continue
            xy = year(xe)
            if xy and cy and int(xy) > int(cy):
                stats["part skipped: released after the compilation"] += 1
                continue
            if not add_work(x, "game inside a compilation"):
                continue
            seen.add(x)
            comp_parts.append({"release": c, "work": x, "via": "includes", "source": src})
            stats["compilation parts added (" + ("Wikidata" if src.startswith(WD) else "enwiki") + ")"] += 1
        # later additions: a dated release of the compilation that includes everything plus the added games
        for d, gs, sent in later.get(c, []):
            if not cy or d[:4] <= cy:
                continue  # the launch itself, or no launch year to compare with
            xs = [x for x in dict.fromkeys(game_q(g) for g in gs) if x and x != c]
            xs = [x for x in xs if not (year(ents[x]) and int(year(ents[x])) > int(d[:4]))]
            if not xs:
                continue
            src = oldid_url(pg["title"], pg["rev"])
            launch_known = [x for x in xs if x in known]
            new_xs = [x for x in xs if x not in seen]
            for x in launch_known:  # another source counts it from launch; the article dates it later
                moved.append((c, title, x, label(ents[x]), d, src))
            if not new_xs and not launch_known:
                continue
            rk = f"{c}+{d}"
            sent_plats = [plat_of(m) for m in re.findall(r"\[\[([^\]|#]+)", sent)]
            plats = [p for p in plats_here if p in CURRENT] or sorted(ex["runs"].get(c, set()) & set(CURRENT))
            if not plats:
                continue
            if rk not in {r["release"] for r in comp_rows}:
                comp_rows.append({"release": rk, "title": f"{title} (with the games added {d})",
                                  "kind": "compilation", "year": d[:4], "source": src})
                for p in plats:
                    comp_runs.append({"release": rk, "platform": p, "mode": "native", "from": d, "until": "",
                                      "source": src})
            for x in new_xs + launch_known:
                if add_work(x, "game a later edition/update added"):
                    comp_parts.append({"release": rk, "work": x, "via": "includes", "source": src})
                    additions.append((c, title, d, x, label(ents[x]), sent, src))
                    seen.add(x)
                    stats["later additions (dated release)"] += 1
        for c2, o, src in comp_remakes:
            if c2 == c:
                add_derived(c, o, "remake", src, "enwiki lead (collection of remakes)")

    # ---- missing current platforms from the infobox (for compilations and derived-looking works)
    my_rel, my_runs = defaultdict(set), defaultdict(set)
    for r in release_of:
        my_rel[r["work"]].add(r["release"])
    for r in runs_on:
        my_runs[r["release"]].add(r["platform"])
    for q, (pg, _, ib) in parsed.items():
        src = oldid_url(pg["title"], pg["rev"])
        e = ents[q]
        have_wd = set(platforms_of(e, pmap))
        if q in comps:
            key = q
            have = have_wd | ex["runs"].get(q, set()) | {  # another source's release of the same compilation counts
                p for rk in ex["release_of"].get(q, set()) for p in ex["runs"].get(rk, set())}
            for p, d in ib.items():
                if p in CURRENT and p not in have:
                    if p in ("switch2", "ps5", "xboxseries") and not d or p == "pc" and (d or year(e) or "9999")[:4] < "1995":
                        continue  # no date and newer hardware: often only backward compatibility
                    comp_runs.append({"release": key, "platform": p, "mode": "native", "from": d, "until": "",
                                      "source": src})
                    stats[f"compilation platform from infobox: {p}"] += 1
            continue
        if q not in graph_q and q not in works:
            continue
        existing_keys = ex["release_of"].get(q, set()) | my_rel.get(q, set())
        have = have_wd | {p for rk in existing_keys for p in ex["runs"].get(rk, set()) | my_runs.get(rk, set())}
        for p, d in ib.items():
            if p in CURRENT and p not in have:
                if p in ("switch2", "ps5", "xboxseries") and not d or p == "pc" and (d or year(e) or "9999")[:4] < "1995":
                    continue
                rk = q if q in existing_keys else f"{q}@{p}"
                if rk not in releases and rk not in ex["rel_rows"]:
                    releases[rk] = {"release": rk, "title": label(e), "kind": "port", "year": d[:4], "source": src}
                    release_of.append({"release": rk, "work": q, "via": "direct", "source": src})
                runs_on.append({"release": rk, "platform": p, "mode": "native", "from": d, "until": "", "source": src})
                stats[f"work platform from infobox: {p}"] += 1

    # ---- wrong contents in other sources: a "game" inside a compilation that is not a video game on Wikidata
    # ("parallax scrolling" in Commander Keen, "ragdoll physics" in Sonic Dreams Collection), plus hand-found ones
    wrong = []
    for c, ws in sorted(ex["includes"].items()):
        for w in sorted(ws):
            e = ents.get(w)
            if e and p31(e) and not is_game(e) and not is_comp(e):
                labs = ", ".join(l for l in class_labels(p31(e)).values() if l) or "no class label"
                wrong.append({"release": c, "work": w, "work_title": label(e),
                              "reason": f"not a video game on Wikidata (instance of: {labs})", "source": WD + w})
    for c, w, why, src in WRONG_HAND:
        if w in ex["includes"].get(c, set()):
            wrong.append({"release": c, "work": w, "work_title": label(ents[w]) if w in ents else w, "reason": why,
                          "source": src})
    for c, _, x, _, d, src in moved:
        wrong.append({"release": c, "work": x, "work_title": label(ents[x]), "source": src,
                      "reason": f"added by a later update/edition on {d}, not at launch (now in release {c}+{d})"})
    stats["wrong contents rows found in other sources"] = len(wrong)
    # keep the rows found by earlier runs (removed since with --remove-wrong), so the file stays the record
    old_path = SOURCES / H / "wrong_contents.csv"
    if old_path.exists():
        with old_path.open(encoding="utf-8") as f:
            seen_w = {(r["release"], r["work"]) for r in wrong}
            # only rows already deleted from their source; one still there and not found again is no longer wrong
            wrong = [r for r in csv.DictReader(f) if (r["release"], r["work"]) not in seen_w
                     and r["work"] not in ex["includes"].get(r["release"], set())] + wrong
    write_csv(H, "wrong_contents.csv", ["release", "work", "work_title", "reason", "source"], wrong)

    # ---- write
    w_rows = list(works.values())
    r_rows = list(releases.values()) + comp_rows
    ro_rows = release_of + comp_parts
    run_rows = runs_on + comp_runs
    known_keys = set(works) | graph_q | {r["release"] for r in comp_rows}
    d_rows = [r for r in derived.values() if r["work"] in known_keys and r["from_work"] in known_keys]
    write_csv(H, "works.csv", HEADERS["works.csv"], w_rows)
    write_csv(H, "releases.csv", HEADERS["releases.csv"], r_rows)
    write_csv(H, "release_of.csv", HEADERS["release_of.csv"], ro_rows)
    write_csv(H, "runs_on.csv", HEADERS["runs_on.csv"], run_rows)
    write_csv(H, "derived.csv", HEADERS["derived.csv"], d_rows)
    write_csv(H, "launch_contents_dated_later.csv", ["compilation", "title", "work", "work_title", "added", "source"],
              [dict(zip(["compilation", "title", "work", "work_title", "added", "source"], m)) for m in moved])
    write_csv(H, "later_additions.csv", ["compilation", "title", "date", "work", "work_title", "sentence", "source"],
              [dict(zip(["compilation", "title", "date", "work", "work_title", "sentence", "source"], a))
               for a in additions])
    counts = {"works.csv": len(w_rows), "releases.csv": len(r_rows), "release_of.csv": len(ro_rows),
              "runs_on.csv": len(run_rows), "derived.csv": len(d_rows), "later_additions.csv": len(additions)}
    (RAW / "stats.json").write_text(json.dumps({"stats": stats, "counts": counts}, indent=1), encoding="utf-8")
    return {"counts": counts, "stats": stats}


def remove_wrong() -> Counter:
    """Delete the rows listed in wrong_contents.csv from the other sources' release_of.csv (via includes only)."""
    stats: Counter = Counter()
    with (SOURCES / H / "wrong_contents.csv").open(encoding="utf-8") as f:
        bad = {(r["release"], r["work"]) for r in csv.DictReader(f)}
    for path in sorted(SOURCES.glob("*/release_of.csv")):
        if path.parent.name == H:
            continue
        with path.open(encoding="utf-8", newline="") as f:
            rd = csv.DictReader(f)
            header, rows = rd.fieldnames, list(rd)
        keep = [r for r in rows if not (r["via"] == "includes" and (r["release"], r["work"]) in bad)]
        if len(keep) != len(rows):
            with path.open("w", encoding="utf-8", newline="") as f:
                w = csv.DictWriter(f, fieldnames=header, lineterminator="\n")
                w.writeheader()
                w.writerows(keep)
            stats[f"removed from {path.parent.name}/release_of.csv"] = len(rows) - len(keep)
    return stats


STORE_OF = {"xboxone": "ms-store", "xboxseries": "ms-store", "ps4": "ps-store", "ps5": "ps-store",
            "switch": "eshop-switch", "switch2": "eshop-switch2"}
CONSOLE_LAUNCH = {"switch": 2017, "switch2": 2025, "ps4": 2013, "ps5": 2020, "xboxone": 2013, "xboxseries": 2020}


def stores(limit: int | None = None, only: str | None = None) -> Counter:
    """Store listing checks for this source's new console releases, with the store harvesters' own search and decision
    code (as editions.py does): listed -> sells.csv, not listed -> not_listed.csv, unsure -> neither. Decisions are
    cached in data/raw/coverage/stores.json, so a rerun only checks what is new. A release older than the console
    (Wikidata over-claiming a platform) is not checked: the route query ignores it anyway."""
    from . import editions, eshop, msstore
    stats: Counter = Counter()
    groups = {"ms": ("xboxone", "xboxseries"), "ps": ("ps4", "ps5"), "eshop": ("switch", "switch2")}
    cache = {}
    for g in groups:  # one cache file per store, so the three stores can be checked by parallel runs
        f = RAW / f"stores-{g}.json"
        if f.exists():
            cache.update(json.loads(f.read_text(encoding="utf-8")))
    cache_path = RAW / f"stores-{only}.json" if only else None
    with (SOURCES / H / "releases.csv").open(encoding="utf-8") as f:
        rels = list(csv.DictReader(f))
    with (SOURCES / H / "runs_on.csv").open(encoding="utf-8") as f:
        runs = defaultdict(set)
        for r in csv.DictReader(f):
            runs[r["release"]].add(r["platform"])
    ex = existing()
    checked = set()
    for path in SOURCES.glob("*/sells.csv"):
        if path.parent.name != H:
            with path.open(encoding="utf-8") as f:
                checked |= {(r["store"], r["release"]) for r in csv.DictReader(f)}
    for path in SOURCES.glob("*/not_listed.csv"):
        if path.parent.name != H:
            with path.open(encoding="utf-8") as f:
                checked |= {(r["store"], r["release"]) for r in csv.DictReader(f)}
    todo = []
    for r in rels:
        for p in sorted(runs.get(r["release"], ())):
            if p not in STORE_OF or (STORE_OF[p], r["release"]) in checked:
                continue
            y = r["year"] or ""
            if y.isdigit() and int(y) < CONSOLE_LAUNCH[p]:
                stats["not checked: release older than the console"] += 1
                continue
            if "+" in r["release"]:
                stats["not checked: dated later-contents release"] += 1
                continue
            todo.append((r, p))
    stats["to check"] = len(todo)
    scache = msstore._load("search.json")
    app, key = eshop.algolia_keys()
    shared = eshop.shared_names()
    done = 0
    for r, p in todo[:limit]:
        ck = f"{r['release']}|{p}"
        if only and p not in groups[only]:
            continue
        if ck not in cache and cache_path is not None:
            work = r["release"].split("@")[0]
            row = {"release": r["release"], "title": r["title"], "year": r["year"], "kind": r["kind"],
                   "platforms": p, "work": work, "released": ""}
            try:
                if p in ("xboxone", "xboxseries"):
                    dec, info = editions.check_ms(row, scache)
                elif p in ("ps4", "ps5"):
                    dec, info = editions.check_ps(row)
                else:
                    dec, info = editions.check_eshop(row, "Nintendo Switch" if p == "switch" else "Nintendo Switch 2",
                                                     app, key, shared)
            except Exception as e:  # noqa: BLE001 - one bad lookup must not stop the run
                log(f"    {r['release']} {p}: {type(e).__name__} {e}")
                dec, info = "unsure", None
            cache[ck] = {"dec": dec, "info": info, "checked": TODAY}
            done += 1
            if done % 50 == 0:
                cache_path.write_text(json.dumps({k: v for k, v in cache.items()
                                                  if k.rsplit("|", 1)[1] in groups[only]}), encoding="utf-8")
                log(f"    store checks {done}/{len(todo)}")
        if ck in cache:
            stats[f"{STORE_OF[p]}: {cache[ck]['dec']}"] += 1
        else:
            stats[f"{STORE_OF[p]}: not checked yet"] += 1
    if cache_path is not None:
        cache_path.write_text(json.dumps({k: v for k, v in cache.items() if k.rsplit("|", 1)[1] in groups[only]}),
                              encoding="utf-8")
        return stats  # a per-store run only fills its cache; `--stores` without --only writes the CSVs
    sells, not_listed = [], []
    for r, p in todo:
        c = cache.get(f"{r['release']}|{p}")
        if not c:
            continue
        if c["dec"] == "listed":
            sells.append({"store": STORE_OF[p], "release": r["release"], "from": c["info"]["from"], "until": "",
                          "source": c["info"]["source"]})
        elif c["dec"] == "not":
            not_listed.append({"store": STORE_OF[p], "release": r["release"], "checked": c["checked"],
                               "query": c["info"]["query"], "source": c["info"]["source"]})
    write_csv(H, "sells.csv", HEADERS["sells.csv"], sells)
    write_csv(H, "not_listed.csv", ["store", "release", "checked", "query", "source"], not_listed)
    stats["sells rows"] = len(sells)
    stats["not_listed rows"] = len(not_listed)
    (RAW / "stores_stats.json").write_text(json.dumps(stats, indent=1), encoding="utf-8")
    return stats


REPORT_METHOD = """## 1. Why games were missing

`wikidata.py` never asks Wikidata for "all games". Its works are a seed set: every QID another source already names
(store, catalogue and subscription sources), a 46-game test set, and 300 pre-2010 games from the enwiki "List of
best-selling ... video games" pages; from those seeds it follows only remaster/remake/port links (P144, P4969,
P5059). There was no platform, sitelink or VGHF filter beyond that: the seed set was the filter. A game no store or
catalogue source named and no best-seller list showed (Chibi-Robo!, Scott Pilgrim vs. the World: The Game, Panzer
Dragoon Saga) could not enter the graph. A second gap: sources added after the Wikidata harvest ran (subscription
history, closed Nintendo stores, Arcade Archives) name QIDs whose other Wikidata platforms were never written.

## 2. Selection rule (the notability threshold)

A Wikidata item becomes a work when it

1. is a video game: P31 video game / video game remaster / remake / edition, or a class whose English label says
   "video game" and is not a series, franchise, mechanic, term, genre, developer, hardware, unfinished project, mod
   ... (`NOT_GAME` in the harvester: "parallax scrolling" is a *video game term*, not a game);
2. has an **English Wikipedia article** (the notability threshold: someone wrote it up, with sources); and
3. lists in P400 at least one platform we model (`data/curated/platforms.yaml`).

Each such work gets one `<QID>@<platform>` release per modelled P400 platform (`original`/`port`, the
platform-qualified P577 date), exactly as `wikidata.py` writes them (its helpers are reused). Works already in another
source keep that source's rows; works a later source added get the `<QID>@<platform>` releases they lack.

## 3. Compilations

Candidates on current platforms (Switch, Switch 2, PS4, PS5, Xbox One, Xbox Series, PC): Wikidata P31 compilation or
bundle; a game item whose P527 lists two or more full games (episodes and series excluded); an item whose enwiki lead
opens "is a ... compilation/collection" (Atari 50); the compilations the compilations source already has; and items
with no enwiki article whose label looks like a collection, read through the redirect their label makes (Disney
Classic Games: Aladdin and The Lion King is a section of *Disney's Aladdin (Genesis video game)*).

Contents: Wikidata P527 / inverse P361; the enwiki lead ("It is a high-definition remaster of *Final Fantasy X* and
*Final Fantasy X-2*"); for compilations new to the graph, the compilations source's own table/list parser; for a
compilation described in a section of another article, that section's sentences (in a broader section such as
"Later releases" only the sentences that name the compilation; the article's own game counts as inside it). A part
released after the compilation is dropped.

**Contents added later.** Sentences saying an update, DLC or later edition added games are read with their date (the
release date in the sentence; else, when the sentence says games were added or the one before it speaks of the later
edition, the latest release date in the two sentences before it). Those games go into a dated release
`<QID>+<YYYY-MM-DD>` of the compilation that runs on its current platforms from that date (`later_additions.csv`), and
are kept out of the launch contents even when the article's game list shows them. A section headed by a sibling's
title (*Capcom Arcade 2nd Stadium* inside the *Capcom Arcade Stadium* article) is not read as this compilation's.

A collection whose lead says it holds remakes (Another Code: Recollection) gets no contents: its originals are linked
as `remake`, which routes do not follow.

## 4. Remasters, ports, editions

For a derived work with a current-platform release: Wikidata P144 based on, P4969 derivative work (stated on the
original), P8646 expansion of, P5059 modified version of, P629 edition of; then the enwiki lead of every game in the
graph ("is a remake of", "is an enhanced version of", "is a port of", "It includes remakes of"). The relation must be
about the article's subject ("..., which was an updated version of *Fatal Fury 2*" is skipped) and only the object of
"of" counts ("a remake of *The Journeyman Project*, using some of the actors from *Buried in Time*" links only the
first). Kinds: remaster, port, edition, remake, compilation, expansion (P8646, not followed as the same game) and
derivative (Wikidata says only "based on"; build.py's title rule decides). A lead's specific kind replaces a bare
Wikidata `derivative`. Pairs another source already states are left to it.

**Missing platforms from the infobox.** Wikidata P400 often lacks a later port. For every game and compilation article
read, current platforms in the infobox `platforms` field that the graph lacks are added with the earliest date the
`released` field gives for that platform ('''Switch''', '''Xbox One''' {{Vgrelease|JP|April 11, 2019|...}}). Not added:
Switch 2 / PS5 / Xbox Series with no date (often only backward compatibility) and "PC" before 1995 (DOS, not Windows).

**Store listings** for the new console releases (released no earlier than the console, not already listed or
checked by another source): the store harvesters' own search and decision code, as `editions.py` uses it. Listed ->
`sells.csv` (the listing's own release date); not listed -> `not_listed.csv` (check date); unsure -> neither, so the
release shows as "listing not checked".

## 5. How rows match our ids

- Works and releases use Wikidata QIDs; a release is `<QID>@<platform>` (as `wikidata.py`), a compilation's release
  is its QID (as `compilations.py`), a later-contents release `<QID>+<YYYY-MM-DD>`.
- An enwiki title becomes a QID through the page's `wikibase_item` (redirects followed); a linked title counts only if
  its item passes the video-game test (a console, a company or a character link is dropped there).
- Every row's `source` is the Wikidata item (`https://www.wikidata.org/wiki/Q...`), the enwiki revision it was read
  from (`...&oldid=...`) or the store page/search.
"""

REPORT_GAPS = """## Known errors and gaps

- **Notability = enwiki article.** Games with only another language's article, or no P400, are not added. Wikidata
  P400 over-claims (a 2001 game listed for Xbox Series): the route query ignores a native release older than its
  console, and the store checks skip them.
- **Same-year Deluxe/Gold editions** (P629) are added as editions (the same game); `editions.py` leaves them out. A
  bought Deluxe edition does play the game, but they are near-duplicates.
- **Later additions** are found only where the article links the added games and dates them (Sonic Origins Plus,
  Atari 50's 2023 update and 2024 Expanded Edition, Disney Classic Games Collection). SNK 40th Anniversary
  Collection's 2018 DLC names its games without links and is missed. Atari 50's two 2024 timelines are both dated
  2024-11-08 (the later date in the text; "The Wider World of Atari" came on 2024-09-26): six weeks late, never early.
- **Lead parse** reads the first two lead paragraphs only; a lead that calls a remake a "remaster" is taken at its
  word (`tools/audit_same_game.py` is the check, section "Same-game audit").
- **Infobox dates** are the earliest date the infobox gives for that platform (often Japan's). A 2027 date in an
  infobox (an announced release) is kept: the route appears only from that date.
- **Section-described compilations** list only games the section links; the article's own game is assumed inside.
- **Store checks**: "unsure" writes neither row, so those releases show as "listing not checked" on consoles. PC
  releases are not checked here. A not-listed row says only that the US store search found no purchasable match.
- `compilations.py` still accepts any class whose label says "video game"; rerunning it would bring back the four
  mechanic/term rows removed below until it uses a stricter test.
"""


def write_report() -> None:
    """report.md from the run's stats, the CSVs, the store tallies and the hand checks (hand_checks.csv,
    before_after.csv)."""
    D = SOURCES / H
    rd = lambda n: list(csv.DictReader((D / n).open(encoding="utf-8"))) if (D / n).exists() else []
    st = json.loads((RAW / "stats.json").read_text(encoding="utf-8"))
    stats, counts = st["stats"], st["counts"]
    sst = json.loads((RAW / "stores_stats.json").read_text(encoding="utf-8")) if (RAW / "stores_stats.json").exists() else {}
    rel, ro, der = rd("releases.csv"), rd("release_of.csv"), rd("derived.csv")
    inc = [r for r in ro if r["via"] == "includes"]
    L = [f"# Coverage source report ({TODAY})", "",
         "Harvester: `src/playable/harvest/coverage.py`. Sources: Wikidata (CC0) through the query service; English "
         "Wikipedia (CC BY-SA 4.0) leads, infoboxes and compilation articles, each row citing the revision read "
         "(`oldid`); the Microsoft Store, PlayStation Store and Nintendo eShop for listings.", "", REPORT_METHOD,
         "## 6. Counts", "",
         f"- items with an enwiki article and a modelled P400 platform: {stats.get('items with an enwiki article and a modelled P400', 0)}; "
         f"already in the graph: {stats.get('already in the graph', 0)}; not a video game class: "
         f"{stats.get('skipped: not a video game class', 0)}",
         f"- new works: {counts['works.csv']} ({stats.get('new works: enwiki article + modelled platform', 0)} by the "
         "selection rule, the rest reached through links: originals of remasters, games inside compilations)",
         f"- releases: {counts['releases.csv']} ({sum(1 for r in rel if r['kind'] == 'compilation')} compilation releases, "
         f"{sum(1 for r in rel if '+' in r['release'])} of them dated later-contents releases); "
         f"{stats.get('releases added to works already in the graph (their Wikidata platforms)', 0)} are releases added "
         "to works another source added after the Wikidata harvest",
         f"- platforms from infoboxes: " + ", ".join(f"{k.rsplit(': ', 1)[1]} {v}" for k, v in sorted(stats.items())
                                                     if k.startswith("work platform from infobox")) +
         " (works); " + ", ".join(f"{k.rsplit(': ', 1)[1]} {v}" for k, v in sorted(stats.items())
                                  if k.startswith("compilation platform from infobox")) + " (compilations)",
         f"- compilation contents: {len(inc)} rows in {len({r['release'].split('+')[0] for r in inc})} compilations "
         f"({sum(1 for r in inc if 'wikidata.org' in r['source'])} from Wikidata, "
         f"{sum(1 for r in inc if 'wikipedia.org' in r['source'])} from enwiki); later additions: "
         f"{counts.get('later_additions.csv', 0)} games (`later_additions.csv`)",
         f"- derived links: {counts['derived.csv']} (" + ", ".join(f"{k} {v}" for k, v in
                                                       Counter(r['kind'] for r in der).most_common()) + "); "
         f"{sum(1 for r in der if 'wikipedia.org' in r['source'])} from enwiki leads; pairs already stated by "
         f"another source left to it: {sum(v for k, v in stats.items() if k.startswith('derived: already stated'))}",
         "- store checks: " + (", ".join(f"{k} {v}" for k, v in sorted(sst.items())) or "not run"), "",
         "Skips and other counts from the last run:", ""]
    L += [f"- {k}: {v}" for k, v in sorted(stats.items())]
    wrong = rd("wrong_contents.csv")
    L += ["", "## 7. Wrong rows removed from other sources", "",
          f"`wrong_contents.csv` ({len(wrong)} rows), deleted from the other sources' `release_of.csv` with "
          "`--remove-wrong`:", "", '| compilation | "game" removed | why | source |', "|---|---|---|---|"]
    L += [f"| {r['release']} | {r['work_title']} ({r['work']}) | {r['reason']} | {r['source']} |" for r in wrong]
    hc = rd("hand_checks.csv")
    L += ["", "## 8. Hand checks", "",
          f"{len(hc)} rows read by hand against their source (Wikidata item, the enwiki revision cited, or the store "
          f"page): {sum(1 for r in hc if r['verdict'] == 'ok')} right, "
          f"{sum(1 for r in hc if r['verdict'] == 'fixed')} wrong and fixed in the harvester before the final run, "
          f"{sum(1 for r in hc if r['verdict'] not in ('ok', 'fixed'))} with a remaining issue.", "",
          "| what | row | verdict | note |", "|---|---|---|---|"]
    L += [f"| {r['what']} | {r['row']} | {r['verdict']} | {r['note']} |" for r in hc]
    ba = rd("before_after.csv")
    if ba:
        L += ["", "## 9. Before and after (built stores, same other sources)", "",
              "| measure | before | after |", "|---|---|---|"]
        L += [f"| {r['measure']} | {r['before']} | {r['after']} |" for r in ba]
    L += ["", REPORT_GAPS]
    (D / "report.md").write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")


def main() -> int:
    if "--report" in sys.argv:
        write_report()
        return 0
    if "--remove-wrong" in sys.argv:
        for k, v in sorted(remove_wrong().items()):
            log(f"  {k}: {v}")
        return 0
    if "--stores" in sys.argv:
        lim = next((int(a.split("=")[1]) for a in sys.argv if a.startswith("--limit=")), None)
        only = next((a.split("=")[1] for a in sys.argv if a.startswith("--only=")), None)
        for k, v in sorted(stores(lim, only).items()):
            log(f"  {k}: {v}")
        return 0
    res = harvest()
    for k, v in sorted(res["stats"].items()):
        log(f"  {k}: {v}")
    log("rows:", res["counts"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
