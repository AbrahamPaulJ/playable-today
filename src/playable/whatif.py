"""What one delisting would erase: close one store listing or subscription offer, re-run the routes, roll back.

    playable what-if --delist eshop-switch "Super Mario 3D All-Stars" --asof 2020-12-01
    playable what-if --delist ps-store Q111186763 --json        # a release key works too

In ONE Relate transaction: the route query for every game the release carries (the release's own work and every game
it is the same game as: remaster, port, compilation contents, edition), then `SET edge.until = $asof` on the live
SELLS or OFFERS edge, then the route query again, inside the same transaction, which sees the write; then ROLLBACK.
"Routes" here are the ways anyone could get the game on that date (every current console and every subscription tier
counted as owned; a copy you already own does not count), so the answer is what the delisting would erase for
everyone, not for one owner.

It runs on the store itself, opened writable, and nothing is ever committed. Two Relate fixes we reported make this
safe (both shipped in Relate 1.6.0): closing a store with nothing committed no longer rewrites the file
(relatedb/relate#1390, PR #1411), so after the rollback the file's bytes and mtime are unchanged; and a read-only handle
now refuses the write at the statement (#1389, PR #1437), so a read-only open cannot be used for a what-if at all. The
result reports `store_unchanged` (size and mtime checked after the close; tests/test_whatif.py also checks the bytes).
If the store cannot be opened writable (a read-only file system, another writer), the same transaction runs on a
temporary writable copy instead (`copy=True` forces that path); both give the same answer.
"""
from __future__ import annotations

import datetime as dt
import shutil
import tempfile
from pathlib import Path

import relate

from playable.cli import ids, routes, stores

EDGE = {"store": ("Store", "SELLS"), "service": ("Service", "OFFERS")}
LIVE = "(e.from IS NULL OR e.from <= date($asof)) AND (e.until IS NULL OR date($asof) < e.until)"

# The live listing or offer, by release key or by title (exact first, then a title containing what was typed).
FIND = """MATCH (x:{label} {{id: $where}})-[e:{rel}]->(r:Release)
WHERE {live} AND (r.key = $release OR toLower(r.title) CONTAINS toLower($release))
RETURN r.key AS key, r.title AS title, r.key = $release OR toLower(r.title) = toLower($release) AS exact
ORDER BY exact DESC, title"""
# Who else lists or offers it on the date (for a helpful error when $where does not).
ELSEWHERE = """MATCH (x)-[e:SELLS|OFFERS]->(r:Release)
WHERE (r.key = $release OR toLower(r.title) = toLower($release)) AND """ + LIVE + """
RETURN DISTINCT x.id AS id, r.key AS key, r.title AS title ORDER BY id"""
# Every game the release is a way to play: the work it is a release of, and what that work is the same game as
# (written from the bound end, relatedb/relate#1339).
AFFECTED = """MATCH (r:Release)-[:RELEASE_OF]->(v:Work) WHERE r.key IN $keys
MATCH (v)-[:DERIVED_FROM {same: true}]->{0,3}(w:Work)
RETURN DISTINCT w.key AS key, w.title AS title, w.year AS year
ORDER BY title"""
# The write: close the live edge on the date (the same shape the nightly job writes when a game leaves).
CLOSE = """MATCH (x:{label} {{id: $where}})-[e:{rel}]->(r:Release)
WHERE r.key IN $keys AND {live}
SET e.until = date($asof)
RETURN count(e) AS closed"""


def everything() -> list[str]:
    """Every current console and every subscription tier you can buy: "anyone", for the route query."""
    plats, svcs = ids()
    return sorted({k for k, v in plats.items() if v.get("current")} | {k for k, v in svcs.items() if not v.get("included_in")})


def ways(conn, work: str, asof: dt.date) -> list[dict]:
    """The ways anyone could get the game on the date (routes.cypher), without copies already owned."""
    return [{"how": r["how"], "via": r["via"], "device": r["device"], "release": r["release"]}
            for r in routes(conn, work, everything(), asof) if not r["how"].startswith("your copy")]


def resolve(conn, kind: str, where: str, release: str, asof: dt.date) -> list[dict]:
    """The releases to delist: one key, or every release with that exact title (Game Pass offers Halo: The Master
    Chief Collection as a PC and an Xbox release: dropping the game drops both). A partial title must name one."""
    label, rel = EDGE[kind]
    hits = conn.execute(FIND.format(label=label, rel=rel, live=LIVE),
                        {"where": where, "release": release, "asof": asof}).fetchall()
    exact = [h for h in hits if h["exact"]]
    hits = list({h["key"]: h for h in (exact or hits)}.values())
    if exact or len({h["title"] for h in hits}) == 1:
        return hits
    if hits:
        raise ValueError(f"{release!r} matches several {where} releases on {asof}; pass a key or the full title: "
                         + "; ".join(f"{h['title']} [{h['key']}]" for h in hits[:8]))
    other = conn.execute(ELSEWHERE, {"release": release, "asof": asof}).fetchall()
    tip = (" It is listed or offered on that date by: " + "; ".join(f"{o['id']} ({o['title']} [{o['key']}])" for o in other[:8])
           if other else " Nothing lists or offers a release by that key or exact title on that date.")
    raise ValueError(f"{where} does not list or offer {release!r} on {asof}.{tip}")


