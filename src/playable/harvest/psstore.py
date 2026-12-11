"""PlayStation Store (US) listing check for PS4 / PS5 releases.

Input: data/checklists/ps-store.csv (release,title,year,kind,platforms,work,released).
For each release we search the US store and decide:
- listed: a purchasable full game (or premium edition) whose name equals the release title after normalising
  case, punctuation and trademark signs, allowing only edition / platform suffixes ("Deluxe Edition",
  "PS4 & PS5") and the Hamster "Arcade Archives" / "ACA NEOGEO" prefixes, on one of the release's platforms
  -> sells.csv (from = the product page's release date).
- not listed: the search worked and nothing plausibly matches, or the only matching full game is not purchasable
  ("Unavailable") -> not_listed.csv.
- unsure: near matches only (title plus other words), demo / add-on only, or the matching game only on the other
  platform -> neither file; listed in report.md.

Source: the store's own GraphQL endpoint (web.np.playstation.com/api/graphql/v1/op), persisted query
`getSearchResults` with the sha256 hash that store.playstation.com/en-us/search/<term> sends (captured from the
site's network requests on 2026-12-07); release dates from the server-rendered product page's embedded state.
The endpoint needs a `content-type: application/json` header (CSRF guard), which common.get() cannot send, so this
module paces and caches its own requests (trimmed JSON under data/raw/psstore/), sending common.UA.

Run: python -I -m playable.harvest.psstore
"""
from __future__ import annotations

import csv
import hashlib
import json
import re
import sys
import threading
import time
import unicodedata
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path
from urllib.parse import quote

import requests

from .common import RAW, ROOT, SOURCES, UA, write_csv

H = "psstore"
STORE = "ps-store"
CHECKLIST = ROOT / "data" / "checklists" / "ps-store.csv"
# PS4/PS5 releases from the PS Plus catalogue history (playable.harvest.subs_history), checked the same way: a game that
# left PS Plus Extra or Premium is often still sold on the store (added Dec 11 after a spot check found four such games).
CHECKLIST_PSPLUS = ROOT / "data" / "checklists" / "ps-store-psplus.csv"
CACHE = RAW / "psstore"
API = "https://web.np.playstation.com/api/graphql/v1/op"
SEARCH_HASH = "4df6284f982e57bec70f23c77e2c219dc792eb19af7fb3d3a81767aa3f1958aa"
HEADERS = {"content-type": "application/json", "x-psn-store-locale-override": "en-US"}
PAGE_SIZE = 48
MAX_RESULTS = 192  # up to four pages for a release that the first page does not settle
SEARCH_URL = "https://store.playstation.com/en-us/search/{}"
SPOT = "## Hand spot-check"
PRODUCT_URL = "https://store.playstation.com/en-us/product/{}"

GAME_CLASSES = {"FULL_GAME", "PREMIUM_EDITION"}
DEMO_CLASSES = {"DEMO", "TRIAL"}
CLASSIC_RE = re.compile(r"^(?:SC|SL|UC|UL|NP)[UEPAJK][SMDAHBG]?\d{5}")
SEQUEL_RE = re.compile(r"^(?:\d+|ii|iii|iv|v|vi|vii|viii|ix|x|xi|xii|xiii|zero)$")
NAMED_EDITION_RE = re.compile(r"^(.+?)\s+[-–—]\s+[^-–—:]{1,40}?\s+edition\s*$", re.I)
PREFIXES = ("arcade archives ", "aca neogeo ", "aca neo geo ")
EDITION_WORDS = (
    "standard", "digital", "deluxe", "complete", "definitive", "gold", "ultimate", "premium", "special", "launch",
    "day one", "game of the year", "goty", "collector s", "digital deluxe", "super deluxe", "cross gen", "legendary",
)
SUFFIX_RE = re.compile(
    r"(?:\s+(?:(?:" + "|".join(EDITION_WORDS) + r")(?:\s+(?:edition|bundle))?|edition|"
    r"ps4 and ps5|ps5 and ps4|ps4|ps5|playstation 4|playstation 5|for ps4|for ps5|ps4 ps5|ps5 ps4))+$")
PLATFORM_RE = re.compile(r"(?:\s+(?:ps4 and ps5|ps5 and ps4|ps4|ps5|playstation 4|playstation 5|for ps4|for ps5))+$")


