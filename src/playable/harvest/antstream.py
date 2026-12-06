"""Antstream Arcade harvester: the retro streaming catalogue, dated from Internet Archive snapshots.

Antstream's own games list is the only catalogue source. It has changed shape over the years, so each snapshot has
its own parser:

  * 2019-11-17  antstream.com/gameslist (Wix): a Wix Data collection embedded in the page (title + "format").
  * 2023-07-14, 2024-06-18, 2024-10-05  antstream.com/games (Wix): one table per original platform, titles only.
    2023-07-14 is the first full list after the VGHF survey date (2023-04-15); none was archived between Aug 2020
    and Jul 2023 (the /gameslist page was a 404 then).
  * today: the live site's own catalogue (www.antstream.com loads a JS module holding every game: id, title,
    platform, year, studio).
Archived /gameslist pages from Nov 2024 on show only the first 100 games (paged), so they are not used: a title
missing from a partial list says nothing.

Dated link evidence: Internet Archive captures of Antstream game pages (live.antstream.com `/game-details/<game id>`
and the web player appstart.antstream.com `?gameid=<game id>`) made before the 2023-07-14 snapshot. The game id
is Antstream's own id, the same one today's catalogue uses, so a capture shows that the game had a page on that
date. It can only move `from` earlier for a game still listed today; it is never used to decide a removal.

Each catalogue entry (title + original platform) is mapped to a Wikidata item when exactly one video game item
(P31 Q7889) has that title as its English label or alias AND lists that platform in P400 (one Wikidata Query
Service query per platform returns every item with that P400, its labels, aliases, P31 check and P577 years).
Titles are compared normalised (case, punctuation, accents, a leading "The", II/III/IV = 2/3/4); a title like
"Brutal Football (Brutal Sports Football)" or "Barbarian 2 / Axe of Rage" is also tried as either name. Several
candidates are separated by the release year (P577) only when the catalogue gives a year and exactly one matches.
Everything else gets a `local:` key; nothing is guessed (e.g. a Wikidata item that lists the C64 and Amiga
versions but not the arcade original is not used for Antstream's arcade entry).

Rows: one emulated release `emu:antstream:<work>` per work, offered by service `antstream`.
  `from`  = the earliest snapshot (or link capture) that shows any of the work's entries;
  `until` = the first full snapshot after the last one showing it, when the work is no longer listed today.
  `source` = the Internet Archive URL of the snapshot behind `from` (today's list: https://www.antstream.com/gameslist).

Run: python -I -m playable.harvest.antstream   (outputs in data/sources/antstream/, raw cache in data/raw/antstream/)
"""
from __future__ import annotations

import csv
import hashlib
import json
import re
import sys
import time
import unicodedata
from collections import Counter, defaultdict
from datetime import date
from html.parser import HTMLParser

import requests

from playable.harvest.common import RAW, SOURCES, UA, get, write_csv

H = "antstream"
OUT = SOURCES / H
CACHE = RAW / H
TODAY = date.today().isoformat()
SURVEY_DATE = "2023-04-15"
SITE = "https://www.antstream.com/"
CURRENT_URL = "https://www.antstream.com/gameslist"

# (date, IA timestamp, original URL, parser). Full lists only, oldest first.
SNAPSHOTS = [
    ("2019-11-17", "20191117071731", "https://www.antstream.com/gameslist", "wixdata"),
    ("2023-07-14", "20230714181411", "https://www.antstream.com/games", "wixtables"),
    ("2024-06-18", "20240618135107", "https://www.antstream.com/games", "wixtables"),
    ("2024-10-05", "20241005161013", "https://www.antstream.com/games", "wixtables"),
]
LINK_CDX_TO = "20230714"  # link captures up to the first post-survey full snapshot

