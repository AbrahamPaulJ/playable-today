"""VGHF/SPN reissue survey -> eval ground truth mapped to Wikidata.

Reads `data/vghf/Survey of Game Reissue Market data.xlsx` (CC BY 4.0, labels as of 2023-04-15) and writes
`data/sources/vghf/labels.csv`, `works.csv` and `report.md`.

- `work`: the QID whose Wikidata P11688 (MobyGames numeric game ID) equals the sheet's MobyGames ID, found with
  CirrusSearch `haswbstatement:P11688=a|P11688=b|...` (OR-batched, 50 IDs a query) and then checked against the
  item's own claims. IDs not found that way are tried as P1933 (the former slug scheme) using the slug in the
  sheet's MobyGames URL. An ID claimed by more than one item is left unmapped (counted as ambiguous).
- `route_type` / `route_platform` (Y rows only): rule-based from the "Source of availability" cell and the notes.
  `unknown` when the text does not say. Never guessed.

Run: python -m playable.harvest.vghf
"""
from __future__ import annotations

import collections
import datetime as dt
import re
import time

import openpyxl
import requests

from .common import ROOT, SOURCES, entities, get, write_csv

XLSX = ROOT / "data" / "vghf" / "Survey of Game Reissue Market data.xlsx"
OUT = SOURCES / "vghf"
WD_API = "https://www.wikidata.org/w/api.php"
ASOF = "2023-04-15"

# sheet name -> orig_platforms id (data/curated/platforms.yaml); Historical has no platform column.
SHEETS = {
    "Historical games": "",
    "Commodore 64": "c64",
    "Game Boy": "gb",
    "Game Boy Color": "gbc",
    "Game Boy Advance": "gba",
    "PlayStation 2": "ps2",
}
# (rows, Y) from the deep vet, docs/ideas/deep-playable-today.md section 2.
EXPECTED = {
    "Historical games": (1500, 199),
    "Commodore 64": (400, 18),
    "Game Boy": (509, 29),
    "Game Boy Color": (442, 12),
    "Game Boy Advance": (922, 69),
    "PlayStation 2": (400, 48),
}
# Wikidata platform items (labels checked on wikidata.org 2026-12-06), used only to pick the NSO tier.
NSO_BASE_PLATFORMS = {"Q172742", "Q183259", "Q186437", "Q203992"}  # NES, SNES, Game Boy, Game Boy Color
NSO_EXPANSION_PLATFORMS = {"Q184839", "Q188642"}  # Nintendo 64, Game Boy Advance

LABEL_HEADER = ["sheet", "row", "title", "mobygames_id", "year", "available", "source_url", "notes",
                "work", "route_type", "route_platform", "forthcoming", "work_via", "work_flag"]
WORKS_HEADER = ["work", "title", "year", "orig_platforms", "mobygames_id", "source"]


# ---------------------------------------------------------------------------------------------- read the sheets
def _year(v) -> str:
    if isinstance(v, (dt.date, dt.datetime)):
        return str(v.year)
    if isinstance(v, (int, float)):
        return str(int(v))
    return str(v).strip() if v else ""


def read_rows() -> list[dict]:
    wb = openpyxl.load_workbook(XLSX, read_only=True, data_only=True)
    rows = []
    for name in SHEETS:
        ws = wb[name]
        for i, r in enumerate(ws.iter_rows(min_row=2, max_col=7, values_only=True), start=2):
            if all(v is None or str(v).strip() == "" for v in r):
                break  # Commodore 64 reports ~1M rows; the data stops at the first empty row
            title, mid, url, year, avail, src, notes = (list(r) + [None] * 7)[:7]
            raw = str(int(mid)) if isinstance(mid, (int, float)) else (str(mid).strip() if mid else "")
            mid_s = raw if raw.isdigit() else ""  # non-numeric cells such as "N/A" count as no ID
            rows.append({
                "sheet": name, "row": i, "title": str(title).strip() if title is not None else "",
                "mobygames_id": mid_s, "mobygames_raw": raw, "mobygames_url": (url or "").strip(), "year": _year(year),
                "available": (str(avail).strip() if avail is not None else ""),
                "source_url": (str(src).strip() if src is not None else ""),
                "notes": (str(notes).strip() if notes is not None else ""),
            })
    return rows