def plat_key(name: str) -> str:
    """Normalised name without spaces and trailing platform tags only (editions kept)."""
    n = norm(name)
    for p in PREFIXES:
        if n.startswith(p):
            n = n[len(p):]
    return PLATFORM_RE.sub("", n).replace(" ", "")

ROMAN = {r: str(i) for i, r in enumerate(
    "ii iii iv v vi vii viii ix x xi xii xiii xiv xv xvi xvii xviii xix xx".split(), 2)}

# From a hand review of every not-listed row against the store's own results (2026-12-07): the US store sells
# these under another name. The alias is searched and must still pass the normal match rules.
ALIASES = {
    "Totally Accurate Battle Simulator": "TABS",
    "ZombiU": "ZOMBI",
    "Runner2": "BIT.TRIP Presents... Runner2: Future Legend of Rhythm Alien",
    "The Walking Dead: Season One": "The Walking Dead: The Complete First Season",
    # found by the hand spot-check (PS2 classics; product IDs carry SLUS21196 / SLPS25906)
    "Fahrenheit": "Indigo Prophecy",
    "ADK Tamashii": "ADK Damashii",
}
# Renamed or replaced by a product that is not clearly the same release: unsure, no row.
RENAMED = {
    "Hitman 3": "now sold as HITMAN World of Assassination",
    "Call of Duty: Warzone 2.0": "now Call of Duty: Warzone (PS5 product only)",
    "Super Stardust HD": "the PS4 game is Super Stardust Ultra",
}

_last: dict[str, float] = {}
_locks: dict[str, threading.Lock] = {}
_sessions: dict[str, requests.Session] = {}
stats: Counter = Counter()


def norm(s: str) -> str:
    s = re.sub(r"[™®©℠]", "", s)  # TM, (R), (C), SM before NFKD turns TM into letters
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = s.lower().replace("&", " and ").replace("+", " and ")
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return " ".join(ROMAN.get(w, w) for w in s.split())  # 'Remnant II' = 'Remnant 2'


def clean(title: str) -> str:
    """Checklist title without a trailing platform note such as '(PS2 Classic, PS4/PS5)'."""
    return re.sub(r"\s*\((?:PS\d|PSP|PlayStation)[^)]*\)\s*$", "", title).strip()


def core(name: str, product: bool = False) -> str:
    """Normalised name without edition / platform suffixes and Arcade Archives prefixes. For a store product name
    any separated '<words> Edition' suffix goes too ('Diablo II: Resurrected - Infernal Edition')."""
    if product:
        m = NAMED_EDITION_RE.match(name)
        if m:
            name = m.group(1)
    n = norm(name)
    for p in PREFIXES:
        if n.startswith(p):
            n = n[len(p):]
    prev = None
    while prev != n:
        prev = n
        n = SUFFIX_RE.sub("", n).strip()
    return n


def _fetch(url: str, params: dict | None = None, *, headers: dict | None = None):
    """GET paced to one request per 1.1 s per host; the two hosts (API, product pages) run in separate threads."""
    host = url.split("/")[2]
    with _locks.setdefault(host, threading.Lock()):
        sess = _sessions.setdefault(host, requests.Session())
        sess.headers["User-Agent"] = UA
        for attempt in range(5):
            wait = 1.1 - (time.monotonic() - _last.get(host, 0.0))
            if wait > 0:
                time.sleep(wait)
            r = sess.get(url, params=params, headers=headers, timeout=60)
            _last[host] = time.monotonic()
            if r.status_code in (429, 500, 502, 503, 504):
                time.sleep(min(60, 5 * 2 ** attempt))
                continue
            r.raise_for_status()
            return r
        r.raise_for_status()
        return r


def _cache_path(kind: str, key: str) -> Path:
    return CACHE / kind / (hashlib.sha1(key.encode()).hexdigest() + ".json")


