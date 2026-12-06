"""Pack a Relate directory store into the browser's OPFS layout, so the page opens a ready-made store.

    RELATE_SNAPSHOT_FORMAT=json python -m playable.build --out build/webstore      # a directory store, JSON snapshot
    python tools/opfs_pack.py build/webstore web/public/data/store                # -> catalog + slot-NN files

Relate's WASM build keeps an `opfs://<name>` store as one `catalog` file plus slot files under
`relate/<name>/` in the origin-private file system. The catalog maps each file of an ordinary directory store
(manifest.json, graph.json, wal/*.log, .relate/schema/schema.cypher) to a slot:

    b"MDBOPF01" | u32 version = 1 | u32 count | count x (u32 slot, u32 path length, path utf-8) | u32 crc32(all before)

(little-endian; read off a store the WASM build wrote, and checked by opening the packed store with relate-wasm).
The page copies these files into OPFS and calls RelateDb.open('opfs://playable', true): no Cypher replay.
"""
import json
import struct
import sys
import zlib
from pathlib import Path

SLOTS = 64
SKIP = {".relate.lock", ".relate.writer"}


def pack(src: Path, out: Path) -> list[dict]:
    files = sorted(p for p in src.rglob("*") if p.is_file() and p.name not in SKIP)
    if len(files) > SLOTS:
        raise SystemExit(f"{len(files)} files, OPFS has {SLOTS} slots")
    if not (src / "manifest.json").exists() or json.loads((src / "manifest.json").read_text())["codec"] != "json":
        raise SystemExit("not a JSON-codec directory store: build with RELATE_SNAPSHOT_FORMAT=json")
    out.mkdir(parents=True, exist_ok=True)
    for old in [*out.glob("slot-*"), *out.glob("catalog*")]:
        old.unlink()
    body = bytearray(b"MDBOPF01") + struct.pack("<II", 1, len(files))
    listing = []
    for slot, f in enumerate(files):
        rel = f.relative_to(src).as_posix()
        name = rel.encode("utf-8")
        body += struct.pack("<II", slot, len(name)) + name
        data = f.read_bytes()
        # Served with an extension so static hosts compress the JSON snapshot; the page drops it when writing to OPFS.
        served = f"slot-{slot:02d}" + (".json" if rel.endswith(".json") else ".bin")
        (out / served).write_bytes(data)
        listing.append({"opfs": f"slot-{slot:02d}", "served": served, "path": rel, "bytes": len(data)})
    body += struct.pack("<I", zlib.crc32(bytes(body)))
    (out / "catalog.bin").write_bytes(bytes(body))
    listing.insert(0, {"opfs": "catalog", "served": "catalog.bin", "path": "(catalog)", "bytes": len(body)})
    return listing


if __name__ == "__main__":
    for x in pack(Path(sys.argv[1]), Path(sys.argv[2])):
        print(f"{x['served']:<16} {x['bytes']:>10}  {x['path']}")