# Antstream's platform labels (all snapshots) -> (display name, platforms.yaml id or "", Wikidata P400 values).
# Wikidata items checked with wbgetentities/wbsearchentities on 2026-12-07.
PLATFORMS = {
    "c64": ("Commodore 64", "c64", {"Q99775"}),
    "spectrum": ("ZX Spectrum", "", {"Q23882"}),
    "zx spectrum": ("ZX Spectrum", "", {"Q23882"}),
    "arcade": ("Arcade", "arcade", {"Q192851"}),
    "amiga": ("Amiga", "", {"Q100047", "Q384656", "Q471158", "Q471094", "Q471102", "Q471144"}),  # Amiga, A500-A4000
    "megadrive": ("Mega Drive", "genesis", {"Q10676"}),
    "genesis": ("Mega Drive", "genesis", {"Q10676"}),
    "snes": ("SNES", "snes", {"Q183259"}),
    "amstrad cpc": ("Amstrad CPC", "", {"Q478829", "Q4862171", "Q2844516"}),
    "amstrad": ("Amstrad CPC", "", {"Q478829", "Q4862171", "Q2844516"}),
    "amstard": ("Amstrad CPC", "", {"Q478829", "Q4862171", "Q2844516"}),  # typo in the 2023-24 table header
    "nes": ("NES", "nes", {"Q172742"}),
    "atari 8 bit": ("Atari 8-bit", "", {"Q249075", "Q3306898"}),
    "atari 8-bit": ("Atari 8-bit", "", {"Q249075", "Q3306898"}),
    "atari 2600": ("Atari 2600", "", {"Q206261"}),
    "atari 5200": ("Atari 5200", "", {"Q743222"}),
    "atari 7800": ("Atari 7800", "", {"Q753600"}),
    "atari lynx": ("Atari Lynx", "", {"Q753657"}),
    "msx": ("MSX", "", {"Q853547", "Q11232203"}),
    "msx2": ("MSX", "", {"Q853547", "Q11232203"}),
    "sony playstation": ("PlayStation", "ps1", {"Q10677"}),
    "ps1": ("PlayStation", "ps1", {"Q10677"}),
    "intellivision": ("Intellivision", "", {"Q1061441"}),
    "dos": ("MS-DOS", "dos", {"Q47604", "Q170434"}),  # MS-DOS, DOS
    "gameboy": ("Game Boy", "gb", {"Q186437"}),
    "game boy": ("Game Boy", "gb", {"Q186437"}),
    "gameboy color": ("Game Boy Color", "gbc", {"Q203992"}),
    "gameboy advance": ("Game Boy Advance", "gba", {"Q188642"}),
    "windows 9x": ("Windows", "pc", {"Q1406"}),
    "console 8": ("Console 8", "", set()),
}
VIDEO_GAME = "Q7889"
HEADERS = {
    "works.csv": ["work", "title", "year", "orig_platforms", "mobygames_id", "source"],
    "releases.csv": ["release", "title", "kind", "year", "source"],
    "release_of.csv": ["release", "work", "via", "source"],
    "offers.csv": ["service", "release", "from", "until", "source"],
}
UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")

_ia = requests.Session()
_ia.headers["User-Agent"] = UA
_last_ia = [0.0]


# ------------------------------------------------------------------------------------------------- fetching
def fetch(url: str, name: str, *, pace: float = 6.0) -> str:
    """GET as UTF-8 text with a raw cache in data/raw/antstream/ and back-off (the Internet Archive rate-limits and
    sometimes answers 'Temporarily Offline')."""
    path = CACHE / name
    if path.exists():
        return path.read_text(encoding="utf-8")
    for attempt in range(7):
        wait = pace - (time.monotonic() - _last_ia[0])
        if wait > 0:
            time.sleep(wait)
        try:
            r = _ia.get(url, timeout=180)
        except requests.RequestException as e:
            print(f"  {e.__class__.__name__} on {url}; retrying", file=sys.stderr)
            _last_ia[0] = time.monotonic()
            time.sleep(min(120, 10 * 2 ** attempt))
            continue
        _last_ia[0] = time.monotonic()
        text = r.content.decode("utf-8", "replace")
        if r.status_code in (429, 502, 503, 504) or "Temporarily Offline" in text[:3000]:
            print(f"  HTTP {r.status_code} on {url}; backing off", file=sys.stderr)
            time.sleep(min(180, 15 * 2 ** attempt))
            continue
        r.raise_for_status()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return text
    raise RuntimeError(f"gave up on {url}")


