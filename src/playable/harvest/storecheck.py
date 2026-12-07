"""Store-listing coverage: check every current-platform release the graph knows that has no listing data on its own
store (Nintendo eShop, PlayStation Store, Microsoft Store, Steam/GOG for PC), and find console versions of
compilations, remasters and editions that the graph does not place on a console at all.

Why: a release with no SELLS / NOT_LISTED edge from its console's store becomes "buy (listing not checked)", and a
release that Wikidata lists only for PC (Castlevania Advance Collection) has no console route at all.

Inventory: every data/sources/*/ CSV except this folder's own (so a re-run is not fooled by its own rows).
A (release, store) pair is checked when the release runs (native or backward-compatible) on a platform the store is
the shop for (switch -> eshop-switch, switch2 -> eshop-switch2, ps4/ps5 -> ps-store, xboxone/xboxseries -> ms-store,
pc -> steam and gog) and no harvester has a sells or not_listed row for it.

Decision order for each pair:
1. **Wikidata store ID** on the release's own item, or on its work's item for a `<QID>@<platform>` release
   (P8084 Nintendo eShop ID, P5944 North America PlayStation Store ID, P12332 PlayStation Store concept ID,
   P5885 Microsoft Store product ID, P1733 Steam application ID, P2725 / P12727 GOG). The product is read on the live
   US store: purchasable on the right platform -> sells.csv; the page exists but cannot be bought -> not_listed.csv.
   An ID held by two of our items goes to the derived one (the compilation or remaster), never to both.
2. **Store search** with the existing harvesters' own decision code (eshop.decide, psstore.decide,
   msstore.classify + confirm; PC: Steam storesearch and the GOG US catalog with the same title rules). A product
   that Wikidata ties to another item is rejected (a same-title remake or sequel, "DOOM" 2016 for Doom 1993, is the
   usual false match); for a release with no item of its own, a same-title work of the graph does not count as
   another item.
3. Microsoft Store "Game Pass only" products (the msstore harvester left them unsure): when displaycatalog shows no
   purchase offer for the console and no near-title edition is sold, the game is not sold on its own ->
   not_listed.csv (GoldenEye 007, Xbox One).
4. Last checks on every listed match (postcheck, pc_publisher_pass): the store title must name the game (no added
   number such as "Steins;Gate 0"; for a work-level ID match only edition words, platform words, a subtitle or a brand
   may be added: "Rebel Galaxy Outlaw" is refused); a year the store names must be the release's; another release of
   the graph with the store's title on that console takes the product; a PC title match years after the game from an
   unrelated publisher is refused; a console found by title search for a compilation needs a publisher match.
Anything else stays unsure (no row) and is listed in report.md. Hand checks and known errors: report.md.

Console extension: for compilations, remasters and remakes keyed by their own QID, and for every item with a console
store ID on Wikidata, the console stores they are missing from are checked the same way (ID first, then search for
QID-keyed releases). A listing found there adds a runs_on row (native, from = the store's release date, source =
the store page) and, for a work with no release on that console yet, a `<QID>@<platform>` release.

Outputs (data/sources/storecheck/): releases.csv, release_of.csv, runs_on.csv, sells.csv, not_listed.csv, report.md.
Caches: data/raw/storecheck/ (git-ignored).

    python -I -m playable.harvest.storecheck            # check and write (hours: paced, cached)
    python -I -m playable.harvest.storecheck --gap      # only print the gap counts per platform
    python -I -m playable.harvest.storecheck --write    # re-apply the last checks to the cached log and rewrite
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import quote, quote_plus

import requests

from . import eshop, msstore, pcstores, psstore
from .common import RAW, SOURCES, UA, write_csv
from .wikidata import HEADERS, sparql

H = "storecheck"
CACHE = RAW / H
TODAY = dt.date.today().isoformat()
CURRENT = ["switch", "switch2", "ps4", "ps5", "xboxone", "xboxseries", "pc"]
CONSOLES = ["switch", "switch2", "ps4", "ps5", "xboxone", "xboxseries"]
STORES = {"switch": ["eshop-switch"], "switch2": ["eshop-switch2"], "ps4": ["ps-store"], "ps5": ["ps-store"],
          "xboxone": ["ms-store"], "xboxseries": ["ms-store"], "pc": ["steam", "gog"]}
LAUNCH = {"switch": "2017-03-03", "switch2": "2025-06-05", "ps4": "2013-11-15", "ps5": "2020-11-12",
          "xboxone": "2013-11-22", "xboxseries": "2020-11-10"}
ID_PROPS = {"P8084": "eshop", "P5944": "ps-product", "P12332": "ps-concept", "P5885": "ms", "P1733": "steam",
            "P2725": "gog-slug", "P12727": "gog-id"}
ESHOP_PLAT = {"Nintendo Switch": "switch", "Nintendo Switch 2": "switch2"}
PS_PLAT = {"PS4": "ps4", "PS5": "ps5"}

# the other harvesters' caches stay theirs: their modules read and write ours while this one runs
msstore.CACHE = CACHE / "msstore"
eshop.FIELDS = eshop.FIELDS + ["softwarePublisher", "softwareDeveloper"]
psstore.CACHE = CACHE / "psstore"
pcstores.CACHE = CACHE / "pc"

stats: Counter = Counter()


# ------------------------------------------------------------------------------------------------- inventory
def _rows(kind: str, own: bool = False) -> list[dict]:
    out = []
    for path in sorted(SOURCES.glob(f"*/{kind}.csv")):
        if path.parent.name == H and not own:
            continue
        with path.open(encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                r["_h"] = path.parent.name
                out.append({k: (v.strip() if isinstance(v, str) else v) for k, v in r.items()})
    return out


def inventory(own: bool = False) -> dict:
    """The graph's releases from every source folder (this one's own rows too when `own`)."""
    _r = _rows
    _rows_ = lambda kind: _r(kind, own)
    works: dict[str, dict] = {}
    for r in _rows_("works"):
        w = works.setdefault(r["work"], {"title": "", "year": ""})
        w["title"] = w["title"] or r.get("title", "")
        w["year"] = w["year"] or (r.get("year") or "")
    rel: dict[str, dict] = {}
    for r in _rows_("releases"):
        x = rel.setdefault(r["release"], {"key": r["release"], "title": "", "kind": "", "year": "", "work": "",
                                          "plats": {}, "derived": False})
        x["title"] = x["title"] or r.get("title", "")
        x["kind"] = x["kind"] or r.get("kind", "")
        x["year"] = x["year"] or (r.get("year") or "")
    derived_from: dict[str, set] = defaultdict(set)  # work -> works it is derived from
    for r in _rows_("derived"):
        if r["work"] != r["from_work"]:
            derived_from[r["work"]].add(r["from_work"])
    for r in _rows_("release_of"):
        if r.get("via") == "includes":
            derived_from[r["release"]].add(r["work"])
            works.setdefault(r["release"], {"title": rel.get(r["release"], {}).get("title", ""), "year": ""})
            if r["release"] in rel:
                rel[r["release"]]["work"] = r["release"]
        elif r["release"] in rel and not rel[r["release"]]["work"]:
            rel[r["release"]]["work"] = r["work"]
        if r["release"] in rel:
            rel[r["release"]]["linked"] = True
    for r in _rows_("runs_on"):
        if r["platform"] in CURRENT and r.get("mode") in ("native", "bc") and r["release"] in rel:
            rel[r["release"]]["plats"].setdefault(r["platform"], r.get("mode"))
    for x in rel.values():
        if not x["work"] and "@" in x["key"]:
            x["work"] = x["key"].split("@")[0]
        x["derived"] = bool(derived_from.get(x["work"])) or x["kind"] in ("compilation", "remaster", "edition")
        if not x["title"]:
            x["title"] = works.get(x["work"], {}).get("title", "")
    sold = {(r["store"], r["release"]): r["_h"] for r in _rows_("sells")}
    notl = {(r["store"], r["release"]): r["_h"] for r in _rows_("not_listed")}
    covered = set(sold) | set(notl)
    return {"works": works, "rel": rel, "derived_from": derived_from, "covered": covered, "sold": sold,
            "notl": notl}


def gap(inv: dict) -> list[tuple[str, str]]:
    """(release, platform) pairs with no sells / not_listed row from that platform's store."""
    out = []
    for k, x in inv["rel"].items():
        if not x.get("linked"):  # a release of no work (DLC, season passes from a catalogue feed): no route reaches it
            continue
        for p in x["plats"]:
            if not any((s, k) in inv["covered"] for s in STORES[p]):
                out.append((k, p))
    return out