def search(term: str, offset: int = 0) -> dict:
    """Trimmed search results for a term: {'total': n, 'results': [...]}, cached on disk."""
    path = _cache_path("search", term if not offset else f"{term}#page{offset}")
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    v = {"countryCode": "US", "languageCode": "en", "nextCursor": "", "pageOffset": offset, "pageSize": PAGE_SIZE,
         "searchTerm": term}
    e = {"persistedQuery": {"version": 1, "sha256Hash": SEARCH_HASH}}
    r = _fetch(API, {"operationName": "getSearchResults", "variables": json.dumps(v), "extensions": json.dumps(e)},
               headers=HEADERS)
    d = r.json()
    if d.get("errors") or not (d.get("data") or {}).get("universalSearch"):
        raise RuntimeError(f"search failed for {term!r}: {str(d)[:300]}")
    us = d["data"]["universalSearch"]
    out = {"total": (us.get("pageInfo") or {}).get("totalCount"), "results": []}
    for x in us.get("results") or []:
        price = x.get("price") or {}
        out["results"].append({
            "type": x.get("__typename"), "id": x.get("id"), "name": x.get("name"),
            "platforms": x.get("platforms") or [], "cls": x.get("storeDisplayClassification"),
            "price": price.get("basePrice"), "free": price.get("isFree"),
            "products": [p.get("id") for p in x.get("products") or []] if x.get("__typename") == "Concept" else None,
        })
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out), encoding="utf-8")
    return out


def release_date(pid: str) -> str:
    """The product page's release date (ISO date) or '' (cached: only the date is stored)."""
    path = _cache_path("product", pid)
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))["releaseDate"]
    t = _fetch(PRODUCT_URL.format(pid)).text
    found = ""
    for m in re.finditer(r'<script id="env:[^"]*" type="application/json">(.*?)</script>', t, re.S):
        try:
            cache = json.loads(m.group(1)).get("cache", {})
        except json.JSONDecodeError:
            continue
        v = cache.get(f"Product:{pid}") or {}
        if v.get("releaseDate"):
            found = v["releaseDate"][:10]
            break
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"releaseDate": found}), encoding="utf-8")
    return found


def purchasable(x: dict) -> bool:
    p = (x.get("price") or "").strip()
    return bool(x.get("free")) or p.startswith("$") or p.lower() == "free"


def is_classic(pid: str) -> bool:
    """PS1/PS2/PSP classics re-sold on PS4/PS5 keep the original disc serial in the product id (SCUS94227...)."""
    return bool(CLASSIC_RE.match(pid.split("-")[-1]))


def pick(row: dict, exact: list[dict]) -> tuple[str, str, dict | None]:
    """One product from several exact-name matches; distinct games under one name (a PS1 classic and its remake)
    are told apart by the classic serial (for kind=port) or by the store release year, else the row is unsure."""
    exact = sorted(exact, key=lambda x: (x["cls"] != "FULL_GAME", core(x["name"], True) != norm(x["name"])))
    titles = {x["id"].split("-")[1] for x in exact}
    if len(titles) == 1:
        return "listed", "exact", exact[0]
    plain = [x for x in exact if norm(x["name"]) == core(x["name"], True)]
    if len(plain) <= 1:
        return "listed", "exact (editions)", (plain or exact)[0]
    want_classic = row["kind"] in ("port", "emulated")
    side = [x for x in plain if is_classic(x["id"]) == want_classic]
    if len(side) == 1 and len(side) < len(plain):
        return "listed", "exact (classic serial)" if want_classic else "exact (not the classic)", side[0]
    if not row.get("_shared"):
        # only one checklist work has this title: same-name SKUs (PS4 and PS5 products, a free and a paid one)
        return "listed", "exact (several SKUs)", (side or plain)[0]
    if row["year"]:
        yr = [x for x in (side or plain) if release_date(x["id"])[:4] == row["year"]]
        if len(yr) == 1:
            return "listed", "exact (store year)", yr[0]
    return "unsure", "several exact matches: " + "; ".join(f"{x['name']} [{x['id']}] {'/'.join(x['platforms'])}"
                                                           for x in plain[:3]), None


