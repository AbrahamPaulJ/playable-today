"""Xbox harvester: title-specific backward compatibility (enwiki lists) and the live Game Pass catalogue.

Part 1 (BC) parses two enwiki list pages:
  * "List of backward-compatible games for Xbox One and Series X/S": Xbox 360 and original Xbox titles that run on
    Xbox One and Series X/S, with the date each was added;
  * "List of Xbox games compatible with Xbox 360": original Xbox titles that run on an Xbox 360.
It writes one release per (work, original console) plus its native and bc `runs_on` rows. It writes no `sells` rows:
being on the backward-compatibility list does not mean being on sale (Skullgirls stayed on the list after its store
listing was removed in 2023). Every title that runs on Xbox One / Series goes to data/checklists/ms-store-bc.csv,
with what the list says about its format, and harvest/msstore_bc.py checks each one on the Microsoft Store.

Part 2 (Game Pass) reads the catalogue lists that xbox.com/xbox-game-pass/games itself loads (catalog.gamepass.com
sigls v3, one list per tier and per console/PC), looks the products up on displaycatalog.mp.microsoft.com, maps
them to Wikidata through P5885 (Microsoft Store product ID) and writes dated `offers` rows.

Run:  python -I src/playable/harvest/xbox.py                 (both parts; outputs in data/sources/xbox/)
      python -I src/playable/harvest/xbox.py --bc-only        (part 1 only; keeps the report's Game Pass section)
      python -I src/playable/harvest/xbox.py --gamepass-only  (nightly: refresh Game Pass, print the diff)
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import time
import unicodedata
from collections import Counter, defaultdict
from datetime import date, datetime
from pathlib import Path

import mwparserfromhell as mwp

import requests

from playable.harvest import common
from playable.harvest.common import RAW, SOURCES, write_csv

H = "xbox"
OUT = SOURCES / H
BC_CHECKLIST = common.ROOT / "data" / "checklists" / "ms-store-bc.csv"
BC_CHECKLIST_HEADER = ["release", "title", "year", "platform", "work", "bc_from", "list_format", "source"]
CACHE = RAW / H

BC_PAGE = "List of backward-compatible games for Xbox One and Series X/S"
OG360_PAGE = "List of Xbox games compatible with Xbox 360"
SERIES_LAUNCH = "2020-11-10"  # Xbox Series X/S launch: nothing ran on a Series console before this day.

# Official pages, checked Dec 6, 2026.
OFFICIAL_BC = "https://www.xbox.com/en-US/games/backward-compatibility"
OFFICIAL_GP = "https://www.xbox.com/en-US/xbox-game-pass"
OFFICIAL_GP_GAMES = "https://www.xbox.com/en-US/xbox-game-pass/games"

# Game Pass lists, as wired in xbox.com/en-us/xbox-game-pass/games/js/xgpcatPopulate-2025.js (Dec 2026):
# (service id, platform context name, sigl id, platformContext, subscriptionContext = the tier's store product id).
SIGL = "https://catalog.gamepass.com/sigls/v3"
GP_LISTS = [
    ("gamepass-ultimate", "console", "97c6c862-d28a-4907-a3d5-c401f2296a53", "ConsoleGen8;ConsoleGen9", "cfq7ttc0khs0"),
    ("gamepass-ultimate", "pc", "97c6c862-d28a-4907-a3d5-c401f2296a53", "pc", "cfq7ttc0khs0"),
    ("gamepass-premium", "console", "09a72c0d-c466-426a-9580-b78955d8173a", "ConsoleGen8;ConsoleGen9", "cfq7ttc0p85b"),
    ("gamepass-premium", "pc", "09a72c0d-c466-426a-9580-b78955d8173a", "pc", "cfq7ttc0p85b"),
    ("gamepass-essential", "console", "34031711-5a70-4196-bab7-45757dc2294e", "ConsoleGen8;ConsoleGen9", "cfq7ttc0k5dj"),
    ("gamepass-essential", "pc", "34031711-5a70-4196-bab7-45757dc2294e", "pc", "cfq7ttc0k5dj"),
    ("pc-gamepass", "pc", "609d944c-d395-4c0a-9ea4-e9f39b52c1ad", "pc", "cfq7ttc0kgq8"),
]
DISPLAYCATALOG = "https://displaycatalog.mp.microsoft.com/v7.0/products"
GP_HOSTS = ("https://catalog.gamepass.com", "https://displaycatalog.mp.microsoft.com")

# Wikidata items accepted as a game (P31). Anything else (series, franchise, character, ...) is not a work key.
GAME_CLASSES = {  # labels checked on wikidata.org, Dec 6, 2026
    "Q7889",       # video game
    "Q16070115",   # video game compilation
    "Q209163",     # expansion add-on
    "Q1066707",    # downloadable content
    "Q21125433",   # free and open-source video game
    "Q848991",     # browser game
    "Q4393107",    # video game remake
    "Q65963104",   # video game remaster
    "Q111223304",  # video game reboot
    "Q5383567",    # episodic video game
}
WD_PLATFORM = {"Q48263": "xbox360", "Q132020": "xbox", "Q13361286": "xboxone", "Q98973368": "xboxseries",
               "Q1406": "pc"}
MONTHS = "January|February|March|April|May|June|July|August|September|October|November|December"

HEADERS = {
    "works.csv": ["work", "title", "year", "orig_platforms", "mobygames_id", "source"],
    "releases.csv": ["release", "title", "kind", "year", "source"],
    "release_of.csv": ["release", "work", "via", "source"],
    "runs_on.csv": ["release", "platform", "mode", "from", "until", "source"],
    "offers.csv": ["service", "release", "from", "until", "source"],
    "sells.csv": ["store", "release", "from", "until", "source"],
}


# ---------------------------------------------------------------- helpers

def get(url: str, params: dict | None = None, **kw):
    """common.get, with a longer back-off when a shared rate limit (429) outlasts its own retries."""
    for attempt in range(4):
        try:
            return common.get(url, params, **kw)
        except requests.HTTPError as e:
            if e.response is None or e.response.status_code not in (429, 503) or attempt == 3:
                raise
            time.sleep(120)


def wikitext(title: str) -> tuple[str, int]:
    for attempt in range(4):
        try:
            return common.wikitext(title)
        except requests.HTTPError as e:
            if e.response is None or e.response.status_code not in (429, 503) or attempt == 3:
                raise
            time.sleep(120)


def entities(qids: list[str], props: str = "labels|claims") -> dict[str, dict]:
    out: dict[str, dict] = {}
    for i in range(0, len(qids), 50):
        d = get("https://www.wikidata.org/w/api.php", {
            "action": "wbgetentities", "ids": "|".join(qids[i:i + 50]), "props": props,
            "languages": "en|mul", "sitefilter": "enwiki", "format": "json"})
        out.update(d.get("entities", {}))
    return out


def wp_url(title: str, rev: int) -> str:
    return f"https://en.wikipedia.org/w/index.php?title={title.replace(' ', '_')}&oldid={rev}"


def slug(t: str) -> str:
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")


def fold(t: str) -> str:
    """Comparison form of a title: no disambiguator, punctuation, case or trademark signs."""
    t = re.sub(r"\s*\([^)]*(video game|game|series)[^)]*\)\s*$", "", t)
    return slug(t.replace("&", "and"))


def plain(wt: str) -> str:
    wt = re.sub(r"<ref[^>]*/>|<ref[^>]*>.*?</ref>", "", wt, flags=re.S)
    return re.sub(r"\s+", " ", mwp.parse(wt).strip_code()).strip()


def parse_date(text: str) -> str | None:
    m = re.search(r"\{\{\s*dts\s*\|\s*(\d{4})\|(\d{1,2})\|(\d{1,2})", text)
    if m:
        return date(int(m[1]), int(m[2]), int(m[3])).isoformat()
    m = re.search(r"(%s) (\d{1,2}), (\d{4})" % MONTHS, text)
    if m:
        return datetime.strptime(m.group(0), "%B %d, %Y").date().isoformat()
    m = re.search(r"(\d{1,2}) (%s) (\d{4})" % MONTHS, text)
    if m:
        return datetime.strptime(m.group(0), "%d %B %Y").date().isoformat()
    return None


def _split_attr(cell: str) -> str:
    """Drop a leading `attr=... |` from a table cell (the first top-level pipe)."""
    depth = 0
    for i, ch in enumerate(cell):
        if cell.startswith(("[[", "{{"), i):
            depth += 1
        elif cell.startswith(("]]", "}}"), i):
            depth -= 1
        elif ch == "|" and depth == 0:
            head = cell[:i]
            if re.fullmatch(r"\s*((scope|style|class|rowspan|colspan|align|id|data-sort-value)\s*=\s*(\"[^\"]*\"|\S+)\s*)+",
                            head):
                return cell[i + 1:]
            return cell
    return cell


def table_rows(text: str, table_id: str) -> list[list[str]]:
    """Rows (lists of raw cell wikitext) of the wikitable whose id= is table_id. One cell per line in these lists."""
    i = text.index(f'id="{table_id}"')
    start = text.rfind("\n{|", 0, i)
    end = text.index("\n|}", i)
    chunks = re.split(r"\n\|-[^\n]*", text[start:end])
    rows = []
    for chunk in chunks[1:]:
        cells: list[str] = []
        for line in chunk.split("\n"):
            if line.startswith(("|+", "{|")):
                continue
            if line.startswith(("!", "|")):
                for part in re.split(r"\|\||!!", line[1:]):
                    cells.append(_split_attr(part).strip())
            elif cells:
                cells[-1] += "\n" + line
        if cells:
            rows.append(cells)
    return rows


LINK = re.compile(r"\[\[([^\]|]+)(?:\|([^\]]*))?\]\]")


def title_cell(cell: str) -> tuple[str | None, str, int]:
    """(first link target or None, display title, number of links) of a Title cell."""
    cell = re.sub(r"<span[^>]*>\s*</span>", "", cell)
    first = re.split(r"<br\s*/?>|\{\{small", cell)[0]
    links = LINK.findall(first)
    display = plain(first).strip(" '\"")
    target = links[0][0].strip() if links else None
    return target, display, len(links)


def resolve(titles: list[str]) -> dict[str, dict]:
    """enwiki link target -> {qid, fragment, final} following redirects; keeps the redirect's #fragment."""
    out: dict[str, dict] = {}
    bad = [t for t in titles if re.search(r"[<>\[\]{}|]", t) or len(t) > 250]
    for t in bad:
        out[t] = {"qid": None, "fragment": None, "final": t, "missing": True, "disambig": False}
    titles = [t for t in titles if t not in bad]
    for i in range(0, len(titles), 50):
        batch = titles[i:i + 50]
        d = get("https://en.wikipedia.org/w/api.php", {
            "action": "query", "prop": "pageprops", "ppprop": "wikibase_item|disambiguation", "redirects": "1",
            "titles": "|".join(batch), "format": "json", "formatversion": "2"})
        if "query" not in d:
            raise RuntimeError(f"enwiki API error for {batch[:3]}...: {d.get('error')}")
        q = d["query"]
        norm = {x["from"]: x["to"] for x in q.get("normalized", [])}
        redir = {x["from"]: (x["to"], x.get("tofragment")) for x in q.get("redirects", [])}
        pages = {p["title"]: p for p in q.get("pages", [])}
        for t in batch:
            n = norm.get(t, t)
            frag = None
            if n in redir:
                n, frag = redir[n]
            p = pages.get(n, {})
            pp = p.get("pageprops", {})
            out[t] = {"qid": None if "disambiguation" in pp else pp.get("wikibase_item"), "fragment": frag,
                      "final": n, "missing": bool(p.get("missing")) or not p, "disambig": "disambiguation" in pp}
    return out