def unchecked(inv: dict, pairs: list[tuple[str, str]]) -> list[tuple[str, str]]:
    """The pairs that routes.cypher turns into "buy (listing not checked)": a console with a shop, and a release not
    older than the console (a backward-compatible release always counts)."""
    out = []
    for k, p in pairs:
        if p == "pc":
            continue
        x = inv["rel"][k]
        y = x["year"] or inv["works"].get(x["work"], {}).get("year", "")
        if x["plats"].get(p) == "bc" or not y.isdigit() or int(y) >= int(LAUNCH[p][:4]):
            out.append((k, p))
    return out


def print_gap(inv: dict) -> None:
    g = gap(inv)
    c = Counter(p for _, p in g)
    pri = Counter(p for k, p in g if inv["rel"][k]["derived"])
    for p in CURRENT:
        print(f"{p:11} releases with no store data: {c[p]:5} (compilations/remasters/editions/derived: {pri[p]})")
    print("total", len(g))


# ------------------------------------------------------------------------------------------------- Wikidata IDs
def wikidata_ids() -> dict[str, dict[str, set]]:
    """prop -> {item QID -> set of IDs} for every item on Wikidata (WDQS, cached; one query a minute)."""
    path = CACHE / "wikidata_ids.json"
    if path.exists():
        d = json.loads(path.read_text(encoding="utf-8"))
        return {p: {q: set(v) for q, v in m.items()} for p, m in d.items()}
    out: dict[str, dict[str, set]] = {}
    for prop in ID_PROPS:
        m: dict[str, set] = defaultdict(set)
        for b in sparql(f"SELECT ?item ?id WHERE {{ ?item wdt:{prop} ?id }}"):
            m[b["item"]["value"].rsplit("/", 1)[1]].add(b["id"]["value"].strip())
        out[prop] = m
        print(f"  {prop}: {len(m)} items", flush=True)
    CACHE.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({p: {q: sorted(v) for q, v in m.items()} for p, m in out.items()}), encoding="utf-8")
    return out


def owners(ids: dict) -> dict[str, dict[str, set]]:
    """family -> {normalised product id -> items holding it}."""
    fam = {"P8084": "eshop", "P5944": "ps", "P12332": "ps-concept", "P5885": "ms", "P1733": "steam",
           "P2725": "gog-slug", "P12727": "gog"}
    out: dict[str, dict[str, set]] = defaultdict(lambda: defaultdict(set))
    for prop, m in ids.items():
        for q, vals in m.items():
            for v in vals:
                out[fam[prop]][norm_id(fam[prop], v)].add(q)
    return out


def norm_id(fam: str, v: str) -> str:
    v = v.strip()
    if fam == "ms":
        return v.upper()
    if fam == "eshop":
        return v.strip("/").rsplit("/", 1)[-1].lower()
    if fam == "gog-slug":
        return v.strip("/").rsplit("/", 1)[-1].lower()
    return v


# ------------------------------------------------------------------------------------------------- HTTP (own cache)
_s = requests.Session()
_s.headers["User-Agent"] = UA
_last: dict[str, float] = {}


def _jload(name: str) -> dict:
    p = CACHE / name
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def _jsave(name: str, d: dict) -> None:
    CACHE.mkdir(parents=True, exist_ok=True)
    tmp = CACHE / (name + ".tmp")
    tmp.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    tmp.replace(CACHE / name)


def fetch(url: str, params: dict | None = None, interval: float = 1.2) -> requests.Response | None:
    """Paced GET; None for a 404/410. Retries 429/5xx and dropped connections."""
    host = url.split("/")[2]
    for attempt in range(6):
        wait = interval - (time.monotonic() - _last.get(host, 0.0))
        if wait > 0:
            time.sleep(wait)
        try:
            r = _s.get(url, params=params, timeout=60)
        except (requests.ConnectionError, requests.Timeout):
            _last[host] = time.monotonic()
            time.sleep(3 * (attempt + 1))
            continue
        _last[host] = time.monotonic()
        if r.status_code in (404, 410):
            return None
        if r.status_code in (429, 500, 502, 503, 504):
            time.sleep(min(60, 5 * 2 ** attempt))
            continue
        r.raise_for_status()
        return r
    raise RuntimeError(f"giving up on {url}")


# ------------------------------------------------------------------------------------------------- Nintendo eShop
class EShop:
    def __init__(self):
        self.app, self.key = eshop.algolia_keys()
        self.shared = eshop.shared_names()

    def search(self, q: str) -> list[dict]:
        return eshop.search(self.app, self.key, q)

    def by_slug(self, slug: str) -> dict | None:
        """The Algolia hit whose product URL ends in this slug (searched by the slug's words), or None."""
        words = re.sub(r"-(switch|switch-2|nintendo-switch-2-edition|3ds|wii-u)$", "", slug).replace("-", " ")
        for q in (words, slug.replace("-", " ")):
            for h in self.search(q):
                if (h.get("url") or "").rstrip("/").rsplit("/", 1)[-1].lower() == slug:
                    return h
        return None

    @staticmethod
    def plats(h: dict) -> set[str]:
        return {ESHOP_PLAT[p] for p in h.get("corePlatforms") or [] if p in ESHOP_PLAT}

    def url(self, h: dict) -> str:
        return eshop.SITE + h["url"]

    @staticmethod
    def pub(h: dict) -> str:
        return " / ".join(x for x in (h.get("softwarePublisher"), h.get("softwareDeveloper")) if x)

    def search_url(self, q: str) -> str:
        return f"{eshop.endpoint(self.app)}?query={quote(q)}"


# ------------------------------------------------------------------------------------------------- PlayStation Store
def ps_page(kind: str, pid: str) -> dict:
    """Name, platforms, class, publisher, release date and purchasability of a US store product or concept page."""
    cache = _jload("ps_pages.json")
    k = f"v2:{kind}:{pid}"
    if k in cache:
        return cache[k]
    url = f"https://store.playstation.com/en-us/{kind}/{pid}"
    r = fetch(url)
    out = {"url": url, "found": False}
    if r is not None:
        merged: dict = {}
        for m in re.finditer(r'<script id="env:[^"]*" type="application/json">(.*?)</script>', r.text, re.S):
            try:
                d = json.loads(m.group(1)).get("cache", {})
            except json.JSONDecodeError:
                continue
            for kk, v in d.items():
                merged.setdefault(kk, {}).update({a: b for a, b in v.items() if b is not None})
        prods = {kk.split(":", 1)[1]: v for kk, v in merged.items() if kk.startswith("Product:")}
        if kind == "concept":
            c = merged.get(f"Concept:{pid}") or {}
            ref = (c.get("defaultProduct") or {}).get("__ref", "")
            main = prods.get(ref.split(":", 1)[1] if ref else "", {})
            if not main and prods:
                main = next(iter(prods.values()))
        else:
            main = prods.get(pid, {})
        ctas = [v for kk, v in merged.items() if kk.startswith("GameCTA:")]
        # a price of its own: "Included" is the PS Plus catalogue button (upSellService PS_PLUS), not a sale
        buy = [c for c in ctas if c.get("type") in ("ADD_TO_CART", "PREORDER")
               and (c.get("meta") or {}).get("upSellService", "NONE") == "NONE"
               and re.match(r"(?i)\$|free", (c.get("local") or {}).get("priceOrText") or "")]
        price = next(((c.get("local") or {}).get("priceOrText") for c in buy), "")
        out.update(found=bool(main), id=main.get("id", ""), name=main.get("name", ""),
                   platforms=main.get("platforms") or [], cls=main.get("storeDisplayClassification") or "",
                   publisher=main.get("publisherName") or "", date=(main.get("releaseDate") or "")[:10],
                   buy=bool(buy), price=price or "",
                   unavailable=bool(re.search(r'"(?:ctaType|type)":"UNAVAILABLE"', r.text)) and not buy)
    cache[k] = out
    _jsave("ps_pages.json", cache)
    return out


# ------------------------------------------------------------------------------------------------- Steam / GOG
def steam_search(term: str) -> list[dict]:
    cache = _jload("steam_search.json")
    if term in cache:
        return cache[term]
    r = fetch("https://store.steampowered.com/api/storesearch/", {"term": term, "l": "english", "cc": "US"}, 1.6)
    items = [] if r is None else [{"id": str(i["id"]), "name": i.get("name", ""), "type": i.get("type", "")}
                                  for i in (r.json().get("items") or [])]
    cache[term] = items
    _jsave("steam_search.json", cache)
    return items


