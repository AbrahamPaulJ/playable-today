"""Evaluate the graph against the VGHF / SPN survey (games labelled available or not, as of 2023-04-15).

    python -I -m playable.eval                  # writes eval/results.json and eval/report.md

For every labelled game that maps to a Wikidata item in the graph, we ask the route query, as of the survey date, for
an owner of every then-current console and every subscription tier: "is there any legal way to get this today?"
Two answers are compared with the survey's label:

- **direct**: only the game itself, sold as itself (no compilation, no derived work, no subscription, no emulated
  re-release). This is what a flat "platforms + store IDs" table gives.
- **graph**: every route the walk finds.

The survey counts compilations, subscriptions and emulated re-releases as "in release" but not remakes, so remakes are
excluded from the graph's answer here. Caveats are written into the report, not hidden.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import relate
import yaml

ROOT = Path(__file__).resolve().parents[2]
SURVEY_DATE = "2023-04-15"
TODAY = dt.date.today().isoformat()


def owner(asof: str) -> list[str]:
    plats = yaml.safe_load((ROOT / "data/curated/platforms.yaml").read_text(encoding="utf-8"))["platforms"]
    svcs = yaml.safe_load((ROOT / "data/curated/services.yaml").read_text(encoding="utf-8"))["services"]
    d = dt.date.fromisoformat(asof)
    hw = [k for k, v in plats.items() if v.get("current") and (not v.get("released") or v["released"] <= d)]
    return hw + list(svcs)


UNCHECKED = "buy (listing not checked)"
# Sheets whose games are whole works, like Wikidata items. The platform sheets (Game Boy, GBC, GBA, C64) ask about one
# platform's version, which Wikidata folds into the same item as every other version.
CORE_SHEETS = ("Historical games", "PlayStation 2")


def classify(r: dict) -> str:
    """The kind of hop that made this route possible."""
    kinds = [k for k in (r.get("chain_kinds") or []) if k]
    if r["how"] == "subscription":
        base = "subscription"
    elif "compilation" in kinds:
        base = "compilation"
    elif kinds:
        base = "derived:" + kinds[-1]
    elif (r.get("release_kind") or "") == "emulated":
        base = "emulated re-release"
    else:
        base = "direct"
    return f"unchecked {base}" if r["how"] == UNCHECKED else base


def evaluate(store: Path, labels_csv: Path) -> dict:
    q = (ROOT / "queries/routes.cypher").read_text(encoding="utf-8")
    c = relate.connect(str(store), read_only=True)
    in_graph = {r["k"] for r in c.execute("MATCH (w:Work) RETURN w.key AS k").fetchall()}
    rows = list(csv.DictReader(labels_csv.open(encoding="utf-8")))
    then, now = owner(SURVEY_DATE), owner(TODAY)

    per = []
    skipped = Counter()
    for r in rows:
        lab = (r.get("available") or "").strip().upper()
        w = (r.get("work") or "").strip()
        if lab not in ("Y", "N") or not w or w not in in_graph:
            continue
        if (r.get("work_flag") or "").strip() == "date":  # Wikidata item dated 5+ years after the game: a wrong match
            skipped["wrong Wikidata match (date)"] += 1
            continue
        if (r.get("forthcoming") or "").strip().lower() in ("1", "true", "yes", "y"):  # not out yet on the survey date
            skipped["forthcoming at the survey date"] += 1
            continue
        routes_then = [x for x in c.execute(q, {"work": w, "owned": then, "asof": SURVEY_DATE}).fetchall()
                       if not x["how"].startswith("your copy")]
        routes_now = [x for x in c.execute(q, {"work": w, "owned": now, "asof": TODAY}).fetchall()
                      if not x["how"].startswith("your copy")]
        kinds_then = sorted({classify(x) for x in routes_then})
        checked_then = [k for k in kinds_then if not k.startswith("unchecked")]
        # A store listing found delisted on the day we checked, with no delisting date: it may or may not have been
        # on sale on the survey date. Routes that rest only on such listings are "undated".
        dated_then = [x for x in routes_then if x["how"] != UNCHECKED
                      and not any("(delisted:" in str(s_) for s_ in x["sources"])]
        per.append({
            "sheet": r["sheet"], "title": r["title"], "work": w, "label": lab,
            "direct": "direct" in kinds_then, "graph": bool(checked_then), "graph_all": bool(kinds_then),
            "graph_dated": bool(dated_then),
            "kinds": kinds_then,
            "now": sorted({classify(x) for x in routes_now if not classify(x).startswith("unchecked")}),
        })
    c.close()

    def score(pred_key: str, subset: list[dict]) -> dict:
        tp = sum(1 for p in subset if p[pred_key] and p["label"] == "Y")
        fp = sum(1 for p in subset if p[pred_key] and p["label"] == "N")
        fn = sum(1 for p in subset if not p[pred_key] and p["label"] == "Y")
        tn = sum(1 for p in subset if not p[pred_key] and p["label"] == "N")
        prec = tp / (tp + fp) if tp + fp else None
        rec = tp / (tp + fn) if tp + fn else None
        return {"tp": tp, "fp": fp, "fn": fn, "tn": tn, "precision": prec, "recall": rec}

    sheets = sorted({p["sheet"] for p in per})
    core = [p for p in per if p["sheet"] in CORE_SHEETS]
    result = {
        "survey_date": SURVEY_DATE, "today": TODAY, "labelled_rows": len(rows), "evaluated": len(per),
        "skipped": dict(skipped),
        "overall": {"direct": score("direct", per), "graph": score("graph", per), "graph_all": score("graph_all", per),
                    "graph_dated": score("graph_dated", per)},
        "core": {"n": len(core), "direct": score("direct", core), "graph": score("graph", core),
                 "graph_all": score("graph_all", core), "graph_dated": score("graph_dated", core)},
        "by_sheet": {s: {"n": sum(1 for p in per if p["sheet"] == s),
                         "direct": score("direct", [p for p in per if p["sheet"] == s]),
                         "graph": score("graph", [p for p in per if p["sheet"] == s])} for s in sheets},
        "found_only_by_a_hop": Counter(k for p in per if p["graph"] and not p["direct"] and p["label"] == "Y"
                                       for k in p["kinds"] if k != "direct" and not k.startswith("unchecked")),
        "came_back_since_survey": [{"title": p["title"], "work": p["work"], "sheet": p["sheet"], "via": p["now"]}
                                   for p in per if p["label"] == "N" and p["now"] and not p["graph"]],
        "graph_says_yes_survey_says_no": [{"title": p["title"], "work": p["work"], "via": p["kinds"]}
                                          for p in per if p["graph"] and p["label"] == "N"],
        "missed": [{"title": p["title"], "work": p["work"], "sheet": p["sheet"]}
                   for p in per if not p["graph"] and p["label"] == "Y"],
    }
    return result


def report(res: dict) -> str:
    def pct(x):
        return "n/a" if x is None else f"{100 * x:.0f}%"

    def row(label, m):
        return (f"| {label} | {pct(m['recall'])} | {pct(m['precision'])} | {m['tp']} | {m['fp']} | {m['fn']} | {m['tn']} |")

    def table(block):
        return ["| Answer | Recall (survey Y found) | Precision | TP | FP | FN | TN |", "|---|---|---|---|---|---|---|",
                row("Direct lookup (the game sold as itself)", block["direct"]),
                row("**Graph walk** (checked routes; same-game links only, remakes excluded)", block["graph"]),
                row("Graph walk, without listings delisted at an unknown date", block["graph_dated"]),
                row("Graph walk + console listings not checked", block["graph_all"])]

    c, o = res["core"], res["overall"]
    lines = [
        "# Evaluation against the VGHF / SPN survey", "",
        f"Survey labels are as of **{res['survey_date']}**; we replay the graph as of that date for an owner of every",
        "then-current console and every subscription tier, and ask: is there any legal way to get this game?",
        f"{res['evaluated']} of {res['labelled_rows']} labelled games map to a Wikidata item in our graph and are evaluated.", "",
        f"## Headline: whole-game sheets (Historical games + PlayStation 2, n = {c['n']})", "",
        *table(c), "",
        "## All sheets", "", *table(o), "",
        "## Survey-available games found only through a hop", "",
    ]
    for k, n in sorted(res["found_only_by_a_hop"].items(), key=lambda x: -x[1]):
        lines.append(f"- {k}: {n}")
    lines += ["", "## By sheet", "", "| Sheet | n | Direct recall | Graph recall | Graph precision |", "|---|---|---|---|---|"]
    for s_, v in res["by_sheet"].items():
        lines.append(f"| {s_} | {v['n']} | {pct(v['direct']['recall'])} | {pct(v['graph']['recall'])} | {pct(v['graph']['precision'])} |")
    cb = res["came_back_since_survey"]
    core_cb = [x for x in cb if x["sheet"] in CORE_SHEETS]
    lines += ["", f"## Came back since the survey: {len(core_cb)} on the whole-game sheets", "",
              f"({len(cb) - len(core_cb)} more on the platform sheets, where a route may be a different version of the game.)", ""]
    for x in core_cb + [x for x in cb if x["sheet"] not in CORE_SHEETS][:10]:
        lines.append(f"- {x['title']} ({x['sheet']}): {', '.join(x['via'])}")
    lines += ["", "## Where the graph disagrees with the survey", "",
              f"- Graph says available, survey says not: {len(res['graph_says_yes_survey_says_no'])} (listed in results.json)",
              f"- Survey says available, graph finds nothing: {len(res['missed'])} (listed in results.json)",
              "", "## Caveats", "",
              "- **Platform sheets measure version conflation.** The Game Boy, Game Boy Color, Game Boy Advance and Commodore 64",
              "  sheets ask whether *that platform's version* is available. Wikidata keeps one item for every version of a game",
              "  (Donkey Kong Country on SNES and on GBA are one item), so the SNES original on Nintendo Switch Online counts",
              "  for the GBA port. That is why their precision is low; the headline uses the whole-game sheets.",
              "- Store listings without a known start date are treated as on sale since forever; delistings that no source",
              "  dates are invisible before the day we checked, so the 2023 replay can overstate availability. Steam/GOG",
              "  listings we found delisted, with no date, are shown with and without.",
              "- Games whose MobyGames ID has no Wikidata item, or whose item is not in the graph, are not evaluated.",
              "- The survey records one route per available game; we only check that some route exists."]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--store", type=Path, default=ROOT / "data/playable.rl")
    ap.add_argument("--labels", type=Path, default=ROOT / "data/sources/vghf/labels.csv")
    ap.add_argument("--out", type=Path, default=ROOT / "eval")
    a = ap.parse_args(argv)
    res = evaluate(a.store, a.labels)
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "results.json").write_text(json.dumps(res, indent=1, default=str, ensure_ascii=False), encoding="utf-8")
    (a.out / "report.md").write_text(report(res), encoding="utf-8")
    print(report(res))
    return 0


if __name__ == "__main__":
    sys.exit(main())