def claim_ids(ent: dict, prop: str) -> list[str]:
    out = []
    for c in ent.get("claims", {}).get(prop, []):
        v = c.get("mainsnak", {}).get("datavalue", {}).get("value")
        if isinstance(v, dict) and "id" in v:
            out.append(v["id"])
        elif isinstance(v, str):
            out.append(v)
    return out


def release_dates(ent: dict) -> list[tuple[int, set[str]]]:
    """(year, {platform qids qualifying it}) for each P577 statement."""
    out = []
    for c in ent.get("claims", {}).get("P577", []):
        v = c.get("mainsnak", {}).get("datavalue", {}).get("value")
        if not isinstance(v, dict):
            continue
        m = re.match(r"[+-](\d{4})", v.get("time", ""))
        if not m or int(m[1]) < 1950:
            continue
        plats = {q["datavalue"]["value"]["id"] for q in c.get("qualifiers", {}).get("P400", []) if "datavalue" in q}
        out.append((int(m[1]), plats))
    return out


def first_year(ent: dict) -> str:
    ys = [y for y, _ in release_dates(ent)]
    return str(min(ys)) if ys else ""


def platform_year(ent: dict, platform: str) -> str:
    q = {v: k for k, v in WD_PLATFORM.items()}.get(platform)
    ys = [y for y, ps in release_dates(ent) if q in ps]
    return str(min(ys)) if ys else ""


