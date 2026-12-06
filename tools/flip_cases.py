"""The demo flips: run each against the Python store and write web/test/cases.json (the browser must match it).

    python -I tools/flip_cases.py [--store data/playable.rl]            # rewrite web/test/cases.json
    python -I tools/flip_cases.py --check [--store data/playable.rl]    # CI: fail if any flip changed
    python -I tools/flip_cases.py --store A.rl --against B.rl            # nightly: two stores give the same answers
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
    ("Turtles in Time, PS5 (only inside the Cowabunga Collection)", "Q2297364", ["ps5"], "2026-12-07"),
    ("MGS3, PS5 (Master Collection or the Delta remake)", "Q247935", ["ps5"], "2026-12-07"),
    ("Halo CE, Xbox Series + Game Pass Ultimate", "Q276217", ["xboxseries", "gamepass-ultimate"], "2026-12-07"),
    ("Red Dead Redemption, PS5, survey day 2023", "Q548203", ["ps5"], "2023-04-15"),
    ("Red Dead Redemption, PS5, today", "Q548203", ["ps5"], "2026-12-07"),
]

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--store", default=str(ROOT / "data" / "playable.rl"))
    ap.add_argument("--check", action="store_true"); ap.add_argument("--against", default=None); a = ap.parse_args()
    q = (ROOT / "queries" / "routes.cypher").read_text(encoding="utf-8")
    c = relate.connect(a.store, read_only=True)
    out = []
    for name, work, owned, asof in CASES:
        rows = c.execute(q, {"work": work, "owned": owned, "asof": asof}).fetchall()
        out.append({"name": name, "work": work, "owned": owned, "asof": asof,
                    "expect": sorted(f"{r['how']} | {r['release']} | {r['device']}" for r in rows)})
        print(f"{len(rows)} route(s)  {name}")
    path = ROOT / "web" / "test" / "cases.json"
    if a.against:
        c2 = relate.connect(a.against, read_only=True)
        bad = [o["name"] for o, (name, work, owned, asof) in zip(out, CASES)
               if o["expect"] != sorted(f"{r['how']} | {r['release']} | {r['device']}"
                                        for r in c2.execute(q, {"work": work, "owned": owned, "asof": asof}).fetchall())]
        for b in bad:
            print(f"DIFFERS from {a.against}: {b}")
        return 1 if bad else 0
    if a.check:
        want = {c["name"]: c["expect"] for c in json.loads(path.read_text(encoding="utf-8"))}
        bad = [o["name"] for o in out if want.get(o["name"]) != o["expect"]]
        for b in bad:
            print(f"CHANGED: {b}")
        return 1 if bad else 0
    path.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    return 0

if __name__ == "__main__":
    sys.exit(main())
