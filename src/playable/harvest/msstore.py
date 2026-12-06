"""Microsoft Store (Xbox, US) listing check for Xbox One and Xbox Series X|S releases.

Input: data/checklists/ms-store.csv (releases that run natively on Xbox One or Series X|S, per Wikidata).
For each distinct title it loads the xbox.com games search page (https://www.xbox.com/en-US/search/results/games?q=...),
which server-renders its results into `window.__PRELOADED_STATE__` (core2.channels -> ordered product IDs,
core2.products.productSummaries -> kind, title, platforms, purchasable prices, release date, Game Pass membership).
The chosen product is then confirmed on displaycatalog.mp.microsoft.com (the same product API xbox.py uses): it must be
a Game with a `Purchase` availability on Windows.Xbox and a console generation that matches the release.

Decisions (see report.md for the counts):
  listed      -> sells.csv      same title (after normalising case, punctuation, (TM)/(R), platform and edition
                                suffixes), purchasable, on one of the release's consoles
  not listed  -> not_listed.csv the search worked and nothing plausibly matches, or the matching product cannot be
                                bought for the release's consoles
  unsure      -> neither        near matches only, demo only, Game Pass with no purchase, or an older-generation
                                (backward-compatible) product

Run:  python -I -m playable.harvest.msstore     (outputs in data/sources/msstore/; caches in data/raw/msstore/)
"""
from __future__ import annotations

import argparse
import csv
import difflib
import json
import re
import sys
import time
import unicodedata
from collections import Counter
from datetime import date
from pathlib import Path
from urllib.parse import quote_plus

import requests

from playable.harvest import common
from playable.harvest.common import RAW, ROOT, SOURCES, write_csv
from playable.harvest.xbox import DISPLAYCATALOG, clean_title, slug

H = "msstore"
STORE = "ms-store"
OUT = SOURCES / H
CACHE = RAW / H
CHECKLIST = ROOT / "data" / "checklists" / "ms-store.csv"
SEARCH = "https://www.xbox.com/en-US/search/results/games"
PRODUCT_PAGE = "https://www.xbox.com/en-US/games/store/x/{}"
XBOX_ONE_LAUNCH = "2013-11-22"
SERIES_LAUNCH = "2020-11-10"
ON = {"XboxOne": "xboxone", "XboxSeriesX": "xboxseries"}
GEN = {"ConsoleGen8": "xboxone", "ConsoleGen9": "xboxseries"}
# Edition and platform suffixes that still name the same release. Definitive/Enhanced/Remastered/Anniversary/
# Legendary/Special/Director's Cut are left alone: Wikidata often has them as releases of their own
# (Skyrim vs Skyrim Special Edition).
EDITIONS = re.compile(r"\s*[-:–]?\s*(Digital Deluxe|Deluxe|Standard|Ultimate|Premium|Complete|Gold|Digital|Launch"
                      r"|Collector'?s|Game of the Year|GOTY|Xbox One|Xbox Series X\|S|Xbox Series X)\s+Edition$", re.I)
ROMAN = {"ii": "2", "iii": "3", "iv": "4", "vi": "6", "vii": "7", "viii": "8"}  # not i/v/x: too often words or letters
DEMO = re.compile(r"\b(demo|trial|prologue|playtest|beta)\b", re.I)


# ---------------------------------------------------------------- titles

XBOX_SUFFIX = re.compile(r"\s*[-–:(]\s*(Xbox Version|Xbox|for Xbox|Xbox Edition|Console Edition|Console)\)?\s*$", re.I)
PLATFORM_TAIL = re.compile(r"\s+(Xbox One(\s*(&|\+|and)\s*Xbox Series X\|S)?|Xbox Series X\|S)\s*$", re.I)
CROSSGEN = re.compile(r"\s*[-:–]?\s*Cross-Gen (Bundle|Edition)$", re.I)
# Hand-checked renames (release -> (store title, how it was checked)). Used as a second title to match.
ALIASES = {
    "Q219119@xboxone": ("Zombi", "ZombiU was re-released on Xbox One as ZOMBI (Ubisoft, 2015); xbox.com search, Dec 7, 2026"),
}
# Hand-checked rows that the title rules would call 'not listed' although the game is sold under another product.
HAND_UNSURE = {
    "Q96216496@xboxone": "renamed: Hitman 3 is sold as HITMAN World of Assassination (xbox.com search, Dec 7, 2026)",
    "Q96216496@xboxseries": "renamed: Hitman 3 is sold as HITMAN World of Assassination (xbox.com search, Dec 7, 2026)",
}


