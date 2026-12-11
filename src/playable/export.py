"""Ship the Relate store to the browser as a ready-made OPFS store (no Cypher replay on the page).

    python -I -m playable.export            # -> web/public/store/{catalog,slot-NN,files.json} + web/public/meta.json

Relate's WASM build opens `opfs://<name>` stores: an ordinary directory store's files laid out as slots in the
browser's origin-private file system. So we build the same graph as a directory store with a JSON snapshot (the
codec the WASM build reads), pack it with tools/opfs_pack.py, and the page copies the files into OPFS and calls
`RelateDb.open('opfs://playable-<version>', true)`. Replaying the graph with CREATE statements in WASM took over two
minutes for this graph; opening the packed store takes seconds.

The browser store leaves out releases no route can use: a release with no store listing (live, delisted or searched
for), no subscription offer, no backward compatibility, and no console whose own store we check (a GameCube disc of a game
that lives on elsewhere, or a PC release that neither Steam nor GOG lists). Every buy and subscription branch in
queries/routes.cypher needs at least one of those, so those answers are the same (CI checks it), and the store opens
several times faster. The one difference: "your copy (on its own console)" is only shown on the page for a retired
console's release that a store listed; the CLI and MCP also show it for an unlisted cartridge or disc. The second: the
version note (queries/versions.cypher, "Versions: Super NES (original); ports: ...") is in the CLI and MCP answers only,
because it reads original and port releases this store leaves out (keeping them would add about 26,000 releases). Every
game is kept, so a search still finds a game with no route. The CLI store (data/playable.rl) keeps everything.

meta.json carries what the page shows before its first query: counts, platforms, services and their tiers.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PART_BYTES = 16 * 1024 * 1024
sys.path.insert(0, str(ROOT / "tools"))


def plain(v):
    if isinstance(v, (dt.date, dt.datetime)):
        return v.isoformat()[:10]
    return v


def meta(conn) -> dict:
    q = lambda s: [{k: plain(v) for k, v in r.items()} for r in conn.execute(s).fetchall()]
    one = lambda s: conn.execute(s).fetchall()[0]["n"]
    return {
        "generated": dt.date.today().isoformat(),
        "nodes": one("MATCH (n) RETURN count(n) AS n"),
        "rels": one("MATCH ()-[r]->() RETURN count(r) AS n"),
        "works": one("MATCH (n:Work) RETURN count(n) AS n"),
        "platforms": q("MATCH (n:Platform) RETURN n.id AS id, n.name AS name, n.current AS current, n.released AS released ORDER BY id"),
        "services": q("MATCH (n:Service) OPTIONAL MATCH (n)-[:INCLUDES_TIER]->(b:Service) "
                      "RETURN n.id AS id, n.name AS name, n.source AS source, collect(b.id) AS includes ORDER BY id"),
        "stores": q("MATCH (n:Store) RETURN n.id AS id, n.name AS name ORDER BY id"),
        # A route is a streaming route when its release key starts with `stream:` (rows carry title and kind).
        "stream_releases": [f"{r['t']}|{r['k']}" for r in q(
            "MATCH (r:Release) WHERE r.key STARTS WITH 'stream:' RETURN DISTINCT r.title AS t, r.kind AS k")],
    }


UNUSABLE = """MATCH (r:Release)
WHERE NOT EXISTS { (r)<-[:SELLS|OFFERS|NOT_LISTED]-() }
  AND NOT EXISTS { (r)-[:RUNS_ON {mode: 'bc'}]->() }
  AND NOT EXISTS { (r)-[:RUNS_ON]->(:Platform)<-[:SHOP_FOR]-(:Store) }
DETACH DELETE r
RETURN count(*) AS n"""


def export(out: Path, sources: Path | None = None) -> dict:
    os.environ["RELATE_SNAPSHOT_FORMAT"] = "json"  # the WASM build reads JSON snapshots
    import relate

    from opfs_pack import pack
    from playable.build import SOURCES, build

    tmp = Path(tempfile.mkdtemp(prefix="playable-webstore-"))
    try:
        store = tmp / "store"
        counts = build(store, sources or SOURCES)
        conn = relate.connect(str(store))
        pruned = conn.execute(UNUSABLE).fetchall()[0]["n"]
        conn.commit()
        m = meta(conn)
        m["pruned_releases"] = pruned
        conn.close()
        if out.exists():
            shutil.rmtree(out)
        listing = pack(store, out / "store")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    h = hashlib.sha1()
    for x in sorted((out / "store").iterdir()):
        h.update(x.name.encode())
        h.update(x.read_bytes())
    files = []
    for x in listing:
        f = {"served": x["served"], "opfs": x["opfs"], "bytes": x["bytes"]}
        if x["bytes"] > PART_BYTES:  # static hosts cap file size (Cloudflare: 25 MiB), so serve it in parts
            whole = out / "store" / x["served"]
            data = whole.read_bytes()
            f["parts"] = []
            for i in range(0, len(data), PART_BYTES):
                name = f"{x['served'].rsplit('.', 1)[0]}.part{i // PART_BYTES}.json"  # .json: hosts compress it
                (out / "store" / name).write_bytes(data[i:i + PART_BYTES])
                f["parts"].append(name)
            whole.unlink()
        files.append(f)
    m["store"] = {"name": f"playable-{h.hexdigest()[:10]}", "files": files,
                  "bytes": sum(x["bytes"] for x in listing), "build": counts}
    (out / "meta.json").write_text(json.dumps(m, indent=1, ensure_ascii=False), encoding="utf-8")
    return m


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=ROOT / "web" / "public" / "data")
    ap.add_argument("--sources", type=Path, default=None)
    a = ap.parse_args(argv)
    m = export(a.out, a.sources)
    print(f"{a.out}: store {m['store']['name']} ({m['store']['bytes'] / 1e6:.1f} MB), "
          f"{m['nodes']} nodes, {m['rels']} relationships")
    return 0


if __name__ == "__main__":
    sys.exit(main())
