"""Audit the same-game links: which DERIVED_FROM {same: true} edges might be remakes (a different game)?

    python -I tools/audit_same_game.py [--store data/playable.rl]

For every same-game edge that is not a hand override (data/curated/same_game.yaml) it gathers three signals about the
derived work and prints the edges where any of them says "remake":
- Wikidata: the item is an instance of video game remake (Q4393107), or its description says remake;
- English Wikipedia: the article's first paragraph calls it a remake ("is a remake of", "a remake of", "remakes of"
  for a compilation) and does not call it a remaster or port in the same breath;
- the title: Re-Pac, Remake, Reimagined, Reborn, Rebirth, Reignited, Remade, Reloaded.
A flag is a question, not an answer: each flagged edge is read by hand, and the ones that are remakes go into
same_game.yaml with the publisher's or Wikipedia's wording as the source. Network: Wikipedia extracts (20 titles a
request, cached under data/raw/http/ by playable.harvest.common.get).
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import relate
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from playable.harvest import common  # noqa: E402
from playable.harvest.wikidata import claim_ids, description, entities, enwiki_title  # noqa: E402

REMAKE_CLASS = "Q4393107"  # video game remake
TITLE = re.compile(r"\b(re-?pac|remake|reimagined|reborn|rebirth|reignited|remade|reloaded)\b", re.I)
LEAD_REMAKE = re.compile(r"\b(is|was|as) an? (\w+ )?(\w+ )?remake\b|\bremakes of\b|\bremake of\b", re.I)
LEAD_REMASTER = re.compile(r"\b(remaster(ed)?|port|re-release|rerelease|enhanced version|high-definition)\b", re.I)


def leads(titles: list[str]) -> dict[str, str]:
    out = {}
    for i in range(0, len(titles), 20):
        batch = titles[i:i + 20]
        d = common.get("https://en.wikipedia.org/w/api.php", {
            "action": "query", "prop": "extracts", "exintro": "1", "explaintext": "1", "exlimit": "20",
            "redirects": "1", "titles": "|".join(batch), "format": "json", "formatversion": "2"}, min_interval=1.0)
        alias = {}
        for kind in ("normalized", "redirects"):
            for x in d["query"].get(kind, []):
                alias[x["to"]] = alias.get(x["from"], x["from"])
        for p in d["query"].get("pages", []):
            text = (p.get("extract") or "").split("\n")[0]
            out[alias.get(p["title"], p["title"])] = text
            out[p["title"]] = text
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--store", type=Path, default=ROOT / "data" / "playable.rl")
    ap.add_argument("--all", action="store_true", help="print every edge, not only the flagged ones")
    a = ap.parse_args(argv)
    overrides = {(o["work"], o["from_work"]) for o in
                 yaml.safe_load((ROOT / "data/curated/same_game.yaml").read_text(encoding="utf-8")) or []}
    c = relate.connect(str(a.store), read_only=True)
    rows = c.execute("""MATCH (a:Work)-[d:DERIVED_FROM {same: true}]->(b:Work)
                        RETURN a.key AS work, a.title AS title, b.key AS from_work, b.title AS from_title,
                               d.kind AS kind ORDER BY kind, title""").fetchall()
    c.close()
    rows = [dict(r) for r in rows if (r["work"], r["from_work"]) not in overrides]
    qids = sorted({r["work"] for r in rows if re.fullmatch(r"Q\d+", r["work"])})
    ents = entities(qids)
    titles = sorted({enwiki_title(ents[q]) for q in qids if q in ents and enwiki_title(ents[q])})
    lead = leads(titles)
    flagged = 0
    by_work: dict[str, list[dict]] = {}
    for r in rows:
        by_work.setdefault(r["work"], []).append(r)
    for w, rs in sorted(by_work.items(), key=lambda x: (x[1][0]["kind"], x[1][0]["title"])):
        e = ents.get(w, {})
        why = []
        if REMAKE_CLASS in claim_ids(e, "P31"):
            why.append("Wikidata class: video game remake")
        if re.search(r"\bremake", description(e), re.I):
            why.append(f"Wikidata description: {description(e)!r}")
        t = enwiki_title(e) if e else None
        ld = lead.get(t, "") if t else ""
        m = LEAD_REMAKE.search(ld)
        if m:
            sent = next((s for s in re.split(r"(?<=[.!?])\s+", ld) if LEAD_REMAKE.search(s)), "")
            why.append(f"enwiki lead{' (also says remaster/port)' if LEAD_REMASTER.search(sent) else ''}: "
                       f"{sent[:220]!r}")
        if TITLE.search(rs[0]["title"] or ""):
            why.append("title word")
        if why or a.all:
            flagged += bool(why)
            origs = "; ".join(f"{r['from_title']} [{r['from_work']}]" for r in rs[:4]) + (" ..." if len(rs) > 4 else "")
            print(f"- {rs[0]['kind']}: {rs[0]['title']} [{w}] -> {origs}" + (f"  (enwiki: {t})" if t else ""))
            for x in why:
                print(f"    * {x}")
    print(f"\n{len(by_work)} derived works on {len(rows)} same-game edges checked; {flagged} flagged.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
