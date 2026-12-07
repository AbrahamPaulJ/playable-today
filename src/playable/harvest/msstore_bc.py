"""Microsoft Store (Xbox, US) check for backward-compatible Xbox 360 and original Xbox titles.

Being on the backward-compatibility list is not being on sale: Skullgirls stayed on the list after its store listing
was removed on 2023-09-25. So every title that the list says runs on Xbox One / Series X|S
(data/checklists/ms-store-bc.csv, written by xbox.py part 1) is looked up in the store itself.

Method (same store access as msstore.py, whose caches it reads):
- Search: the xbox.com games search page for the list title, then the same search without punctuation, then the
  store autosuggest. Candidates are Game products whose title equals the list title after msstore.py's
  normalisation (case, punctuation, (TM)/(R), platform and edition suffixes).
- Confirm on displaycatalog.mp.microsoft.com (v7.0, US): a backward-compatible product is packaged as
  `Xbox360BackwardCompatibil.*` (Microsoft packages both Xbox 360 and original Xbox titles this way for Xbox One /
  Series); its OriginalReleaseDate must fit the release's generation (original Xbox up to 2008, Xbox 360 from 2005)
  and not be older than the release, so the 2003 Xbox "Crimson Skies" is not taken for an Xbox 360 game.
- Titles also match when the store abbreviates the subtitle to initials ("Castlevania: SOTN"), drops an edition
  subtitle ("Skullgirls" for "Skullgirls: Encore"), or drops the subtitle altogether ("Condemned" for "Condemned:
  Criminal Origins") when no other title on the list shares the main title and only one product has it.
- Delisting dates: a backward-compatible product that has no purchase offer is looked up on delistedgames.com
  (WordPress REST search, exact title only); the latest dated delisting that names Xbox 360 or Xbox One, with no
  later Xbox relisting, becomes `until`.

Decisions:
  listed      -> sells.csv      BC product with a Purchase offer on Windows.Xbox. from = the day the title was added
                                to backward compatibility (the list's date), source = the xbox.com product page.
  delisted    -> sells.csv      BC product, no purchase offer now:
                                - with a delistedgames.com date after the BC date: from = BC date, until = that date;
                                - else, if the list calls it a digital (XBLA) title: until = the check date and
                                  "(delisted: ...)" in the source (the convention pcstores.py uses: the delisting
                                  date is unknown; the evaluation's "dated" variant leaves these out).
  not listed  -> not_listed.csv the search answered and no same-title BC product is sold (disc-only titles, products
                                with no purchase offer that the list does not call digital, no product at all).
  unsure      -> neither        only near-title BC products, or the search failed (the route stays "listing not
                                checked").

Run:  python -I -m playable.harvest.msstore_bc     (outputs in data/sources/msstore_bc/; caches in data/raw/msstore_bc/)
"""
from __future__ import annotations

import argparse
import csv
import difflib
import html
import json
import re
import sys
import time
from collections import Counter
from datetime import date, datetime
from pathlib import Path

import requests

from playable.harvest import common, msstore
from playable.harvest.common import RAW, ROOT, SOURCES, write_csv
from playable.harvest.msstore import (AUTOSUGGEST, DISPLAYCATALOG, PRODUCT_PAGE, SEARCH, autosuggest, norm,
                                      norm_edition, plain_query, query_for, search, search_url)

H = "msstore_bc"
STORE = "ms-store"
OUT = SOURCES / H
CACHE = RAW / H
CHECKLIST = ROOT / "data" / "checklists" / "ms-store-bc.csv"
BC_PACKAGE = "Xbox360BackwardCompatibil."
DELISTED_API = "https://delistedgames.com/wp-json/wp/v2/posts"
MONTHS = "January|February|March|April|May|June|July|August|September|October|November|December"


def _load(name: str) -> dict:
    p = CACHE / name
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def _save(name: str, d: dict) -> None:
    CACHE.mkdir(parents=True, exist_ok=True)
    tmp = CACHE / (name + ".tmp")
    tmp.write_text(json.dumps(d, separators=(",", ":"), sort_keys=True), encoding="utf-8")
    tmp.replace(CACHE / name)