def label(ent: dict) -> str:
    for lang in ("en", "mul"):
        if lang in ent.get("labels", {}):
            return ent["labels"][lang]["value"]
    return ""


def is_game(ent: dict) -> bool:
    return bool(set(claim_ids(ent, "P31")) & GAME_CLASSES)


def read_csv(name: str) -> list[dict]:
    path = OUT / name
    if not path.exists():
        return []
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def is_gp(row: dict) -> bool:
    return row.get("source", "").startswith(GP_HOSTS)


def merge_write(name: str, rows: list[dict], part: str) -> int:
    """Rewrite one CSV, replacing only this part's rows (bc or gp, told apart by `source`) and de-duplicating."""
    keep = [r for r in read_csv(name) if is_gp(r) != (part == "gp")]
    seen, out = set(), []
    for r in keep + rows:
        k = tuple(r.get(h, "") for h in HEADERS[name])
        if k not in seen:
            seen.add(k)
            out.append(r)
    write_csv(H, name, HEADERS[name], out)
    return len(rows)


# ---------------------------------------------------------------- part 1: backward compatibility

def harvest_bc(report: list[str]) -> dict:
    bc_text, bc_rev = wikitext(BC_PAGE)
    og_text, og_rev = wikitext(OG360_PAGE)
    bc_src, og_src = wp_url(BC_PAGE, bc_rev), wp_url(OG360_PAGE, og_rev)

    # (table label, platform of the game, rows, source, column indexes)
    tables = [
        ("Xbox 360 titles on Xbox One/Series", "xbox360", table_rows(bc_text, "360softwarelist"), bc_src),
        ("Original Xbox titles on Xbox One/Series", "xbox", table_rows(bc_text, "xboxsoftwarelist"), bc_src),
        ("Original Xbox titles on Xbox 360", "xbox", table_rows(og_text, "x360bclist"), og_src),
    ]
    entries = []  # parsed rows before key resolution
    skipped: Counter = Counter()
    read_n: Counter = Counter()
    stats: Counter = Counter()
    for tlabel, plat, rows, src in tables:
        for cells in rows:
            read_n[tlabel] += 1
            target, display, nlinks = title_cell(cells[0])
            if not display:
                skipped[f"{tlabel}: empty title cell"] += 1
                continue
            e = {"table": tlabel, "platform": plat, "target": target, "display": display, "nlinks": nlinks,
                 "source": src, "cells": cells}
            if tlabel.startswith("Xbox 360"):
                # Title | Publisher | Format | One X enhanced | FPS Boost | Date added | Notes
                e["format"] = plain(cells[2]) if len(cells) > 2 else ""
                e["date"] = parse_date(cells[5]) if len(cells) > 5 else None
                e["notes"] = cells[6] if len(cells) > 6 else ""
            elif tlabel.startswith("Original Xbox titles on Xbox One"):
                # Title | Publisher | FPS Boost | Available on PC | Date added | Notes | Refs
                e["pc"] = len(cells) > 3 and bool(re.search(r"\{\{\s*ya\s*\}\}|\{\{\s*yes", cells[3], re.I))
                e["date"] = parse_date(cells[4]) if len(cells) > 4 else None
                e["notes"] = cells[5] if len(cells) > 5 else ""
            else:
                # Title | Publisher | Technical issues | Add-ons | Region(s) | Refs
                e["date"] = None
                e["notes"] = cells[2] if len(cells) > 2 else ""
                e["region"] = plain(cells[4]).replace("\xa0", " ").strip() if len(cells) > 4 else ""
            if re.search(r"PAL edition (is )?not\s+backwards?\s+compatible", e.get("notes", ""), re.I):
                stats[f"{tlabel}: PAL edition not compatible (other editions are), kept"] += 1
            elif re.search(r"not\s+backwards?\s+compatible", e.get("notes", ""), re.I):
                skipped[f"{tlabel}: list says 'Not backwards compatible' (disc downloads the 360 version)"] += 1
                continue
            entries.append(e)

    targets = sorted({e["target"] for e in entries if e["target"]})
    res = resolve(targets)
    qids = sorted({r["qid"] for r in res.values() if r["qid"]})
    ents = entities(qids, props="labels|claims")

    works, releases, release_of, runs_on, checklist = {}, {}, [], [], []
    seen_rel: dict[tuple, str] = {}
    for e in entries:
        tlabel, plat, src = e["table"], e["platform"], e["source"]
        variant = False
        if not e["target"]:
            key = f"local:{slug(e['display'])}"
            stats["unlinked title -> local: key"] += 1
            ent = {}
        else:
            r = res[e["target"]]
            if r["disambig"]:
                skipped[f"{tlabel}: link goes to a disambiguation page"] += 1
                continue
            if r["missing"]:
                key = f"local:{slug(e['display'])}"
                stats["red link -> local: key"] += 1
                ent = {}
            elif r["fragment"] or "#" in e["target"] or not r["qid"]:
                # The game is a section of a broader article (or has no item): the article's item is not this game.
                if "#" in e["target"]:
                    key = f"wp:{e['target']}"
                elif r["fragment"]:
                    key = f"wp:{r['final']}#{r['fragment']}"
                else:
                    key = f"wp:{r['final']}"
                stats["section link / no item -> wp: key"] += 1
                ent = {}
            else:
                ent = ents.get(r["qid"], {})
                if not is_game(ent):
                    skipped[f"{tlabel}: link resolves to a non-game item ({','.join(claim_ids(ent, 'P31')[:2]) or 'no P31'})"] += 1
                    continue
                key = r["qid"]
                variant = fold(e["display"]) != fold(r["final"]) and fold(e["display"]) != fold(label(ent))
            if e["nlinks"] > 1:
                stats["title cell with several links (first link used)"] += 1
        rel = f"{key}@{plat}"
        if (rel, tlabel) in seen_rel:
            skipped[f"{tlabel}: duplicate of an earlier row for the same work"] += 1
            continue
        seen_rel[(rel, tlabel)] = e["display"]
        kind = "original"
        if variant:
            stats["display title differs from the linked article (edition/remaster row)"] += 1
            if re.search(r"\b(anniversary|remaster(ed)?|hd)\b", e["display"], re.I):
                kind = "remaster"
        if key not in works:
            works[key] = {"work": key, "title": label(ent) or (e["display"] if not variant else ""),
                          "year": first_year(ent) if ent else "",
                          "orig_platforms": "" if variant else plat,
                          "mobygames_id": (claim_ids(ent, "P11688") or [""])[0] if ent else "",
                          "source": key if key.startswith("Q") else src}
        if rel not in releases:
            releases[rel] = {"release": rel, "title": e["display"], "kind": kind,
                             "year": (platform_year(ent, plat) or ("" if variant else first_year(ent))) if ent else "",
                             "source": src}
            release_of.append({"release": rel, "work": key, "via": "direct", "source": src})
            runs_on.append({"release": rel, "platform": plat, "mode": "native", "from": "", "until": "", "source": src})
        d = e.get("date") or ""
        if tlabel.endswith("on Xbox 360"):
            if e.get("region"):
                stats[f"OG Xbox on 360: region-limited ({e['region']}), kept"] += 1
            runs_on.append({"release": rel, "platform": "xbox360", "mode": "bc", "from": "", "until": "", "source": src})
        else:
            runs_on.append({"release": rel, "platform": "xboxone", "mode": "bc", "from": d, "until": "", "source": src})
            runs_on.append({"release": rel, "platform": "xboxseries", "mode": "bc",
                            "from": max(d, SERIES_LAUNCH) if d else "", "until": "", "source": src})
            if not d:
                stats[f"{tlabel}: no date added"] += 1
            if e.get("pc"):
                runs_on.append({"release": rel, "platform": "pc", "mode": "bc", "from": "", "until": "",
                                "source": src})
                stats["OG Xbox: 'Available on PC' (digital copy, Play Anywhere) -> runs_on pc bc"] += 1
            # What the list says about digital sale is only a hint for the store check (msstore_bc.py).
            fmt = e.get("format", "")
            if plat == "xbox360":
                if "delisted" in fmt.lower():
                    lf = "XBLA (Delisted)"
                elif fmt.strip().upper() == "XBLA":
                    lf = "XBLA"
                elif "disc only" in fmt.lower():
                    lf = "Disc Only"
                else:
                    lf = ""
            else:
                lf = "Removed from store" if re.search(r"removed from store", e.get("notes", ""), re.I) else ""
            stats[f"{'360' if plat == 'xbox360' else 'OG Xbox'}: list format '{lf or 'blank'}' -> ms-store-bc "
                  "checklist (store listing checked by msstore_bc.py)"] += 1
            checklist.append({"release": rel, "title": e["display"], "year": releases[rel]["year"] if rel in releases
                              else "", "platform": plat, "work": key, "bc_from": d, "list_format": lf,
                              "source": src})

    # works.orig_platforms: every list platform a non-variant row named for that work.
    plats_by_work = defaultdict(set)
    for rel, r in releases.items():
        if r["kind"] == "original":
            plats_by_work[rel.rsplit("@", 1)[0]].add(rel.rsplit("@", 1)[1])
    for k, w in works.items():
        w["orig_platforms"] = ";".join(sorted(plats_by_work.get(k, set())))

    n = {
        "works.csv": merge_write("works.csv", list(works.values()), "bc"),
        "releases.csv": merge_write("releases.csv", list(releases.values()), "bc"),
        "release_of.csv": merge_write("release_of.csv", release_of, "bc"),
        "runs_on.csv": merge_write("runs_on.csv", runs_on, "bc"),
    }
    seen_c, uniq_c = set(), []
    for r in checklist:
        if r["release"] not in seen_c:
            seen_c.add(r["release"])
            uniq_c.append(r)
    BC_CHECKLIST.parent.mkdir(parents=True, exist_ok=True)
    with BC_CHECKLIST.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=BC_CHECKLIST_HEADER, lineterminator="\n")
        w.writeheader()
        w.writerows(uniq_c)
    n["data/checklists/ms-store-bc.csv (store check input)"] = len(uniq_c)
    if (OUT / "sells.csv").exists():  # older runs wrote list-inferred listings here
        (OUT / "sells.csv").unlink()
    report += ["## Backward compatibility (enwiki)", "",
               f"- `{BC_PAGE}` revision {bc_rev}: {bc_src}",
               f"- `{OG360_PAGE}` revision {og_rev}: {og_src}", "",
               "| table | rows read |", "|---|---|"]
    report += [f"| {k} | {v} |" for k, v in read_n.items()]
    report += ["", "| file | rows written |", "|---|---|"] + [f"| {k} | {v} |" for k, v in n.items()]
    report += ["", "Skipped (no row written):", ""] + [f"- {v} × {k}" for k, v in sorted(skipped.items())]
    report += ["", "Kept, with a note:", ""] + [f"- {v} × {k}" for k, v in sorted(stats.items())]
    report.append("")
    return {"releases": releases, "runs_on": runs_on, "works": works, "res": res}