def decide(row: dict, res: dict) -> tuple[str, str, dict | None]:
    """-> (decision, reason, product). decision is listed / not_listed / unsure."""
    title = norm(clean(row["title"]))
    tcore = core(clean(row["title"]))
    t_edition = tcore.replace(" ", "") != plat_key(clean(row["title"]))
    plats = {p.strip().upper() for p in row["platforms"].split(";") if p.strip()}
    tkey = tcore.replace(" ", "")
    twords = set(tcore.split())
    exact, near, other_plat, unavailable, demo, addon, concept, similar = [], [], [], [], [], [], [], []
    for x in res["results"]:
        words = set(core(x["name"], True).split())
        nwords = set(norm(x["name"]).split())
        nkey = norm(x["name"]).replace(" ", "")
        same_numbers = {w for w in nwords if w.isdigit()} == {w for w in twords if w.isdigit()}
        if (min(len(words), len(twords)) >= 2 and same_numbers and (twords <= nwords or words <= twords)
                or (len(tkey) >= 8 and tkey in nkey)):  # 'Kyukyoku Tiger-Heli' in 'Kyukyoku TigerHeli -TOAPLAN...'
            similar.append(x)  # every word of one name is in the other: reordered or extended names
        if x["type"] == "Concept":
            if core(x["name"], True).replace(" ", "") == tkey:
                concept.append(x)
            continue
        c = core(x["name"], True)
        n = norm(x["name"])
        cls = x["cls"] or ""
        if re.search(r"(?:trial|demo)", n):
            cls = "DEMO"  # 'Far Cry 6 FREE Trial' is filed as FULL_GAME
        same = c.replace(" ", "") == tkey  # 'FARCRY 6' = 'Far Cry 6'
        if t_edition:  # the release is itself an edition ('... Odyssey - Gold Edition'): the name must say so too
            same = plat_key(x["name"]) == plat_key(clean(row["title"]))
        if cls == "GAME_BUNDLE" and same:
            cls = "FULL_GAME"  # the store files some single games (and compilations) as GAME_BUNDLE; same name only
        if cls in GAME_CLASSES and same:
            if not plats & set(x["platforms"]):
                other_plat.append(x)
            elif purchasable(x):
                exact.append(x)
            else:
                unavailable.append(x)
        elif cls in DEMO_CLASSES and (same or n.startswith(title + " ")):
            demo.append(x)
        elif cls in GAME_CLASSES and (c.startswith(tcore + " ") or (tcore.startswith(c + " ") and len(c) >= 6)):
            longer = c if c.startswith(tcore + " ") else tcore
            extra = longer[len(min(c, tcore, key=len)):].split()
            if plats & set(x["platforms"]) and not SEQUEL_RE.match(extra[0]):  # 'Darksiders III' is not near
                near.append(x)
        elif cls not in GAME_CLASSES and cls not in ("GAME_BUNDLE", "BUNDLE") and n.startswith(title + " "):
            addon.append(x)
    if exact:
        return pick(row, exact)
    if unavailable:
        return "not_listed", "unavailable", unavailable[0]
    if other_plat:
        return "unsure", "other platform only: " + ", ".join(f"{x['name']} ({'/'.join(x['platforms'])})"
                                                           for x in other_plat[:3]), None
    if (len(near) == 1 and row["kind"] in ("port", "emulated") and is_classic(near[0]["id"])
            and core(near[0]["name"], True).startswith(tcore + " ") and purchasable(near[0])
            and re.match(r"^" + r"\W*".join(map(re.escape, clean(row["title"]).split())) + r"\s*[:\-–]",
                         near[0]["name"].replace("™", "").replace("®", ""), re.I)):
        # the PS classic re-release with a subtitle the checklist title lacks ('Blood Omen 2: Legacy of Kain')
        return "listed", "classic with subtitle", near[0]
    if near:
        return "unsure", "near matches: " + "; ".join(x["name"] for x in near[:3]), None
    if concept:
        return "unsure", "concept only: " + "; ".join(x["name"] for x in concept[:3]), None
    if demo:
        return "unsure", "demo/trial only: " + demo[0]["name"], None
    if addon:
        return "unsure", f"add-ons only ({len(addon)}): " + addon[0]["name"], None
    if similar:
        return "unsure", "similar names: " + "; ".join(x["name"] for x in similar[:3]), None
    return "not_listed", "no match", None


