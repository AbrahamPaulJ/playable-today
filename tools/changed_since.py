"""What changed since the VGHF / SPN survey date: games that lost every legal route, and games that came back.

    python -I tools/changed_since.py     # about 6 minutes; writes eval/changed-since.json and eval/changed-since.md

One statement, queries/changed-since.cypher (generated from routes.cypher by tools/gen_queries.py), runs the route
query for every game in the store on two dates, 2023-04-15 (the survey date) and 2026-12-11, for an owner of every
console current on each date and every subscription tier, as playable.eval does. Then, in Python, for each game it
calls lost:
- "dated" when at least one of its 2023 routes ended on a known date (a subscription's leaving date, a dated
  delisting), "undated" when every 2023 route rests on a listing we only ever saw already gone (the end date is our
  first harvest day, or a "(delisted:" source without a date), so it may have ended before 2023;
- "Antstream-only" when every 2023 route was Antstream Arcade, whose end dates are inferred from Internet Archive
  snapshots of its games list (playable.harvest.antstream), checked separately in eval/lost-check/.
"Came back" is reported against the survey's own labels (games it found out of print), because store-wide a start
date can be our first harvest day rather than a real arrival; that list must equal playable.eval's
came_back_since_survey, and tests/test_changed_since.py checks it does.
"""
from __future__ import annotations

import csv
import json
import re
import sys
import time
from collections import Counter
from pathlib import Path

import relate

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from playable.eval import owner  # noqa: E402

STORE = ROOT / "data" / "playable.rl"
QUERY = ROOT / "queries" / "changed-since.cypher"
OUT = ROOT / "eval" / "changed-since"
UNCHECKED = "buy (listing not checked)"
END = """MATCH (st:Store)-[s:SELLS]->(r:Release) WHERE r.title = $release AND st.name = $via
RETURN coalesce(s.until_is_harvest_day, false) AS harvest_day"""


def params() -> dict:
    return json.loads(re.search(r"// params: (\{.*\})", QUERY.read_text(encoding="utf-8")).group(1))


def run(c, works: list[str] | None) -> list[dict]:
    p = params()
    p["works"] = works
    return c.execute(QUERY.read_text(encoding="utf-8"), p).fetchall()


def survey_works(c) -> dict[str, list[tuple[str, str]]]:
    """The survey's evaluated games (playable.eval's filter): work -> [(sheet, label)]."""
    in_graph = {r["k"] for r in c.execute("MATCH (w:Work) RETURN w.key AS k").fetchall()}
    out: dict[str, list[tuple[str, str]]] = {}
    for r in csv.DictReader((ROOT / "data/sources/vghf/labels.csv").open(encoding="utf-8")):
        w, lab = (r.get("work") or "").strip(), (r.get("available") or "").strip().upper()
        if lab not in ("Y", "N") or w not in in_graph or (r.get("work_flag") or "").strip() == "date":
            continue
        if (r.get("forthcoming") or "").strip().lower() in ("1", "true", "yes", "y"):
            continue
        out.setdefault(w, []).append((r["sheet"], lab))
    return out


def describe_lost(c, g: dict, then: str) -> dict:
    routes = [x for x in c.execute((ROOT / "queries/routes.cypher").read_text(encoding="utf-8"),
                                   {"work": g["work"], "owned": owner(then), "asof": then}).fetchall()
              if not x["how"].startswith("your copy") and x["how"] != UNCHECKED]
    undated = []
    for x in routes:
        hd = x["how"] == "buy" and any(e["harvest_day"] for e in c.execute(END, {"release": x["release"],
                                                                                  "via": x["via"]}).fetchall())
        undated.append(hd or "(delisted:" in " ".join(str(s) for s in (x.get("sources") or [])))
    vias = sorted({x["via"].split(" > ")[0] for x in routes})
    return {"work": g["work"], "title": g["title"], "year": g["year"], "via_2023": vias,
            "kind": "subscription" if all(x["how"] == "subscription" for x in routes) else "buy",
            "dated": not all(undated), "antstream_only": vias == ["Antstream Arcade"]}