def steam_details(appids: list[str]) -> dict[str, dict]:
    """pcstores' appdetails reader (cache seeded once from pcstores' own cache, read-only)."""
    mine = CACHE / "pc" / "steam_appdetails.json"
    theirs = RAW / "pcstores" / "steam_appdetails.json"
    if not mine.exists() and theirs.exists():
        mine.parent.mkdir(parents=True, exist_ok=True)
        mine.write_text(theirs.read_text(encoding="utf-8"), encoding="utf-8")
    pcstores.STEAM_CAP = 5000
    return pcstores.steam_details(appids, Counter())


_gog: dict = {}


def gog_catalog() -> dict:
    if not _gog:
        _gog.update(pcstores.gog_catalog())
    return _gog


# ------------------------------------------------------------------------------------------------- title rules (PC)
SAFE_SUFFIX = re.compile(r" (?:game of the year|goty|complete|deluxe|definitive|enhanced|classic|gold|ultimate|"
                         r"special|anniversary|collectors|digital deluxe|standard)(?: edition)?$| edition$")


def pc_title(t: str) -> str:
    t = re.sub(r"\s*\((?:\d{4}|classic|original)\)\s*$", "", t, flags=re.I)
    return eshop.norm(t)


def pc_match(want: str, have: str) -> str:
    """'' / 'exact' / 'edition' (the store title is ours plus an edition suffix)."""
    a, b = pc_title(want), pc_title(have)
    if not a or not b:
        return ""
    if a == b or a.replace(" ", "") == b.replace(" ", ""):
        return "exact"
    if b.startswith(a + " ") and SAFE_SUFFIX.fullmatch(" " + b[len(a) + 1:]):
        return "edition"
    return ""


# ------------------------------------------------------------------------------------------------- publishers
CORP = {"inc", "ltd", "llc", "co", "corp", "corporation", "entertainment", "interactive", "games", "game", "america",
        "of", "europe", "publishing", "studios", "studio", "software", "the", "digital", "limited", "company", "and",
        "media", "group", "inc.", "na", "usa", "us", "international", "productions", "works", "online", "s", "a"}


def publishers(qids: list[str]) -> dict[str, list[str]]:
    """English labels of each item's publishers (P123) and developers (P178), via WDQS (cached)."""
    path = CACHE / "publishers.json"
    have = _jload("publishers.json")
    need = sorted({q for q in qids if q not in have}, key=lambda q: int(q[1:]))
    for i in range(0, len(need), 200):
        batch = need[i:i + 200]
        q = ("SELECT ?item ?l WHERE { VALUES ?item { " + " ".join("wd:" + x for x in batch) + " } "
             "?item wdt:P123|wdt:P178 ?p . ?p rdfs:label ?l FILTER(lang(?l) = 'en') }")
        for x in batch:
            have.setdefault(x, [])
        for b in sparql(q):
            have[b["item"]["value"].rsplit("/", 1)[1]].append(b["l"]["value"])
        _jsave("publishers.json", have)
    return {q: have.get(q, []) for q in qids}


def pub_tokens(name: str) -> set[str]:
    return {w for w in eshop.norm(name).split() if w not in CORP and len(w) > 1}


def pub_ok(ours: list[str], store: str) -> bool | None:
    """Do the item's publishers/developers share a name word with the store's publisher? None = unknown."""
    if not ours or not store:
        return None
    st = pub_tokens(store)
    return any(pub_tokens(o) & st for o in ours)


def ms_publisher(pid: str) -> str:
    cache = _jload("ms_publishers.json")
    if pid not in cache:
        r = fetch(msstore.DISPLAYCATALOG, {"bigIds": pid, "market": "US", "languages": "en-us"}, 1.0)
        lp = ((((r.json() if r is not None else {}).get("Products") or [{}])[0]).get("LocalizedProperties") or [{}])[0]
        cache[pid] = " / ".join(x for x in (lp.get("PublisherName"), lp.get("DeveloperName")) if x)
        _jsave("ms_publishers.json", cache)
    return cache[pid]