def products(ids: list[str]) -> dict[str, dict]:
    """Trimmed displaycatalog records with the package family (the backward-compatibility marker), cached."""
    cache = _load("products.json")
    todo = sorted({i for i in ids if i not in cache})
    for i in range(0, len(todo), 20):
        batch = todo[i:i + 20]
        d = msstore.fetch(DISPLAYCATALOG, {"bigIds": ",".join(batch), "market": "US", "languages": "en-us"})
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
                "package": pr.get("PackageFamilyName") or "", "demo": bool(pr.get("IsDemo")),
                "buy": sorted(x for x in buy if x), "price": price,
            }
        for pid in batch:
            cache.setdefault(pid, {"missing": True})
        _save("products.json", cache)
    return cache


# ---------------------------------------------------------------- matching

def same_title(a: str, b: str) -> bool:
    flat = lambda k: k.replace("-", "")
    return bool({flat(norm(a)[0]), flat(norm_edition(a))} & {flat(norm(b)[0]), flat(norm_edition(b))})


def abbreviated(store: str, listed: str) -> bool:
    """The store shortens the subtitle to its initials: "Castlevania: SOTN" = "Castlevania: Symphony of the Night"."""
    x, y = norm(store)[0].split("-"), norm(listed)[0].split("-")
    if len(x) < 2 or len(y) <= len(x) or x[:-1] != y[:len(x) - 1]:
        return False
    rest = y[len(x) - 1:]
    return len(rest) >= 2 and x[-1] == "".join(w[0] for w in rest)


def near_title(a: str, b: str) -> bool:
    x, y = norm(a)[0], norm(b)[0]
    return (x.startswith(y + "-") or y.startswith(x + "-") or x.endswith("-" + y) or y.endswith("-" + x)
            or sorted(x.split("-")) == sorted(y.split("-"))
            or difflib.SequenceMatcher(None, x, y).ratio() >= 0.85)


EDITION_TAIL = re.compile(r"^(encore|hd|complete|deluxe|goty|game of the year|ultimate|remastered|[\w' ]*edition)$",
                          re.I)


def edition_dropped(store: str, listed: str) -> bool:
    """The store drops an edition subtitle: "Skullgirls" for the list's "Skullgirls: Encore"."""
    m = re.match(r"^(.*?)\s*[:\-–]\s*([^:\-–]+)$", listed)
    return bool(m) and EDITION_TAIL.match(m[2].strip()) is not None and same_title(store, m[1])


def main_title(t: str) -> str:
    """The title before its subtitle: "Condemned" for "Condemned: Criminal Origins"."""
    return re.split(r"\s*:\s+|\s+[-–]\s+", t, maxsplit=1)[0]


def first_word(t: str) -> str:
    return norm(t)[0].split("-")[0]


def is_bc(p: dict) -> bool:
    return bool(p) and not p.get("missing") and p.get("kind") == "Game" and not p.get("demo") \
        and p.get("package", "").startswith(BC_PACKAGE)


def year_ok(row: dict, p: dict) -> bool:
    """The product is of the release's generation: an original Xbox product before 2009, an Xbox 360 one from 2005
    on; and not older than the release (an XBLA port can be years younger than the game's first release)."""
    y, py = row.get("year") or "", (p.get("released") or "")[:4]
    if not py.isdigit() or py in ("1753", "9998", "9999", "0001"):
        return True
    gen = row["release"].rsplit("@", 1)[-1]
    if (gen == "xbox" and int(py) > 2008) or (gen == "xbox360" and int(py) < 2005):
        return False
    return not y.isdigit() or int(py) >= int(y) - 1


# ---------------------------------------------------------------- delisting dates (delistedgames.com)