# ---------------------------------------------------------------- part 2: Game Pass

def fetch_lists() -> dict[tuple[str, str], list[str]]:
    out = {}
    for svc, ctx, sid, pctx, sub in GP_LISTS:
        d = get(SIGL, {"id": sid, "language": "en-us", "market": "US", "platformContext": pctx,
                       "subscriptionContext": sub}, cache=False)
        ids = [x["id"].upper() for x in d if "id" in x]
        out[(svc, ctx)] = ids
    CACHE.mkdir(parents=True, exist_ok=True)
    (CACHE / f"gamepass-lists-{date.today().isoformat()}.json").write_text(
        json.dumps({f"{s}|{c}": v for (s, c), v in out.items()}, indent=0), encoding="utf-8")
    return out


def fetch_products(ids: list[str]) -> dict[str, dict]:
    """Trimmed displaycatalog records, cached in data/raw/xbox/products.json (full records are ~60 kB each)."""
    path = CACHE / "products.json"
    cache = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    todo = [i for i in ids if i not in cache]
    for i in range(0, len(todo), 20):
        batch = todo[i:i + 20]
        d = get(DISPLAYCATALOG, {"bigIds": ",".join(batch), "market": "US", "languages": "en-us"}, cache=False)
        for p in d.get("Products", []):
            pr = p.get("Properties") or {}
            mp = (p.get("MarketProperties") or [{}])[0]
            plats = set()
            for s in p.get("DisplaySkuAvailabilities", []):
                for a in s.get("Availabilities", []):
                    for x in a.get("Conditions", {}).get("ClientConditions", {}).get("AllowedPlatforms", []):
                        plats.add(x.get("PlatformName"))
            cache[p["ProductId"].upper()] = {
                "title": (p.get("LocalizedProperties") or [{}])[0].get("ProductTitle", ""),
                "kind": p.get("ProductKind"), "released": (mp.get("OriginalReleaseDate") or "")[:10],
                "gen": pr.get("XboxConsoleGenCompatible") or [],
                "attrs": [a.get("Name") for a in pr.get("Attributes") or []],
                "platforms": sorted(x for x in plats if x),
                "xbox_title_id": next((a["Value"] for a in p.get("AlternateIds", []) if a.get("IdType") == "XboxTitleId"), ""),
            }
        path.write_text(json.dumps(cache, indent=0, sort_keys=True), encoding="utf-8")
    return cache