def _transaction(path: Path, kind: str, where: str, release: str, asof: dt.date):
    """One explicit transaction on a writable handle: routes before, close the edge, routes after (the transaction
    sees its own write), then roll back whatever happens."""
    conn = relate.connect(str(path))
    conn.autocommit = False
    try:
        hits = resolve(conn, kind, where, release, asof)
        keys = [h["key"] for h in hits]
        games = conn.execute(AFFECTED, {"keys": keys}).fetchall()
        before = {g["key"]: ways(conn, g["key"], asof) for g in games}
        label, rel = EDGE[kind]
        closed = conn.execute(CLOSE.format(label=label, rel=rel, live=LIVE),
                              {"where": where, "keys": keys, "asof": asof}).fetchall()[0]["closed"]
        after = {g["key"]: ways(conn, g["key"], asof) for g in games}
    finally:
        conn.rollback()
        conn.close()
    return hits, games, before, closed, after


def _cannot_write(e: Exception) -> bool:
    """The store could not be opened or written (permissions, a lock, a read-only file system): use a copy."""
    m = str(e).lower()
    return any(w in m for w in ("permission", "read-only", "readonly", "lock", "access is denied", "in use"))


def delist(store: Path, where: str, release: str, asof: dt.date, copy: bool = False) -> dict:
    """Close one live listing (a store id) or subscription offer (a service id) as of `asof` in one transaction,
    re-run the routes, roll back, and report which games lose every route and which keep others."""
    svcs, shops = ids()[1], stores()
    kind = "store" if where in shops else "service" if where in svcs else None
    if not kind:
        raise ValueError(f"unknown store or service {where!r}; stores: {', '.join(shops)}; services: {', '.join(svcs)}")
    if copy:
        with tempfile.TemporaryDirectory(prefix="playable-whatif-") as tmp:
            shutil.copyfile(store, Path(tmp) / store.name)
            hits, games, before, closed, after = _transaction(Path(tmp) / store.name, kind, where, release, asof)
        how, unchanged = "temporary writable copy", True
    else:
        stat = store.stat()
        try:
            hits, games, before, closed, after = _transaction(store, kind, where, release, asof)
        except (relate.Error, OSError) as e:
            if isinstance(e, relate.Error) and not _cannot_write(e):
                raise
            return delist(store, where, release, asof, copy=True)
        now = store.stat()
        how, unchanged = "store itself", (now.st_size, now.st_mtime_ns) == (stat.st_size, stat.st_mtime_ns)
    out = {"delist": {"where": where, "kind": kind, "edge": EDGE[kind][1], "releases": [h["key"] for h in hits],
                      "title": hits[0]["title"]},
           "asof": asof.isoformat(), "edges_closed": closed, "rolled_back": True, "ran_on": how,
           "store_unchanged": unchanged,
           "loses_every_route": [], "keeps_other_routes": [], "had_no_route": []}
    for g in games:
        b, a = before[g["key"]], after[g["key"]]
        row = {"key": g["key"], "title": g["title"], "year": g["year"], "routes_before": len(b), "routes_after": a}
        if not b:
            out["had_no_route"].append(row)
        elif not a:
            out["loses_every_route"].append(row)
        else:
            out["keeps_other_routes"].append(row)
    return out


def describe(res: dict) -> str:
    d = res["delist"]
    what = "listing on" if d["kind"] == "store" else "offer in"
    lines = [f"What if {d['title']} [{', '.join(d['releases'])}] lost its {what} {d['where']} on {res['asof']}?",
             f"(one transaction on the {res['ran_on']}: {res['edges_closed']} {d['edge']} edge(s) closed, routes "
             "re-run, rolled back; " + ("the store file is unchanged)" if res["store_unchanged"]
                                         else "WARNING: the store file's size or mtime changed)")]
    lose, keep = res["loses_every_route"], res["keeps_other_routes"]
    lines.append(f"Games that would lose every legal route ({len(lose)}):")
    lines += [f"  - {g['title']}" + (f" ({g['year']})" if g.get("year") else "") for g in lose] or ["  none"]
    lines.append(f"Games that keep other routes ({len(keep)}):")
    for g in keep:
        vias = sorted({f"{r['how']}: {r['via']}" for r in g["routes_after"]})
        year = f" ({g['year']})" if g.get("year") else ""
        lines.append(f"  - {g['title']}{year}: {len(g['routes_after'])} route(s) left, " + "; ".join(vias[:3])
                     + (" ..." if len(vias) > 3 else ""))
    if res["had_no_route"]:
        lines.append("Had no route on that date anyway: " + "; ".join(g["title"] for g in res["had_no_route"]))
    return "\n".join(lines)