def ia_url(ts: str, url: str) -> str:
    return f"https://web.archive.org/web/{ts}/{url}"


# ------------------------------------------------------------------------------------------------- parsing
def norm(t: str) -> str:
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower()
    t = t.replace("&", " and ").replace("'", "").replace("’", "")
    t = re.sub(r"[^a-z0-9]+", " ", t).strip()
    t = " ".join(WORDS.get(w, w) for w in t.split())
    return re.sub(r"^the ", "", t)


WORDS = {"ii": "2", "iii": "3", "iv": "4", "pt": "part", "jnr": "jr"}


def alternates(title: str) -> list[str]:
    """Other names in a title: 'Brutal Football (Brutal Sports Football)' and 'Barbarian 2 / Axe of Rage' give both
    names. A one-word aside like '(Game)' is not taken as a name."""
    m = re.fullmatch(r"(.+?)\s*\((.+)\)\s*", title)
    if m:
        return [x for x in (m.group(1), m.group(2)) if len(norm(x).split()) >= 2 or x is m.group(1)]
    parts = re.split(r"\s+/\s*|\s*/\s+", title)
    return parts if len(parts) == 2 and all(norm(x) for x in parts) else []


def slug(s: str) -> str:
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def platform(label: str) -> str | None:
    key = re.sub(r"\s+", " ", label.strip().lower())
    return key if key in PLATFORMS else None