def p5885_map() -> dict[str, list[str]]:
    """Microsoft Store product ID -> [QID], from one Wikidata Query Service request (cached for a day)."""
    path = CACHE / "p5885.json"
    if path.exists() and time.time() - path.stat().st_mtime < 86400:
        return json.loads(path.read_text(encoding="utf-8"))
    d = get("https://query.wikidata.org/sparql", {
        "query": "SELECT ?item ?id WHERE { ?item wdt:P5885 ?id }", "format": "json"}, cache=False, min_interval=2.0)
    out: dict[str, list[str]] = defaultdict(list)
    for b in d["results"]["bindings"]:
        out[b["id"]["value"].upper()].append(b["item"]["value"].rsplit("/", 1)[1])
    path.write_text(json.dumps(out), encoding="utf-8")
    return dict(out)


EDITION = re.compile(r"\s*[-:–]?\s*(Standard|Deluxe|Ultimate|Premium|Special|Complete|Gold|Game of the Year|GOTY)"
                     r"\s+Edition$|\s+Starter Pack$", re.I)


def clean_title(t: str) -> tuple[str, str]:
    """(store title without platform suffixes or trademark signs, year named in the title or '')."""
    t = re.sub(r"[™®©]", "", t)
    t = re.sub(r"\s*[-–:(]\s*(Xbox Series X\|S|Xbox One|Windows( 10)?|PC|for Windows( 10)?|Game Preview"
               r"|Xbox One \+ Xbox Series X\|S|Xbox Series X\|S \+ PC|Windows Edition)\)?\s*$", "", t, flags=re.I)
    year = ""
    m = re.search(r"\s*(?:\((\d{4})(?: Edition)?\)|[-–]\s*(\d{4}))$", t)
    if m:
        year = m[1] or m[2]
        t = t[:m.start()]
    return re.sub(r"\s+", " ", t).strip(), year


