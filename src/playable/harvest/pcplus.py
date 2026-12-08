"""PC routes the store-ID harvester (pcstores) cannot see: the whole GOG catalogue matched by title, the Epic Games
Store, and Xbox Play Anywhere.

1. GOG: every game and pack product in the US catalogue (catalog.gog.com/v1/catalog, the public API gog.com's own
   catalogue page uses) is matched to our works by title. A match needs the same normalised title (case,
   punctuation, "The", roman numerals; a GOTY/Gold/Complete/Enhanced suffix may be dropped) AND either the original
   release year within one year of GOG's `releaseDate` or a shared developer/publisher name (Wikidata P178/P123 via
   SPARQL against GOG's developers/publishers); with several same-title works the best-supported one wins, a tie is
   skipped. Packs and compilations ("Alone in the Dark: The Trilogy 1+2+3", "Dungeon Siege Collection") are opened
   with GOG's product API (api.gog.com/v2/games/<id>, `includesGames`); each included game not sold on its own is
   matched by its own title (when GOG gives every game in the pack the same date, the nearest same-title work wins,
   never one newer than the GOG product or 10+ years away). Two or more matched games make a compilation release
   `gog:<slug>` that includes them; one makes a sale of that game's PC release. Titles naming several games
   ("Diablo + Hellfire") are split. `from` is GOG's `storeReleaseDate`. Releases pcstores already covers are left to it.
2. Epic Games Store: every work whose Wikidata item has an Epic Games Store ID (P6278, one SPARQL query). The product
   is checked on Epic's store-content API (store-content-ipv4.ak.epicgames.com/api/en-US/content/products/<slug>; the
   store page itself sits behind a bot check): 200 with an offer -> sells.csv. That API only serves Epic's older
   pages, so a 404 is not a delisting: then the Wayback Machine's latest capture of the store page decides (a 200
   capture from 2026 -> sells.csv with the snapshot as source; anything else -> no row). `from` is left empty.
3. Xbox Play Anywhere: every Microsoft Store listing any harvester recorded (ms-store sells rows) is looked up on
   displaycatalog.mp.microsoft.com. A product with Microsoft's "XPA" attribute (the flag behind xbox.com's Play
   Anywhere badge) that can be bought for Windows.Desktop as well as Windows.Xbox gives the Windows version with the
   same purchase: the Xbox release gets RUNS_ON pc (native) and a store `ms-store-pc` sells row. Only XPA listings
   get such a row, so no other Xbox listing turns into a PC route (ms-store itself stays Xbox-only).

Output: data/sources/pcplus/{releases,release_of,runs_on,sells,not_listed}.csv, gog_matches.csv (one line per GOG
product matched, for checking), report.md (written by hand). Caches: data/raw/pcplus/.

    python -I -m playable.harvest.pcplus
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import re
import time
import unicodedata
from collections import Counter, defaultdict

import requests

from .common import RAW, SOURCES, write_csv
from .wikidata import HEADERS

HARVESTER = "pcplus"
TODAY = dt.date.today().isoformat()
CACHE = RAW / "pcplus"
GENERIC_UA = "Mozilla/5.0 (compatible; data-research/0.1)"
NL_HEADER = ["store", "release", "checked", "query", "source"]

_s = requests.Session()
_s.headers["User-Agent"] = GENERIC_UA
_last: dict[str, float] = {}


def _req(method: str, url: str, interval: float = 1.5, ok404: bool = False, **kw):
    host = url.split("/")[2]
    for attempt in range(8):
        wait = interval - (time.monotonic() - _last.get(host, 0))
        if wait > 0:
            time.sleep(wait)
        r = _s.request(method, url, timeout=90, **kw)
        _last[host] = time.monotonic()
        if r.status_code in (429, 500, 502, 503, 504):
            ra = r.headers.get("Retry-After", "")
            time.sleep(int(ra) + 1 if ra.isdigit() else min(150, 10 * 2 ** attempt))
            continue
        if ok404 and r.status_code == 404:
            return None
        r.raise_for_status()
        return r
    r.raise_for_status()


def _load(name: str):
    p = CACHE / name
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def _save(name: str, data) -> None:
    CACHE.mkdir(parents=True, exist_ok=True)
    (CACHE / name).write_text(json.dumps(data, ensure_ascii=False, sort_keys=True), encoding="utf-8")


def _gogdate(s: str) -> str:
    m = re.match(r"(\d{4})\.(\d{2})\.(\d{2})", s or "")
    return f"{m[1]}-{m[2]}-{m[3]}" if m else ""


# --------------------------------------------------------------------------------------------- titles
ROMAN = {"ii": "2", "iii": "3", "iv": "4", "v": "5", "vi": "6", "vii": "7", "viii": "8", "ix": "9"}
SUFFIX = re.compile(r"[\s:\-\u2013(]*(?:the\s+)?(?:game of the year|goty|gold|complete|enhanced|deluxe|platinum|classic|"
                    r"collector'?s|ultimate|special|digital deluxe|premium|standard)(?:\s+edition)?\)?\s*$", re.I)


def norm(t: str) -> str:
    t = unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode().lower().replace("&", " and ")
    toks = [ROMAN.get(x, x) for x in re.findall(r"[a-z0-9]+", t)]
    if toks and toks[0] == "the":
        toks = toks[1:]
    return "".join(toks)


def strip_suffix(t: str) -> str:
    prev = None
    while prev != t:
        prev, t = t, SUFFIX.sub("", t).strip()
    return t


def split_parts(title: str) -> list[str]:
    """Several games named in one product title, else []."""
    t = re.sub(r"[™®]", "", title).strip()
    m = re.match(r"^(.*?)(?::\s*the\s+(?:trilogy|collection|anthology|saga|series))?\s+(\d(?:\s*\+\s*\d)+)\s*$", t, re.I)
    if m:
        base = m[1].strip()
        nums = re.findall(r"\d", m[2])
        return [base if n == "1" else f"{base} {n}" for n in nums]
    if "+" not in t:
        return []
    bits = [b.strip() for b in t.split("+") if b.strip()]
    if len(bits) < 2:
        return []
    base = re.sub(r"\s+(\d+|[ivx]+)$", "", bits[0], flags=re.I)
    out = [bits[0]]
    for b in bits[1:]:
        if re.fullmatch(r"\d+|[ivx]+", b, re.I):
            out.append(f"{base} {b}")
        else:
            out.append(b)
            out.append(f"{base}: {b}")
    return out


COMPANY_STOP = {"inc", "ltd", "llc", "co", "corp", "corporation", "entertainment", "games", "game", "studios", "studio",
                "software", "interactive", "the", "and", "of", "productions", "publishing", "digital", "media", "sa",
                "gmbh", "ab", "limited", "company", "group", "ag", "srl", "kk", "plc", "europe", "america", "japan",
                "international", "development", "labs", "works", "team", "online", "systems"}


def company_tokens(names) -> set[str]:
    out = set()
    for n in names:
        n = unicodedata.normalize("NFKD", n or "").encode("ascii", "ignore").decode().lower()
        out |= {w for w in re.findall(r"[a-z0-9]+", n) if len(w) >= 3 and w not in COMPANY_STOP}
    return out


# --------------------------------------------------------------------------------------------- our data
def read_ours():
    works: dict[str, dict] = {}
    titles: dict[str, set] = defaultdict(set)
    for path in sorted(SOURCES.glob("*/works.csv")):
        if path.parent.name == HARVESTER:
            continue
        with path.open(encoding="utf-8") as f:
            for r in csv.DictReader(f):
                w = works.setdefault(r["work"], {"title": r["title"], "year": None})
                if not w["year"] and (r.get("year") or "").isdigit():
                    w["year"] = int(r["year"])
                if re.fullmatch(r"Q\d+", r["work"]) and r["title"]:
                    titles[norm(r["title"])].add(r["work"])
    releases: dict[str, dict] = {}
    for path in sorted(SOURCES.glob("*/releases.csv")):
        if path.parent.name == HARVESTER:
            continue
        with path.open(encoding="utf-8") as f:
            for r in csv.DictReader(f):
                x = releases.setdefault(r["release"], {"title": r["title"], "kind": r.get("kind", ""), "year": None})
                if not x["year"] and (r.get("year") or "").isdigit():
                    x["year"] = int(r["year"])
                if re.fullmatch(r"Q\d+", r["release"]) and r["title"]:
                    titles[norm(r["title"])].add(r["release"])
    runs_pc: set[str] = set()
    for path in sorted(SOURCES.glob("*/runs_on.csv")):
        if path.parent.name == HARVESTER:
            continue
        with path.open(encoding="utf-8") as f:
            for r in csv.DictReader(f):
                if r["platform"] == "pc" and r["mode"] in ("native", "bc"):
                    runs_pc.add(r["release"])
    sells = []
    for path in sorted(SOURCES.glob("*/sells.csv")):
        if path.parent.name == HARVESTER:
            continue
        with path.open(encoding="utf-8") as f:
            for r in csv.DictReader(f):
                r["_h"] = path.parent.name
                sells.append(r)
    return works, releases, titles, runs_pc, sells


def year_of(q: str, works, releases):
    return (works.get(q) or {}).get("year") or (releases.get(q) or {}).get("year")


def title_of(q: str, works, releases):
    return (works.get(q) or {}).get("title") or (releases.get(q) or {}).get("title") or q


# --------------------------------------------------------------------------------------------- Wikidata (SPARQL)
def sparql(query: str):
    r = _req("POST", "https://query.wikidata.org/sparql", interval=3.0, data={"query": query},
             headers={"Accept": "application/sparql-results+json"})
    return r.json()["results"]["bindings"]


def companies(qids: list[str]) -> dict[str, list[str]]:
    cache = _load("companies.json") or {}
    need = [q for q in qids if q not in cache]
    for i in range(0, len(need), 300):
        batch = need[i:i + 300]
        rows = sparql("SELECT ?item ?l WHERE { VALUES ?item { " + " ".join(f"wd:{q}" for q in batch) +
                      " } ?item wdt:P178|wdt:P123 ?c . ?c rdfs:label ?l . FILTER(lang(?l) = 'en') }")
        got = defaultdict(list)
        for b in rows:
            got[b["item"]["value"].rsplit("/", 1)[-1]].append(b["l"]["value"])
        for q in batch:
            cache[q] = got.get(q, [])
        _save("companies.json", cache)
        print(f"  companies {i + len(batch)}/{len(need)}", flush=True)
    return {q: cache.get(q, []) for q in qids}


def epic_ids() -> dict[str, list[str]]:
    cache = _load("wikidata_p6278.json")
    if cache and cache.get("checked") == TODAY:
        return cache["items"]
    rows = sparql("SELECT ?item ?v WHERE { ?item wdt:P6278 ?v }")
    items = defaultdict(list)
    for b in rows:
        items[b["item"]["value"].rsplit("/", 1)[-1]].append(b["v"]["value"])
    _save("wikidata_p6278.json", {"checked": TODAY, "items": items})
    return items


# --------------------------------------------------------------------------------------------- GOG
def gog_catalog() -> dict:
    cat = _load("gog_catalog.json")
    if cat and cat.get("checked") == TODAY:
        return cat
    prods, page, pages = {}, 1, 1
    while page <= pages:
        d = _req("GET", "https://catalog.gog.com/v1/catalog", params={
            "limit": 100, "page": page, "countryCode": "US", "order": "asc:title", "productType": "in:game,pack"}).json()
        pages = d["pages"]
        for p in d["products"]:
            prods[p["id"]] = {k: p.get(k) for k in ("slug", "title", "releaseDate", "storeReleaseDate", "developers",
                                                     "publishers", "productType", "productState", "operatingSystems")}
        page += 1
    cat = {"checked": TODAY, "count": len(prods), "products": prods}
    _save("gog_catalog.json", cat)
    return cat


MULTI = re.compile(r"collection|trilogy|anthology|quadrilogy|saga|bundle|\+", re.I)


_v2n = [0]


def gog_v2(pid: str, cache: dict) -> dict:
    """GOG's own product API: title, original release date, developers and, for a pack, the games it includes."""
    if pid in cache:
        return cache[pid]
    r = _req("GET", f"https://api.gog.com/v2/games/{pid}", interval=0.8, ok404=True, params={"locale": "en-US"})
    if r is None:
        cache[pid] = {"missing": True}
        return cache[pid]
    d = r.json()
    e = d.get("_embedded") or {}
    pr = e.get("product") or {}
    inc = [re.search(r"/games/(\d+)", x.get("href", ""))[1] for x in (d.get("_links") or {}).get("includesGames") or []
           if re.search(r"/games/(\d+)", x.get("href", ""))]
    cache[pid] = {"title": pr.get("title", ""), "date": (pr.get("globalReleaseDate") or "")[:10],
                  "developers": [x.get("name", "") for x in e.get("developers") or []],
                  "publishers": [(e.get("publisher") or {}).get("name", "")], "includes": inc,
                  "for_sale": bool(pr.get("isAvailableForSale"))}
    _v2n[0] += 1
    if _v2n[0] % 25 == 0:
        _save("gog_v2.json", cache)
    return cache[pid]


