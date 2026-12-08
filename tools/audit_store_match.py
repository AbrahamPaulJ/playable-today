"""Audit store matches: which SELLS / OFFERS rows may name the wrong game (a reboot or remake with the same title)?

    python -I tools/audit_store_match.py [--all] [--tsv out.tsv]

A store listing is matched to one of our releases, and a release belongs to a work. Two signals say the listing may
belong to another work with the same name (the PS Store "Tomb Raider" is the 2013 reboot, not the 1996 game):

- high: another work with the same normalised title came out 5+ years after the matched work, is not one of its
  editions / remasters / ports (data/sources/*/derived.csv, data/curated/same_game.yaml), and the listing's date (its
  `from`, else the release year) falls 0-3 years after that later work: a reboot or remake listed when it came out;
- medium: the release is a native one (not emulated, not a collection) on a platform that came out 10+ years after
  the work, under the work's own title (a remake sold under the old name, e.g. an Xbox 360 "Lode Runner").

A flag is a question: every high-risk row was read by hand. The verdicts are in
data/sources/fixes2/store_match_reviewed.csv (ok = the listing is the matched game; wrong rows were removed from
their source or reassigned and say so). tests/test_store_match_audit.py fails when the number of high-risk rows
with no verdict grows, so a new source cannot add such matches silently.
"""
from __future__ import annotations

import argparse
import csv
import re
import sys
import unicodedata
from collections import defaultdict
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ROOT / "data" / "sources"
REVIEWED = SOURCES / "fixes2" / "store_match_reviewed.csv"
LATER, NEAR = 5, 3  # a same-title work 5+ years later; a listing dated 0-3 years after it
GAP = 10  # years between a work and a platform's launch before a same-title native release is questioned

# North American launch years for platforms with no `released` in data/curated/platforms.yaml.
LAUNCH = {"nes": 1985, "snes": 1991, "n64": 1996, "gamecube": 2001, "wii": 2006, "gb": 1989, "gbc": 1998,
          "gba": 2001, "ds": 2004, "virtualboy": 1995, "ps1": 1995, "ps2": 2000, "psp": 2005, "xbox": 2001,
          "dreamcast": 1999, "saturn": 1995, "genesis": 1989, "megadrive": 1989, "mastersystem": 1986}


