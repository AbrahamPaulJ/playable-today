"""Editions harvester: later editions of a game that Wikidata keeps as items of their own (P629 "edition of").

Wikidata models a re-release such as *Skullgirls 2nd Encore* (2015) as an instance of video game edition (Q60997816)
with P629 = the game (Skullgirls, Q766633), not through the remaster/port links (P144, P4969, P5059) the wikidata
harvester follows. An edition is the same game, so each becomes a work DERIVED_FROM {kind: 'edition'} the game, with
its own releases.

Kept: editions of a work already in the graph, first released in a later year than the game (a re-release, not a
launch-day Deluxe/Gold SKU of the same release), on at least one current platform. One WDQS query lists every
edition item; the items are read with wbgetentities (cached like the other Wikidata harvesters).

Store listings for the console releases are checked with the existing checkers' own search and decision code
(Microsoft Store: msstore.py; PlayStation Store: psstore.py; Nintendo eShop: eshop.py): listed -> sells.csv, not
listed -> not_listed.csv, unsure -> neither (the route then says "listing not checked"). PC releases are written
without a listing check (no PC store is checked here, so they open no route).

Outputs (data/sources/editions/): works.csv, derived.csv, releases.csv, release_of.csv, runs_on.csv, sells.csv,
not_listed.csv, report.md.

    python -I -m playable.harvest.editions
"""
from __future__ import annotations

import csv
import sys
from collections import Counter
from datetime import date
from urllib.parse import quote

from . import eshop, msstore, psstore
from .common import SOURCES, write_csv
from .wikidata import (HEADERS, entities, label, platform_first_dates, platform_map, platforms_of, sparql, year)

H = "editions"
EDITION_CLASS = "Q60997816"  # video game edition (label checked on wikidata.org, Dec 7 2026)
CURRENT = ["switch", "switch2", "ps4", "ps5", "xboxone", "xboxseries", "pc"]
TODAY = date.today().isoformat()
QUERY = f"SELECT ?ed ?work WHERE {{ ?ed wdt:P31 wd:{EDITION_CLASS}; wdt:P629 ?work }}"


def graph_works() -> set[str]:
    out = set()
    for path in SOURCES.glob("*/works.csv"):
        if path.parent.name == H:
            continue
        with path.open(encoding="utf-8") as f:
            out |= {r["work"] for r in csv.DictReader(f)}
    return out


def check_ms(row: dict, scache: dict) -> tuple[str, dict | None]:
    res = msstore.search(msstore.query_for(row["title"]), scache)
    if res is None:
        return "unsure", None
    d = msstore.classify(row, res)
    if d["state"] == "listed":
        prods = msstore.fetch_products(d["ids"])
        pid, why = msstore.confirm(row, d["ids"], prods)
        if pid:
            return "listed", {"from": msstore.from_date(row, prods[pid]), "source": msstore.PRODUCT_PAGE.format(pid)}
        return "unsure", None
    if d["state"] == "not":
        q = msstore.query_for(row["title"])
        return "not", {"query": q, "source": msstore.search_url(q)}
    return "unsure", None


def check_ps(row: dict) -> tuple[str, dict | None]:
    q = psstore.clean(row["title"])
    dec, why, prod = psstore.decide({**row, "_shared": False}, psstore.search(q))
    if dec == "listed":
        return "listed", {"from": psstore.release_date(prod["id"]), "source": psstore.PRODUCT_URL.format(prod["id"])}
    if dec == "not_listed":
        return "not", {"query": q, "source": psstore.SEARCH_URL.format(quote(q, safe=""))}
    return "unsure", None


def check_eshop(row: dict, platform: str, app: str, key: str, shared: set) -> tuple[str, dict | None]:
    q = eshop.query_text(row["title"])
    dec, hit, note = eshop.decide(row, eshop.search(app, key, q), platform, set(), shared)
    if dec == "listed":
        return "listed", {"from": (hit.get("releaseDate") or "")[:10], "source": eshop.SITE + hit["url"]}
    if dec in ("not", "gone"):
        return "not", {"query": q, "source": (eshop.SITE + hit["url"]) if hit else
                       f"{eshop.endpoint(app)}?query={quote(q)}"}
    return "unsure", None