def _cands(t: str, titles) -> list[str]:
    return sorted(titles.get(norm(t)) or titles.get(norm(strip_suffix(t))) or [])


def _hint(t: str, titles) -> bool:
    """Does a multi-game title name anything we have (whole, split, or the series name)?"""
    if _cands(t, titles) or any(_cands(x, titles) for x in split_parts(t)):
        return True
    base = re.split(r":| - ", t)[0]
    base = re.sub(r"\b(the|complete|classic|retro|legacy|anniversary|\d+(st|nd|rd|th)?)\b|" + MULTI.pattern, " ", base,
                  flags=re.I)
    return bool(norm(base)) and bool(_cands(base, titles))


def _pick(cands, ry, sy, gtok, first, works, releases, comp, stats):
    """The one work these candidates mean, or None. -> (qid, why)."""
    ok = []
    for q in cands:
        y = year_of(q, works, releases)
        dev = bool(gtok & company_tokens(comp.get(q, [])))
        if first:
            yok = bool(y and ry and abs(y - ry) <= 1)
            good = yok or (dev and (not y or not ry or abs(y - ry) <= 3))
        else:  # a later game named in a compilation title: released after the first one, before the GOG release
            yok = bool(y and ry and ry - 1 <= y and (not sy or y <= sy))
            good = dev and (yok or not y)
        if sy and y and y > sy:
            good = False  # a game newer than the GOG product cannot be in it
        if good:
            ok.append((2 * yok + dev, q, yok, dev))
    if not ok:
        return None
    ok.sort(reverse=True)
    if len(ok) > 1 and ok[0][0] == ok[1][0]:
        # duplicate items (same game twice): keep the one we already have a PC release for, else give up
        tied = [x for x in ok if x[0] == ok[0][0]]
        pcs = [x for x in tied if f"{x[1]}@pc" in releases or x[1] in releases]
        if len(pcs) != 1:
            stats["gog: ambiguous (several equally good works), skipped"] += 1
            return None
        ok = pcs
    _, q, yok, dev = ok[0]
    return q, ("year" if yok else "") + ("+" if yok and dev else "") + ("developer" if dev else "")