# ------------------------------------------------------------------------------------------------- the checker
class Checker:
    def __init__(self, inv: dict, ids: dict):
        self.inv = inv
        self.ids = ids
        self.own = owners(ids)
        self.es = EShop()
        self.mscache = _jload("ms_search.json")
        self._title = ""
        self.titles = defaultdict(set)  # normalised title -> works (for edition-suffixed matches)
        for w, x in inv["works"].items():
            self.titles[eshop.norm(x["title"])].add(w)
        self.ours = set(inv["works"]) | {k for k in inv["rel"] if "@" not in k}
        # a work and the works derived from it (both directions) count as the same game for ID ownership
        self.family: dict[str, set] = defaultdict(set)
        for w, fs in inv["derived_from"].items():
            for f in fs:
                self.family[w].add(f)
                self.family[f].add(w)

    # ----- helpers
    def item_of(self, rel: dict) -> list[str]:
        """Wikidata items whose store IDs describe this release: its own QID, else its work."""
        k = rel["key"]
        if re.fullmatch(r"Q\d+", k):
            return [k]
        if "@" in k and re.fullmatch(r"Q\d+", k.split("@")[0]):
            return [k.split("@")[0]]
        return []

    def foreign(self, fam: str, pid: str, items: list[str]) -> list[str]:
        """Wikidata items other than this release's own that hold this product ID. Strict on purpose: a product of
        the remaster or compilation (even one in the graph) belongs to that release, not to the original's port."""
        holders = self.own.get(fam, {}).get(norm_id(fam, pid), set())
        if not items and self._title:
            # a release with no Wikidata item of its own (a catalogue feed's "local:" key): a holder that is a work
            # of the graph with the very same title is this game's item, not another game's
            t = eshop.core(eshop.norm(self._title))
            holders = {h for h in holders if eshop.core(eshop.norm(self.inv["works"].get(h, {}).get("title", ""))) != t}
        return sorted(h for h in holders if h not in set(items))

    def item_ids(self, items: list[str], prop: str) -> list[str]:
        """The items' IDs for a store, minus any ID that an item derived from them also holds (Wikidata sometimes
        files a remaster's or compilation's product on the original too: it goes to the derived release)."""
        fam = {"P8084": "eshop", "P5944": "ps", "P12332": "ps-concept", "P5885": "ms", "P1733": "steam",
               "P2725": "gog-slug", "P12727": "gog"}[prop]
        out = set()
        for q in items:
            for v in self.ids.get(prop, {}).get(q, set()):
                holders = self.own.get(fam, {}).get(norm_id(fam, v), set()) - {q}
                if any(q in self.inv["derived_from"].get(h, ()) for h in holders):
                    stats["id skipped: also on a derived item"] += 1
                    continue
                out.add(v)
        return sorted(out)

    # ----- eShop
    def eshop(self, rel: dict, plat: str, id_only: bool = False) -> dict:
        self._title = rel["title"]
        items = self.item_of(rel)
        pname = "Nintendo Switch" if plat == "switch" else "Nintendo Switch 2"
        notsold = None
        for slug in self.item_ids(items, "P8084"):
            slug = norm_id("eshop", slug)
            if slug.endswith(("-3ds", "-wii-u")):
                continue
            h = self.es.by_slug(slug)
            if h is None:
                continue
            if plat not in self.es.plats(h):
                continue
            if not eshop.is_game(h):
                continue
            fl = eshop.flaw(h)
            if fl is None:
                return {"dec": "listed", "how": "wikidata id", "from": (h.get("releaseDate") or "")[:10],
                        "source": self.es.url(h), "store_title": h["title"], "publisher": self.es.pub(h)}
            if fl == "no longer sold":
                notsold = notsold or {"dec": "not", "how": "wikidata id, page not sold", "source": self.es.url(h),
                                      "query": slug, "store_title": h["title"]}
        if id_only:
            return notsold or {"dec": "unsure", "how": "wikidata id", "note": "no listed product for this console"}
        q = eshop.query_text(rel["title"])
        # "ACA NEOGEO X" / "Arcade Archives X": decide on the bare title (eshop.decide unwraps the store's prefix,
        # not ours) and search both forms (the prefix alone fills the 40 hits with other Hamster reissues)
        bare = re.sub(r"(?i)^(?:arcade archives(?: 2)?|aca neo ?geo|sega ages|console archives|eggconsole)\s+", "", q)
        hits = self.es.search(q)
        if bare != q:
            seen = {h["url"] for h in hits}
            hits += [h for h in self.es.search(bare) if h["url"] not in seen]
        row = {"release": rel["key"], "title": bare, "year": rel["year"], "kind": rel["kind"]}
        dec, hit, note = eshop.decide(row, hits, pname, set(), self.es.shared)
        if hit is not None and dec in ("listed", "gone"):
            slug = hit["url"].rstrip("/").rsplit("/", 1)[-1].lower()
            f = self.foreign("eshop", slug, items)
            if f:
                return {"dec": "unsure", "how": "search", "note": f"store product belongs to {', '.join(f[:3])}"}
        if dec == "listed":
            return {"dec": "listed", "how": "search", "from": (hit.get("releaseDate") or "")[:10],
                    "source": self.es.url(hit), "store_title": hit["title"], "publisher": self.es.pub(hit)}
        if notsold and dec != "unsure":
            return notsold
        if dec == "gone":
            return {"dec": "not", "how": "search, page not sold", "source": self.es.url(hit), "query": q,
                    "store_title": hit["title"]}
        if dec == "not":
            return {"dec": "not", "how": "search", "source": self.es.search_url(q), "query": q}
        return {"dec": "unsure", "how": "search", "note": note}

    # ----- PlayStation
    def ps(self, rel: dict, plats: set[str], id_only: bool = False) -> dict:
        self._title = rel["title"]
        items = self.item_of(rel)
        want = {p.upper() for p in plats}
        pages = [("product", i) for i in self.item_ids(items, "P5944")] + \
                [("concept", i) for i in self.item_ids(items, "P12332")]
        notsold = None
        for kind, pid in pages:
            pg = ps_page(kind, pid)
            if not pg["found"] or not (want & set(pg["platforms"])):
                continue
            if pg["cls"] and pg["cls"] not in ("FULL_GAME", "PREMIUM_EDITION", "GAME_BUNDLE"):
                continue
            url = psstore.PRODUCT_URL.format(pg["id"]) if pg["id"] else pg["url"]
            if pg["buy"]:
                return {"dec": "listed", "how": "wikidata id", "from": pg["date"], "source": url,
                        "store_title": pg["name"], "platforms": pg["platforms"], "publisher": pg["publisher"]}
            notsold = notsold or {"dec": "not", "how": "wikidata id, page not sold", "source": url,
                                  "query": pid, "store_title": pg["name"]}
        if id_only:
            return notsold or {"dec": "unsure", "how": "wikidata id", "note": "no listed product for this console"}
        q = psstore.clean(rel["title"])
        row = {"release": rel["key"], "title": rel["title"], "year": rel["year"], "kind": rel["kind"],
               "platforms": ";".join(sorted(plats)), "_shared": False}
        res = psstore.search(q)
        dec, why, prod = psstore.decide(row, res)
        off = psstore.PAGE_SIZE
        while dec != "listed" and (res["total"] or 0) > off and off < psstore.MAX_RESULTS:
            more = psstore.search(q, off)
            res = {"total": res["total"], "results": res["results"] + more["results"]}
            dec, why, prod = psstore.decide(row, res)
            off += psstore.PAGE_SIZE
        if prod is not None:
            f = self.foreign("ps", prod["id"], items)
            if f:
                return {"dec": "unsure", "how": "search", "note": f"store product belongs to {', '.join(f[:3])}"}
        if dec == "listed":
            return {"dec": "listed", "how": "search", "from": psstore.release_date(prod["id"]),
                    "source": psstore.PRODUCT_URL.format(prod["id"]), "store_title": prod["name"],
                    "platforms": prod["platforms"]}
        if notsold and dec != "unsure":
            return notsold  # the item's own product page cannot be bought and the search finds no other edition
        if dec == "not_listed":
            src = psstore.PRODUCT_URL.format(prod["id"]) if prod else psstore.SEARCH_URL.format(quote(q, safe=""))
            return {"dec": "not", "how": "search" + (", page not sold" if prod else ""), "source": src, "query": q}
        return {"dec": "unsure", "how": "search", "note": why}

    # ----- Microsoft Store (Xbox)
    def ms(self, rel: dict, plats: set[str], id_only: bool = False) -> dict:
        self._title = rel["title"]
        items = self.item_of(rel)
        gen = {"xboxone": "ConsoleGen8", "xboxseries": "ConsoleGen9"}
        pids = [norm_id("ms", i) for i in self.item_ids(items, "P5885")]
        notsold = None
        if pids:
            prods = msstore.fetch_products(pids)
            for pid in pids:
                p = prods.get(pid) or {}
                if p.get("missing") or p.get("kind") != "Game" or p.get("demo"):
                    continue
                if not {gen[x] for x in plats} & set(p.get("gen", [])):
                    continue
                url = msstore.PRODUCT_PAGE.format(pid)
                if "Windows.Xbox" in p.get("buy", []):
                    native = any(rel["plats"].get(x) == "native" for x in plats) or not rel["plats"]
                    if not native and (p.get("released") or "0000") >= msstore.XBOX_ONE_LAUNCH:
                        # an Xbox 360 / Xbox release (backward compatible) sold as a newer Xbox One product: that
                        # product is its own release (a remaster or port), not this one
                        notsold = notsold or {"dec": "unsure", "how": "wikidata id",
                                              "note": f"BC release, store product is a newer one ({p.get('title')})"}
                        continue
                    if native and (p.get("released") or "9999") < msstore.XBOX_ONE_LAUNCH:
                        # the Xbox 360 product sold through backward compatibility, not this native release
                        notsold = notsold or {"dec": "unsure", "how": "wikidata id",
                                              "note": "store product is the older-generation (BC) version"}
                        continue
                    row = {"release": rel["key"], "platforms": ";".join(sorted(plats))}
                    return {"dec": "listed", "how": "wikidata id", "from": msstore.from_date(row, p), "source": url,
                            "store_title": p.get("title", ""), "gens": p.get("gen", [])}
                notsold = notsold or {"dec": "not", "how": "wikidata id, no purchase offer", "source": url,
                                      "query": pid, "store_title": p.get("title", "")}
        if id_only:
            return notsold or {"dec": "unsure", "how": "wikidata id", "note": "no listed product for this console"}
        q = msstore.query_for(rel["title"])
        row = {"release": rel["key"], "title": rel["title"], "year": rel["year"], "kind": rel["kind"],
               "platforms": ";".join(sorted(plats))}
        res = msstore.search(q, self.mscache)
        if res is None:
            return {"dec": "unsure", "how": "search", "note": "search page failed"}
        d = msstore.classify(row, res)
        if d["state"] != "listed":
            extra = list(res)
            pq = msstore.plain_query(q)
            if pq and pq != q:
                extra += msstore.search(pq, self.mscache) or []
            sid = msstore.autosuggest(q, self.mscache) or []
            have = {r["id"] for r in extra}
            prods = msstore.fetch_products([i for i in sid if i not in have])
            extra += [s for s in (msstore.as_summary(i, prods.get(i)) for i in sid if i not in have) if s]
            seen, merged = set(), []
            for r in extra:
                if r["id"] not in seen:
                    seen.add(r["id"])
                    merged.append(r)
            d2 = msstore.classify(row, merged)
            if d2["state"] == "listed" or (d2["state"] == "unsure" and d["state"] == "not"):
                d = d2
            res = merged
        _jsave("ms_search.json", self.mscache)
        # a product with a near title (the game's other edition, "Diablo II: Resurrected - Infernal Edition") is sold
        # for the console: never call the game not listed
        want = msstore.norm(rel["title"])[0]
        sold_near = [r for r in res if r["kind"] == "Game" and r["buy"] and {msstore.ON.get(o) for o in r["on"]} & plats
                     and msstore.norm(r["title"])[0] != want and (msstore.norm(r["title"])[0].startswith(want + "-")
                                                               or msstore.norm_edition(r["title"]) == want)]
        if d["state"] == "listed":
            prods = msstore.fetch_products(d["ids"])
            ids = [i for i in d["ids"] if not self.foreign("ms", i, items)]
            if not ids:
                return {"dec": "unsure", "how": "search",
                        "note": f"store product belongs to {', '.join(self.foreign('ms', d['ids'][0], items)[:3])}"}
            pid, why = msstore.confirm(row, ids, prods)
            if pid and rel["plats"] and all(rel["plats"].get(x) == "bc" for x in plats):
                # msstore.confirm only takes Xbox One-era products: for a backward-compatible Xbox 360 release that
                # is a newer port or remaster, not this release (msstore_bc.py owns the BC products)
                return {"dec": "unsure", "how": "search", "note": "BC release, the store product is a newer one: "
                        + prods[pid].get("title", "")}
            if pid:
                return {"dec": "listed", "how": "search", "from": msstore.from_date(row, prods[pid]),
                        "source": msstore.PRODUCT_PAGE.format(pid), "store_title": prods[pid].get("title", ""),
                        "gens": prods[pid].get("gen", [])}
            return {"dec": "unsure", "how": "search", "note": why}
        if sold_near:
            return {"dec": "unsure", "how": "search", "note": "a near-title product is sold: "
                    + "; ".join(r["title"] for r in sold_near[:3])}
        if notsold:
            return notsold
        if d["state"] == "unsure" and d["reason"].startswith("Game Pass only"):
            # The product exists for the console but the search shows no purchase price: confirm on displaycatalog.
            want = msstore.norm(rel["title"])[0]
            cands = [r for r in res if r["kind"] == "Game" and msstore.norm(r["title"])[0] == want
                     and {msstore.ON.get(o) for o in r["on"]} & plats and not self.foreign("ms", r["id"], items)]
            prods = msstore.fetch_products([r["id"] for r in cands])
            gens = {gen[x] for x in plats}
            ok = [r for r in cands if gens & set((prods.get(r["id"]) or {}).get("gen", []))]
            if ok and not any("Windows.Xbox" in (prods.get(r["id"]) or {}).get("buy", []) for r in ok):
                return {"dec": "not", "how": "search, Game Pass only: no purchase offer on displaycatalog",
                        "source": msstore.PRODUCT_PAGE.format(ok[0]["id"]), "query": q,
                        "store_title": ok[0]["title"]}
            return {"dec": "unsure", "how": "search", "note": d["reason"]}
        if d["state"] == "not":
            return {"dec": "not", "how": "search", "source": msstore.search_url(q), "query": q}
        return {"dec": "unsure", "how": "search", "note": d["reason"] + ": " + "; ".join(d.get("cands", [])[:3])}

    # ----- PC: Steam and GOG
    def steam(self, rel: dict) -> dict:
        self._title = rel["title"]
        items = self.item_of(rel)
        appids = self.item_ids(items, "P1733")
        appids = [a for a in appids if a.isdigit()]
        how = "wikidata id"
        q = re.sub(r"[™®©]", "", rel["title"]).strip()
        if not appids:
            how = "search"
            hits = [h for h in steam_search(q) if h["type"] == "app"]
            exact = [h for h in hits if pc_match(rel["title"], h["name"]) == "exact"]
            ed = [h for h in hits if pc_match(rel["title"], h["name"]) == "edition"]
            pick = exact or ed
            pick = [h for h in pick if not self.foreign("steam", h["id"], items)]
            if not pick:
                if any(pc_match(rel["title"], h["name"]) for h in hits):
                    return {"dec": "unsure", "how": how, "note": "same-title Steam app belongs to another item"}
                near = [h["name"] for h in hits if pc_title(h["name"]).startswith(pc_title(rel["title"]) + " ")]
                if near:
                    return {"dec": "unsure", "how": how, "note": "near: " + "; ".join(near[:3])}
                if not hits and len(q) < 4:
                    return {"dec": "unsure", "how": how, "note": "short title, no hits"}
                return {"dec": "not", "how": how, "query": q,
                        "source": f"https://store.steampowered.com/search/?term={quote_plus(q)}"}
            if len({pc_title(h["name"]) for h in pick}) > 1 or (exact and len(exact) > 1):
                return {"dec": "unsure", "how": how, "note": "several Steam apps: " + "; ".join(h["name"] for h in pick[:3])}
            appids = [pick[0]["id"]]
            if ed and not exact:
                how = "search (edition-suffixed title)"
        info = steam_details(appids)
        checked = [(a, info[a]) for a in appids if a in info]
        games = [(a, i) for a, i in checked if not (i["success"] and i["type"] not in ("game", ""))]
        sold = [(a, i) for a, i in games if pcstores.steam_status(i) == "sold"]
        if sold:
            a, i = sold[0]
            ry = pcstores._iso(i["release_date"])
            if how.startswith("search") and ry and rel["year"].isdigit() and int(ry[:4]) < int(rel["year"]):
                return {"dec": "unsure", "how": how, "note": f"Steam app released {ry}, before the game ({rel['year']})"}
            return {"dec": "listed", "how": how, "from": ry, "source": f"https://store.steampowered.com/app/{a}/",
                    "store_title": i["name"]}
        if games and all(pcstores.steam_status(i) == "delisted" for _, i in games):
            a, i = games[0]
            return {"dec": "not", "how": how + ", app not sold", "query": a,
                    "source": f"https://store.steampowered.com/app/{a}/"}
        return {"dec": "unsure", "how": how, "note": "Steam app coming soon, not a game, or not checked"}

    def gog(self, rel: dict) -> dict:
        self._title = rel["title"]
        items = self.item_of(rel)
        cat = gog_catalog()["products"]
        by_slug = {p["slug"]: (pid, p) for pid, p in cat.items()}
        gids = self.item_ids(items, "P12727")
        slugs = [norm_id("gog-slug", s) for s in self.item_ids(items, "P2725")]
        for g in gids:
            if g in cat:
                p = cat[g]
                return {"dec": "listed", "how": "wikidata id", "from": pcstores._iso(p["store"]),
                        "source": f"https://www.gog.com/en/game/{p['slug']}", "store_title": p["title"]}
        for s in slugs:
            if s in by_slug:
                p = by_slug[s][1]
                return {"dec": "listed", "how": "wikidata id", "from": pcstores._iso(p["store"]),
                        "source": f"https://www.gog.com/en/game/{p['slug']}", "store_title": p["title"]}
        if gids or slugs:
            ref = f"https://www.gogdb.org/product/{gids[0]}" if gids else f"https://www.gog.com/en/game/{slugs[0]}"
            return {"dec": "not", "how": "wikidata id, not in the US catalog", "source": ref,
                    "query": (gids or slugs)[0]}
        exact = [(pid, p) for pid, p in cat.items() if pc_match(rel["title"], p["title"]) == "exact"]
        ed = [(pid, p) for pid, p in cat.items() if pc_match(rel["title"], p["title"]) == "edition"]
        pick = [(pid, p) for pid, p in (exact or ed) if not self.foreign("gog", pid, items)
                and not self.foreign("gog-slug", p["slug"], items)]
        if len(pick) == 1:
            pid, p = pick[0]
            ry = pcstores._iso(p["store"])
            return {"dec": "listed", "how": "catalog title" + (" (edition-suffixed)" if not exact else ""),
                    "from": ry, "source": f"https://www.gog.com/en/game/{p['slug']}", "store_title": p["title"]}
        if pick or exact or ed:
            return {"dec": "unsure", "how": "catalog title",
                    "note": "several or foreign: " + "; ".join(p["title"] for _, p in (exact or ed)[:3])}
        return {"dec": "not", "how": "catalog title", "query": rel["title"],
                "source": f"https://www.gog.com/en/games?query={quote_plus(rel['title'])}"}


