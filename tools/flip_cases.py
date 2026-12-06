"""The demo flips: run each against the Python store and write web/test/cases.json (the browser must match it).

    python -I tools/flip_cases.py [--store data/playable.rl]
"""
import argparse, json, sys
from pathlib import Path
import relate

ROOT = Path(__file__).resolve().parents[1]
CASES = [
    ("Sunshine, Switch 1, Dec 2020 (in 3D All-Stars)", "Q639955", ["switch", "nso-expansion"], "2020-12-01"),
    ("Sunshine, Switch 1, Jan 2022 (delisted)", "Q639955", ["switch", "nso-expansion"], "2022-01-01"),
    ("Sunshine, Switch 2 + Expansion, today", "Q639955", ["switch2", "nso-expansion"], "2026-12-07"),
    ("F-Zero GX, Switch 1 + Expansion", "Q1940315", ["switch", "nso-expansion"], "2026-12-07"),
    ("F-Zero GX, Switch 2 + Expansion", "Q1940315", ["switch2", "nso-expansion"], "2026-12-07"),
    ("Jak and Daxter, PS5", "Q1784103", ["ps5"], "2026-12-07"),
    ("Demon's Souls, PS5 + Premium", "Q1153708", ["ps5", "psplus-premium"], "2026-12-07"),
]

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--store", default=str(ROOT / "data" / "playable.rl")); a = ap.parse_args()
    q = (ROOT / "queries" / "routes.cypher").read_text(encoding="utf-8")
    c = relate.connect(a.store)
    out = []
    for name, work, owned, asof in CASES:
        rows = c.execute(q, {"work": work, "owned": owned, "asof": asof}).fetchall()
        out.append({"name": name, "work": work, "owned": owned, "asof": asof,
                    "expect": sorted(f"{r['how']} | {r['release']} | {r['device']}" for r in rows)})
        print(f"{len(rows)} route(s)  {name}")
    (ROOT / "web" / "test" / "cases.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    return 0

if __name__ == "__main__":
    sys.exit(main())