def _yr(s):
    return int(s[:4]) if (s or "")[:4].isdigit() else None


EXTRA = re.compile(r"\b(dlc|upgrade|soundtrack|ost|artbook|art of|bonus|season pass|expansion pass|costumes?|skins?|"
                   r"wallpapers?|manual|guide|walkthrough)\b", re.I)


def _pick_item(gi, ry, sy, shared, gtok, titles, works, releases, comp, stats):
    """A game GOG lists inside a pack (its title names one game): -> (qid, why) or None."""
    t = gi["title"]
    if EXTRA.search(t):
        return None  # DLC, upgrade, soundtrack or artbook: not a game of its own
    cands = _cands(t, titles) or _cands(re.sub(r"\s+1$", "", t), titles)
    if not cands:  # "King's Quest 4 - The Perils of Rosella": try the part before the subtitle
        head = re.split(r" - |: ", t)[0]
        if head != t and re.search(r"\d|\b[ivx]+$", head, re.I):
            cands = _cands(head, titles)
    if not shared:
        return _pick(cands, ry, sy, gtok, True, works, releases, comp, stats)
    ok = []
    for q in cands:
        y = year_of(q, works, releases)
        # the shared date is the first game's: the right one is the candidate nearest to it (a remake or reboot of
        # the same name is years away), never one newer than the GOG product
        if not (y and ry) or abs(y - ry) > 10 or (sy and y > sy):
            continue
        dev = bool(gtok & company_tokens(comp.get(q, [])))
        ok.append((-abs(y - ry), dev, q))
    if not ok:
        return None
    ok.sort(reverse=True)
    if len(ok) > 1 and ok[0][:2] == ok[1][:2]:
        stats["gog: ambiguous (several equally good works), skipped"] += 1
        return None
    return ok[0][2], "named in the pack" + ("+developer" if ok[0][1] else "")