def main() -> None:
    sys.stdout.reconfigure(errors="replace")
    rows = list(csv.DictReader(CHECKLIST.open(encoding="utf-8")))
    if CHECKLIST_PSPLUS.exists():
        rows += list(csv.DictReader(CHECKLIST_PSPLUS.open(encoding="utf-8")))
    works_by_title: dict[str, set] = {}
    for row in rows:
        works_by_title.setdefault(core(clean(row["title"])), set()).add(row["work"] or row["release"])
    for row in rows:
        row["_shared"] = len(works_by_title[core(clean(row["title"]))]) > 1  # e.g. a PS1 classic and its remake
    today = date.today().isoformat()
    sells, not_listed, unsure, unavailable, decisions = [], [], [], [], []
    dates = ThreadPoolExecutor(1)  # product pages are on another host: fetch them alongside the searches
    for i, row in enumerate(rows, 1):
        q = clean(row["title"])
        res = search(q)
        dec, why, prod = decide(row, res)
        off = PAGE_SIZE
        while dec != "listed" and (res["total"] or 0) > off and off < MAX_RESULTS:
            # franchise names bury the game under add-ons: read further pages before giving up
            more = search(q, off)
            res = {"total": res["total"], "results": res["results"] + more["results"]}
            dec, why, prod = decide(row, res)
            off += PAGE_SIZE
            stats["searches: extra pages read"] += 1
        alt = norm(q)
        if dec == "not_listed" and why == "no match" and alt != q.lower():
            res2 = search(alt)  # retry once with the normalised title (punctuation can upset the search)
            dec2, why2, prod2 = decide(row, res2)
            if dec2 != "not_listed" or why2 != "no match":
                q, res, dec, why, prod = alt, res2, dec2, why2, prod2
        if dec == "not_listed" and row["title"] in ALIASES:
            alias = ALIASES[row["title"]]
            dec2, why2, prod2 = decide({**row, "title": alias}, search(alias))
            if dec2 == "listed":
                q, dec, why, prod = alias, dec2, "store name (hand-checked alias): " + alias, prod2
        if dec == "not_listed" and row["title"] in RENAMED:
            dec, why, prod = "unsure", "renamed on the store (hand review): " + RENAMED[row["title"]], None
        stats[dec] += 1
        stats[f"{dec}: {why.split(':')[0]}"] += 1
        surl = SEARCH_URL.format(quote(q, safe=""))
        if dec == "listed":
            sells.append({"store": STORE, "release": row["release"], "from": dates.submit(release_date, prod["id"]), "until": "",
                          "source": PRODUCT_URL.format(prod["id"])})
        elif dec == "not_listed":
            not_listed.append({"store": STORE, "release": row["release"], "checked": today, "query": q,
                               "source": surl})
            if prod:
                unavailable.append((row, prod))
        else:
            unsure.append((row, why, surl))
        decisions.append({"release": row["release"], "title": row["title"], "platforms": row["platforms"],
                          "decision": dec, "reason": why, "product": prod["name"] if prod else "",
                          "product_id": prod["id"] if prod else "", "query": q})
        if i % 50 == 0:
            print(i, dict(stats), flush=True)
    for r in sells:
        r["from"] = r["from"].result()
    dates.shutdown()
    # Listings a person reviewed as the wrong game (a same-title remake or reboot: tools/audit_store_match.py,
    # data/sources/fixes2/store_match_reviewed.csv) stay out, so a re-run cannot bring them back.
    with (SOURCES / "fixes2" / "store_match_reviewed.csv").open(encoding="utf-8", newline="") as f:
        wrong = {r["release"] for r in csv.DictReader(f)
                 if r["table"] == "sells" and r["seller"] == "ps-store" and r["verdict"] == "wrong"}
    dropped = [r for r in sells if r["release"] in wrong]
    sells = [r for r in sells if r["release"] not in wrong]
    print(f"left out {len(dropped)} listing(s) reviewed as the wrong game", file=sys.stderr)
    write_csv(H, "sells.csv", ["store", "release", "from", "until", "source"], sells)
    write_csv(H, "not_listed.csv", ["store", "release", "checked", "query", "source"], not_listed)
    (CACHE / "decisions.json").write_text(json.dumps(decisions, indent=0), encoding="utf-8")
    write_report(rows, sells, not_listed, unsure, unavailable, today)
    print(dict(stats))
    print("unsure:", len(unsure), "unavailable:", len(unavailable))
    for row, why, _ in unsure:
        print("  ", row["release"], row["title"], row["platforms"], "|", why)


