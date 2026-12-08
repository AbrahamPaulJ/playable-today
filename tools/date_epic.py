"""Give every Epic Games Store listing in data/sources/pcplus/sells.csv a real start date (run after pcplus.py).

    python -I tools/date_epic.py            # fetch what is missing (cached), rewrite the epic rows
    python -I tools/date_epic.py --offline  # rewrite from the cache only

Neither Epic source the harvester uses says when a game came to Epic, and an empty `from` reads as "always on sale",
which put Alan Wake on Epic in 2018. Here `from` becomes the day of the Wayback Machine's earliest successful capture
of the game's Epic store page, under either URL form Epic has used (`epicgames.com/store/<locale>/product/<slug>`
until 2021, `store.epicgames.com/<locale>/p/<slug>` since). That capture proves the page was up on that day, so the
date is "listed no later than": it can be late (the graph then says "not yet" too long), never early. A capture can
show a coming-soon or pre-purchase page (Sonic Origins was captured two months before its June 2022 launch), so `from`
is never earlier than the release itself: its Wikidata release date on Windows (P577 qualified P400 = Microsoft
Windows), or, for a release that is its own item (a compilation, not a `<QID>@pc` port), its earliest day-precise
release date in or after its release year; and never earlier than the release's year. With no capture at all, `from`
is the day we checked, flagged `from_is_harvest_day` (the graph then claims nothing about earlier dates).
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import re
import sys
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
SELLS = ROOT / "data" / "sources" / "pcplus" / "sells.csv"
CACHE = ROOT / "data" / "raw" / "pcplus" / "epic_first.json"
DAYS = ROOT / "data" / "raw" / "pcplus" / "p577_days.json"  # {qid: [[yyyy-mm-dd, platform qid or ""], ...]}
WINDOWS = "Q1406"
CHECKED = "2026-12-08"  # the day pcplus.py checked these listings (its report)
UA = "Mozilla/5.0 (compatible; data-research/0.1)"
SLUG = re.compile(r"/p/([^/?#]+)")


def first_capture(s: requests.Session, slug: str) -> dict:
    """Earliest 200 capture of the slug's Epic page. Exact URLs only (a prefix search is ~20x slower and also hits
    longer slugs: "alan-wake" -> "alan-wake-remastered"). The old URL forms are tried first: a page there predates
    any capture of the new form, so the new form is looked up only when the old ones have none."""
    for url in (f"epicgames.com/store/en-US/product/{slug}/home", f"epicgames.com/store/en-US/product/{slug}",
                f"store.epicgames.com/en-US/p/{slug}"):
        for attempt in range(6):
            try:
                r = s.get("https://web.archive.org/cdx/search/cdx", timeout=90, params={
                    "url": url, "fl": "timestamp,original", "filter": "statuscode:200", "limit": "1"})
            except requests.RequestException:
                time.sleep(10 * (attempt + 1))
                continue
            time.sleep(0.5)
            if r.status_code in (429, 500, 502, 503, 504):
                time.sleep(min(120, 10 * 2 ** attempt))
                continue
            r.raise_for_status()
            line = r.text.strip().split()
            if len(line) >= 2:
                return {"ts": line[0], "url": line[1]}
            break
        else:
            return {"error": True}
    return {}


def release_days(s: requests.Session, qids: list[str], offline: bool) -> dict:
    """Every day-precise Wikidata release date (P577) of the items, with its platform qualifier (P400) if any."""
    days = json.loads(DAYS.read_text(encoding="utf-8")) if DAYS.exists() else {}
    todo = [q for q in qids if q not in days]
    if offline or not todo:
        return days
    for i in range(0, len(todo), 250):
        vals = " ".join("wd:" + q for q in todo[i:i + 250])
        q = (f"SELECT ?item ?d ?plat WHERE {{ VALUES ?item {{ {vals} }} ?item p:P577 ?st. ?st ps:P577 ?d; "
             f"psv:P577/wikibase:timePrecision ?p. FILTER(?p >= 11) OPTIONAL {{ ?st pq:P400 ?plat. }} }}")
        for attempt in range(5):
            r = s.post("https://query.wikidata.org/sparql", data={"query": q}, timeout=120,
                       headers={"Accept": "application/sparql-results+json"})
            if r.status_code == 200:
                break
            time.sleep(15 * (attempt + 1))
        r.raise_for_status()
        for q2 in todo[i:i + 250]:
            days.setdefault(q2, [])
        for b in r.json()["results"]["bindings"]:
            days[b["item"]["value"].rsplit("/", 1)[1]].append(
                [b["d"]["value"][:10], b.get("plat", {}).get("value", "").rsplit("/", 1)[-1]])
        time.sleep(2)
    DAYS.write_text(json.dumps(days, indent=0), encoding="utf-8")
    return days


def released_on(release: str, year: int | None, days: dict) -> str:
    """The release's own release day, if Wikidata says it: on Windows; else, for an item of its own, its first day."""
    qid = re.match(r"Q\d+", release).group(0)
    ds = days.get(qid) or []
    win = sorted(d for d, p in ds if p == WINDOWS)
    if win:
        return win[0]
    if "@" in release:
        return ""
    own = sorted(d for d, p in ds if not year or d >= f"{year}-01-01")
    return own[0] if own else ""