def main() -> int:
    c = relate.connect(str(STORE), read_only=True)
    p = params()
    t0 = time.time()
    rows = run(c, None)
    secs = round(time.time() - t0)
    lost = [describe_lost(c, g, p["then"]) for g in rows if g["change"] == "lost"]
    sw = survey_works(c)
    srows = run(c, sorted(sw))
    back = sorted({(r["work"], s) for r in srows if r["change"] == "came back" for s, lab in sw[r["work"]] if lab == "N"})
    slost = sorted({(r["work"], s) for r in srows if r["change"] == "lost" for s, lab in sw[r["work"]] if lab == "Y"})
    core = ("Historical games", "PlayStation 2")
    dated = [g for g in lost if g["dated"]]
    res = {
        "then": p["then"], "now": p["now"], "statement_seconds_store_wide": secs, "works_in_store": len(
            c.execute("MATCH (w:Work) RETURN w.key AS k").fetchall()),
        "lost": {"total": len(lost), "dated": len(dated), "undated": len(lost) - len(dated),
                 "dated_antstream_only": sum(g["antstream_only"] for g in dated),
                 "dated_other": sum(not g["antstream_only"] for g in dated),
                 "dated_other_subscription_only": sum(not g["antstream_only"] and g["kind"] == "subscription"
                                                      for g in dated),
                 "dated_other_buy": sum(not g["antstream_only"] and g["kind"] == "buy" for g in dated),
                 "dated_other_by_route": Counter(" + ".join(g["via_2023"]) for g in dated
                                                 if not g["antstream_only"]).most_common()},
        "survey": {"works": len(sw), "came_back": len(back), "came_back_core": sum(s in core for _, s in back),
                   "lost": len(slost), "lost_core": sum(s in core for _, s in slost)},
        "lost_games": sorted(lost, key=lambda g: (not g["dated"], g["antstream_only"], g["title"])),
        "survey_came_back": [{"work": w, "sheet": s} for w, s in back],
        "survey_lost": [{"work": w, "sheet": s} for w, s in slost],
    }
    OUT.with_suffix(".json").write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n", encoding="utf-8",
                                        newline="\n")
    L = res["lost"]
    md = [f"# What changed since the survey date ({p['then']} to {p['now']})", "",
          "Generated by `tools/changed_since.py` from one statement, "
          "[`queries/changed-since.cypher`](../queries/changed-since.cypher); do not edit by hand.", "",
          f"**Lost every legal route** (store-wide, {res['works_in_store']} games; statement {secs} s): {L['total']} games; "
          f"{L['dated']} with a dated end, {L['undated']} resting only on listings we saw already gone (end date unknown).",
          f"Of the dated: {L['dated_other']} through stores and the big subscriptions ({L['dated_other_subscription_only']} "
          f"subscription-only, {L['dated_other_buy']} sold), {L['dated_antstream_only']} Antstream-only "
          "(end dates inferred from archived snapshots of its games list).",
          "A spot check is in [`lost-check/check.md`](lost-check/check.md).", "",
          f"**Against the survey's own labels** ({res['survey']['works']} evaluated games): "
          f"{res['survey']['came_back']} the survey found out of print have a legal route today "
          f"({res['survey']['came_back_core']} on the whole-game sheets); {res['survey']['lost']} it found in release have "
          f"none today ({res['survey']['lost_core']} on the whole-game sheets).", "",
          "| Dated, not Antstream: 2023 route | Games |", "|---|---|"]
    md += [f"| {k} | {v} |" for k, v in L["dated_other_by_route"]]
    md += ["", "| Lost game | Year | 2023 route | Dated end | Antstream-only |", "|---|---|---|---|---|"]
    md += [f"| {g['title']} | {g['year'] or ''} | {' + '.join(g['via_2023'])} | {'yes' if g['dated'] else 'no'} | "
           f"{'yes' if g['antstream_only'] else ''} |" for g in res["lost_games"]]
    OUT.with_suffix(".md").write_text("\n".join(md) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({k: res[k] for k in ("lost", "survey", "statement_seconds_store_wide")}, indent=1)[:1500])
    return 0


if __name__ == "__main__":
    sys.exit(main())