def match_gog(cat, works, releases, titles, stats):
    """-> list of (product id, product, [target qids], [why], whole?)."""
    prods = cat["products"]
    v2 = _load("gog_v2.json") or {}
    prelim, packs = [], []  # packs: (pid, p, [included game dicts])
    for pid, p in prods.items():
        if p.get("productState") not in ("default", None, ""):
            stats[f"gog: productState {p['productState']} skipped"] += 1
            continue
        t, is_pack = p["title"], p["productType"] == "pack"
        cands = _cands(t, titles)
        if cands and not is_pack:
            prelim.append((pid, p, [(t, cands)], True))
            continue
        if is_pack or MULTI.search(t):
            if not _hint(t, titles):
                stats["gog: packs/compilations naming nothing we have"] += is_pack
                continue
            info = gog_v2(pid, v2)
            inc = info.get("includes") or []
            if inc:
                items = []
                for g in inc:
                    if prods.get(g, {}).get("productType") == "game":
                        continue  # sold on its own too: matched as its own product
                    gi = gog_v2(g, v2)
                    if not gi.get("missing"):
                        items.append(gi)
                if items:
                    packs.append((pid, p, items))
                else:
                    stats["gog: packs of products sold on their own (skipped)"] += 1
                continue
            if is_pack:
                stats["gog: packs without a contents list (skipped)"] += 1
                continue
        parts = split_parts(t)
        if parts:
            pc = [(x, _cands(x, titles)) for x in parts]
            if any(c for _, c in pc):
                prelim.append((pid, p, pc, False))
    _save("gog_v2.json", v2)
    allq = {q for _, _, pc, _ in prelim for _, cs in pc for q in cs}
    allq |= {q for _, _, items in packs for gi in items for q in _cands(gi["title"], titles)}
    allq = sorted(allq, key=lambda q: int(q[1:]))
    stats["gog: products with a title candidate"] = len(prelim)
    stats["gog: packs/compilations whose own contents list has games not sold alone"] = len(packs)
    comp = companies(allq)

    out = []
    for pid, p, pc, whole in prelim:
        ry, sy = _yr(p.get("releaseDate")), _yr(p.get("storeReleaseDate"))
        gtok = company_tokens((p.get("developers") or []) + (p.get("publishers") or []))
        chosen, why = [], []
        for i_part, (part, cands) in enumerate(pc):
            hit = _pick(cands, ry, sy, gtok, whole or i_part == 0, works, releases, comp, stats)
            if hit and hit[0] not in chosen:
                chosen.append(hit[0])
                why.append(hit[1])
        if chosen:
            out.append((pid, p, chosen, why, whole))
        else:
            stats["gog: title candidates rejected (year/developer disagree)"] += 1
    for pid, p, items in packs:
        sy = _yr(p.get("storeReleaseDate"))
        # GOG often gives every game in a pack the pack's date (the first game's): then it is only a lower bound
        shared = len(items) > 1 and len({gi["date"] for gi in items}) == 1
        chosen, why = [], []
        for gi in items:
            gtok = company_tokens(gi["developers"] + gi["publishers"] + (p.get("developers") or []) +
                                  (p.get("publishers") or []))
            hit = _pick_item(gi, _yr(gi["date"]), sy, shared, gtok, titles, works, releases, comp, stats)
            if hit and hit[0] not in chosen:
                chosen.append(hit[0])
                why.append(f"contents: {gi['title']} ({hit[1]})")
        if chosen:
            out.append((pid, p, chosen, why, False))
        else:
            stats["gog: pack contents matched nothing"] += 1
    return out