STOP = {"the", "a", "of", "and", "edition", "version", "for", "ps4", "ps5", "xbox", "one", "series", "x", "s",
        "nintendo", "switch"}


def _words(t: str) -> list[str]:
    return [w for w in eshop.norm(t).split() if w not in STOP]


def title_ok(ours: list[str], store: str) -> bool:
    """A store title found through a Wikidata ID must still name the same game: every word of the shorter title is
    in the longer one (a word may be abbreviated: 'Anniv.'). Catches IDs that Wikidata files on the wrong item
    ('Super Stardust Portable' on Super Stardust HD)."""
    sw = _words(re.sub(r"\([^)]*\)", " ", store))  # "(XBOX 360)", "(Episodes 1-5)"
    for t in ours:
        ow = _words(t)
        if not ow or not sw:
            continue
        # a number the store adds is a sequel or a later game ("Steins;Gate 0", "WRC 24"); "1" and years are not
        extra = {w for w in sw if w.isdigit() and w != "1" and not re.fullmatch(r"(19|20)\d\d", w)} - set(ow)
        if extra:
            continue
        small, big = (sw, ow) if len(sw) <= len(ow) else (ow, sw)
        if all(any(b == w or (len(w) >= 3 and b.startswith(w)) for b in big) for w in small):
            return True
    return False