class Tables(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tables: list[list[list[str]]] = []
        self.row = self.cell = None

    def handle_starttag(self, tag, attrs):
        if tag == "table":
            self.tables.append([])
        elif tag == "tr" and self.tables:
            self.row = []
            self.tables[-1].append(self.row)
        elif tag in ("td", "th") and self.row is not None:
            self.cell = []

    def handle_endtag(self, tag):
        if tag in ("td", "th") and self.cell is not None:
            self.row.append(" ".join("".join(self.cell).split()))
            self.cell = None
        elif tag == "table":
            self.row = None

    def handle_data(self, data):
        if self.cell is not None:
            self.cell.append(data)


def parse_wixdata(html: str, stats: Counter) -> list[tuple[str, str]]:
    """2019 /gameslist: Wix Data items {"format": "C64, Spectrum", "_id": ..., "title": ...} embedded in the page."""
    items = {}
    pat = (r'\{"format":"((?:[^"\\]|\\.)*)","_id":"([0-9a-f-]{36})"(?:[^{}]|\{[^{}]*\})*?'
           r'"title":"((?:[^"\\]|\\.)*)"\}')
    for m in re.finditer(pat, html):
        items[m.group(2)] = (json.loads(f'"{m.group(3)}"'), json.loads(f'"{m.group(1)}"'))
    out = []
    for title, fmt in items.values():
        stats["items read"] += 1
        for f in re.split(r"\s*,\s*", fmt):
            p = platform(f)
            if not p:
                stats[f"skipped: unknown platform label {f!r}"] += 1
                continue
            out.append((title.strip(), p))
    return out


def parse_wixtables(html: str, stats: Counter) -> list[tuple[str, str]]:
    """2023-24 /games: one Wix table per platform; header cells like 'Amiga 0 -H', 'C64 I - P', 'Amstard Q - Z'."""
    p = Tables()
    p.feed(html)
    out = []
    for t in p.tables:
        if not t:
            continue
        labels = {re.sub(r"\s+[0-9A-Z]\s*-\s*[A-Z]$", "", c).strip() for c in t[0]} - {"Title"}
        keys = [platform(x) for x in labels]
        if None in keys or len({PLATFORMS[k][0] for k in keys}) != 1:
            stats[f"skipped table: header {t[0]!r}"] += 1
            continue
        pl = keys[0]
        for row in t[1:]:
            for cell in row:
                if not cell:
                    continue
                stats["cells read"] += 1
                out.append((cell, pl))
    return out


def current_catalogue() -> list[dict]:
    """The live site's catalogue module (assets/gamesCatalog-*.js, a JSON.parse(`...`) literal)."""
    home = fetch(SITE, f"current-{TODAY}-home.html", pace=1)
    index = re.search(r'src="(/assets/index-[^"]+\.js)"', home).group(1)
    js = fetch(SITE.rstrip("/") + index, f"current-{TODAY}-index.js", pace=1)
    mod = re.search(r'"assets/(gamesCatalog-[^"]+\.js)"', js).group(1)
    cat = fetch(SITE + "assets/" + mod, f"current-{TODAY}-{mod}", pace=1)
    i = cat.index("JSON.parse(`") + len("JSON.parse(`")
    j = cat.index("`)", i)
    # Template-literal escapes: \\ -> \ (the JSON's own escapes survive), \` -> `.
    raw = re.sub(r"\\([\\`$])", r"\1", cat[i:j])
    return json.loads(raw)


LINK_PAGES = [  # (CDX prefix, cache name, game id pattern in the captured URL)
    ("live.antstream.com/game-details/", "game-details", r"https?://live\.antstream\.com/game-details/(%s)"),
    ("appstart.antstream.com/", "appstart", r"https?://appstart\.antstream\.com/.*[?&]gameid=(%s)"),
]


def link_captures() -> dict[str, tuple[str, str]]:
    """Antstream game id -> (earliest capture date, capture URL) of its game page on live.antstream.com or
    appstart.antstream.com (the web player), from the Internet Archive CDX index."""
    best: dict[str, tuple[str, str]] = {}
    for prefix, name, pat in LINK_PAGES:
        text = fetch(f"https://web.archive.org/cdx/search/cdx?url={prefix}&matchType=prefix"
                     f"&to={LINK_CDX_TO}&fl=original,timestamp,statuscode&limit=50000",
                     f"cdx-{name}-to-{LINK_CDX_TO}.txt")
        for line in text.splitlines():
            parts = line.split()
            if len(parts) < 2 or not parts[1].isdigit():
                continue
            orig, ts = parts[0], parts[1]
            m = re.match(pat % UUID.pattern, orig)
            if not m:
                continue
            d = f"{ts[:4]}-{ts[4:6]}-{ts[6:8]}"
            if m.group(1) not in best or d < best[m.group(1)][0]:
                best[m.group(1)] = (d, ia_url(ts, orig))
    return best


# ------------------------------------------------------------------------------------------------- Wikidata
SPARQL = """SELECT ?item ?name ?game ?year WHERE { ?item wdt:P400 wd:%s .
  { ?item rdfs:label ?name } UNION { ?item skos:altLabel ?name }
  FILTER(LANG(?name) IN ("en", "mul"))
  BIND(EXISTS { ?item wdt:P31 wd:%s } AS ?game)
  OPTIONAL { ?item wdt:P577 ?d . BIND(YEAR(?d) AS ?year) } }"""
# Platforms with too many games for a full dump (Windows: >100 MB): ask only for the exact catalogue titles.
SPARQL_TITLES = """SELECT ?item ?name ?game ?year WHERE { VALUES ?name { %s }
  ?item rdfs:label|skos:altLabel ?name . ?item wdt:P400 wd:%s .
  BIND(EXISTS { ?item wdt:P31 wd:%s } AS ?game)
  OPTIONAL { ?item wdt:P577 ?d . BIND(YEAR(?d) AS ?year) } }"""
BIG_PLATFORMS = {"Q1406"}


def wikidata_index(titles: dict[str, set[str]]) -> tuple[dict[str, dict[str, set[str]]], dict[str, dict]]:
    """Per platform QID: normalised English label/alias -> items whose P400 (platform) includes it; plus, per item,
    whether P31 (instance of) includes video game and its P577 (publication date) years. One WDQS query a platform
    (`titles`: platform QID -> catalogue titles, used only for BIG_PLATFORMS)."""
    idx: dict[str, dict[str, set[str]]] = {}
    info: dict[str, dict] = defaultdict(lambda: {"game": False, "years": set()})
    for q in sorted(titles):
        if q in BIG_PLATFORMS:
            vals = " ".join(f"{json.dumps(t)}@{lang}" for t in sorted(titles[q]) for lang in ("en", "mul"))
            query = SPARQL_TITLES % (vals, q, VIDEO_GAME)
        else:
            query = SPARQL % (q, VIDEO_GAME)
        for attempt in range(5):  # WDQS answers 502/504 now and then; common.get already retries 429/503
            try:
                d = get("https://query.wikidata.org/sparql", {"query": query, "format": "json"}, min_interval=2.0)
                break
            except (requests.HTTPError, requests.ConnectionError, ValueError) as e:
                print(f"  WDQS {e.__class__.__name__} for platform {q}; retrying", file=sys.stderr)
                # common.get caches the body before parsing it: drop a truncated answer so the retry refetches.
                params = {"query": query, "format": "json"}
                h = hashlib.sha1(("https://query.wikidata.org/sparql" + json.dumps(params, sort_keys=True)).encode())
                (RAW / "http" / h.hexdigest()).unlink(missing_ok=True)
                time.sleep(20 * (attempt + 1))
        else:
            raise SystemExit(f"WDQS kept failing for platform {q}")
        m: dict[str, set[str]] = defaultdict(set)
        for b in d["results"]["bindings"]:
            item = b["item"]["value"].rsplit("/", 1)[1]
            m[norm(b["name"]["value"])].add(item)
            info[item]["game"] |= b["game"]["value"] == "true"
            if "year" in b and b["year"]["value"].lstrip("-").isdigit():
                info[item]["years"].add(int(b["year"]["value"]))
        idx[q] = m
    return idx, info


# ------------------------------------------------------------------------------------------------- main
def main() -> int:
    stats: dict[str, Counter] = defaultdict(Counter)

    # 1. Read every snapshot into entries keyed (normalised title, platform key).
    def key(title: str, pl: str) -> tuple[str, str]:
        return norm(title), PLATFORMS[pl][0]

    entries: dict[tuple[str, str], dict] = {}

    def entry(title: str, pl: str) -> dict:
        k = key(title, pl)
        if k not in entries:
            entries[k] = {"title": title, "pl": pl, "year": "", "id": "", "seen": {}, "link": None}
        return entries[k]

    cur = current_catalogue()
    for g in cur:
        s = stats["today"]
        s["items read"] += 1
        pl = platform(g.get("platform", ""))
        if not pl:
            s[f"skipped: unknown platform label {g.get('platform')!r}"] += 1
            continue
        if not g.get("title", "").strip():
            s["skipped: empty title"] += 1
            continue
        e = entry(g["title"].strip(), pl)
        if TODAY in e["seen"]:
            s["duplicate entry (same title and platform)"] += 1
        e["title"], e["id"] = g["title"].strip(), g["id"]
        y = str(g.get("year") or "")
        e["year"] = y if re.fullmatch(r"(19|20)\d\d", y) else e["year"]
        e["seen"][TODAY] = CURRENT_URL

    for d, ts, url, kind in SNAPSHOTS:
        html = fetch(f"https://web.archive.org/web/{ts}id_/{url}", f"{ts}-{url.rsplit('/', 1)[1]}.html")
        s = stats[d]
        rows = parse_wixdata(html, s) if kind == "wixdata" else parse_wixtables(html, s)
        if not rows:
            raise SystemExit(f"snapshot {d} parsed to nothing: the page format changed?")
        got: set[tuple[str, str]] = set()
        for title, pl in rows:
            if key(title, pl) not in entries:
                alt = [a for a in alternates(title) if key(a, pl) in entries]
                if alt:
                    s["matched an earlier entry by a name in or before parentheses"] += 1
                    title = entries[key(alt[0], pl)]["title"]
            e = entry(title, pl)
            got.add(key(title, pl))
            if d in e["seen"]:
                s["duplicate entry (same title and platform)"] += 1
            e["seen"][d] = ia_url(ts, url)
        s["entries"] = len(got)
        s["entries also listed today"] = sum(1 for k in got if TODAY in entries[k]["seen"])

    by_id = {e["id"]: e for e in entries.values() if e["id"]}
    links = link_captures()
    for gid, (d, url) in links.items():
        stats["links"]["game pages captured"] += 1
        if gid in by_id:
            by_id[gid]["link"] = (d, url)
            stats["links"]["resolved to a game listed today"] += 1
        else:
            stats["links"]["skipped: game id not in today's catalogue"] += 1

    # 2. Map entries to Wikidata.
    ptitles: dict[str, set[str]] = defaultdict(set)
    for e in entries.values():
        for pq in PLATFORMS[e["pl"]][2]:
            ptitles[pq].add(e["title"])
    idx, info = wikidata_index(ptitles)
    cands = {}
    for k, e in entries.items():
        c = set()
        for n in [k[0]] + [norm(a) for a in alternates(e["title"])]:
            for pq in PLATFORMS[e["pl"]][2]:
                c |= idx[pq].get(n, set())
            if c:
                break
        cands[k] = c
    m = stats["mapping"]
    for k, e in entries.items():
        ok = [q for q in sorted(cands[k]) if info[q]["game"]]  # P400 already matched in the query
        by_year = False
        if len(ok) > 1 and e["year"]:
            same = [q for q in ok if int(e["year"]) in info[q]["years"]]
            if len(same) == 1:
                ok, by_year = same, True
        if len(ok) == 1:
            e["qid"] = ok[0]
            m["mapped: several video game items, one with the catalogue's year" if by_year else
              "mapped: one video game item with this title on this platform"] += 1
        else:
            e["qid"] = None
            if not cands[k]:
                m["local key: no Wikidata item with this title on this platform"] += 1
            elif not ok:
                m["local key: name matches, but no video game (P31 Q7889) item on this platform"] += 1
            else:
                m[f"local key: ambiguous ({len(ok)} video game items, year does not separate them)"] += 1

    # 3. Works: a QID, or a local key (title alone when no other unmapped entry shares the slug).
    slugs = Counter(slug(e["title"]) for e in entries.values() if not e["qid"])
    works: dict[str, list[dict]] = defaultdict(list)
    for e in entries.values():
        if e["qid"]:
            w = e["qid"]
        else:
            s_ = slug(e["title"])
            w = f"local:{s_}" if slugs[s_] == 1 else f"local:{s_}-{slug(PLATFORMS[e['pl']][0])}"
        e["work"] = w
        works[w].append(e)

    full = [d for d, *_ in SNAPSHOTS] + [TODAY]
    out = {n: [] for n in HEADERS}
    gaps = 0
    for w, es in sorted(works.items()):
        ev = []  # (date, url)
        for e in es:
            ev += list(e["seen"].items())
            if e["link"]:
                ev.append(e["link"])
        start, src = min(ev)
        present = {d for e in es for d in e["seen"]}
        if TODAY in present:
            until = ""
        else:
            last = max(present)
            until = next(d for d in full if d > last)
        seen_full = [d for d in full if d in present]
        if seen_full and any(d not in present for d in full if seen_full[0] < d < seen_full[-1]):
            gaps += 1
        title = next((e["title"] for e in es if TODAY in e["seen"]), es[0]["title"])
        years = sorted(int(e["year"]) for e in es if e["year"])
        orig = sorted({PLATFORMS[e["pl"]][1] for e in es} - {""})
        rel = f"emu:antstream:{w}"
        out["works.csv"].append({"work": w, "title": title, "year": years[0] if years else "",
                                 "orig_platforms": ";".join(orig), "mobygames_id": "", "source": src})
        out["releases.csv"].append({"release": rel, "title": title, "kind": "emulated", "year": start[:4],
                                    "source": src})
        out["release_of.csv"].append({"release": rel, "work": w, "via": "direct", "source": src})
        out["offers.csv"].append({"service": "antstream", "release": rel, "from": start, "until": until,
                                  "source": src})
    for name, rows in out.items():
        write_csv(H, name, HEADERS[name], rows)

    # 4. Must-pass check: VGHF games credited to Antstream (available = Y), by QID, on the survey date.
    offers = {r["release"]: r for r in out["offers.csv"]}
    by_work = {w: offers[f"emu:antstream:{w}"] for w in works}
    labels = [r for r in csv.DictReader(open(SOURCES / "vghf" / "labels.csv", encoding="utf-8"))
              if r["route_platform"] == "antstream" and r["available"] == "Y"]
    check = []
    for r in labels:
        q = r["work"]
        o = by_work.get(q) if q else None
        if not q:
            status = "no QID in labels.csv"
        elif not o:
            status = "not in any Antstream snapshot (by QID)"
        elif o["from"] <= SURVEY_DATE and (not o["until"] or SURVEY_DATE < o["until"]):
            status = "active"
        elif o["from"] > SURVEY_DATE:
            status = f"first seen {o['from']} (after the survey date)"
        else:
            status = f"removed before the survey date (until {o['until']})"
        entries_q = [f"{e['title']} ({PLATFORMS[e['pl']][0]})" for e in works.get(q, [])] if q else []
        check.append((r, status, o, entries_q))
    with_q = [c for c in check if c[0]["work"]]
    active = [c for c in with_q if c[1] == "active"]
    qset = {c[0]["work"] for c in with_q}
    qactive = {c[0]["work"] for c in active}
    seen_any = [c for c in with_q if c[2]]
    in_first = [c for c in with_q if any(SNAPSHOTS[1][0] in e["seen"] for e in works.get(c[0]["work"], []))]

    # 5. Report.
    L = [f"# Antstream harvester report ({TODAY})", "",
         "Service `antstream` (Antstream Arcade). Catalogue from Antstream's own games list: Internet Archive "
         "snapshots and today's site. See the module docstring of `src/playable/harvest/antstream.py` for method.", "",
         "## Snapshots", "", "| date | source | read | entries (title + platform) | also listed today |",
         "|---|---|---|---|---|"]
    for d, ts, url, kind in SNAPSHOTS:
        s = stats[d]
        read = s["items read"] or s["cells read"]
        L.append(f"| {d} | {ia_url(ts, url)} | {read} {'items' if kind == 'wixdata' else 'table cells'} | "
                 f"{s['entries']} | {s['entries also listed today']} |")
    L.append(f"| {TODAY} (today) | {CURRENT_URL} (catalogue module of the live site) | {stats['today']['items read']} "
             f"items | {sum(1 for e in entries.values() if TODAY in e['seen'])} | - |")
    L += ["", "No full list was archived between 2020-08 and 2023-07, so the closest list after the survey date "
          "(2023-04-15) is 2023-07-14. A game first seen there gets `from` 2023-07-14 unless an earlier dated "
          "game-page capture exists.", "",
          f"Game-page captures before {LINK_CDX_TO}: {stats['links']['game pages captured']} game ids, "
          f"{stats['links']['resolved to a game listed today']} resolved through today's catalogue (the rest are "
          "games no longer listed, skipped).", "",
          "Entries per platform (snapshot columns: entries; a list that only shows titles is matched to today's "
          "entries by normalised title + platform):", "",
          "| platform | " + " | ".join(full) + " |", "|---" * (len(full) + 1) + "|"]
    per = defaultdict(Counter)
    for e in entries.values():
        for d in e["seen"]:
            per[PLATFORMS[e["pl"]][0]][d] += 1
    for pl in sorted(per, key=lambda x: -per[x][TODAY]):
        L.append(f"| {pl} | " + " | ".join(str(per[pl][d]) for d in full) + " |")
    L += ["", "## Wikidata mapping", "",
          f"{len(entries)} distinct entries (title + platform) across all snapshots.", ""]
    L += [f"- {n} x {r}" for r, n in sorted(m.items())]
    L += ["", "Aliases count as names, so a match follows Wikidata's own aliases: e.g. Antstream's MSX "
          "\"Super Lode Runner\" maps to Lode Runner (Q1197566), which lists that alias and MSX."]
    L += ["", f"Works: {len(works)} ({sum(1 for w in works if not w.startswith('local:'))} Wikidata, "
          f"{sum(1 for w in works if w.startswith('local:'))} `local:`). "
          f"{gaps} works are missing from a middle snapshot but listed again later; they are treated as offered "
          "throughout (the title-only tables are sometimes spelled differently).", "",
          "Platforms with no id in `data/curated/platforms.yaml` (ZX Spectrum, Amiga, Amstrad CPC, Atari, MSX, "
          "Intellivision) are left out of `orig_platforms`; the Wikidata check still uses them.", "",
          "## Rows", "", "| file | rows written |", "|---|---|"]
    L += [f"| {n} | {len(rows)} |" for n, rows in out.items()]
    removed = [r for r in out["offers.csv"] if r["until"]]
    on_survey = [r for r in out["offers.csv"]
                 if r["from"] <= SURVEY_DATE and (not r["until"] or SURVEY_DATE < r["until"])]
    gap_2019 = [r for r in removed if r["from"] == SNAPSHOTS[0][0] and r["until"] == SNAPSHOTS[1][0]]
    L += ["", f"Offers: {len(out['offers.csv'])}; {len(removed)} with `until` (no longer listed today); "
          f"{len(on_survey)} active on {SURVEY_DATE}.", "",
          f"Caveat: {len(gap_2019)} works are in the {SNAPSHOTS[0][0]} list but not in the {SNAPSHOTS[1][0]} one. "
          f"Their removal date lies somewhere in between; following the rule (`until` = first snapshot missing it) "
          f"they get `until` {SNAPSHOTS[1][0]}, so they count as offered on {SURVEY_DATE} although some may have "
          "left earlier.", "", "Skipped or merged while reading:", ""]
    for d in [x[0] for x in SNAPSHOTS] + ["today", "links"]:
        for r, n in sorted(stats[d].items()):
            if r.startswith(("skipped", "duplicate", "matched")):
                L.append(f"- {d}: {n} x {r}")
    L += ["", "## Must-pass check: VGHF games credited to Antstream", "",
          f"`data/sources/vghf/labels.csv` rows with `route_platform` = antstream and available = Y: {len(check)} "
          f"({len(with_q)} with a QID, {len(qset)} distinct QIDs).", "",
          f"**Active Antstream offer on {SURVEY_DATE}: {len(active)} of {len(with_q)} rows with a QID "
          f"({len(qactive)} of {len(qset)} distinct QIDs).** In any snapshot at all: {len(seen_any)} rows; "
          f"listed on {SNAPSHOTS[1][0]} (the first list after the survey date): {len(in_first)} rows.", "",
          "| sheet | title | QID | status | Antstream entries for this QID |", "|---|---|---|---|---|"]
    for r, status, o, eq in check:
        L.append(f"| {r['sheet']} | {r['title']} | {r['work'] or '-'} | {status} | {'; '.join(eq) or '-'} |")
    (OUT / "report.md").write_text("\n".join(L) + "\n", encoding="utf-8")

    print(f"entries {len(entries)}, works {len(works)}; rows: " + ", ".join(f"{n} {len(r)}" for n, r in out.items()))
    print(f"VGHF antstream Y: {len(active)}/{len(with_q)} rows with a QID active on {SURVEY_DATE} "
          f"({len(qactive)}/{len(qset)} QIDs); {len(seen_any)} rows in some snapshot")
    for r, status, o, eq in check:
        if status != "active":
            print(f"  {r['sheet']} | {r['title']} | {r['work']} | {status}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