def _clean(t: str) -> tuple[str, str]:
    t = re.sub(r"[™®©]", "", t)
    t = unicodedata.normalize("NFKC", t).replace("’", "'")
    t = PLATFORM_TAIL.sub("", XBOX_SUFFIX.sub("", t))
    return clean_title(t)


def _key(t: str) -> str:
    return "-".join(ROMAN.get(w, w) for w in slug(t.replace("&", " and ")).split("-"))


def norm(t: str) -> tuple[str, str]:
    """(comparison key, year named in the title) for a store or Wikidata title."""
    t, year = _clean(t)
    return _key(t), year


def norm_edition(t: str) -> str:
    """Comparison key with one edition suffix removed as well."""
    t, _ = _clean(t)
    t, _ = _clean(EDITIONS.sub("", CROSSGEN.sub("", t)))
    return _key(t)


# ---------------------------------------------------------------- store access

def _load(name: str) -> dict:
    p = CACHE / name
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def _save(name: str, d: dict) -> None:
    CACHE.mkdir(parents=True, exist_ok=True)
    tmp = CACHE / (name + ".tmp")
    tmp.write_text(json.dumps(d, separators=(",", ":"), sort_keys=True), encoding="utf-8")
    tmp.replace(CACHE / name)


def fetch(url: str, params: dict, **kw):
    """common.get with retries: new TLS connections to the store hosts are sometimes dropped (SSL EOF)."""
    for attempt in range(6):
        try:
            return common.get(url, params, cache=False, min_interval=1.0, **kw)
        except (requests.ConnectionError, requests.Timeout):
            if attempt == 5:
                raise
            time.sleep(3 * (attempt + 1))


def parse_search(html: str) -> list[dict] | None:
    """Trimmed search results in page order; None when the page carries no search channel (a failed search)."""
    i = html.find("__PRELOADED_STATE__ = ")
    if i < 0:
        return None
    state, _ = json.JSONDecoder().raw_decode(html[i + len("__PRELOADED_STATE__ = "):])
    core = state.get("core2") or {}
    chans = (core.get("channels") or {}).get("channelData") or {}
    key = next((k for k in chans if k.startswith("SEARCH_GAMES")), None)
    if key is None:
        return None
    ids = [p["productId"] for p in (chans[key].get("data") or {}).get("products", [])]
    summ = (core.get("products") or {}).get("productSummaries") or {}
    out = []
    for pid in ids:
        s = summ.get(pid)
        if not s:
            continue
        out.append({
            "id": pid, "kind": s.get("productKind"), "title": s.get("title", ""),
            "on": s.get("availableOn") or [],
            "buy": bool((s.get("specificPrices") or {}).get("purchaseable")),
            "passes": bool(s.get("includedWithPassesProductIds")),
            "date": (s.get("releaseDate") or "")[:10],
        })
    return out


def search(q: str, cache: dict) -> list[dict] | None:
    if q in cache:
        return cache[q]
    try:
        html = fetch(SEARCH, {"q": q}, as_json=False)
    except requests.RequestException as e:
        print(f"search failed: {q!r}: {e}", file=sys.stderr)
        return None
    res = parse_search(html)
    if res is not None:
        cache[q] = res
    return res


AUTOSUGGEST = "https://displaycatalog.mp.microsoft.com/v7.0/productFamilies/autosuggest"


def autosuggest(q: str, cache: dict) -> list[str] | None:
    """Game product IDs from the Microsoft Store autosuggest endpoint (a second, punctuation-tolerant search)."""
    k = "autosuggest:" + q
    if k in cache:
        return cache[k]
    try:
        d = fetch(AUTOSUGGEST, {"market": "US", "languages": "en-us", "query": q, "productFamilyNames": "Games"})
    except requests.RequestException as e:
        print(f"autosuggest failed: {q!r}: {e}", file=sys.stderr)
        return None
    ids = [p["ProductId"].upper() for r in d.get("Results", []) for p in r.get("Products", [])
           if p.get("Type") == "Game"]
    cache[k] = ids
    return ids