# ---------------------------------------------------------------------------------------------- Wikidata mapping
def _search(prop: str, values: list[str], batch: int) -> set[str]:
    """Items carrying any of prop=value (CirrusSearch haswbstatement, OR-batched with '|')."""
    found: set[str] = set()
    for i in range(0, len(values), batch):
        chunk = values[i:i + batch]
        q = "haswbstatement:" + "|".join(f"{prop}={v}" for v in chunk)
        params = {"action": "query", "list": "search", "srsearch": q, "srlimit": "max",
                  "srprop": "", "srnamespace": "0", "format": "json"}
        for attempt in range(6):  # the host is shared with other harvesters; back off hard on 429
            try:
                d = get(WD_API, params, min_interval=3.0)
                break
            except requests.HTTPError as e:
                if e.response is None or e.response.status_code != 429 or attempt == 5:
                    raise
                time.sleep(120)
        hits = d["query"]["search"]
        if d["query"]["searchinfo"]["totalhits"] > len(hits):
            raise RuntimeError(f"search truncated for batch at {i}")
        found.update(h["title"] for h in hits)
    return found


def _claim_values(ent: dict, prop: str) -> list[str]:
    out = []
    for c in ent.get("claims", {}).get(prop, []):
        v = c.get("mainsnak", {}).get("datavalue", {}).get("value")
        if isinstance(v, str):
            out.append(v)
        elif isinstance(v, dict) and "id" in v:
            out.append(v["id"])
    return out


def map_ids(prop: str, values: list[str], batch: int, ents: dict) -> dict[str, set[str]]:
    """value -> set of QIDs whose own `prop` claims include it (search hits are verified, never trusted)."""
    wanted = set(values)
    cands = sorted(_search(prop, sorted(wanted), batch) - set(ents))
    ents.update(entities(cands, "labels|claims"))
    out: dict[str, set[str]] = collections.defaultdict(set)
    for qid, ent in ents.items():
        if "missing" in ent:
            continue
        for v in _claim_values(ent, prop):
            if v in wanted:
                out[v].add(ent.get("id", qid))
    return out


def _slug(url: str) -> str:
    m = re.match(r"https?://(?:www\.)?mobygames\.com/game/([^/?#]+)/?$", url)
    return m.group(1) if m and not m.group(1).isdigit() else ""


# ---------------------------------------------------------------------------------------------- route rules
URL_RE = re.compile(r"https?://[^\s)\"']+")
STORE_HOSTS = [  # (host suffix, route_platform); stores/services ids from data/curated/services.yaml where they exist
    ("store.steampowered.com", "steam"), ("gog.com", "gog"), ("store.playstation.com", "ps-store"),
    ("playstation.com", "ps-store"), ("marketplace.xbox.com", "xbox360-marketplace"), ("xbox.com", "ms-store"),
    ("store.epicgames.com", "epic"), ("apps.apple.com", "ios-app-store"), ("play.google.com", "google-play"),
    ("shop.battle.net", "battlenet"), ("store.ubi.com", "ubisoft-store"), ("zoom-platform.com", "zoom-platform"),
    ("evercade.co.uk", "evercade"), ("amazon.com", "retail"),
    ("antstream.com", "antstream"),
    # publisher / download-shop websites selling the PC version
    ("gamehouse.com", "web-store"), ("gamefools.com", "web-store"), ("wildtangent.com", "web-store"),
    ("herinteractive.com", "web-store"), ("strandgames.com", "web-store"), ("novalogic.com", "web-store"),
]
FREE_HINTS = ("freeware", "made free", "freely available", "open source", "still available for download",
              "packed/hidden in with mac os")