def main() -> int:
    stats: Counter = Counter()
    pmap = platform_map()
    pairs = [(r["ed"]["value"].rsplit("/", 1)[1], r["work"]["value"].rsplit("/", 1)[1]) for r in sparql(QUERY)]
    stats["edition items on Wikidata (P31 video game edition, with P629)"] = len(pairs)
    have = graph_works()
    pairs = [(e, w) for e, w in pairs if w in have]
    stats["editions of a work in the graph"] = len(pairs)
    ents = entities(sorted({x for p in pairs for x in p}))

    works, derived, releases, release_of, runs_on, kept = [], [], [], [], [], []
    for e, w in sorted(pairs, key=lambda p: int(p[0][1:])):
        ee, we = ents.get(e), ents.get(w)
        if not ee or not we:
            stats["skipped: item missing"] += 1
            continue
        ye, yw = year(ee), year(we)
        plats = [p for p in platforms_of(ee, pmap) if p in CURRENT]
        if not (ye and yw):
            stats["skipped: no release year on the edition or the game"] += 1
            continue
        if int(ye) <= int(yw):
            stats["skipped: same year as the game (a launch edition, not a re-release)"] += 1
            continue
        if not plats:
            stats["skipped: no current platform"] += 1
            continue
        kept.append((e, w, plats))
        works.append({"work": e, "title": label(ee), "year": ye, "orig_platforms": "", "mobygames_id": "", "source": e})
        derived.append({"work": e, "from_work": w, "kind": "edition", "source": e})
        dates = platform_first_dates(ee, pmap)
        for p in plats:
            rel = f"{e}@{p}"
            releases.append({"release": rel, "title": label(ee), "kind": "edition", "year": (dates.get(p) or ye)[:4],
                             "source": e})
            release_of.append({"release": rel, "work": e, "via": "direct", "source": e})
            runs_on.append({"release": rel, "platform": p, "mode": "native", "from": dates.get(p, ""), "until": "",
                            "source": e})
    stats["editions kept"] = len(kept)

    # Store checks, one per console release, with the store harvesters' own decision code.
    sells, not_listed, log = [], [], []
    scache = msstore._load("search.json")
    app, key = eshop.algolia_keys()
    shared = eshop.shared_names()
    for rel in releases:
        e, p = rel["release"].rsplit("@", 1)
        row = {"release": rel["release"], "title": rel["title"], "year": rel["year"], "kind": "edition",
               "platforms": p, "work": e, "released": ""}
        if p in ("xboxone", "xboxseries"):
            store, (dec, info) = "ms-store", check_ms(row, scache)
        elif p in ("ps4", "ps5"):
            store, (dec, info) = "ps-store", check_ps(row)
        elif p in ("switch", "switch2"):
            store = "eshop-switch" if p == "switch" else "eshop-switch2"
            dec, info = check_eshop(row, "Nintendo Switch" if p == "switch" else "Nintendo Switch 2", app, key, shared)
        else:
            stats["pc release: no listing check"] += 1
            continue
        stats[f"{store}: {dec}"] += 1
        log.append((rel["release"], rel["title"], store, dec, (info or {}).get("source", "")))
        if dec == "listed":
            sells.append({"store": store, "release": rel["release"], "from": info["from"], "until": "",
                          "source": info["source"]})
        elif dec == "not":
            not_listed.append({"store": store, "release": rel["release"], "checked": TODAY, "query": info["query"],
                               "source": info["source"]})

    for name, rows in (("works.csv", works), ("derived.csv", derived), ("releases.csv", releases),
                       ("release_of.csv", release_of), ("runs_on.csv", runs_on), ("sells.csv", sells)):
        write_csv(H, name, HEADERS[name], rows)
    write_csv(H, "not_listed.csv", ["store", "release", "checked", "query", "source"], not_listed)

    lines = [f"# Editions harvester report ({TODAY})", "",
             f"Source: Wikidata (CC0). WDQS: `{QUERY}`; items read with wbgetentities.", "",
             "An edition (P31 video game edition, P629 edition of = the game) first released in a later year than the "
             "game, on a current platform, becomes a work `DERIVED_FROM {kind: 'edition'}` the game (followed as the "
             "same game) with one release per current platform. Console listings checked with msstore.py / "
             "psstore.py / eshop.py decision code; unsure rows are in neither file.", "",
             "## Counts", ""]
    lines += [f"- {k}: {v}" for k, v in stats.items()]
    lines += ["", f"- rows written: works {len(works)}, derived {len(derived)}, releases {len(releases)}, "
              f"sells {len(sells)}, not_listed {len(not_listed)}", "", "## Editions kept", "",
              "| edition | game | platforms |", "|---|---|---|"]
    for e, w, plats in kept:
        lines.append(f"| {label(ents[e])} ({e}) | {label(ents[w])} ({w}) | {', '.join(plats)} |")
    lines += ["", "## Store checks", "", "| release | title | store | decision | source |", "|---|---|---|---|---|"]
    for r in log:
        lines.append("| " + " | ".join(x.replace("|", "/") for x in r) + " |")
    (SOURCES / H / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(lines[:20]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