# --------------------------------------------------------------------------------------------- Epic
def epic_check(slug: str, cache: dict) -> dict:
    if slug in cache:
        return cache[slug]
    r = _req("GET", f"https://store-content-ipv4.ak.epicgames.com/api/en-US/content/products/{slug}",
             interval=0.6, ok404=True)
    if r is None:
        res = {"status": 404, "offer": False, "title": ""}
    else:
        d = r.json()
        offer = any(((pg.get("offer") or {}).get("hasOffer")) for pg in d.get("pages") or [])
        res = {"status": 200, "offer": offer, "title": d.get("productName") or d.get("_title") or ""}
    res["checked"] = TODAY
    cache[slug] = res
    return res


WAYBACK_RECENT = "20260101"


def epic_wayback(slug: str, cache: dict) -> dict:
    """Latest Wayback Machine capture of the Epic store page since 2025: {status, ts} or {}."""
    if slug in cache:
        return cache[slug]
    r = _req("GET", "https://web.archive.org/cdx/search/cdx", interval=1.0, params={
        "url": f"store.epicgames.com/en-US/p/{slug}", "fl": "timestamp,statuscode", "from": "2025", "limit": "-1"})
    line = (r.text.strip().splitlines() or [""])[-1].split()
    cache[slug] = {"ts": line[0], "status": line[1]} if len(line) == 2 else {}
    return cache[slug]