_twins: dict = {}


def twins(inv: dict) -> dict:
    """(platform, normalised title) -> releases with that title on that platform."""
    if not _twins:
        for k, r in inv["rel"].items():
            if r.get("linked"):
                for p in r["plats"]:
                    _twins.setdefault((p, eshop.core(eshop.norm(r["title"]))), set()).add(k)
    return _twins


EDITION_EXTRA = {"edition", "cut", "remastered", "remaster", "hd", "collection", "complete", "definitive", "deluxe",
                 "goty", "year", "enhanced", "ultimate", "anniversary", "version", "classic", "classics", "story",
                 "redux", "reloaded", "special", "gold", "premium", "standard", "digital", "bundle", "trilogy",
                 "director", "directors", "final", "season", "episodes", "1", "remake"}


PLATFORM_WORDS = {"ps4", "ps5", "playstation", "xbox", "one", "series", "x", "s", "nintendo", "switch", "for", "pc",
                  "windows", "4", "5", "2"}


def extra_ok(ours: list[str], store: str) -> bool:
    """For a work-level release (Q..@platform) matched through its work's store ID: a store title longer than ours
    may add an edition name ("Hollow Knight Voidheart Edition"), platform words ("... PS4 & PS5"), a subtitle after
    a separator ("Potion Craft: Alchemist Simulator") or a brand in front ("Disney Bolt"), but not a plain word:
    "Rebel Galaxy Outlaw" is another game whose ID Wikidata files on Rebel Galaxy."""
    store = re.sub(r"\([^)]*\)|\[[^]]*\]", " ", re.sub(r"[™®©]", "", store))
    sw = eshop.norm(store).split()
    head = eshop.norm(re.split(r"\s*[:~|]\s*|\s+[-–—]\s*|\s*[-–—]\s+", store, maxsplit=1)[0])
    for t in ours:
        ow = eshop.norm(t).split()
        extra = set(sw) - set(ow) - PLATFORM_WORDS
        if not extra or extra & (EDITION_EXTRA | {"console", "ultra", "evolved", "revolution"}):
            return True
        if len(sw) > len(ow) and sw[-len(ow):] == ow and len(extra) <= 3:
            return True  # a brand in front
        if head == " ".join(ow):
            return True  # our title, then a subtitle after a separator
    return False


def postcheck(x: dict, inv: dict) -> dict:
    """Last checks on a logged decision (also applied to an older log when the CSVs are rewritten)."""
    m = re.search(r"\((?:19|20)\d\d\)|[-–]\s*(?:19|20)\d\d\s*$", x.get("store_title") or "")
    if x["dec"] == "listed" and m:
        # the store names a year ("Dead Space (2008)"): it must be this release's or its work's year, else the
        # product is a same-title game from another year (a remake or the original)
        y = int(re.search(r"(?:19|20)\d\d", m.group(0)).group(0))
        r = inv["rel"].get(x["release"], {})
        years = {v for v in (x.get("year"), r.get("year"), inv["works"].get(r.get("work", ""), {}).get("year"))
                 if v and str(v)[:4].isdigit()}
        if years and all(abs(int(str(v)[:4]) - y) > 1 for v in years):
            return {**x, "dec": "unsure", "note": f"store title names {y}, the release is from {sorted(years)} "
                    f"({x.get('store_title')})"}
    if x["dec"] == "listed" and x["ext"] and x["how"].startswith("search") and x.get("pub_ok") is not True:
        return {**x, "dec": "unsure", "note": "console found by title search without a publisher check"}
    if x["dec"] == "listed" and x["how"].startswith("search") and x["store"] not in ("steam", "gog"):
        # another release of the graph on this console has the store's title (Final Fantasy VI for the SNES port
        # vs the Pixel Remaster): the product is that release's, so this one stays unchecked
        t = twins(inv)
        other = set()
        mine = inv["rel"].get(x["release"], {}).get("plats", {})
        for p in x["plats"]:
            for n in (x["title"], x.get("store_title", "")):
                # an Xbox 360 game playable by backward compatibility is sold as its own (older) product
                other |= {o for o in t.get((p, eshop.core(eshop.norm(n))), set())
                          if not (mine.get(p) == "native" and inv["rel"][o]["plats"].get(p) == "bc")}
        other.discard(x["release"])
        if other:
            return {**x, "dec": "unsure", "note": f"same title as {sorted(other)[0]}, which the product may belong to"}
    if x["dec"] == "listed" and x.get("store_title"):
        r = inv["rel"].get(x["release"], {})
        names = [x["title"], inv["works"].get(r.get("work") or x["release"].split("@")[0], {}).get("title", "")]
        if not title_ok([n for n in names if n], x["store_title"]):
            return {**x, "dec": "unsure", "note": f"store title '{x['store_title']}' does not name this game "
                    f"({x['how']})"}
        if "@" in x["release"] and x["how"].startswith("wikidata id") and                 not extra_ok([n for n in names if n], x["store_title"]):
            return {**x, "dec": "unsure", "note": f"store title '{x['store_title']}' adds words that are not an "
                    f"edition name ({x['how']})"}
    return x


def pc_publisher(store: str, source: str) -> str:
    """Publishers and developers of a Steam app or GOG product (cached)."""
    cache = _jload("pc_publishers.json")
    if source not in cache:
        names: list[str] = []
        if store == "steam":
            a = re.search(r"/app/(\d+)", source).group(1)
            r = fetch("https://store.steampowered.com/api/appdetails", {"appids": a, "cc": "us", "l": "en"}, 1.6)
            d = (((r.json() if r is not None else {}) or {}).get(a) or {}).get("data") or {}
            names = (d.get("publishers") or []) + (d.get("developers") or [])
        else:
            slug = source.rstrip("/").rsplit("/", 1)[1]
            pid = next((k for k, p in gog_catalog()["products"].items() if p["slug"] == slug), "")
            r = fetch(f"https://api.gog.com/v2/games/{pid}", {"locale": "en-US"}, 1.5) if pid else None
            e = (r.json() if r is not None else {}).get("_embedded") or {}
            names = [(e.get("publisher") or {}).get("name", "")] + [x.get("name", "") for x in e.get("developers") or []]
        cache[source] = " / ".join(n for n in names if n)
        _jsave("pc_publishers.json", cache)
    return cache[source]


def pc_publisher_pass(log: list[dict], inv: dict) -> None:
    """A PC title match (no Wikidata store ID) must not contradict the game's publisher or developer: the same title
    is often a different game on Steam ("Apocalyptica", 2003 Konami vs a 2026 indie game). Unknown on either side
    = kept; both known, no shared name word and the listing more than 5 years after the game = unsure."""
    todo = [x for x in log if x["dec"] == "listed" and x["store"] in ("steam", "gog")
            and not x["how"].startswith("wikidata id")]
    qid = lambda x: (re.match(r"Q\d+", x["release"]) or [None])[0]
    pubs = publishers(sorted({qid(x) for x in todo if qid(x)}))
    for x in todo:
        ours = pubs.get(qid(x), []) if qid(x) else []
        if not ours:
            continue
        store = pc_publisher(x["store"], x["source"])
        x["publisher"] = store
        sy, wy = (x.get("from") or "")[:4], (x.get("year") or "")[:4]
        late = sy.isdigit() and wy.isdigit() and int(sy) - int(wy) > 5
        # a same-year listing with another publisher is usually the same game (a publisher deal, a label Wikidata
        # lacks); a listing years later from an unrelated publisher is usually another game with the same name
        if pub_ok(ours, store) is False and late:
            x.update(dec="unsure", note=f"publisher differs: store '{store}' vs Wikidata {ours[:3]} "
                                        f"({x.get('store_title')})")
            stats["pc title match dropped: publisher differs"] += 1


# ------------------------------------------------------------------------------------------------- main
def store_pub(store: str, d: dict) -> str:
    src = d.get("source", "")
    if store == "ps-store" and "/product/" in src:
        return ps_page("product", src.rsplit("/", 1)[1]).get("publisher", "")
    if store == "ms-store" and "/store/x/" in src:
        return ms_publisher(src.rsplit("/", 1)[1])
    return ""