def read(kind: str, sources: Path = SOURCES) -> list[dict]:
    rows = []
    for path in sorted(sources.glob(f"*/{kind}.csv")):
        with path.open(encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                r["_h"] = path.parent.name
                rows.append(r)
    return rows


def norm(t: str) -> str:
    t = unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode().lower().replace("&", " and ")
    t = re.sub(r"^the\s+", "", t)
    return re.sub(r"[^a-z0-9]", "", t)


def year(s: str) -> int | None:
    m = re.match(r"(\d{4})", s or "")
    return int(m.group(1)) if m else None


def launches() -> dict[str, int]:
    p = yaml.safe_load((ROOT / "data" / "curated" / "platforms.yaml").read_text(encoding="utf-8"))["platforms"]
    out = dict(LAUNCH)
    for k, v in p.items():
        if v.get("released"):
            out[k] = int(str(v["released"])[:4])
    return out


def audit(sources: Path = SOURCES) -> list[dict]:
    works: dict[str, dict] = {}
    for r in read("works", sources):  # the Wikidata harvests' title and year first (store sources may differ)
        wd = r["_h"] in ("wikidata", "coverage")
        w = works.setdefault(r["work"], {"title": r["title"], "year": year(r["year"]), "wd": wd})
        if wd and not w["wd"]:
            w.update(title=r["title"], year=year(r["year"]) or w["year"], wd=True)
        if w["year"] is None:
            w["year"] = year(r["year"])
    by_title: dict[str, set[str]] = defaultdict(set)
    for k, w in works.items():
        if norm(w["title"]):
            by_title[norm(w["title"])].add(k)
    rel = {}
    for r in read("releases", sources):
        rel.setdefault(r["release"], r)
    direct: dict[str, set[str]] = defaultdict(set)
    for r in read("release_of", sources):
        if r.get("via", "direct") in ("direct", ""):
            direct[r["release"]].add(r["work"])
    plat: dict[str, set[str]] = defaultdict(set)
    for r in read("runs_on", sources):
        if r.get("mode", "native") == "native":
            plat[r["release"]].add(r["platform"])
    launch = launches()
    # editions, remasters and ports of a work are the same game: a listing of one is a listing of the other
    kinds = {frozenset((r["work"], r["from_work"])): r["kind"] for r in read("derived", sources)}
    for o in yaml.safe_load((ROOT / "data" / "curated" / "same_game.yaml").read_text(encoding="utf-8")) or []:
        kinds[frozenset((o["work"], o["from_work"]))] = o["kind"]
    same = {k for k, v in kinds.items() if v in ("edition", "remaster", "port")}
    rows = [dict(r, _table="sells", _seller=r["store"]) for r in read("sells", sources)]
    rows += [dict(r, _table="offers", _seller=r["service"]) for r in read("offers", sources)]
    out = []
    for r in rows:
        rid = r["release"]
        if rid.startswith("emu:"):
            continue
        info = rel.get(rid, {})
        if info.get("kind") in ("compilation", "emulated"):
            continue
        ws = direct.get(rid) or ({rid.split("@")[0]} if rid.split("@")[0] in works else set())
        when = year(r.get("from")) or year(info.get("year"))
        for wk in ws:
            w = works.get(wk)
            if not w or not w["year"]:
                continue
            flags = []
            if when:
                for other in by_title.get(norm(w["title"]), ()):
                    oy = works[other]["year"]
                    if (other != wk and oy and oy >= w["year"] + LATER and oy <= when <= oy + NEAR
                            and frozenset((wk, other)) not in same):
                        flags.append(f"same title as {other} ({oy}); listing date {when} is within {NEAR} years "
                                     f"after that work")
            risk = "high" if flags else ""
            if not flags and norm(info.get("title", w["title"])) == norm(w["title"]):
                late = [p for p in plat.get(rid, ()) if launch.get(p) and launch[p] >= w["year"] + GAP]
                if late:
                    flags.append(f"native {'/'.join(sorted(late))} release ({min(launch[p] for p in late)}+) of a "
                                 f"{w['year']} work under the same title")
                    risk = "medium"
            if flags:
                out.append({"risk": risk, "table": r["_table"], "seller": r["_seller"], "release": rid, "work": wk,
                            "title": w["title"], "year": w["year"], "listed": r.get("from", ""), "harvester": r["_h"],
                            "source": r.get("source", ""), "why": "; ".join(flags)})
    return out


def reviewed(path: Path | None = None) -> dict[tuple, dict]:
    """Verdicts: fixes2's file, plus any other source's own store_match_reviewed.csv (its rows' reviews)."""
    paths = [path] if path else [REVIEWED] + sorted(p for p in SOURCES.glob("*/store_match_reviewed.csv")
                                                     if p != REVIEWED)
    out = {}
    for p in paths:
        if p.exists():
            with p.open(encoding="utf-8", newline="") as f:
                for r in csv.DictReader(f):
                    out.setdefault((r["table"], r["seller"], r["release"], r["work"]), r)
    return out


def summary(sources: Path = SOURCES) -> dict:
    flags = audit(sources)
    rv = reviewed()
    key = lambda f: (f["table"], f["seller"], f["release"], f["work"])
    high = [f for f in flags if f["risk"] == "high"]
    return {"flags": flags, "high": len(high), "medium": sum(f["risk"] == "medium" for f in flags),
            "high_reviewed": sum(key(f) in rv for f in high),
            "high_unreviewed": [f for f in high if key(f) not in rv]}


def apply(sources: Path = SOURCES) -> dict[str, int]:
    """Remove every high-risk row with verdict `wrong` from its harvester's CSV; when the later work has a release on
    the same platform with no row for that store / service, write the row there instead (data/sources/fixes2/manual/).
    Removed rows are appended to data/sources/fixes2/store_match_removed.csv (what, where, why)."""
    rv = reviewed()
    wrong = [f for f in audit(sources) if f["risk"] == "high"
             and rv.get((f["table"], f["seller"], f["release"], f["work"]), {}).get("verdict") == "wrong"]
    if not wrong:
        return {}
    plat: dict[str, set[str]] = defaultdict(set)
    for r in read("runs_on", sources):
        plat[r["release"]].add(r["platform"])
    rels_of: dict[str, set[str]] = defaultdict(set)
    for r in read("release_of", sources):
        if r.get("via", "direct") in ("direct", ""):
            rels_of[r["work"]].add(r["release"])
    have = {(r.get("store") or r.get("service"), r["release"], r.get("source", "").split(" ")[0])
            for t in ("sells", "offers") for r in read(t, sources)}
    n: dict[str, int] = defaultdict(int)
    removed, added = [], {"sells": [], "offers": []}
    for f in wrong:
        path = sources / f["harvester"] / f"{f['table']}.csv"
        with path.open(encoding="utf-8", newline="") as fh:
            rd = csv.DictReader(fh)
            hdr, rows = rd.fieldnames, list(rd)
        col = "store" if f["table"] == "sells" else "service"
        hit = [r for r in rows if r[col] == f["seller"] and r["release"] == f["release"]
               and r.get("from", "") == f["listed"] and r.get("source", "") == f["source"]]
        if not hit:
            continue
        keep = [r for r in rows if r not in hit]
        with path.open("w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=hdr, lineterminator="\n")
            w.writeheader()
            w.writerows(keep)
        other = re.findall(r"same title as (\S+) \(", f["why"])
        url = f["source"].split(" ")[0]  # the later work already has this very listing: nothing to move
        listed = any((f["seller"], x, url) in have for o in other for x in rels_of.get(o, ()))
        to = [] if listed else sorted(x for o in other for x in rels_of.get(o, ()) if plat[x] & plat[f["release"]])
        for r in hit:
            removed.append({"harvester": f["harvester"], "table": f["table"], "seller": f["seller"],
                            "release": f["release"], "from": r.get("from", ""), "until": r.get("until", ""),
                            "source": r.get("source", ""), "reassigned_to": to[0] if to else "",
                            "why": rv[(f["table"], f["seller"], f["release"], f["work"])]["note"]})
            n[f"{f['harvester']}/{f['table']}.csv rows removed"] += 1
            if to:
                added[f["table"]].append({col: f["seller"], "release": to[0], "from": r.get("from", ""),
                                          "until": r.get("until", ""), "source": r.get("source", "")})
                have.add((f["seller"], to[0], url))
                n[f"{f['table']} rows reassigned"] += 1
    log = sources / "fixes2" / "store_match_removed.csv"
    new = not log.exists()
    with log.open("a", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(removed[0]) if removed else ["harvester"], lineterminator="\n")
        if new:
            w.writeheader()
        w.writerows(removed)
    for t, rows in added.items():
        if not rows:
            continue
        p = sources / "fixes2" / "manual" / f"{t}.csv"
        p.parent.mkdir(parents=True, exist_ok=True)
        new = not p.exists()
        with p.open("a", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
            if new:
                w.writeheader()
            w.writerows(rows)
    return dict(n)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--all", action="store_true", help="print medium-risk rows too")
    ap.add_argument("--tsv", help="write every flagged row to this TSV file")
    ap.add_argument("--apply", action="store_true", help="remove (or reassign) the rows reviewed as wrong")
    a = ap.parse_args(argv)
    if a.apply:
        print(apply())
    s = summary()
    print(f"flagged: {len(s['flags'])} (high {s['high']}, medium {s['medium']}); high reviewed {s['high_reviewed']}, "
          f"high unreviewed {len(s['high_unreviewed'])}")
    for f in s["high_unreviewed"] + ([x for x in s["flags"] if x["risk"] == "medium"] if a.all else []):
        print("\t".join(str(f[k]) for k in ("risk", "table", "seller", "release", "work", "title", "year", "listed",
                                            "why", "source")))
    if a.tsv:
        with open(a.tsv, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(s["flags"][0]) if s["flags"] else ["risk"], delimiter="\t",
                               lineterminator="\n")
            w.writeheader()
            w.writerows(s["flags"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