# --------------------------------------------------------------------------------------------- Play Anywhere
XPA_LAUNCH = "2016-09-13"  # https://news.xbox.com/en-us/2016/09/13/xbox-play-anywhere-available-today/
# ms-store rows from other harvesters that put a listing on the wrong game; their XPA flag must not become a PC route.
WRONG_UPSTREAM = {
    "BZSWRLXJM182": "STAR WARS Battlefront listed 2018-04-23 is the 2004 game (Xbox backward compatibility), not Q54862 (2015)",
    "BPV56ZX2B8PJ": "Star Wars Battlefront II listed 2018-04-23 is the 2005 game, not Q29154231 (2017)",
}
# Epic store pages that Wikidata's Epic ID (P6278) puts on the wrong one of our works (found Dec 8 by listing every
# page claimed by two works; the other pairs are a base game and its edition, which both are fine).
EPIC_WRONG = {
    ("Q1051853", "cave-story-plus"): "the page is Cave Story+ (Q101076778, its own row), which our data links as a "
                                     "remake; same verdict as its eShop listing in fixes2/store_match_reviewed.csv",
    ("Q1101863", "undying"): "the page is Undying (2021, Vanimals), not Clive Barker's Undying (2001)",
}
BIGID = re.compile(r"(?:/store/[^/]+/|bigIds=)([0-9A-Z]{12})")