def write_report(rows, sells, not_listed, unsure, unavailable, today) -> None:
    path = SOURCES / H / "report.md"
    keep = ""
    if path.exists():
        old = path.read_text(encoding="utf-8")
        if SPOT in old:
            keep = old[old.index(SPOT):]
    n_dated = sum(1 for r in sells if r["from"])
    L = [f"# PlayStation Store (US) listing check", "",
         f"Run: {today}. Input: `data/checklists/ps-store.csv` ({len(rows)} PS4/PS5 releases).", "",
         "## Method", "",
         "- One search per release on the US store through the store's own GraphQL endpoint "
         "(`web.np.playstation.com/api/graphql/v1/op`, persisted query `getSearchResults`, hash "
         f"`{SEARCH_HASH[:12]}...`, captured from the requests `store.playstation.com/en-us/search/<term>` makes; "
         f"{PAGE_SIZE} results a page). When the first page settles nothing and the search has more results, up to "
         f"{MAX_RESULTS} results are read (franchise names bury the game under add-ons). A title with no plausible hit "
         "is searched once more in normalised form.",
         "- Hand review of every not-listed row against the store's own results found games sold under another "
         "name (two more were found by the spot-check below); they are searched by that name (`ALIASES`: " + "; ".join(f"{k} -> {v}" for k, v in ALIASES.items())
         + ") and must still pass the match rules. Three renamed or replaced games are unsure instead (`RENAMED`: "
         + "; ".join(f"{k}: {v}" for k, v in RENAMED.items()) + ").",
         "- Names are compared after lower-casing, dropping accents, trademark signs and punctuation, '&' -> 'and'. "
         "Allowed differences: edition and platform suffixes (Deluxe / Gold / Complete / Game of the Year / "
         "Cross-Gen Edition, 'PS4 & PS5') and the Hamster 'Arcade Archives' / 'ACA NEOGEO' prefixes. "
         "A trailing '(PS2 Classic, PS4/PS5)' note in the checklist title is dropped before searching.",
         "- **listed** (`sells.csv`): a FULL_GAME or PREMIUM_EDITION product with that name (or a GAME_BUNDLE "
         "product with exactly that name: the store files some single games and compilations that way), sold on one "
         "of the release's platforms, with a price or marked free. `from` is the product page's release date.",
         "- Several products with that name: one game's SKUs are fine; when two checklist works share the "
         "title (a PS1 classic and its remake), a classic product (its ID carries the original disc serial, e.g. "
         "`SCUS94227`) goes to the port and the other to the remake, else the store release year must equal the "
         "release year, else unsure.",
         "- **not listed** (`not_listed.csv`): nothing plausibly matching, or the matching game's product is "
         "not purchasable ('Unavailable': a delisted page).",
         "- **unsure** (no row): only near matches (the title plus other words, e.g. 'Remastered'), only a "
         "concept page, only a demo or add-ons, the matching game only on the other platform, or several "
         "same-name games that could not be told apart.", "",
         "## Counts", "",
         f"| decision | releases |", "|---|---|",
         f"| listed (`sells.csv`) | {len(sells)} ({n_dated} with a store release date) |",
         f"| not listed (`not_listed.csv`) | {len(not_listed)} (of which product page exists but unavailable: "
         f"{len(unavailable)}) |",
         f"| unsure (no row) | {len(unsure)} |",
         f"| total | {len(rows)} |", "",
         "By reason:", ""]
    L += [f"- {k}: {v}" for k, v in sorted(stats.items()) if ":" in k]
    L += ["", "## Not listed although a product page exists (not purchasable)", ""]
    L += [f"- {r['release']} {r['title']} ({r['platforms']}): {p['name']} {PRODUCT_URL.format(p['id'])} "
          f"price '{p['price']}'" for r, p in unavailable] or ["- none"]
    L += ["", "## Unsure (no row written)", ""]
    L += [f"- {r['release']} {r['title']} ({r['platforms']}, {r['kind']}): {why}" for r, why, _ in unsure]
    L += ["", keep or f"{SPOT}" + chr(10) + chr(10) + "(not done yet)" + chr(10)]
    path.write_text(chr(10).join(L), encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
