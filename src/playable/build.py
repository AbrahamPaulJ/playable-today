"""Build the Relate store from data/sources/*/*.csv and data/curated/*.yaml.

    python -I -m playable.build            # writes data/playable.rl
    python -I -m playable.build --out x.rl

The build reads only local files, so it is reproducible offline. Every relationship keeps the `source` it came from.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import sys
import os
import re
import shutil
import subprocess
import unicodedata
import time
from collections import defaultdict
from pathlib import Path

import relate
import yaml

ROOT = Path(__file__).resolve().parents[2]
SOURCES = ROOT / "data" / "sources"
CURATED = ROOT / "data" / "curated"
DEFAULT_OUT = ROOT / "data" / "playable.rl"
SCHEMA = ROOT / "queries" / "schema.cypher"
BATCH = 2000


def read(kind: str, sources: Path = SOURCES) -> list[dict]:
    """All rows of <kind>.csv across harvester folders, each tagged with its harvester."""
    rows = []
    for path in sorted(sources.glob(f"*/{kind}.csv")):
        with path.open(encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                r["_h"] = path.parent.name
                rows.append({k: (v.strip() if isinstance(v, str) else v) for k, v in r.items()})
    return rows


def date(s: str | None):
    if not s:
        return None
    try:
        return dt.date.fromisoformat(s[:10])
    except ValueError:
        return None


def run(conn, query: str, rows: list[dict]) -> None:
    for i in range(0, len(rows), BATCH):
        conn.execute(query, {"rows": rows[i:i + BATCH]}).fetchall()


EDITION = re.compile(r"\b(hd|remaster(ed)?|definitive|deluxe|anniversary|special edition|enhanced|complete|"
                     r"director'?s cut|reloaded|redux|edition|classic|collection|final mix|game of the year|goty)\b")


def _norm_title(t: str) -> str:
    t = unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode().lower()
    return " ".join(re.sub(r"[^a-z0-9']+", " ", t).split())


# The day the live feeds and stores were first harvested. A `from` or `until` on that day means "first seen" or "gone
# when we first checked", not the day it happened, so those edges say so (`from_is_harvest_day`,
# `until_is_harvest_day`); the "joined" / "left" / "delisted" saved queries leave them out. Dates the nightly job
# writes afterwards are accurate to the day, because the feed is checked daily.
FIRST_HARVEST = "2026-12-07"


def harvest_day(r: dict) -> dict:
    """A one-off check made on another day marks its own rows: optional CSV columns `from_is_harvest_day` /
    `until_is_harvest_day` ("true") say the date is only when we checked (data/sources/legacy/: 2026-12-08)."""
    flag = lambda k: (r.get(k) or "").strip().lower() in ("true", "1", "yes")
    return {"fh": (r.get("from") or "") == FIRST_HARVEST or flag("from_is_harvest_day"),
            "uh": (r.get("until") or "") == FIRST_HARVEST or flag("until_is_harvest_day")}


def same_game(kind: str, new: dict, old: dict) -> bool:
    """Is the derived work a way to play the original itself, or a different game?

    Compilations, remasters, ports and editions (Wikidata "edition of", e.g. Skullgirls 2nd Encore) are the same game. Wikidata's "remake" and "based on" (derivative) links mix
    true remakes, sequels and spin-offs with plain re-releases, so those count only when the new title is the old
    one plus an edition word ("Halo: Combat Evolved Anniversary", "... Special Edition", "... HD"), or the very same
    title in the same year (a duplicate item). Everything else is shown as related, never as a route.
    """
    if kind in ("compilation", "remaster", "port", "edition"):
        return True
    a, b = _norm_title(new.get("title", "")), _norm_title(old.get("title", ""))
    if not a or not b:
        return False
    if a == b:
        return bool(new.get("year")) and new.get("year") == old.get("year")
    return a.startswith(b + " ") and bool(EDITION.search(a[len(b):]))


def build(out: Path, sources: Path = SOURCES) -> dict:
    t0 = time.time()
    platforms = yaml.safe_load((CURATED / "platforms.yaml").read_text(encoding="utf-8"))
    services = yaml.safe_load((CURATED / "services.yaml").read_text(encoding="utf-8"))
    overrides = {(o["work"], o["from_work"]): o
                 for o in yaml.safe_load((CURATED / "same_game.yaml").read_text(encoding="utf-8")) or []}

    works: dict[str, dict] = {}
    for r in read("works", sources):
        w = works.setdefault(r["work"], {"key": r["work"], "title": "", "year": None, "mobygames": None, "source": r["source"]})
        w["title"] = w["title"] or r.get("title", "")
        w["year"] = w["year"] or (int(r["year"]) if (r.get("year") or "").isdigit() else None)
        w["mobygames"] = w["mobygames"] or (r.get("mobygames_id") or None)
    releases: dict[str, dict] = {}
    for r in read("releases", sources):
        rel = releases.setdefault(r["release"], {"key": r["release"], "title": r.get("title", ""), "kind": r.get("kind", ""),
                                                 "year": None, "source": r["source"]})
        rel["year"] = rel["year"] or (int(r["year"]) if (r.get("year") or "").isdigit() else None)

    release_of = read("release_of", sources)
    derived = read("derived", sources)

    # A compilation is a work of its own that contains other works. Harvesters write its contents as
    # RELEASE_OF {via: includes} from the compilation's release; here each one becomes
    # (compilation work)-[:DERIVED_FROM {kind: 'compilation'}]->(game), and the compilation's release a direct
    # release of the compilation work. Every other release of that work (the Xbox One SKU on Game Pass, the
    # PS5 disc) then reaches the games inside too.
    plain = []
    for r in release_of:
        if r.get("via") != "includes":
            plain.append(r)
            continue
        c = r["release"]
        works.setdefault(c, {"key": c, "title": releases.get(c, {}).get("title") or c,
                             "year": releases.get(c, {}).get("year"), "mobygames": None, "source": r["source"]})
        derived.append({"work": c, "from_work": r["work"], "kind": "compilation", "source": r["source"]})
        plain.append({"release": c, "work": c, "via": "direct", "source": releases.get(c, {}).get("source") or r["source"]})
    release_of = plain
    runs_on = read("runs_on", sources)
    offers = read("offers", sources)
    sells = read("sells", sources)
    not_listed = read("not_listed", sources)

    # Placeholders for keys referenced but never described, so no edge is dropped silently.
    for r in release_of:
        works.setdefault(r["work"], {"key": r["work"], "title": r["work"], "year": None, "mobygames": None, "source": r["source"]})
        releases.setdefault(r["release"], {"key": r["release"], "title": "", "kind": "", "year": None, "source": r["source"]})
    for r in derived:
        for k in (r["work"], r["from_work"]):
            works.setdefault(k, {"key": k, "title": k, "year": None, "mobygames": None, "source": r["source"]})
    for rows in (runs_on, offers, sells):
        for r in rows:
            releases.setdefault(r["release"], {"key": r["release"], "title": "", "kind": "", "year": None, "source": r["source"]})

    if out.exists():
        shutil.rmtree(out) if out.is_dir() else out.unlink()
    if not out.suffix:  # a path without an extension is a directory store (what tools/opfs_pack.py packs)
        out.mkdir(parents=True)
    conn = relate.connect(str(out))
    # The graph type first (queries/schema.cypher): from here on the engine refuses any write that breaks it.
    conn.execute(SCHEMA.read_text(encoding="utf-8")).fetchall()
    for stmt in (
        "CREATE INDEX work_key IF NOT EXISTS FOR (n:Work) ON (n.key)",
        "CREATE INDEX release_key IF NOT EXISTS FOR (n:Release) ON (n.key)",
        "CREATE INDEX platform_id IF NOT EXISTS FOR (n:Platform) ON (n.id)",
        "CREATE INDEX service_id IF NOT EXISTS FOR (n:Service) ON (n.id)",
        "CREATE INDEX store_id IF NOT EXISTS FOR (n:Store) ON (n.id)",
    ):
        conn.execute(stmt).fetchall()

    run(conn, "UNWIND $rows AS r CREATE (:Platform {id: r.id, name: r.name, current: r.current, qid: r.qid, released: r.released})",
        [{"id": k, "name": v["name"], "current": bool(v.get("current")), "qid": v.get("qid"), "released": v.get("released")}
         for k, v in platforms["platforms"].items()])
    run(conn, """UNWIND $rows AS r MATCH (a:Platform {id: r.a}), (b:Platform {id: r.b})
                 CREATE (a)-[:PLAYS {source: r.source, note: r.note}]->(b)""",
        [{"a": p["a"], "b": p["b"], "source": p.get("source"), "note": p.get("note")} for p in platforms.get("plays") or []])
    run(conn, "UNWIND $rows AS r CREATE (:Service {id: r.id, name: r.name, source: r.source})",
        [{"id": k, "name": v["name"], "source": v.get("source")} for k, v in services["services"].items()])
    run(conn, "UNWIND $rows AS r CREATE (:Store {id: r.id, name: r.name})",
        [{"id": k, "name": v["name"]} for k, v in services["stores"].items()])
    on_rows, tier_rows = [], []
    for kind in ("services", "stores"):
        for k, v in services[kind].items():
            # YAML 1.1 reads a bare `on:` key as True, so the key is `platforms:`; accept the old spellings too.
            plats = v.get("platforms") or v.get("on") or v.get(True) or []
            on_rows += [{"label": kind, "id": k, "p": p} for p in plats]
            if kind == "services":
                tier_rows += [{"hi": k, "lo": lo} for lo in v.get("includes", [])]
                tier_rows += [{"hi": hi, "lo": k} for hi in v.get("included_in", [])]
    run(conn, "UNWIND $rows AS r MATCH (s:Service {id: r.id}), (p:Platform {id: r.p}) CREATE (s)-[:ON]->(p)",
        [r for r in on_rows if r["label"] == "services"])
    run(conn, "UNWIND $rows AS r MATCH (s:Store {id: r.id}), (p:Platform {id: r.p}) CREATE (s)-[:ON]->(p)",
        [r for r in on_rows if r["label"] == "stores"])
    run(conn, "UNWIND $rows AS r MATCH (a:Service {id: r.hi}), (b:Service {id: r.lo}) CREATE (a)-[:INCLUDES_TIER]->(b)",
        tier_rows)
    run(conn, "UNWIND $rows AS r MATCH (s:Store {id: r.id}), (p:Platform {id: r.p}) CREATE (s)-[:SHOP_FOR]->(p)",
        [{"id": k, "p": p} for k, v in services["stores"].items() for p in v.get("sells_for", [])])

    run(conn, "UNWIND $rows AS r CREATE (:Work {key: r.key, title: r.title, year: r.year, mobygames: r.mobygames, source: r.source})",
        list(works.values()))
    run(conn, "UNWIND $rows AS r CREATE (:Release {key: r.key, title: r.title, kind: r.kind, year: r.year, source: r.source})",
        list(releases.values()))

    def dedupe(rows, keys):
        seen, out_rows = set(), []
        for r in rows:
            k = tuple(r.get(x) for x in keys)
            if k not in seen:
                seen.add(k)
                out_rows.append(r)
        return out_rows

    run(conn, """UNWIND $rows AS r MATCH (a:Release {key: r.release}), (b:Work {key: r.work})
                 CREATE (a)-[:RELEASE_OF {via: r.via, source: r.source}]->(b)""",
        dedupe(release_of, ("release", "work", "via")))
    dr = dedupe([r for r in derived if r["work"] != r["from_work"]], ("work", "from_work"))
    for r in dr:
        r["same"] = same_game(r["kind"], works.get(r["work"], {}), works.get(r["from_work"], {}))
        o = overrides.get((r["work"], r["from_work"]))
        if o:  # a hand override with its own source (data/curated/same_game.yaml)
            r.update(kind=o["kind"], same=same_game(o["kind"], {}, {}), source=o["source"])
    run(conn, """UNWIND $rows AS r MATCH (a:Work {key: r.work}), (b:Work {key: r.from_work})
                 CREATE (a)-[:DERIVED_FROM {kind: r.kind, same: r.same, source: r.source}]->(b)""", dr)
    plat_ids = set(platforms["platforms"])
    bad = defaultdict(int)
    ro = []
    for r in dedupe(runs_on, ("release", "platform", "mode")):
        if r["platform"] not in plat_ids:
            bad[f"runs_on unknown platform {r['platform']}"] += 1
            continue
        ro.append({**r, "from": date(r.get("from")), "until": date(r.get("until"))})
    run(conn, """UNWIND $rows AS r MATCH (a:Release {key: r.release}), (p:Platform {id: r.platform})
                 CREATE (a)-[:RUNS_ON {mode: r.mode, from: r.from, until: r.until, source: r.source}]->(p)""", ro)
    svc_ids, store_ids = set(services["services"]), set(services["stores"])
    of = []
    for r in offers:
        if r["service"] not in svc_ids:
            bad[f"offers unknown service {r['service']}"] += 1
            continue
        of.append({**r, "from": date(r.get("from")), "until": date(r.get("until")), **harvest_day(r)})
    run(conn, """UNWIND $rows AS r MATCH (s:Service {id: r.service}), (a:Release {key: r.release})
                 CREATE (s)-[:OFFERS {from: r.from, until: r.until, source: r.source,
                                      from_is_harvest_day: r.fh, until_is_harvest_day: r.uh}]->(a)""", of)
    se = []
    for r in sells:
        if r["store"] not in store_ids:
            bad[f"sells unknown store {r['store']}"] += 1
            continue
        se.append({**r, "from": date(r.get("from")), "until": date(r.get("until")), **harvest_day(r)})
    run(conn, """UNWIND $rows AS r MATCH (s:Store {id: r.store}), (a:Release {key: r.release})
                 CREATE (s)-[:SELLS {from: r.from, until: r.until, source: r.source,
                                     from_is_harvest_day: r.fh, until_is_harvest_day: r.uh}]->(a)""", se)
    nl = [{**r, "checked": date(r.get("checked"))} for r in dedupe(not_listed, ("store", "release"))
          if r["store"] in store_ids and r["release"] in releases]
    run(conn, """UNWIND $rows AS r MATCH (s:Store {id: r.store}), (a:Release {key: r.release})
                 CREATE (s)-[:NOT_LISTED {checked: r.checked, query: r.query, source: r.source}]->(a)""", nl)

    conn.execute("CREATE FULLTEXT INDEX work_title IF NOT EXISTS FOR (n:Work) ON EACH [n.title]").fetchall()
    conn.commit()
    counts = {
        "works": len(works), "releases": len(releases), "release_of": len(release_of), "derived": len(derived),
        "runs_on": len(ro), "offers": len(of), "sells": len(se), "not_listed": len(nl), "skipped": dict(bad), "seconds": round(time.time() - t0, 1),
    }
    conn.close()
    return counts


def compact(out: Path) -> str:
    """Rewrite a .rl bundle with `relate clone` (Relate's CLI), which writes one fresh snapshot: ~18 MB -> ~2 MB here.

    Uses `relate` on PATH or $RELATE_BIN; without the CLI the store is left as built (it is valid either way).
    """
    exe = os.environ.get("RELATE_BIN") or shutil.which("relate")
    if out.suffix != ".rl" or not exe:
        return "skipped (no relate CLI)" if out.suffix == ".rl" else "skipped (directory store)"
    tmp = out.with_name(out.stem + ".compact.rl")
    if tmp.exists():
        tmp.unlink()
    subprocess.run([exe, "clone", str(out), str(tmp)], check=True, capture_output=True)
    before = out.stat().st_size
    tmp.replace(out)
    return f"{before / 1e6:.1f} MB -> {out.stat().st_size / 1e6:.1f} MB"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--sources", type=Path, default=SOURCES)
    a = ap.parse_args(argv)
    counts = build(a.out, a.sources)
    for k, v in counts.items():
        print(f"{k}: {v}")
    print(f"compact: {compact(a.out)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