def xpa_lookup(bigids: list[str]) -> dict:
    cache = _load("xpa.json") or {}
    need = [b for b in bigids if b not in cache]
    for i in range(0, len(need), 20):
        batch = need[i:i + 20]
        d = _req("GET", "https://displaycatalog.mp.microsoft.com/v7.0/products", interval=1.0,
                 params={"bigIds": ",".join(batch), "market": "US", "languages": "en-US"}).json()
        for p in d.get("Products") or []:
            attrs = [a.get("Name") for a in (p.get("Properties") or {}).get("Attributes") or []]
            buy = set()
            for sku in p.get("DisplaySkuAvailabilities") or []:
                for av in sku.get("Availabilities") or []:
                    if "Purchase" in (av.get("Actions") or []):
                        for pl in ((av.get("Conditions") or {}).get("ClientConditions") or {}).get("AllowedPlatforms") or []:
                            buy.add(pl.get("PlatformName"))
            cache[p["ProductId"]] = {"title": (p.get("LocalizedProperties") or [{}])[0].get("ProductTitle", ""),
                                     "xpa": "XPA" in attrs, "buy": sorted(x for x in buy if x), "checked": TODAY}
        for b in batch:
            cache.setdefault(b, {"missing": True, "checked": TODAY})
        if (i // 20) % 10 == 0:
            _save("xpa.json", cache)
            print(f"  displaycatalog {i + len(batch)}/{len(need)}", flush=True)
    _save("xpa.json", cache)
    return cache


# --------------------------------------------------------------------------------------------- main
def harvest():
    stats: Counter = Counter()
    works, releases, titles, runs_pc, sells = read_ours()
    rel_rows, ro_rows, run_rows, sell_rows, nl_rows, match_rows = [], [], [], [], [], []
    made: set[str] = set()
    covered = {(r["store"], r["release"]) for r in sells}
    have_run: set[str] = set()

    def pc_release(q: str, src: str, store_year) -> str:
        """The release a PC store sells for target q, created (with RUNS_ON pc) when we have none."""
        if f"{q}@pc" in releases or f"{q}@pc" in made:
            key = f"{q}@pc"
        elif q in releases:
            key = q
        else:
            key = f"{q}@pc"
            made.add(key)
            rel_rows.append({"release": key, "title": title_of(q, works, releases), "kind": "re-release",
                             "year": store_year or "", "source": src})
            ro_rows.append({"release": key, "work": q, "via": "direct", "source": src})
            stats["new <QID>@pc releases (no PC release before)"] += 1
        if key not in runs_pc and key not in have_run:
            have_run.add(key)
            run_rows.append({"release": key, "platform": "pc", "mode": "native", "from": "", "until": "", "source": src})
            stats["RUNS_ON pc added"] += 1
        return key

    # ---- GOG
    cat = gog_catalog()
    stats["gog: catalogue products (US, games and packs)"] = len(cat["products"])
    for pid, p, chosen, why, whole in match_gog(cat, works, releases, titles, stats):
        url = f"https://www.gog.com/en/game/{p['slug']}"
        frm = _gogdate(p.get("storeReleaseDate") or "")
        sy = frm[:4] if frm else ""
        if len(chosen) >= 2:
            key = f"gog:{p['slug']}"
            if ("gog", key) in covered:
                continue
            rel_rows.append({"release": key, "title": p["title"], "kind": "compilation", "year": sy, "source": url})
            for q in chosen:
                ro_rows.append({"release": key, "work": q, "via": "includes", "source": url})
            run_rows.append({"release": key, "platform": "pc", "mode": "native", "from": "", "until": "", "source": url})
            sell_rows.append({"store": "gog", "release": key, "from": frm, "until": "", "source": url})
            stats["gog: compilation products (2+ of our games)"] += 1
            stats["gog: games inside compilations"] += len(chosen)
        else:
            q = chosen[0]
            key = pc_release(q, url, sy)
            if ("gog", key) in covered:
                stats["gog: release already has a GOG row (pcstores or another product)"] += 1
                continue
            covered.add(("gog", key))
            sell_rows.append({"store": "gog", "release": key, "from": frm, "until": "", "source": url})
            stats["gog: single-game products matched"] += 1
        covered.add(("gog", key))
        match_rows.append({"gog_id": pid, "gog_title": p["title"], "gog_release": _gogdate(p.get("releaseDate") or ""),
                           "gog_developers": "; ".join(p.get("developers") or []), "release": key,
                           "works": ";".join(chosen), "our_titles": " | ".join(title_of(q, works, releases) for q in chosen),
                           "our_years": ";".join(str(year_of(q, works, releases) or "") for q in chosen),
                           "matched_on": ";".join(why), "source": url})

    # ---- Epic
    ids = epic_ids()
    stats["epic: Wikidata items with P6278"] = len(ids)
    ecache = _load("epic.json") or {}
    wcache = _load("epic_wayback.json") or {}
    n = 0
    for q, slugs in sorted(ids.items(), key=lambda x: int(x[0][1:])):
        if q not in works and q not in releases:
            continue
        stats["epic: our works/releases with P6278"] += 1
        y = year_of(q, works, releases)
        if y and y > int(TODAY[:4]):
            stats["epic: not released yet (a coming-soon page), no row"] += 1
            continue
        res, slug = None, None
        for s in slugs:
            s2 = s.strip().strip("/").split("/")[-1]
            r = epic_check(s2, ecache)
            n += 1
            if n % 100 == 0:
                _save("epic.json", ecache)
                print(f"  epic {n}", flush=True)
            if res is None or (r["offer"] and not res["offer"]):
                res, slug = r, s2
        url = f"https://store.epicgames.com/en-US/p/{slug}"
        if (q, slug) in EPIC_WRONG:
            stats["epic: page is a different game (EPIC_WRONG), no row"] += 1
            continue
        if res["status"] == 200 and res["offer"]:
            key = pc_release(q, url, "")
            if ("epic", key) in covered:
                continue
            covered.add(("epic", key))
            sell_rows.append({"store": "epic", "release": key, "from": "", "until": "", "source": url})
            stats["epic: listed (product live with an offer)"] += 1
        else:
            # The content API only serves pages from Epic's older CMS (newer slugs end in a hex suffix and 404 there),
            # so a 404 is not a delisting. Fall back on the Wayback Machine's latest capture of the store page.
            wb = epic_wayback(slug, wcache)
            if len(wcache) % 50 == 0:
                _save("epic_wayback.json", wcache)
            pg = f"https://store.epicgames.com/en-US/p/{slug}"
            if wb.get("status") == "200" and wb["ts"] >= WAYBACK_RECENT:
                key = pc_release(q, f"https://web.archive.org/web/{wb['ts']}/{pg}", "")
                if ("epic", key) in covered:
                    continue
                covered.add(("epic", key))
                sell_rows.append({"store": "epic", "release": key, "from": "", "until": "",
                                  "source": f"https://web.archive.org/web/{wb['ts']}/{pg}"})
                stats["epic: listed (store page captured live by the Wayback Machine since 2026)"] += 1
            elif wb.get("status") == "404":
                key = f"{q}@pc" if (f"{q}@pc" in releases or f"{q}@pc" in made) else (q if q in releases else "")
                if key:
                    ts = wb["ts"]
                    nl_rows.append({"store": "epic", "release": key, "checked": f"{ts[:4]}-{ts[4:6]}-{ts[6:8]}",
                                    "query": slug, "source": f"https://web.archive.org/web/{ts}/{pg}"})
                    stats["epic: not listed (latest Wayback capture of the page is a 404)"] += 1
            else:
                stats["epic: unsure (no recent Wayback capture, or a redirect), no row"] += 1
    _save("epic.json", ecache)
    _save("epic_wayback.json", wcache)

    # ---- Xbox Play Anywhere
    ms = [r for r in sells if r["store"] == "ms-store" and BIGID.search(r["source"] or "")]
    stats["xpa: ms-store listings with a product id"] = len(ms)
    bigids = sorted({BIGID.search(r["source"])[1] for r in ms})
    xp = xpa_lookup(bigids)
    stats["xpa: distinct products looked up"] = len(bigids)
    xpa_products = {b for b in bigids if xp.get(b, {}).get("xpa") and "Windows.Desktop" in xp[b].get("buy", [])}
    for b in WRONG_UPSTREAM:
        if b in xpa_products:
            xpa_products.discard(b)
            stats["xpa: products left out (the ms-store row maps them to the wrong game)"] += 1
    stats["xpa: products with XPA and a Windows.Desktop purchase"] = len(xpa_products)
    stats["xpa: products with XPA but no Desktop purchase (no row)"] = sum(
        1 for b in bigids if xp.get(b, {}).get("xpa") and "Windows.Desktop" not in xp[b].get("buy", []))
    xpa_titles = set()
    for r in ms:
        b = BIGID.search(r["source"])[1]
        if b not in xpa_products:
            continue
        key = r["release"]
        if ("ms-store-pc", key) in covered:
            continue
        covered.add(("ms-store-pc", key))
        url = f"https://www.xbox.com/en-US/games/store/x/{b}"
        if key not in runs_pc and key not in have_run:
            have_run.add(key)
            run_rows.append({"release": key, "platform": "pc", "mode": "native", "from": "", "until": "", "source": url})
            stats["xpa: RUNS_ON pc added to Xbox releases"] += 1
        # When the PC side began is not in the catalogue. A product first listed after Play Anywhere launched
        # (2016-09-13) for a game from the Xbox One era on ships its Windows package at launch, so it keeps the
        # listing's date; an older game (a backward-compatible classic or a late port, whose PC package may have come
        # years later) gets only the day we checked, flagged as such.
        wy = year_of(key.split("@")[0], works, releases) or (releases.get(key) or {}).get("year")
        frm, fh = r.get("from", ""), r.get("from_is_harvest_day", "")
        if not (frm and frm >= XPA_LAUNCH and wy and wy >= 2013):
            frm, fh = TODAY, "true"
            stats["xpa: rows dated only by our check (older game or no listing date)"] += 1
        sell_rows.append({"store": "ms-store-pc", "release": key, "from": frm, "until": r.get("until", ""),
                          "source": url, "from_is_harvest_day": fh,
                          "until_is_harvest_day": r.get("until_is_harvest_day", "")})
        xpa_titles.add(b)
    stats["xpa: ms-store-pc rows"] = sum(1 for r in sell_rows if r["store"] == "ms-store-pc")
    stats["xpa: Play Anywhere products used"] = len(xpa_titles)

    sh = HEADERS["sells.csv"] + ["from_is_harvest_day", "until_is_harvest_day"]
    for r in sell_rows:
        r.setdefault("from_is_harvest_day", "")
        r.setdefault("until_is_harvest_day", "")
    write_csv(HARVESTER, "releases.csv", HEADERS["releases.csv"], rel_rows)
    write_csv(HARVESTER, "release_of.csv", HEADERS["release_of.csv"], ro_rows)
    write_csv(HARVESTER, "runs_on.csv", HEADERS["runs_on.csv"], run_rows)
    write_csv(HARVESTER, "sells.csv", sh, sell_rows)
    write_csv(HARVESTER, "not_listed.csv", NL_HEADER, nl_rows)
    write_csv(HARVESTER, "gog_matches.csv", list(match_rows[0].keys()) if match_rows else ["gog_id"], match_rows)
    (CACHE / "stats.json").write_text(json.dumps(stats, indent=1, sort_keys=True), encoding="utf-8")
    return stats


def main():
    stats = harvest()
    for k, v in sorted(stats.items()):
        print(f"  {k}: {v}")


if __name__ == "__main__":
    main()