def years() -> dict:
    out = {}
    for f in sorted((ROOT / "data" / "sources").glob("*/releases.csv")):
        for r in csv.DictReader(open(f, encoding="utf-8")):
            y = (r.get("year") or "").strip()
            if y.isdigit():
                out[r["release"]] = min(int(y), out.get(r["release"], 9999))
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--offline", action="store_true")
    a = ap.parse_args(argv)
    cache = json.loads(CACHE.read_text(encoding="utf-8")) if CACHE.exists() else {}
    rows = list(csv.DictReader(open(SELLS, encoding="utf-8")))
    fields = list(rows[0].keys())
    yr = years()
    s = requests.Session()
    s.headers["User-Agent"] = UA
    n = 0
    stats = {"dated by first capture": 0, "no capture: check day, flagged": 0, "raised to release year": 0,
             "raised to release day (pre-purchase page)": 0}
    days = release_days(s, sorted({re.match(r"Q\d+", r["release"]).group(0) for r in rows if r["store"] == "epic"}),
                        a.offline)
    for r in rows:
        if r["store"] != "epic":
            continue
        r["source"] = r["source"].split(" (listed no later than ")[0]
        m = SLUG.search(r["source"])
        slug = m.group(1) if m else ""
        if slug and (slug not in cache or cache[slug].get("error")) and not a.offline:
            cache[slug] = first_capture(s, slug)
            n += 1
            if n % 25 == 0:
                CACHE.write_text(json.dumps(cache, indent=0), encoding="utf-8")
                print(f"  {n} looked up", flush=True)
        c = cache.get(slug) or {}
        if c.get("ts"):
            d = f"{c['ts'][:4]}-{c['ts'][4:6]}-{c['ts'][6:8]}"
            y = yr.get(r["release"])
            seen = d
            if y and d < f"{y}-01-01":
                d = f"{y}-01-01"
                stats["raised to release year"] += 1
            rel = released_on(r["release"], y, days)
            note = ""
            if rel and rel > d:
                d = rel
                stats["raised to release day (pre-purchase page)"] += 1
                note = f"; released {rel}: https://www.wikidata.org/wiki/{re.match(r'Q[0-9]+', r['release']).group(0)}#P577"
            r["from"], r["from_is_harvest_day"] = d, ""
            r["source"] = (f"{r['source']} (listed no later than {d}: page captured {seen}, "
                           f"https://web.archive.org/web/{c['ts']}/{c['url']}{note})")
            stats["dated by first capture"] += 1
        else:
            r["from"], r["from_is_harvest_day"] = CHECKED, "true"
            stats["no capture: check day, flagged"] += 1
    CACHE.write_text(json.dumps(cache, indent=0), encoding="utf-8")
    with open(SELLS, "w", encoding="utf-8", newline="\n") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(stats)
    return 0


if __name__ == "__main__":
    sys.exit(main())
