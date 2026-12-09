"""Write the store's own counts into README.md, so the figures there cannot go stale.

    python -I tools/readme_stats.py           # rewrite every <!--s:NAME-->...<!--/s--> span in README.md
    python -I tools/readme_stats.py --check   # exit 1 if any span differs from the store (tests run this)

Every figure is read from data/playable.rl (opened read-only) and its file size; nothing is typed by hand.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import relate

ROOT = Path(__file__).resolve().parent.parent
README = ROOT / "README.md"
STORE = ROOT / "data" / "playable.rl"
SPAN = re.compile(r"<!--s:([a-z_]+)-->(.*?)<!--/s-->")


def k(n: int) -> str:
    """29688 -> "29.7k"; under 10,000 with a thousands comma."""
    return f"{n / 1000:.1f}k" if n >= 10000 else f"{n:,}"


def stats() -> dict[str, str]:
    c = relate.connect(str(STORE), read_only=True)
    one = lambda q: c.execute(q).fetchall()[0]["n"]  # noqa: E731
    labels = {r["l"]: r["n"] for r in c.execute("MATCH (n) RETURN labels(n)[0] AS l, count(*) AS n").fetchall()}
    rels = one("MATCH ()-[r]->() RETURN count(*) AS n")
    dated = one("MATCH ()-[r]->() WHERE (r.from IS NOT NULL AND coalesce(r.from_is_harvest_day, false) = false) "
                "OR (r.until IS NOT NULL AND coalesce(r.until_is_harvest_day, false) = false) RETURN count(*) AS n")
    checked = one("MATCH (:Store)-[:SELLS|NOT_LISTED]->(x:Release) RETURN count(DISTINCT x) AS n")
    c.close()
    return {
        "works": k(labels.get("Work", 0)),
        "releases": k(labels.get("Release", 0)),
        "platforms": str(labels.get("Platform", 0)),
        "services": str(labels.get("Service", 0)),
        "stores": str(labels.get("Store", 0)),
        "rels": k(rels),
        "dated": k(dated),
        "checked": k(checked),
        "mb": f"{STORE.stat().st_size / 1e6:.1f} MB",
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args(argv)
    s = stats()
    text = README.read_text(encoding="utf-8")
    unknown = sorted({m.group(1) for m in SPAN.finditer(text)} - set(s))
    if unknown:
        print("README names unknown figures:", ", ".join(unknown))
        return 1
    new = SPAN.sub(lambda m: f"<!--s:{m.group(1)}-->{s[m.group(1)]}<!--/s-->", text)
    if a.check:
        stale = [f"{m.group(1)}: README {m.group(2)!r}, store {s[m.group(1)]!r}" for m in SPAN.finditer(text)
                 if m.group(2) != s[m.group(1)]]
        print("\n".join(stale) if stale else f"README figures match the store ({len(SPAN.findall(text))} spans)")
        return 1 if stale else 0
    if new != text:
        README.write_text(new, encoding="utf-8", newline="\n")
    print(s)
    return 0


if __name__ == "__main__":
    sys.exit(main())