COMPILATION_HINTS = ("collection", "compilation", "reissued in", "reissue in", "part of", "included in",
                     "bundle", "bundled in", "-pack", "_pack", " pack", "atari 50")
REMASTER_HINTS = ("remaster", "hd edition", "redux", "remake of", "_hd/", "_hd_", "-hd-")


def _host(url: str) -> str:
    return re.sub(r"^https?://", "", url).split("/")[0].lower()


def _platform_for_url(url: str) -> str:
    h = _host(url)
    if h.endswith("nintendo.com"):
        return "nso" if "nintendo-switch-online" in url.lower() else "eshop-switch"
    for suffix, pid in STORE_HOSTS:
        if h == suffix or h.endswith("." + suffix) or h.endswith(suffix):
            return pid
    return "unknown"


def _nso_tier(row: dict, text: str, p400: set[str]) -> str:
    if "nintendo entertainment system" in text or "super-nintendo" in text or "nes game" in text \
            or "snes" in text:
        return "nso"
    if row["sheet"] in ("Game Boy", "Game Boy Color"):
        return "nso"  # Game Boy / Game Boy Color classics are in the base tier
    if row["sheet"] == "Game Boy Advance":
        return "nso-expansion"  # GBA classics need the Expansion Pack
    if p400 and p400 <= NSO_EXPANSION_PLATFORMS | NSO_BASE_PLATFORMS:
        if p400 & NSO_EXPANSION_PLATFORMS and not p400 & NSO_BASE_PLATFORMS:
            return "nso-expansion"
        if p400 & NSO_BASE_PLATFORMS and not p400 & NSO_EXPANSION_PLATFORMS:
            return "nso"
    return "nso-unknown-tier"


def route(row: dict, p400: set[str]) -> tuple[str, str, str]:
    """(route_type, route_platform, forthcoming) for a Y row."""
    src, notes = row["source_url"], row["notes"]
    text = f"{src} {notes}".lower()
    forthcoming = "yes" if "forthcoming" in text else ("maybe" if "will be available" in text else "")
    urls = URL_RE.findall(src) or URL_RE.findall(notes)
    url = urls[0] if urls else ""

    # Platform from the first route the cell names.
    first = src.split(",")[0].lower() if src and not src.lower().startswith("http") else ""
    if "switch online" in text and (not url or "nintendo-switch-online" in url.lower() or "switch online" in first):
        return "subscription", _nso_tier(row, text, p400), forthcoming
    if first.startswith("arcade archives") and "nsw" in src.lower():
        return "store", "eshop-switch", forthcoming
    if first.startswith("antstream") or (not url and "antstream" in text):
        return "subscription", "antstream", forthcoming
    if "playstation plus premium" in first:
        return "subscription", "psplus-premium", forthcoming
    if first.startswith("evercade"):
        return "compilation", "evercade", forthcoming
    if first.startswith("ios"):
        return "store", "ios-app-store", forthcoming
    if first.startswith("atari 50"):
        return "compilation", "unknown", forthcoming

    if any(h in text for h in FREE_HINTS):
        return "free", "unknown", forthcoming
    if not url:
        if "remaster" in text and "steam" in text:
            return "remaster", "steam", forthcoming
        return "unknown", "unknown", forthcoming

    platform = _platform_for_url(url)
    if platform == "antstream":
        return "subscription", "antstream", forthcoming
    if platform == "nso":
        return "subscription", _nso_tier(row, text, p400), forthcoming
    if platform == "ms-store" and re.search(r"backwards? compatab|backwards? compatib", text):
        return "bc", "xboxseries", forthcoming
    if platform == "evercade":
        return "compilation", "evercade", forthcoming
    if "not properly tagged \"compilation\"" in text or "not properly tagged 'compilation'" in text:
        return "store", platform, forthcoming  # the row's own work is the pack; its games are sold singly
    # Side remarks about other routes ("Also included in Ubisoft+", "Humble Bundle" the store) are not compilations.
    ctext = re.sub(r"also (included|bundled|available)[^.]*", "", text).replace("humble bundle", "")
    gog_pack = platform == "gog" and re.search(r"_\d+_\d+", url)  # e.g. space_quest_4_5_6, super_huey_1_2_airdrop
    if any(h in ctext for h in COMPILATION_HINTS) or gog_pack:
        return "compilation", platform, forthcoming
    if any(h in text for h in REMASTER_HINTS) or re.search(r"[_/]hd[_/]", url.lower()):
        return "remaster", platform, forthcoming
    if platform == "unknown":
        return "unknown", "unknown", forthcoming
    return "store", platform, forthcoming