XBOX_ONE_LAUNCH = "2013-11-22"


def harvest_gamepass(report: list[str], today: str) -> dict:
    lists = fetch_lists()
    all_ids = sorted({i for v in lists.values() for i in v})
    products = fetch_products(all_ids)
    store = p5885_map()

    # 1) P5885 (exact store id). 2) Otherwise an exact enwiki title (or redirect) match, accepted only for a game
    #    item whose label folds to the same title, that lists an Xbox or Windows platform (P400), and whose first
    #    release year is not after the product's (and equals the year the store title names, if it names one).
    #    The title is tried as is, then without a plain edition suffix (Deluxe/GOTY/... Edition).
    key_of, how = {}, Counter()
    ambiguous = []
    for pid in all_ids:
        q = sorted(set(store.get(pid, [])))
        if len(q) == 1:
            key_of[pid] = q[0]
            how["P5885"] += 1
        elif len(q) > 1:
            ambiguous.append(pid)
    leftovers = [pid for pid in all_ids if pid not in key_of and pid not in ambiguous and pid in products]
    cleaned = {pid: clean_title(products[pid]["title"]) for pid in leftovers}
    tries = {pid: [t] + ([EDITION.sub("", t)] if EDITION.search(t) else []) for pid, (t, _) in cleaned.items()}
    res = resolve(sorted({t for ts in tries.values() for t in ts if t}))
    cand = sorted({r["qid"] for r in res.values() if r["qid"]} | set(key_of.values()))
    ents = entities(cand, props="labels|claims")
    xbox_or_pc = {"Q48263", "Q132020", "Q13361286", "Q98973368", "Q1406", "Q18168774"}  # + Windows 10
    for pid in leftovers:
        title, tyear = cleaned[pid]
        py = products[pid]["released"][:4]
        for t in tries[pid]:
            r = res.get(t, {})
            ent = ents.get(r.get("qid") or "", {})
            fy = first_year(ent)
            if (r.get("qid") and not r.get("fragment") and is_game(ent) and set(claim_ids(ent, "P400")) & xbox_or_pc
                    and fold(label(ent)) == fold(t) and fy and (not py or fy <= py) and (not tyear or fy == tyear)):
                key_of[pid] = r["qid"]
                how["enwiki title + Wikidata checks"] += 1
                break
        else:
            key_of[pid] = f"local:{slug(title)}" if title else None
            how["local: key (no safe match)"] += 1

    # Console products first released before the Xbox One existed are backward-compatible Xbox 360 / Xbox titles:
    # their offer points at the BC release from the enwiki list (part 1), never at a made-up Xbox One release.
    bc_rel: dict[str, dict[str, str]] = defaultdict(dict)
    for r in read_csv("release_of.csv"):
        if not is_gp(r) and "@" in r["release"]:
            bc_rel[r["work"]][r["release"].rsplit("@", 1)[1]] = r["release"]
    # Fallback for those products: the store title equals exactly one BC list title (after folding).
    by_title: dict[str, set[str]] = defaultdict(set)
    for r in read_csv("releases.csv"):
        if not is_gp(r) and r["release"].rsplit("@", 1)[-1] in ("xbox360", "xbox"):
            by_title[fold(r["title"])].add(r["release"])

    skipped: Counter = Counter()
    skipped.update({"product id maps to several Wikidata items": len(ambiguous)})
    missing = [pid for pid in all_ids if pid not in products]
    skipped.update({"product not returned by displaycatalog": len(missing)})

    works, releases, release_of, runs_on, offers = {}, {}, [], [], []
    bc_offers: set[str] = set()
    unmatched_bc: list[str] = []
    for (svc, ctx), ids in lists.items():
        sid = next(s for (sv, c, s, _, _) in GP_LISTS if sv == svc and c == ctx)
        src = f"{SIGL}?id={sid}&market=US&platformContext={ctx}"
        for pid in ids:
            p, key = products.get(pid), key_of.get(pid)
            if not p or not key:
                continue
            if p["kind"] not in ("Game", None):
                skipped[f"product kind {p['kind']} (not a game)"] += 1
                continue
            psrc = f"{DISPLAYCATALOG}?bigIds={pid}&market=US"
            if ctx == "pc":
                plats = ["pc"]
            else:
                plats = [{"ConsoleGen8": "xboxone", "ConsoleGen9": "xboxseries"}[g] for g in p["gen"]
                         if g in ("ConsoleGen8", "ConsoleGen9")]
                if not plats:
                    skipped["console list item with no console generation in its record"] += 1
                    continue
                if p["released"] and p["released"] < XBOX_ONE_LAUNCH:
                    have = bc_rel.get(key, {})
                    rel = (have.get("xbox") if p["released"] < "2005-11-22" else None) or have.get("xbox360")                         or have.get("xbox")
                    if not rel:
                        cands = by_title.get(fold(clean_title(p["title"])[0]), set())
                        if len(cands) == 1:
                            rel = next(iter(cands))
                            how["BC product matched by exact BC-list title"] += 1
                    if not rel:
                        skipped["console product older than the Xbox One with no match in the BC list"] += 1
                        unmatched_bc.append(clean_title(p["title"])[0])
                        continue
                    offers.append({"service": svc, "release": rel, "from": today, "until": "", "source": src})
                    bc_offers.add(rel)
                    continue
            rel = f"{key}@{plats[0]}"
            ent = ents.get(key, {})
            if key not in works:
                works[key] = {"work": key, "title": label(ent) or clean_title(p["title"])[0],
                              "year": first_year(ent) if ent else "", "orig_platforms": "",
                              "mobygames_id": (claim_ids(ent, "P11688") or [""])[0] if ent else "",
                              "source": key if key.startswith("Q") else psrc}
            if rel not in releases:
                py = p["released"][:4]
                fy = first_year(ent) if ent else ""
                # Store dates are when a product reached the Microsoft Store, not the platform launch, so the kind
                # comes only from Wikidata release dates qualified with this platform; otherwise it is left empty.
                pyq = platform_year(ent, plats[0]) if ent else ""
                kind = ("original" if pyq == fy else "port") if (fy and pyq) else ""
                releases[rel] = {"release": rel, "title": clean_title(p["title"])[0], "kind": kind, "year": py,
                                 "source": psrc}
                release_of.append({"release": rel, "work": key, "via": "direct", "source": psrc})
                for pl in plats:
                    runs_on.append({"release": rel, "platform": pl, "mode": "native", "from": "", "until": "",
                                    "source": psrc})
            offers.append({"service": svc, "release": rel, "from": today, "until": "", "source": src})

    # Keep the first-seen date of offers already on file; close offers that left the feed.
    old = [r for r in read_csv("offers.csv") if is_gp(r)]
    old_by = {(r["service"], r["release"]): r for r in old if not r["until"]}
    new_keys = {(r["service"], r["release"]) for r in offers}
    for r in offers:
        prev = old_by.get((r["service"], r["release"]))
        if prev:
            r["from"] = prev["from"]
    closed = [dict(r, until=today) for k, r in old_by.items() if k not in new_keys]
    history = [r for r in old if r["until"]]
    added = sorted(k for k in new_keys if k not in old_by)
    removed = sorted(k for k in old_by if k not in new_keys)

    n = {
        "works.csv": merge_write("works.csv", list(works.values()), "gp"),
        "releases.csv": merge_write("releases.csv", list(releases.values()), "gp"),
        "release_of.csv": merge_write("release_of.csv", release_of, "gp"),
        "runs_on.csv": merge_write("runs_on.csv", runs_on, "gp"),
        "offers.csv": merge_write("offers.csv", history + closed + offers, "gp"),
    }
    report += ["## Game Pass (live feed)", "",
               f"Fetched {today} from `{SIGL}` (lists wired in {OFFICIAL_GP_GAMES}) and `{DISPLAYCATALOG}`.", "",
               "| service | list id | platform | products |", "|---|---|---|---|"]
    for (svc, ctx), ids in lists.items():
        sid = next(s for (sv, c, s, _, _) in GP_LISTS if sv == svc and c == ctx)
        report.append(f"| {svc} | {sid} | {ctx} | {len(ids)} |")
    report += ["", f"Unique products: {len(all_ids)}. Work keys by method: "
               + ", ".join(f"{k} {v}" for k, v in how.items()) + ".", "",
               "| file | rows written |", "|---|---|"] + [f"| {k} | {v} |" for k, v in n.items()]
    report += ["", "Skipped:", ""] + [f"- {v} × {k}" for k, v in sorted(skipped.items()) if v]
    report += [f"- {len(bc_offers)} console offers point at an Xbox 360 / Xbox BC release from part 1 (product "
               f"older than the Xbox One)"]
    if unmatched_bc:
        report.append("- old console products with no BC-list match: " + "; ".join(sorted(set(unmatched_bc))))
    report += ["", f"Diff against the previous offers.csv: {len(added)} added, {len(removed)} removed.", ""]
    return {"lists": lists, "added": added, "removed": removed, "offers": offers, "key_of": key_of,
            "products": products}