def _plain(h: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", h or ""))).strip()


def _dates(text: str) -> list[tuple[str, str]]:
    """(ISO date, the platforms text after it) for every 'Month D, YYYY - platforms' item."""
    out = []
    for m in re.finditer(rf"({MONTHS}) (\d{{1,2}}), (\d{{4}})\s*[-–]\s*([^\n]*?)(?=(?:{MONTHS}) \d{{1,2}}, \d{{4}}|$)",
                         text):
        try:
            d = datetime.strptime(f"{m[1]} {m[2]} {m[3]}", "%B %d %Y").date().isoformat()
        except ValueError:
            continue
        out.append((d, m[4]))
    return out


def delisting(title: str, cache: dict) -> tuple[str, str] | None:
    """(date, page URL) of the latest Xbox delisting on delistedgames.com for an exactly matching entry, or None."""
    if title not in cache:
        try:
            d = common.get(DELISTED_API, {"search": title, "_fields": "title,link,content", "per_page": 10},
                           cache=False, min_interval=2.0)
        except requests.RequestException as e:
            print(f"delistedgames failed: {title!r}: {e}", file=sys.stderr)
            return None
        hits = []
        for p in d if isinstance(d, list) else []:
            text = _plain((p.get("content") or {}).get("rendered", ""))
            i, j = text.find("Delisting"), text.find("Developer")
            k = text.find("Relisting")
            dl = text[i + 9:(k if 0 < k < j else j)] if i >= 0 and j > i else ""
            rl = text[k + 9:j] if 0 <= k < j else ""
            hits.append({"title": _plain((p.get("title") or {}).get("rendered", "")), "link": p.get("link", ""),
                         "delisted": _dates(dl), "relisted": _dates(rl)})
        cache[title] = hits
    for h in cache[title]:
        if not same_title(h["title"], title):
            continue
        xb = lambda s: re.search(r"Xbox (360|One)", s)
        dl = sorted(d for d, s in h["delisted"] if xb(s))
        rl = sorted(d for d, s in h["relisted"] if xb(s))
        if dl and not (rl and rl[-1] > dl[-1]):
            return dl[-1], h["link"]
    return None


# ---------------------------------------------------------------- main

def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--today", default=date.today().isoformat())
    ap.add_argument("--limit", type=int, default=0, help="check only the first N rows (testing)")
    a = ap.parse_args(argv)

    with CHECKLIST.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    if a.limit:
        rows = rows[:a.limit]
    # Start from msstore.py's search cache (the same pages), keep our own copy.
    scache = {**_load_ms("search.json"), **_load("search.json")}
    dcache = _load("delistedgames.json")

    found: dict[str, list[dict]] = {}
    failed = set()
    for n, row in enumerate(rows, 1):
        q = query_for(row["title"])
        res = search(q, scache)
        if res is None:
            failed.add(row["release"])
            continue
        extra = list(res)
        pq = plain_query(q)
        if pq and pq != q:
            extra += search(pq, scache) or []
        ids = autosuggest(q, scache) or []
        have = {r["id"] for r in extra}
        extra += [{"id": i, "kind": "Game", "title": ""} for i in ids if i not in have]
        found[row["release"]] = extra
        if n % 25 == 0:
            _save("search.json", scache)
            print(f"{n}/{len(rows)} searched", file=sys.stderr)
    _save("search.json", scache)

    # Products to read: every search hit whose title is the same or near (autosuggest hits have no title yet).
    want = []
    for row in rows:
        for r in found.get(row["release"], []):
            if r.get("kind") == "Game" and (not r["title"] or same_title(r["title"], row["title"])
                                            or abbreviated(r["title"], row["title"])
                                            or near_title(r["title"], row["title"])):
                want.append(r["id"])
    prods = products(want)
    # Rows with no same- or near-title product: read the first results too, so that a backward-compatible product the
    # store titles differently ("PAC-MAN CE DX+", "Monkey Island 2: SE") makes the row unsure rather than not listed.
    more = []
    for row in rows:
        res = [r for r in found.get(row["release"], []) if r.get("kind") == "Game"]
        if not any(r["id"] in want for r in res):
            more += [r["id"] for r in res[:8]]
    prods = products(want + more)

    # The store often drops the subtitle ("Condemned" for "Condemned: Criminal Origins"). That counts as the same title
    # only when no other title on the list has the same main title (two "Magic: The Gathering - ..." games would both
    # match the one "Magic: The Gathering" product) and only one backward-compatible product has it.
    mains = Counter(norm(main_title(r["title"]))[0] for r in rows)
    sells, not_listed, unsure = [], [], []
    reasons = Counter()
    for row in rows:
        rel = row["release"]
        if rel in failed:
            unsure.append((row, "search failed", []))
            reasons["unsure: search failed"] += 1
            continue
        q = query_for(row["title"])
        seen, strong, near = set(), [], []
        for r in found.get(rel, []):
            pid = r["id"]
            if pid in seen:
                continue
            seen.add(pid)
            p = prods.get(pid) or {}
            if not is_bc(p) or not year_ok(row, p):
                continue
            if same_title(p["title"], row["title"]) or abbreviated(p["title"], row["title"])                     or edition_dropped(p["title"], row["title"]):
                strong.append((pid, p))
            elif near_title(p["title"], row["title"]):
                near.append((pid, p))
        if not strong and main_title(row["title"]) != row["title"] and mains[norm(main_title(row["title"]))[0]] == 1:
            sub = [(pid, p) for pid, p in near if same_title(p["title"], main_title(row["title"]))]
            if len(sub) == 1:
                strong, near = sub, [x for x in near if x not in sub]
                reasons["(matched with the subtitle dropped by the store)"] += 1
        buyable = [(pid, p) for pid, p in strong if "Windows.Xbox" in p.get("buy", [])]
        bc_from = row.get("bc_from") or ""
        if buyable:
            pid, p = buyable[0]
            sells.append({"store": STORE, "release": rel, "from": bc_from, "until": "",
                          "source": PRODUCT_PAGE.format(pid)})
            reasons["listed: backward-compatible product with a purchase offer"] += 1
            continue
        if strong:
            pid, p = strong[0]
            dl = delisting(row["title"], dcache)
            if not dl and not same_title(p["title"], row["title"]):  # "Skullgirls" on the store for "Skullgirls: Encore"
                dl = delisting(re.sub(r"[™®©]", "", p["title"]), dcache)
            if dl and (not bc_from or dl[0] > bc_from):
                sells.append({"store": STORE, "release": rel, "from": bc_from, "until": dl[0],
                              "source": f"{dl[1]} (Xbox delisting date; {PRODUCT_PAGE.format(pid)} has no purchase "
                                        f"offer on {a.today})"})
                reasons["delisted: dated by delistedgames.com"] += 1
            elif row["list_format"] == "XBLA":
                sells.append({"store": STORE, "release": rel, "from": "", "until": a.today,
                              "source": f"{PRODUCT_PAGE.format(pid)} (delisted: no purchase offer on displaycatalog "
                                        f"on {a.today}, US store)"})
                reasons["delisted: list says XBLA, no purchase offer now, date unknown"] += 1
            else:
                not_listed.append({"store": STORE, "release": rel, "checked": a.today, "query": q,
                                   "source": PRODUCT_PAGE.format(pid)})
                why = f"list format '{row['list_format'] or 'blank'}'"
                if dl:
                    why += f", delisted {dl[0]} (before or on the BC date)"
                reasons[f"not listed: backward-compatible product has no purchase offer ({why.split(',')[0]})"] += 1
            continue
        if near:
            unsure.append((row, "near-title backward-compatible products only", [p["title"] for _, p in near[:4]]))
            reasons["unsure: near-title backward-compatible products only"] += 1
            continue
        other = [p for p in (prods.get(r["id"]) or {} for r in found.get(rel, [])[:8])
                 if is_bc(p) and year_ok(row, p) and first_word(p["title"]) == first_word(row["title"])]
        if other:
            unsure.append((row, "backward-compatible products with the same first word (store abbreviations)",
                           [p["title"] for p in other[:4]]))
            reasons["unsure: backward-compatible products with the same first word"] += 1
            continue
        not_listed.append({"store": STORE, "release": rel, "checked": a.today, "query": q, "source": search_url(q)})
        reasons[f"not listed: no backward-compatible product found (list format "
                f"'{row['list_format'] or 'blank'}')"] += 1
    _save("delistedgames.json", dcache)

    write_csv(H, "sells.csv", ["store", "release", "from", "until", "source"], sells)
    write_csv(H, "not_listed.csv", ["store", "release", "checked", "query", "source"], not_listed)

    lines = [f"# Microsoft Store check of backward-compatible titles ({a.today})", "",
             "Being on the backward-compatibility list is not being on sale, so each title the enwiki list says runs on "
             "Xbox One / Series X|S is looked up in the US Microsoft Store (see the module docstring of "
             "`src/playable/harvest/msstore_bc.py`).", "",
             "## Method", "",
             "- Input: `data/checklists/ms-store-bc.csv` (xbox.py part 1: release, list title, year, date added to "
             "backward compatibility, and the list's format column: XBLA, XBLA (Delisted), Disc Only, blank; original "
             "Xbox: 'Removed from store' or blank).",
             f"- Search: `{SEARCH}?q=<title>`, the same without punctuation, and `{AUTOSUGGEST}` (as msstore.py).",
             f"- Confirm: `{DISPLAYCATALOG}` (US). A backward-compatible product has a package family name starting "
             f"`{BC_PACKAGE}`; its release date must fit the release's generation (original Xbox up to 2008, Xbox 360 "
             "from 2005). Titles match after msstore.py's normalisation, or when the store abbreviates the subtitle "
             "to initials (\"Castlevania: SOTN\") or drops an edition subtitle (\"Skullgirls\" for \"Skullgirls: "
             "Encore\"), or drops the subtitle (\"Condemned\" for \"Condemned: Criminal Origins\") when no other list title "
             "shares the main title and only one backward-compatible product has it. Listed = a `Purchase` "
             "availability on `Windows.Xbox`.",
             "- A row with no matching product is unsure, not 'not listed', when one of the first eight results is a "
             "backward-compatible product whose title starts with the same word (the store abbreviates: "
             "\"PAC-MAN CE DX+\", \"Monkey Island 2: SE\").",
             f"- Delisting dates: `{DELISTED_API}?search=<title>` (delistedgames.com), exact title only; the latest "
             "delisting that names Xbox 360 or Xbox One with no later Xbox relisting.",
             "- `from` of a listing = the date the title was added to backward compatibility (the list's column), "
             "since that is when the Xbox One store could sell it.", "",
             "## Counts", "",
             f"- checklist rows: {len(rows)}",
             f"- `sells.csv`: {len(sells)} ({sum(1 for s in sells if not s['until'])} on sale now, "
             f"{sum(1 for s in sells if s['until'] and '(delisted:' not in s['source'])} delisted with a date, "
             f"{sum(1 for s in sells if '(delisted:' in s['source'])} delisted at an unknown date)",
             f"- `not_listed.csv`: {len(not_listed)}",
             f"- unsure (neither file; the route stays 'listing not checked'): {len(unsure)}", "",
             "### By reason", ""]
    lines += [f"- {k}: {v}" for k, v in sorted(reasons.items())]
    fmt = Counter()
    sold_now = {s["release"] for s in sells if not s["until"]}
    for row in rows:
        fmt[(row["list_format"] or "blank", row["release"] in sold_now)] += 1
    lines += ["", "### What the list's format column said vs the store today", "",
              "| list format | on sale now | not on sale now |", "|---|---|---|"]
    for f_ in sorted({k for k, _ in fmt}):
        lines.append(f"| {f_} | {fmt[(f_, True)]} | {fmt[(f_, False)]} |")
    lines += ["", "## Delisted with a date", "", "| release | title | from | until | source |", "|---|---|---|---|---|"]
    titles = {r["release"]: r["title"] for r in rows}
    for s in sells:
        if s["until"] and "(delisted:" not in s["source"]:
            lines.append(f"| {s['release']} | {titles[s['release']]} | {s['from']} | {s['until']} | "
                         f"{s['source'].split(' ')[0]} |")
    lines += ["", "## Unsure (left out of both files)", "", "| release | title | reason | store candidates |",
              "|---|---|---|---|"]
    for row, why, cands in sorted(unsure, key=lambda x: x[0]["title"].lower()):
        lines.append(f"| {row['release']} | {row['title'].replace('|', '/')} | {why} | "
                     f"{'; '.join(cands)[:160].replace('|', '/')} |")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(lines[:30]))
    return 0


def _load_ms(name: str) -> dict:
    p = RAW / "msstore" / name
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


if __name__ == "__main__":
    sys.exit(main())