# ---------------------------------------------------------------------------------------------- main
def main() -> None:
    rows = read_rows()
    ents: dict[str, dict] = {}

    ids = sorted({r["mobygames_id"] for r in rows if r["mobygames_id"]}, key=int)
    by_id = map_ids("P11688", ids, 50, ents)
    unmapped = [r for r in rows if r["mobygames_id"] and r["mobygames_id"] not in by_id]
    slugs = sorted({_slug(r["mobygames_url"]) for r in unmapped} - {""})
    by_slug = map_ids("P1933", slugs, 25, ents)

    for r in rows:
        qs = by_id.get(r["mobygames_id"]) if r["mobygames_id"] else None
        via = "P11688"
        if not qs:
            qs, via = by_slug.get(_slug(r["mobygames_url"])), "P1933"
        if qs and len(qs) == 1:
            r["work"], r["work_via"] = next(iter(qs)), via
        else:
            r["work"], r["work_via"] = "", ("ambiguous:" + ";".join(sorted(qs)) if qs else "")
        p400 = set(_claim_values(ents.get(r["work"], {}), "P400")) if r["work"] else set()
        r["work_flag"] = _flag(r, ents.get(r["work"], {})) if r["work"] else ""
        if r["available"] == "Y":
            r["route_type"], r["route_platform"], r["forthcoming"] = route(r, p400)
        else:
            r["route_type"] = r["route_platform"] = r["forthcoming"] = ""

    write_csv("vghf", "labels.csv", LABEL_HEADER, [{k: r[k] for k in LABEL_HEADER} for r in rows])

    works: dict[str, dict] = {}
    for r in rows:
        if not r["work"] or "date" in r["work_flag"]:
            continue  # date-flagged mappings stay in labels.csv but do not seed works.csv (could be a wrong P11688)
        w = works.setdefault(r["work"], {"work": r["work"], "title": r["title"], "year": r["year"],
                                         "plats": set(), "ids": set(),
                                         "source": f"vghf:{r['sheet']}!{r['row']}"})
        if r["year"] and (not w["year"] or r["year"] < w["year"]):
            w["year"] = r["year"]
        if SHEETS[r["sheet"]]:
            w["plats"].add(SHEETS[r["sheet"]])
        w["ids"].add(r["mobygames_id"])
    write_csv("vghf", "works.csv", WORKS_HEADER, [
        {"work": w["work"], "title": w["title"], "year": w["year"], "orig_platforms": ";".join(sorted(w["plats"])),
         "mobygames_id": ";".join(sorted(w["ids"] - {""}, key=int)), "source": w["source"]}
        for w in sorted(works.values(), key=lambda w: int(w["work"][1:]))])

    checks = report(rows, ents, works)
    print("\n".join(checks))


def _first_year(ent: dict) -> int | None:
    ys = []
    for c in ent.get("claims", {}).get("P577", []):
        v = c.get("mainsnak", {}).get("datavalue", {}).get("value")
        if isinstance(v, dict) and v.get("time", "")[1:5].isdigit():
            ys.append(int(v["time"][1:5]))
    return min(ys) if ys else None