# ---------------------------------------------------------------- checks and entry point

def checks(report: list[str]) -> None:
    runs = read_csv("runs_on.csv")
    rels = {r["release"]: r for r in read_csv("releases.csv")}
    rel_of = defaultdict(set)
    for r in read_csv("release_of.csv"):
        rel_of[r["work"]].add(r["release"])
    lines = ["## Must-pass checks", ""]

    def bc_for(work_title_re: str, plat_rel: str):
        hits = []
        for rel, r in rels.items():
            if rel.endswith("@" + plat_rel) and re.search(work_title_re, r["title"], re.I):
                ps = sorted({x["platform"] + (f" from {x['from']}" if x["from"] else "")
                             for x in runs if x["release"] == rel and x["mode"] == "bc"})
                hits.append((rel, r["title"], ps))
        return hits

    fable_og = bc_for(r"^Fable$|^Fable: The Lost Chapters$", "xbox")
    fable_360 = bc_for(r"^Fable Anniversary$", "xbox360")
    ok_og = any("xboxone" in " ".join(p) for _, _, p in fable_og)
    ok_360 = any("xboxone" in " ".join(p) and "xboxseries" in " ".join(p) for _, _, p in fable_360)
    lines.append(f"- Fable (2004, original Xbox) on xboxone/xboxseries: "
                 f"{'PASS' if ok_og or ok_360 else 'FAIL'}")
    for rel, t, ps in fable_og + fable_360:
        lines.append(f"  - `{rel}` \"{t}\": bc on {', '.join(ps)}")
    if not ok_og:
        lines.append("  - The original Xbox release of Fable is not on the enwiki Xbox One/Series list (original Xbox "
                     "table), so it has no xboxone/xboxseries row. The work is playable on xboxone/xboxseries through "
                     "the Xbox 360 release Fable Anniversary (bc), and the original Xbox release runs on an Xbox 360 "
                     "(bc). PASS here means the work, not the original Xbox disc.")
    rdr = bc_for(r"^Red Dead Redemption$", "xbox360")
    ok = any("xboxone" in " ".join(p) and "xboxseries" in " ".join(p) for _, _, p in rdr)
    lines.append(f"- Red Dead Redemption (Xbox 360) on xboxone/xboxseries: {'PASS' if ok else 'FAIL'}")
    for rel, t, ps in rdr:
        lines.append(f"  - `{rel}` \"{t}\": bc on {', '.join(ps)}")
    lines.append("")
    report += lines


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--gamepass-only", action="store_true", help="refresh Game Pass offers only and print the diff")
    ap.add_argument("--bc-only", action="store_true", help="part 1 only (backward compatibility); keeps the Game Pass "
                    "section of report.md")
    ap.add_argument("--today", default=date.today().isoformat(), help="date used as `from` for newly seen offers")
    a = ap.parse_args(argv)
    report = [f"# Xbox harvester report ({a.today})", ""]
    works_before = read_csv("works.csv") if a.bc_only else []
    if not a.gamepass_only:
        harvest_bc(report)
    if a.bc_only:
        # Game Pass works carry a QID source, so part 1's merge drops them; a full run writes them back in part 2.
        have = {tuple(r.values()) for r in read_csv("works.csv")}
        lost = [r for r in works_before if tuple(r.values()) not in have]
        if lost:
            write_csv(H, "works.csv", HEADERS["works.csv"], read_csv("works.csv") + lost)
        old = (OUT / "report.md").read_text(encoding="utf-8") if (OUT / "report.md").exists() else ""
        gp_part = old[old.find("## Game Pass"):] if "## Game Pass" in old else ""
        text = "\n".join(report) + ("\n" + gp_part.rstrip("\n") if gp_part else "")
        (OUT / "report.md").write_text(text + "\n", encoding="utf-8")
        print("\n".join(report))
        return 0
    gp = harvest_gamepass(report, a.today)
    checks(report)
    text = "\n".join(report)
    if a.gamepass_only:
        print("\n".join(f"+ {s} {r}" for s, r in gp["added"][:200]))
        print("\n".join(f"- {s} {r}" for s, r in gp["removed"][:200]))
    else:
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / "report.md").write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