def store_for(plat: str) -> str:
    return STORES[plat][0]


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--gap", action="store_true", help="only print the gap counts")
    ap.add_argument("--report", action="store_true", help="only rewrite report.md from the last run's log")
    ap.add_argument("--write", action="store_true", help="rewrite the CSVs and report from the last run's log")
    ap.add_argument("--redo-ps-ids", action="store_true",
                    help="re-decide the PlayStation Store pairs whose item has a store ID (after a ps_page fix)")
    ap.add_argument("--redo-foreign", action="store_true",
                    help="re-decide item-less releases that a same-title work's store ID blocked")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--skip-pc", action="store_true")
    ap.add_argument("--skip-extend", action="store_true")
    a = ap.parse_args(argv)
    inv = inventory()
    if a.gap:
        print_gap(inv)
        return 0
    if a.report:
        report()
        return 0
    if a.redo_ps_ids or a.redo_foreign:
        log = _jload_list("log.json")
        ck = Checker(inv, wikidata_ids())
        n = 0
        for i, x in enumerate(log):
            k = x["release"]
            r = dict(inv["rel"][k]) if k in inv["rel"] else {
                "key": k, "title": x["title"], "kind": x["kind"], "year": x["year"], "work": k.split("@")[0],
                "plats": {}, "derived": False}
            items = ck.item_of(r)
            if a.redo_foreign:
                if items or not x.get("note", "").startswith("store product belongs to") and not (
                        x["store"] in ("steam", "gog") and x.get("note", "").startswith(("same-title", "several"))):
                    continue
            elif x["store"] != "ps-store" or not (ck.item_ids(items, "P5944") or ck.item_ids(items, "P12332")):
                continue
            store = x["store"]
            if store.startswith("eshop"):
                d = ck.eshop(r, x["plats"][0], x["ext"] and "@" in k)
            elif store == "ps-store":
                d = ck.ps(r, set(x["plats"]), x["ext"] and "@" in k)
            elif store == "ms-store":
                d = ck.ms(r, set(x["plats"]), x["ext"] and "@" in k)
            elif store == "steam":
                d = ck.steam(r)
            else:
                d = ck.gog(r)
            log[i] = {k2: v for k2, v in x.items() if k2 in ("release", "store", "plats", "ext", "title", "year",
                                                            "kind", "derived")} | d
            n += 1
            if n % 100 == 0:
                print(n, flush=True)
                _jsave("log.json", log)
        _jsave("log.json", log)
        print("re-decided", n)
        return 0
    if a.write:  # rewrite the CSVs and report from the last run's log
        log = _jload_list("log.json")
        pc_publisher_pass(log, inv)
        _jsave("log.json", log)
        write(inv, log)
        report()
        return 0
    ids = wikidata_ids()
    ck = Checker(inv, ids)
    rel = inv["rel"]

    # ---- 1. the gap: releases on a platform with no data from its store
    pairs = gap(inv)
    pairs.sort(key=lambda kp: (not rel[kp[0]]["derived"], kp[1] == "pc", kp[0]))
    tasks: dict[tuple[str, str], set] = defaultdict(set)  # (release, store) -> platforms
    for k, p in pairs:
        if p == "pc":
            if a.skip_pc:
                continue
            tasks[(k, "steam")].add("pc")
            tasks[(k, "gog")].add("pc")
        else:
            tasks[(k, store_for(p))].add(p)

    # ---- 2. console extension: QID-keyed compilations/remasters/remakes and items with console store IDs
    ext: dict[tuple[str, str], set] = defaultdict(set)
    if not a.skip_extend:
        idq = {q for prop in ("P8084", "P5944", "P12332", "P5885") for q in ids.get(prop, {})}
        keyed = {k for k, x in rel.items() if re.fullmatch(r"Q\d+", k) and x["plats"]}
        work_rel = defaultdict(set)
        for k, x in rel.items():
            if "@" in k:
                work_rel[k.split("@")[0]].add(k)
        for k in sorted(keyed):
            for p in CONSOLES:
                if p not in rel[k]["plats"]:
                    ext[(k, store_for(p))].add(p)
        for q in sorted(idq & set(inv["works"])):
            if q in keyed:
                continue
            on = {rp.split("@")[1] for rp in work_rel.get(q, ())}
            for p in CONSOLES:
                if p not in on:
                    ext[(f"{q}@{p}", store_for(p))].add(p)

    items = list(tasks.items()) + [(k, v) for k, v in ext.items() if k not in tasks]
    pubs = publishers(sorted({k for (k, _), _ in items if re.fullmatch(r"Q\d+", k)}))
    if a.limit:
        items = items[:a.limit]
    log = []
    t0 = time.time()
    for n, ((k, store), plats) in enumerate(items, 1):
        is_ext = (k, store) not in tasks
        if k in rel:
            r = dict(rel[k])
        else:  # a would-be <QID>@<platform> release of a work with a console store ID
            q = k.split("@")[0]
            w = inv["works"].get(q, {})
            r = {"key": k, "title": w.get("title", ""), "kind": "", "year": w.get("year", ""), "work": q,
                 "plats": {}, "derived": False}
        id_only = is_ext and "@" in k
        if id_only:
            # extension of a plain work: Wikidata ID only (a search on an old title is too loose)
            if not ck.item_ids(ck.item_of(r), {"eshop-switch": "P8084", "eshop-switch2": "P8084",
                                               "ps-store": "P5944", "ms-store": "P5885"}[store]) and not (
                    store == "ps-store" and ck.item_ids(ck.item_of(r), "P12332")):
                continue
        try:
            if store.startswith("eshop"):
                d = ck.eshop(r, next(iter(plats)), id_only)
            elif store == "ps-store":
                d = ck.ps(r, plats, id_only)
            elif store == "ms-store":
                d = ck.ms(r, plats, id_only)
            elif store == "steam":
                d = ck.steam(r)
            else:
                d = ck.gog(r)
        except (requests.RequestException, RuntimeError, KeyError, ValueError) as e:
            d = {"dec": "unsure", "how": "error", "note": f"{type(e).__name__}: {e}"[:200]}
        if is_ext and d["dec"] == "listed" and d["how"].startswith("search") and "@" not in k:
            # a compilation or remaster found on another console by title alone: the publisher must agree too
            d["publisher"] = d.get("publisher") or store_pub(store, d)
            ok = pub_ok(pubs.get(k, []), d["publisher"])
            d["pub_ok"] = ok
            if not ok:
                d = {"dec": "unsure", "how": d["how"], "note": f"publisher differs or unknown: store "
                     f"'{d['publisher']}' vs Wikidata {pubs.get(k, [])[:3]} ({d.get('store_title')})"}
        if is_ext and d["dec"] == "listed" and "@" in k and not d["how"].startswith("wikidata id"):
            d = {"dec": "unsure", "how": d["how"], "note": "extension by search only for QID-keyed releases"}
        if is_ext and d["dec"] == "listed" and not re.fullmatch(r"Q\d+", k) and "@" not in k:
            d = {"dec": "unsure", "how": d["how"], "note": "not a Wikidata-keyed release"}
        log.append(postcheck({"release": k, "store": store, "plats": sorted(plats), "ext": is_ext,
                              "title": r["title"], "year": r["year"], "kind": r["kind"], "derived": r["derived"], **d},
                             inv))
        stats[f"{'extension' if is_ext else 'gap'} {store}: {d['dec']}"] += 1
        if n % 50 == 0:
            print(f"{n}/{len(items)} {time.time() - t0:.0f}s {dict(stats)}", flush=True)
            _jsave("log.json", log)
    pc_publisher_pass(log, inv)
    _jsave("log.json", log)
    write(inv, log)
    report()
    for k2 in sorted(stats):
        print(f"{k2}: {stats[k2]}")
    return 0


conflicts: list[tuple[str, str, str, str]] = []


