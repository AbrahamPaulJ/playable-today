"""Apply the day's Game Pass changes to the committed store, in one Relate transaction.

    python src/playable/harvest/xbox.py --gamepass-only      # refresh data/sources/xbox/*.csv from the live feed
    python -I -m playable.live [--store data/playable.rl] [--dry-run] [--max-change 0.25]

Games that joined a tier get an OFFERS edge dated today (and, if the store has never seen the release, the Release with
its RELEASE_OF and RUNS_ON edges); games that left get their open edge closed (`until` = today), so the history stays
in the graph and `$asof` can replay any day. A (:FeedRun) node records the run. If more than --max-change of the open
offers would change at once, the feed is assumed broken and the transaction is rolled back.

The nightly GitHub Action runs this, checks the result against a full rebuild from the CSVs, and commits the store.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import sys
from pathlib import Path

import relate

ROOT = Path(__file__).resolve().parents[2]
XBOX = ROOT / "data" / "sources" / "xbox"
GP = ("gamepass-essential", "gamepass-premium", "gamepass-ultimate", "pc-gamepass")


def rows(name: str, base: Path | None = None) -> list[dict]:
    with ((base or XBOX) / name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def diff(conn, xbox: Path = XBOX) -> tuple[list[dict], list[dict], int]:
    """(joins, leaves, open offers now in the store), comparing the store with the refreshed offers.csv."""
    want = {(r["service"], r["release"]): r for r in rows("offers.csv", xbox) if r["service"] in GP and not r["until"]}
    have = {(r["s"], r["r"]) for r in conn.execute(
        "MATCH (s:Service)-[o:OFFERS]->(r:Release) WHERE s.id IN $gp AND o.until IS NULL RETURN s.id AS s, r.key AS r",
        {"gp": list(GP)}).fetchall()}
    joins = [want[k] for k in sorted(set(want) - have)]
    leaves = [{"service": s, "release": r} for s, r in sorted(have - set(want))]
    return joins, leaves, len(have)


def apply(store: Path, today: dt.date, max_change: float = 0.25, dry_run: bool = False, xbox: Path = XBOX) -> dict:
    ro = relate.connect(str(store), read_only=True)  # decide first, without touching the file
    try:
        joins, leaves, open_now = diff(ro, xbox)
    finally:
        ro.close()
    out = {"date": today.isoformat(), "open_before": open_now, "joined": len(joins), "left": len(leaves)}
    if open_now and (len(joins) + len(leaves)) > max_change * open_now:
        out["refused"] = f"{len(joins) + len(leaves)} changes > {max_change:.0%} of {open_now} open offers"
        return out
    if dry_run or not (joins or leaves):
        return out
    conn = relate.connect(str(store))
    conn.autocommit = False  # relate-db connections autocommit each statement unless told otherwise
    try:
        new_keys = {j["release"] for j in joins}
        known = {r["k"] for r in conn.execute("MATCH (r:Release) WHERE r.key IN $ks RETURN r.key AS k",
                                              {"ks": sorted(new_keys)}).fetchall()}
        missing = new_keys - known
        rel = [r for r in rows("releases.csv", xbox) if r["release"] in missing]
        rel_of = [r for r in rows("release_of.csv", xbox) if r["release"] in missing]
        works = {r["work"]: r for r in rows("works.csv", xbox)}
        runs = [r for r in rows("runs_on.csv", xbox) if r["release"] in missing]
        # One transaction: everything below commits together or not at all.
        conn.execute("""UNWIND $rows AS r MERGE (n:Release {key: r.release})
                        ON CREATE SET n.title = r.title, n.kind = r.kind, n.year = toInteger(r.year), n.source = r.source""",
                     {"rows": rel}).fetchall()
        conn.execute("""UNWIND $rows AS r MERGE (w:Work {key: r.work})
                        ON CREATE SET w.title = r.title, w.year = toInteger(r.year), w.source = r.source""",
                     {"rows": [{**works.get(r["work"], {"title": r["work"], "year": "", "source": r["source"]}),
                                "work": r["work"]} for r in rel_of]}).fetchall()
        conn.execute("""UNWIND $rows AS r MATCH (a:Release {key: r.release}), (b:Work {key: r.work})
                        MERGE (a)-[x:RELEASE_OF]->(b) ON CREATE SET x.via = r.via, x.source = r.source""",
                     {"rows": rel_of}).fetchall()
        conn.execute("""UNWIND $rows AS r MATCH (a:Release {key: r.release}), (p:Platform {id: r.platform})
                        MERGE (a)-[x:RUNS_ON {mode: r.mode}]->(p) ON CREATE SET x.source = r.source""",
                     {"rows": runs}).fetchall()
        conn.execute("""UNWIND $rows AS r MATCH (s:Service {id: r.service}), (a:Release {key: r.release})
                        CREATE (s)-[:OFFERS {from: date($today), until: null, source: r.source}]->(a)""",
                     {"rows": joins, "today": today.isoformat()}).fetchall()
        conn.execute("""UNWIND $rows AS r MATCH (s:Service {id: r.service})-[o:OFFERS]->(a:Release {key: r.release})
                        WHERE o.until IS NULL SET o.until = date($today)""",
                     {"rows": leaves, "today": today.isoformat()}).fetchall()
        conn.execute("""CREATE (:FeedRun {feed: 'gamepass', at: date($today), joined: $j, left: $l,
                        source: 'https://catalog.gamepass.com/sigls/v3'})""",
                     {"today": today.isoformat(), "j": len(joins), "l": len(leaves)}).fetchall()
        conn.commit()
        out["new_releases"] = len(rel)
        return out
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--store", type=Path, default=ROOT / "data" / "playable.rl")
    ap.add_argument("--today", default=dt.date.today().isoformat())
    ap.add_argument("--max-change", type=float, default=0.25)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    out = apply(a.store, dt.date.fromisoformat(a.today), a.max_change, a.dry_run)
    if "new_releases" in out:  # something was written: rewrite the bundle compactly (needs Relate's CLI)
        from playable.build import compact
        out["compact"] = compact(a.store)
    print(out)
    return 3 if "refused" in out else 0


if __name__ == "__main__":
    sys.exit(main())