def as_summary(pid: str, p: dict) -> dict | None:
    """A displaycatalog record in the shape of a search result (for autosuggest hits)."""
    if not p or p.get("missing"):
        return None
    on = [k for k, g in (("XboxOne", "ConsoleGen8"), ("XboxSeriesX", "ConsoleGen9")) if g in p.get("gen", [])]
    if "Windows.Desktop" in p.get("buy", []):
        on.append("PC")
    return {"id": pid, "kind": p.get("kind"), "title": p.get("title", ""), "on": on,
            "buy": "Windows.Xbox" in p.get("buy", []) and bool(on), "passes": False, "date": p.get("released", "")}


def plain_query(q: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s']", " ", q)).strip()


def search_url(q: str) -> str:
    return f"{SEARCH}?q={quote_plus(q)}"


def fetch_products(ids: list[str]) -> dict[str, dict]:
    """Trimmed displaycatalog records (purchase platforms, console generations, release date), cached on disk."""
    cache = _load("products.json")
    todo = sorted({i for i in ids if i not in cache})
    for i in range(0, len(todo), 20):
        batch = todo[i:i + 20]
        d = fetch(DISPLAYCATALOG, {"bigIds": ",".join(batch), "market": "US", "languages": "en-us"})
        for p in d.get("Products", []):
            pr = p.get("Properties") or {}
            mp = (p.get("MarketProperties") or [{}])[0]
            buy, price = set(), None
            for s in p.get("DisplaySkuAvailabilities", []):
                for a in s.get("Availabilities", []):
                    if "Purchase" not in (a.get("Actions") or []):
                        continue
                    for x in a.get("Conditions", {}).get("ClientConditions", {}).get("AllowedPlatforms", []):
                        buy.add(x.get("PlatformName"))
                    lp = ((a.get("OrderManagementData") or {}).get("Price") or {}).get("ListPrice")
                    if lp is not None and (price is None or lp < price):
                        price = lp
            cache[p["ProductId"].upper()] = {
                "title": (p.get("LocalizedProperties") or [{}])[0].get("ProductTitle", ""),
                "kind": p.get("ProductKind"), "released": (mp.get("OriginalReleaseDate") or "")[:10],
                "gen": pr.get("XboxConsoleGenCompatible") or [], "demo": bool(pr.get("IsDemo")),
                "buy": sorted(x for x in buy if x), "price": price,
            }
        for pid in batch:
            cache.setdefault(pid, {"missing": True})
        _save("products.json", cache)
    return cache


# ---------------------------------------------------------------- decisions

def read_checklist() -> list[dict]:
    with CHECKLIST.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def query_for(title: str) -> str:
    t = re.sub(r"[™®©]", "", title)
    return re.sub(r"\s+", " ", t).strip()


def _common_lead(a: str, b: str) -> int:
    n = 0
    for x, y in zip(a.split("-"), b.split("-")):
        if x != y:
            break
        n += 1
    return n


def classify(row: dict, results: list[dict]) -> dict:
    """Search-stage decision. Returns {'state': listed|not|unsure, 'reason', 'ids' (strong matches to confirm)}."""
    plats = set(filter(None, row["platforms"].split(";")))
    names = [row["title"]] + ([ALIASES[row["release"]][0]] if row["release"] in ALIASES else [])
    qkeys = [(norm(t)[0], norm_edition(t)) for t in names]
    qyear = norm(row["title"])[1]
    flat = lambda k: k.replace("-", "")  # "FARCRY 6" = "Far Cry 6"
    strong, near, demos = [], [], []
    for r in results:
        if r["kind"] != "Game":
            continue
        n, year = norm(r["title"])
        ne = norm_edition(r["title"])
        is_demo = bool(DEMO.search(r["title"])) and not DEMO.search(row["title"])
        year_clash = bool(year and ((qyear and year != qyear) or (not qyear and row.get("year") and year != row["year"])))
        same = any({flat(n), flat(ne)} & {flat(qn), flat(qe)} for qn, qe in qkeys)
        if same and not year_clash:
            (demos if is_demo else strong).append(r)
            continue
        if is_demo and norm_edition(DEMO.sub("", r["title"])) in {k for qk in qkeys for k in qk}:
            demos.append(r)
            continue
        if same or any(n.startswith(qn + "-") or qn.startswith(n + "-") or ne.startswith(qe + "-")
                       or n.endswith("-" + qn) or qn.endswith("-" + n)
                       or sorted(n.split("-")) == sorted(qn.split("-"))
                       or _common_lead(n, qn) >= 4
                       or difflib.SequenceMatcher(None, n, qn).ratio() >= 0.85 for qn, qe in qkeys):
            near.append(r)
    on_console = lambda r: bool({ON.get(o) for o in r["on"]} & plats)
    console = [r for r in strong if on_console(r)]
    if not qyear and not row.get("year"):
        # No year to tell remakes apart: a yearless "Doom" (1993) matches the 2016 "DOOM" and an undated 1993 "DOOM".
        exact = [r for r in console if norm(r["title"])[0] in {qn for qn, _ in qkeys}]
        years = {norm(r["title"])[1] or (r.get("date") or "")[:4] for r in exact}
        if len(years) > 1:
            return {"state": "unsure", "reason": "same title, products of different years, release year unknown",
                    "ids": [], "cands": [r["title"] for r in console[:4]]}
    if console:
        buyable = [r for r in console if r["buy"]]
        if buyable:
            return {"state": "listed", "ids": [r["id"] for r in buyable], "reason": "same title, purchasable"}
        if any(r["passes"] for r in console):
            return {"state": "unsure", "reason": "Game Pass only (no purchase offer)", "ids": [],
                    "cands": [r["title"] for r in console]}
        d = {"state": "not", "reason": "product exists for the console but is not purchasable", "ids": []}
    elif strong:
        if {o for r in strong for o in r["on"]} & set(ON):
            d = {"state": "not", "reason": "same title sold only for the other Xbox generation", "ids": []}
        else:
            d = {"state": "not", "reason": "same title only for PC/other devices", "ids": []}
    elif demos:
        return {"state": "unsure", "reason": "demo/trial only", "ids": [], "cands": [r["title"] for r in demos]}
    elif near:
        return {"state": "unsure", "reason": "near matches only", "ids": [], "cands": [r["title"] for r in near[:4]]}
    else:
        return {"state": "not", "reason": "no matching title in the results", "ids": []}
    # A 'not' stands only if no near-title product is sold for the console (a delisted base game whose
    # Definitive/Juggernaut/Remastered edition is still sold is left for a human).
    sold_near = [r for r in near if on_console(r) and r["buy"]]
    if sold_near:
        return {"state": "unsure", "reason": "same-title product not sold, but a near-title product is", "ids": [],
                "cands": [r["title"] for r in sold_near[:4]]}
    return d


def confirm(row: dict, ids: list[str], products: dict) -> tuple[str | None, str]:
    """Pick the displaycatalog-confirmed product for a 'listed' row: (product id or None, reason)."""
    plats = set(filter(None, row["platforms"].split(";")))
    own = row["release"].rsplit("@", 1)[1] if "@" in row["release"] else ""
    ok = []
    for pid in ids:
        p = products.get(pid) or {}
        if p.get("missing") or p.get("kind") != "Game" or p.get("demo"):
            continue
        gens = {GEN[g] for g in p.get("gen", []) if g in GEN}
        if "Windows.Xbox" not in p.get("buy", []) or not (gens & plats):
            continue
        exact = norm(p.get("title", ""))[0] == norm(row["title"])[0]
        ok.append((not exact, own not in gens, p.get("released") or "9999", pid, p))
    if not ok:
        return None, "displaycatalog shows no console purchase for the release's generation"
    ok.sort(key=lambda x: x[:3])
    pid, p = ok[0][3], ok[0][4]
    if (p.get("released") or "9999") < XBOX_ONE_LAUNCH:
        return None, f"store product is the older-generation (backward-compatible) version, released {p['released']}"
    return pid, "ok"


def from_date(row: dict, p: dict) -> str:
    d = p.get("released") or ""
    if not re.fullmatch(r"\d{4}-\d\d-\d\d", d) or d.startswith(("9998", "9999", "0001", "1753")):
        return ""
    own = row["release"].rsplit("@", 1)[1] if "@" in row["release"] else ""
    plats = set(filter(None, row["platforms"].split(";")))
    if own == "xboxseries" or plats == {"xboxseries"}:
        d = max(d, SERIES_LAUNCH)
    return d


# ---------------------------------------------------------------- main

def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--today", default=date.today().isoformat())
    ap.add_argument("--limit", type=int, default=0, help="check only the first N rows (testing)")
    a = ap.parse_args(argv)

    rows = read_checklist()
    if a.limit:
        rows = rows[:a.limit]
    xbox_sells = set()
    xp = SOURCES / "xbox" / "sells.csv"
    if xp.exists():
        with xp.open(encoding="utf-8", newline="") as f:
            xbox_sells = {r["release"] for r in csv.DictReader(f) if r["store"] == STORE}

    scache = _load("search.json")
    decisions = []
    for n, row in enumerate(rows, 1):
        q = query_for(row["title"])
        res = search(q, scache)
        if n % 25 == 0:
            _save("search.json", scache)
            print(f"{n}/{len(rows)} searched", file=sys.stderr)
        if res is None:
            decisions.append((row, q, {"state": "failed", "reason": "search page failed", "ids": []}))
            continue
        d = classify(row, res)
        if d["state"] != "listed":
            # Second chance: xbox.com search without punctuation, then the store autosuggest (its search finds
            # nothing for some punctuated titles, e.g. "Void/Breaker").
            extra = list(res)
            pq = plain_query(q)
            if pq and pq != q:
                extra += search(pq, scache) or []
            if row["release"] in ALIASES:
                extra += search(ALIASES[row["release"]][0], scache) or []
            ids = autosuggest(q, scache) or []
            have = {r["id"] for r in extra}
            prods = fetch_products([i for i in ids if i not in have])
            extra += [s for s in (as_summary(i, prods.get(i)) for i in ids if i not in have) if s]
            seen, merged = set(), []
            for r in extra:
                if r["id"] not in seen:
                    seen.add(r["id"])
                    merged.append(r)
            d2 = classify(row, merged)
            d2["fallback"] = True
            if d2["state"] == "listed" or (d2["state"] == "unsure" and d["state"] == "not"):
                d = d2
        if d["state"] == "not" and row["release"] in HAND_UNSURE:
            d = {"state": "unsure", "reason": "hand check: " + HAND_UNSURE[row["release"]], "ids": []}
        decisions.append((row, q, d))
    _save("search.json", scache)

    products = fetch_products([i for _, _, d in decisions if d["state"] == "listed" for i in d["ids"]])

    sells, not_listed, unsure, failed = [], [], [], []
    reasons = Counter()
    smart = 0
    for row, q, d in decisions:
        if row["release"] in xbox_sells:
            reasons["skipped: release already in xbox/sells.csv"] += 1
            continue
        if d["state"] == "listed":
            pid, why = confirm(row, d["ids"], products)
            if pid:
                p = products[pid]
                if {"ConsoleGen8", "ConsoleGen9"} <= set(p.get("gen", [])):
                    smart += 1
                sells.append({"store": STORE, "release": row["release"], "from": from_date(row, p), "until": "",
                              "source": PRODUCT_PAGE.format(pid)})
                reasons["listed: " + re.sub(r", released .*", "", d["reason"])] += 1
                d["pid"] = pid
                continue
            d.update(state="unsure", reason=why, cands=[products.get(i, {}).get("title", i) for i in d["ids"]])
        if d["state"] == "not":
            not_listed.append({"store": STORE, "release": row["release"], "checked": a.today, "query": q,
                               "source": search_url(q)})
            reasons["not listed: " + re.sub(r", released .*", "", d["reason"])] += 1
        elif d["state"] == "unsure":
            unsure.append((row, d))
            reasons["unsure: " + re.sub(r", released .*", "", d["reason"])] += 1
        elif d["state"] == "failed":
            failed.append(row)
            reasons["skipped: search page failed"] += 1

    write_csv(H, "sells.csv", ["store", "release", "from", "until", "source"], sells)
    write_csv(H, "not_listed.csv", ["store", "release", "checked", "query", "source"], not_listed)
    _save("decisions.json", {row["release"]: {"q": q, **{k: v for k, v in d.items()}} for row, q, d in decisions})

    lines = [f"# Microsoft Store (Xbox, US) harvester report ({a.today})", "",
             "## Method", "",
             "- Input: `data/checklists/ms-store.csv` (Xbox One / Series X|S releases from Wikidata).",
             f"- Search: one request per distinct title to `{SEARCH}?q=<title>` (the xbox.com games search page). "
             "The page server-renders its results into `window.__PRELOADED_STATE__`; the harvester reads the ordered "
             "product IDs (`core2.channels`) and each product's kind, title, platforms (`availableOn`), purchasable "
             "prices, Game Pass membership and release date (`core2.products.productSummaries`). Up to 25 results.",
             "- Second chance (rows not matched on the first search): the same search without punctuation, then the "
             f"store autosuggest (`{AUTOSUGGEST}`), whose Game hits are read on displaycatalog. The xbox.com search "
             "returns nothing for some punctuated titles (\"Void/Breaker\"); autosuggest finds them.",
             "- Match: titles compared after removing (TM)/(R)/(C), case, punctuation, `&`/and, platform suffixes "
             "(Xbox One, Xbox Series X|S, Windows, `(Xbox Version)` ...), a trailing year, and one edition suffix "
             "(Standard/Deluxe/Ultimate/Premium/Gold/Complete/GOTY/Xbox One Edition ...). Definitive, Enhanced, "
             "Remastered, Anniversary and Legendary editions are not stripped (Wikidata keeps them apart). A year in "
             "the store title must agree with the release's year. Demos, trials, betas and add-ons never count.",
             "- Confirm: every chosen product is re-read on displaycatalog.mp.microsoft.com (v7.0, US): it must be a "
             "`Game` with a `Purchase` availability on `Windows.Xbox` and a console generation (`ConsoleGen8` = "
             "Xbox One, `ConsoleGen9` = Series X|S) among the release's platforms. A product released before the Xbox "
             "One launch (2013-11-22) is the backward-compatible older version, so the row goes to unsure.",
             "- `from` is displaycatalog `OriginalReleaseDate` (raised to 2020-11-10 for Series X|S releases, since "
             "nothing was sold for Series before its launch); `source` is the xbox.com product page.",
             "- Near matches (title prefix/suffix of the other, same words reordered, first 4+ words shared, similarity "
             ">= 0.85, or a clashing year) never become rows: with no same-title product they make the row unsure, and "
             "a would-be `not_listed` row is also left unsure when a near-title product is sold for the console.",
             "- `not_listed` means: the search page answered and no same-title game exists for the release's consoles, "
             "or it exists but has no purchase offer (delisted / unreleased). Products for PC only count as not listed.",
             f"- Caches (trimmed, git-ignored): `data/raw/{H}/search.json`, `products.json`, `decisions.json`.", "",
             "## Counts", "",
             f"- checklist rows read: {len(rows)} ({len({query_for(r['title']) for r in rows})} distinct queries)",
             f"- listed (`sells.csv`): {len(sells)}",
             f"- not listed (`not_listed.csv`): {len(not_listed)}",
             f"- unsure (neither file): {len(unsure)}",
             f"- search failed (neither file): {len(failed)}",
             f"- listed products that run on both Xbox One and Series X|S (one product, both generations): {smart}",
             "", "### By reason", ""]
    lines += [f"- {k}: {v}" for k, v in sorted(reasons.items())]
    lines += ["", "## Unsure (left out of both files)", "", "| release | title | reason | store candidates |",
              "|---|---|---|---|"]
    for row, d in sorted(unsure, key=lambda x: x[0]["title"].lower()):
        c = "; ".join(d.get("cands", []))[:160].replace("|", "/")
        lines.append(f"| {row['release']} | {row['title'].replace('|', '/')} | {d['reason']} | {c} |")
    OUT.mkdir(parents=True, exist_ok=True)
    rp = OUT / "report.md"
    old = rp.read_text(encoding="utf-8") if rp.exists() else ""
    keep = old.split("<!-- SPOT-CHECK -->", 1)[1] if "<!-- SPOT-CHECK -->" in old else ""
    text = "\n".join(lines) + "\n"
    if keep:
        text += "\n<!-- SPOT-CHECK -->" + keep
    rp.write_text(text, encoding="utf-8")
    print("\n".join(lines[:16]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