def write(inv: dict, log: list[dict]) -> None:
    rel = inv["rel"]
    sells, notl, releases, release_of, runs_on = [], [], [], [], []
    seen_sells, seen_nl, new_rel, seen_ro = set(), set(), set(), set()
    conflicts.clear()
    log[:] = [postcheck(x, inv) for x in log]
    for x in log:
        k, store = x["release"], x["store"]
        if (store, k) in inv["covered"]:
            # another source has listing data for this pair by now (several harvesters run at once): keep theirs,
            # except a not-listed row that a purchasable listing found through the item's own Wikidata store ID
            # contradicts (both rows are kept; SELLS wins in routes.cypher; the conflict is listed in report.md)
            if not ((store, k) in inv["notl"] and (store, k) not in inv["sold"] and x["dec"] == "listed"
                    and x["how"].startswith("wikidata id")):
                stats["written: skipped, another source covers the pair now"] += 1
                continue
            conflicts.append((store, k, inv["notl"][(store, k)], x["source"]))
        if x["dec"] == "listed":
            # platforms the listing is for: the console(s) checked, narrowed to what the product says
            plats = list(x["plats"])
            if store == "ps-store" and x.get("platforms"):
                plats = [p for p in plats if p.upper() in x["platforms"]] or plats
            if store == "ms-store" and x.get("gens"):
                g = {"ConsoleGen8": "xboxone", "ConsoleGen9": "xboxseries"}
                plats = [p for p in plats if p in {g.get(y) for y in x["gens"]}] or plats
            if x["ext"]:
                if "@" in k and k not in rel and k not in new_rel:
                    q, p = k.split("@")
                    w = inv["works"].get(q, {})
                    new_rel.add(k)
                    y = (x.get("from") or "")[:4] or w.get("year", "")
                    releases.append({"release": k, "title": w.get("title") or x.get("store_title", ""),
                                     "kind": "re-release" if (w.get("year") or "9999") < LAUNCH[p][:4] else "port",
                                     "year": y, "source": x["source"]})
                    release_of.append({"release": k, "work": q, "via": "direct", "source": x["source"]})
                for p in plats:
                    if (k, p) in seen_ro or p in rel.get(k, {}).get("plats", {}):
                        continue
                    seen_ro.add((k, p))
                    frm = x.get("from") or ""
                    if frm and frm < LAUNCH.get(p, ""):
                        frm = LAUNCH[p]
                    runs_on.append({"release": k, "platform": p, "mode": "native", "from": frm, "until": "",
                                    "source": x["source"]})
            if (store, k) not in seen_sells:
                seen_sells.add((store, k))
                frm = x.get("from") or ""
                lo = min((LAUNCH[p] for p in plats if p in LAUNCH), default="")
                if frm and lo and frm < lo:
                    frm = lo  # a store date before the console existed is the game's original date
                sells.append({"store": store, "release": k, "from": frm, "until": "", "source": x["source"]})
        elif x["dec"] == "not" and not x["ext"] and (store, k) not in seen_nl:
            if store in ("steam", "gog") and not x["how"].startswith("wikidata id"):
                # a PC title search that finds nothing is weak evidence (Steam's search returns apps only, not
                # bundles such as Crysis Remastered Trilogy; GOG titles vary), and on PC a missing row opens no
                # unchecked route, so only an ID-settled check is written
                continue
            seen_nl.add((store, k))
            notl.append({"store": store, "release": k, "checked": TODAY, "query": x.get("query", ""),
                         "source": x["source"]})
    write_csv(H, "releases.csv", HEADERS["releases.csv"], releases)
    write_csv(H, "release_of.csv", HEADERS["release_of.csv"], release_of)
    write_csv(H, "runs_on.csv", HEADERS["runs_on.csv"], runs_on)
    write_csv(H, "sells.csv", HEADERS["sells.csv"], sells)
    write_csv(H, "not_listed.csv", ["store", "release", "checked", "query", "source"], notl)
    print(f"rows: sells {len(sells)}, not_listed {len(notl)}, runs_on {len(runs_on)}, releases {len(releases)}")


SPOT = "## Hand check"


def report() -> None:
    """report.md from the last run's log (data/raw/storecheck/log.json); a hand-written SPOT section is kept."""
    log = _jload_list("log.json")
    before, after = inventory(False), inventory(True)
    gb, ga = gap(before), gap(after)
    ub, ua = unchecked(before, gb), unchecked(after, ga)
    path = SOURCES / H / "report.md"
    kept = ""
    if path.exists():
        old = path.read_text(encoding="utf-8")
        if SPOT in old:
            kept = old[old.index(SPOT):]
    cnt = lambda pairs: Counter(p for _, p in pairs)
    L = [f"# Store-listing coverage (storecheck) report", "",
         f"Run: {TODAY} (US stores). Harvester: `src/playable/harvest/storecheck.py` (method in its docstring).", "",
         "## Before and after (this folder's rows left out / included)", "",
         "A release counts on a platform when it runs there (native or backward-compatible) and is linked to a work. "
         "\"No store data\" = no sells or not_listed row from that platform's store (PC: Steam or GOG). \"Listing "
         "not checked\" = the subset that routes.cypher turns into a \"buy (listing not checked)\" route.", "",
         "| platform | releases with no store data, before | after | 'listing not checked', before | after |",
         "|---|---|---|---|---|"]
    for p in CURRENT:
        L.append(f"| {p} | {cnt(gb)[p]} | {cnt(ga)[p]} | {cnt(ub)[p] if p != 'pc' else '-'} | "
                 f"{cnt(ua)[p] if p != 'pc' else '-'} |")
    L.append(f"| total | {len(gb)} | {len(ga)} | {len(ub)} | {len(ua)} |")
    rows = {n: sum(1 for _ in csv.DictReader((SOURCES / H / n).open(encoding="utf-8")))
            for n in ("sells.csv", "not_listed.csv", "runs_on.csv", "releases.csv")}
    L += ["", "## Rows written", ""] + [f"- `{n}`: {v}" for n, v in rows.items()]
    L += ["", "## Decisions", "", "| part | store | decision | how | pairs |", "|---|---|---|---|---|"]
    c = Counter(("extension" if x["ext"] else "gap", x["store"], x["dec"], re.sub(r" \(.*", "", x["how"]))
                for x in log)
    L += [f"| {a} | {b} | {d} | {h} | {n} |" for (a, b, d, h), n in sorted(c.items())]
    ext = [x for x in log if x["ext"] and x["dec"] == "listed"]
    L += ["", "## Console listings found for releases the graph did not place on that console", "",
          f"{len(ext)} (store, release) pairs before the rows other sources already cover are dropped; every one is "
          "in `sells.csv` + `runs_on.csv` (and `releases.csv` for a new `<QID>@<platform>` release). The first 40:", "",
          "| release | title | store | store title | from | source |", "|---|---|---|---|---|---|"]
    for x in ext[:40]:
        L.append(f"| {x['release']} | {x['title']} | {x['store']} | {x.get('store_title', '')} | "
                 f"{x.get('from', '')} | {x['source']} |")
    L += ["", "## Another source's not-listed row contradicted by a listing found through the Wikidata store ID", "",
          "Both rows are in the graph (the SELLS edge gives the buy route). The other source's row looks wrong; it "
          "is not edited here because that source is still being written by its own harvester.", ""]
    L += [f"- {st} `{k}` (not_listed in `data/sources/{h}/`): listed at {src}" for st, k, h, src in conflicts] or ["- none"]
    uns = [x for x in log if not x["ext"] and x["dec"] == "unsure" and x["store"] not in ("steam", "gog")]
    def reason(note: str) -> str:
        note = re.sub(r"'[^']*'", "'...'", note)
        note = re.sub(r"(?:Q\d+|local:|wp:)\S*", "<release>", note)
        return re.sub(r"[:(].*", "", note).replace("<release>, <release>", "<release>").strip()
    why = Counter(reason(x.get("note", "")) for x in uns)
    L += ["", "## Unsure on a console the graph already had (no row; the route stays 'listing not checked')", "",
          f"{len(uns)} pairs. By reason:", ""] + [f"- {k}: {v}" for k, v in why.most_common()]
    L += ["", "The first 60:", ""]
    for x in uns[:60]:
        L.append(f"- {x['store']} `{x['release']}` {x['title']}: {x.get('note', '')[:160]}")
    pcu = Counter(re.sub(r":.*", "", x.get("note", "")) for x in log
                  if not x["ext"] and x["dec"] == "unsure" and x["store"] in ("steam", "gog"))
    L += ["", "## PC unsure, by reason (no row)", ""] + [f"- {k}: {v}" for k, v in pcu.most_common()]
    nl = chr(10)
    path.write_text(nl.join(L) + nl * 2 + (kept or SPOT + nl * 2 + "(not done yet)" + nl), encoding="utf-8",
                    newline=nl)
    print(nl.join(L[:20]))


def _jload_list(name: str) -> list:
    p = CACHE / name
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else []


if __name__ == "__main__":
    sys.exit(main())