def _flag(r: dict, ent: dict) -> str:
    """Suspect mappings (kept, not dropped): `date` = Wikidata's earliest P577 is more than 5 years after the sheet
    year (often a Wikidata gap, sometimes a wrong P11688); `label` = the item label shares no word with the title."""
    flags = []
    y = _first_year(ent)
    if y and r["year"].isdigit() and y > int(r["year"]) + 5:
        flags.append("date")
    if not (_words(r["title"]) & _words(_label(ent))):
        flags.append("label")
    return ";".join(flags)


def _label(ent: dict) -> str:
    labels = ent.get("labels", {})
    return (labels.get("en") or labels.get("mul") or {}).get("value", "")


def _words(s: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9]+", s.lower()) if len(w) > 2 or w.isdigit()}


def report(rows: list[dict], ents: dict, works: dict) -> list[str]:
    L = ["# VGHF / SPN survey mapped to Wikidata", "",
         f"Generated {dt.date.today().isoformat()} by `src/playable/harvest/vghf.py` from `data/vghf/Survey of Game "
         f"Reissue Market data.xlsx` (CC BY 4.0, Video Game History Foundation and Software Preservation Network). "
         f"Labels are as of **{ASOF}**.", "",
         "Mapping: sheet MobyGames ID -> Wikidata **P11688** (MobyGames numeric game ID; format `^[1-9]\\d*$`), found "
         "with OR-batched `haswbstatement:P11688=a|P11688=b|...` searches (50 IDs a query) and checked against each "
         "item's own P11688 claims. IDs still unmapped were retried as **P1933** (former slug scheme) with the slug "
         "from the sheet's MobyGames URL. An ID claimed by more than one item is left unmapped. Suspect mappings "
         "are kept but marked in `work_flag` (see Oddities).", "",
         "## Counts per sheet", "",
         "| sheet | rows | Y | N | ? | other | no MobyGames ID | with QID | coverage | via P1933 | ambiguous | "
         "Y with QID | Y coverage |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    checks = ["== must-pass checks =="]
    tot = collections.Counter()
    for s in SHEETS:
        rs = [r for r in rows if r["sheet"] == s]
        c = collections.Counter(r["available"] for r in rs)
        other = len(rs) - c["Y"] - c["N"] - c["?"]
        noid = sum(1 for r in rs if not r["mobygames_id"])
        mapped = sum(1 for r in rs if r["work"])
        p1933 = sum(1 for r in rs if r["work_via"] == "P1933" and r["work"])
        amb = sum(1 for r in rs if r["work_via"].startswith("ambiguous"))
        ys = [r for r in rs if r["available"] == "Y"]
        ymapped = sum(1 for r in ys if r["work"])
        L.append(f"| {s} | {len(rs)} | {c['Y']} | {c['N']} | {c['?']} | {other} | {noid} | {mapped} | "
                 f"{mapped / len(rs):.1%} | {p1933} | {amb} | {ymapped} | {ymapped / max(1, len(ys)):.1%} |")
        for k, v in (("rows", len(rs)), ("Y", c["Y"]), ("mapped", mapped), ("ymapped", ymapped), ("ys", len(ys))):
            tot[k] += v
        er, ey = EXPECTED[s]
        ok = (len(rs), c["Y"]) == (er, ey)
        checks.append(f"{'PASS' if ok else 'FAIL'} {s}: {len(rs)} rows, {c['Y']} Y (expected {er}, {ey} Y)"
                      f"; coverage {mapped}/{len(rs)} = {mapped / len(rs):.1%}")
    L.append(f"| **all** | {tot['rows']} | {tot['Y']} | | | | | {tot['mapped']} | {tot['mapped'] / tot['rows']:.1%} | "
             f"| | {tot['ymapped']} | {tot['ymapped'] / tot['ys']:.1%} |")
    checks.append(f"coverage overall: {tot['mapped']}/{tot['rows']} = {tot['mapped'] / tot['rows']:.1%}; "
                  f"Y rows {tot['ymapped']}/{tot['ys']} = {tot['ymapped'] / tot['ys']:.1%}; "
                  f"{len(works)} distinct QIDs in works.csv (date-flagged rows excluded: "
                  f"{sum(1 for r in rows if 'date' in r['work_flag'])}, of which Y "
                  f"{sum(1 for r in rows if 'date' in r['work_flag'] and r['available'] == 'Y')})")
    L += ["", "Every sheet's row count and Y count match the deep vet (docs/ideas/deep-playable-today.md section 2)."
          if all(c.startswith("PASS") for c in checks[1:-1]) else
          "**Row or Y counts differ from the deep vet; see the must-pass checks below.**", ""]

    ys = [r for r in rows if r["available"] == "Y"]
    L += ["## Route types of the Y rows", "",
          "Derived by rules in `route()` from *Source of availability* and the notes. Each Y row records **one** "
          "route (the one the labellers cited), not every route. `unknown` means the text does not say; nothing "
          "was guessed.", "",
          "- `store`: buy a release of the game itself; `compilation`: buy a collection that contains it; "
          "`remaster`: buy a remaster/HD version (the survey counts derived versions, not remakes); "
          "`subscription`: a streaming/emulation catalogue (NSO, Antstream, PS Plus Premium); "
          "`bc`: Xbox backward compatibility named in the notes; `free`: freeware or released free by the author.",
          "- `route_platform` uses store/service ids from `data/curated/services.yaml` where they exist "
          "(steam, gog, eshop-switch, ps-store, ms-store, nso, nso-expansion, psplus-premium) and new descriptive "
          "ids otherwise (antstream, xbox360-marketplace, evercade, epic, battlenet, ios-app-store, google-play, "
          "ubisoft-store, zoom-platform, retail, web-store = a publisher or download-shop site). "
          "`nso-unknown-tier` = NSO named but the tier could not be read from the sheet or Wikidata P400.",
          "- `forthcoming`: `yes` when the notes say the reissue was forthcoming at the study date; `maybe` for "
          "\"Available or will be available on Nintendo Switch Online\".", "",
          "| route_type | Y rows | " + " | ".join(SHEETS) + " |", "|---|---|" + "---|" * len(SHEETS)]
    rt = collections.Counter(r["route_type"] for r in ys)
    for t, n in rt.most_common():
        L.append(f"| {t} | {n} | " + " | ".join(
            str(sum(1 for r in ys if r["sheet"] == s and r["route_type"] == t)) for s in SHEETS) + " |")
    L += ["", "| route_platform | Y rows |", "|---|---|"]
    for p, n in collections.Counter(r["route_platform"] for r in ys).most_common():
        L.append(f"| {p} | {n} |")
    fc = collections.Counter(r["forthcoming"] for r in ys if r["forthcoming"])
    L += ["", f"Forthcoming at the study date: {fc['yes']} rows `yes`, {fc['maybe']} rows `maybe`.", ""]
    checks.append("route_type (Y rows): " + ", ".join(f"{t} {n}" for t, n in rt.most_common()))

    # Oddities
    L += ["## Oddities", ""]
    noid = [r for r in rows if not r["mobygames_id"]]
    L.append(f"- Rows with no MobyGames ID: {len(noid)}" + (": " + "; ".join(
        f"{r['sheet']}!{r['row']} {r['title']} (cell: {r['mobygames_raw'] or 'empty'})" for r in noid[:30]) if noid else "."))
    for scope, key in (("within a sheet", lambda r: (r["sheet"], r["mobygames_id"])),
                       ("across sheets", lambda r: r["mobygames_id"])):
        g = collections.defaultdict(list)
        for r in rows:
            if r["mobygames_id"]:
                g[key(r)].append(r)
        dups = {k: v for k, v in g.items() if len(v) > 1 and (scope == "within a sheet" or
                                                              len({x["sheet"] for x in v}) > 1)}
        L.append(f"- MobyGames IDs repeated {scope}: {len(dups)}" + (": " + "; ".join(
            " / ".join(f"{x['sheet']}!{x['row']} {x['title']} ({x['available']})" for x in v)
            for v in list(dups.values())[:15]) if dups else "."))
        if scope == "across sheets" and dups:
            conflict = [v for v in dups.values() if len({x["available"] for x in v}) > 1]
            L.append(f"  - of which labelled differently across sheets: {len(conflict)}" + (": " + "; ".join(
                " / ".join(f"{x['sheet']}!{x['row']} {x['available']}" for x in v) for v in conflict[:10])
                if conflict else ""))
    amb = [r for r in rows if r["work_via"].startswith("ambiguous")]
    L.append(f"- MobyGames IDs claimed by several Wikidata items (left unmapped): {len(amb)}" + (": " + "; ".join(
        f"{r['sheet']}!{r['row']} {r['title']} -> {r['work_via'][10:]}" for r in amb[:20]) if amb else "."))
    shared = collections.defaultdict(list)
    for r in rows:
        if r["work"]:
            shared[r["work"]].append(r)
    multi = {q: v for q, v in shared.items() if len({x["mobygames_id"] for x in v}) > 1}
    L.append(f"- QIDs reached from more than one MobyGames ID: {len(multi)}" + (": " + "; ".join(
        f"{q} <- " + ", ".join(sorted({"%s (%s)" % (x["title"], x["mobygames_id"]) for x in v})) for q, v in
        list(multi.items())[:15]) if multi else "."))
    dflag = [r for r in rows if "date" in r["work_flag"]]
    L.append(f"- `work_flag` contains `date` (Wikidata's earliest publication date is more than 5 years after the "
             f"sheet year): {len(dflag)} rows ({sum(1 for r in dflag if r['available'] == 'Y')} Y). Some are Wikidata "
             f"gaps (only a re-release dated), some are wrong P11688 claims on Wikidata (e.g. C64 \"War\" -> "
             f"Warcraft Rumble, C64 \"Melee\" -> Super Smash Bros. Melee). The mapping is kept in labels.csv but not "
             f"written to works.csv; **the eval should skip rows with a `date` flag** or check them by hand: " + "; ".join(
                 f"{r['sheet']}!{r['row']} \"{r['title']}\" ({r['year']}) -> {r['work']} "
                 f"\"{_label(ents.get(r['work'], {}))}\" ({_first_year(ents.get(r['work'], {}))})" for r in dflag))
    mism = [r for r in rows if "label" in r["work_flag"]]
    L.append(f"- `work_flag` contains `label` (Wikidata label shares no word with the sheet title; usually a "
             f"translated or renamed title, check by hand): {len(mism)}" + (": " + "; ".join(
                 f"{r['sheet']}!{r['row']} \"{r['title']}\" -> {r['work']} \"{_label(ents.get(r['work'], {}))}\""
                 for r in mism[:25]) if mism else "."))
    unk = [r for r in ys if r["route_type"] == "unknown" or r["route_platform"] in ("unknown", "nso-unknown-tier")]
    L.append(f"- Y rows with an unknown route type or platform: {len(unk)}" + (": " + "; ".join(
        f"{r['sheet']}!{r['row']} {r['title']} [{r['route_type']}/{r['route_platform']}]" for r in unk)
        if unk else "."))
    L.append("- Y rows whose cited route was not playable on current hardware at the study date are still "
             "labelled Y by the survey (e.g. Xbox 360 Marketplace pages; Historical games!394 notes \"not "
             "compatible with currently supported systems\"). They are kept as labelled.")
    L.append("- The '?' value exists in the workbook's Values sheet but no row in these six sheets uses it.")
    L += ["", "## Must-pass checks", "", "```", *checks, "```", ""]
    (OUT / "report.md").write_text("\n".join(L), encoding="utf-8")
    return checks


if __name__ == "__main__":
    main()
