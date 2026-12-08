"""Improvement loop: re-run the graph on every question of eval runs 1-3 against a store, score yes/no.

    python -I eval/iterate.py [--store data/playable.rl] [--show]

NOT an evaluation: these questions were all seen while fixing the data, so these numbers measure progress, not
accuracy on new games (only a fresh pre-registered run can do that). The committed graph answers, truths and reports
of each run are not touched.

For each single question: the graph says playable if it has any route (the asker owns no copy, as in the runs), and
that is compared with the run's hand-adjudicated truth (`truth.json`; questions without a settled truth are skipped).
Run 3's list questions are scored per game. Routes that differ from the run's committed `graph_answers.json` are listed
(new ones need a hand check: the truth only covers routes someone named before).
"""
from __future__ import annotations

import argparse
import datetime as dt
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "src"))

# Web-search arms on the same questions (each run's report.md), for reference.
REFERENCE = {
    "agents": {"gpt-web": "36/39", "claude-web": "37/39"},
    "agents2": {"gpt-web": "50/51", "claude-web": "51/51"},
    "agents3": {"gpt-web": "55/55 single, 66/70 list games", "claude-web": "51/55 single, 69/70 list games"},
}


def load_run1():
    spec = importlib.util.spec_from_file_location("run1_iter", HERE / "agents" / "run.py")
    m = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(HERE / "agents"))
    spec.loader.exec_module(m)
    return m


def key(r: dict) -> str:
    return f"{r['how']} | {r['via']} | {r['device']} | {r['release']}"


def truths(run: str) -> dict:
    t = json.loads((HERE / run / "truth.json").read_text(encoding="utf-8"))
    return t["items"] if "items" in t else t


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--store", default=str(ROOT / "data" / "playable.rl"))
    ap.add_argument("--show", action="store_true", help="print every wrong answer and every changed route")
    a = ap.parse_args(argv)
    import relate
    run1 = load_run1()
    run1.ROUTES_Q = None
    today1 = run1.TODAY
    conn = relate.connect(a.store, read_only=True)
    total_ok = total_n = 0
    out = {}
    try:
        for run in ("agents", "agents2", "agents3"):
            qs = json.loads((HERE / run / "questions.json").read_text(encoding="utf-8"))["questions"]
            truth = truths(run)
            old = json.loads((HERE / run / "graph_answers.json").read_text(encoding="utf-8"))
            ok = n = 0
            wrong, changed = [], []
            for q in qs:
                run1.TODAY = q.get("asof") or today1
                games = q["games"] if q.get("kind") == "list" else [{"work": q["work"], "title": q["title"]}]
                for i, g in enumerate(games, 1):
                    qid = f"{q['id']}.{i}" if q.get("kind") == "list" else q["id"]
                    routes = run1.graph_routes(conn, g["work"], q["owned_ids"])
                    said = bool(routes)
                    tr = truth.get(qid, {})
                    if tr.get("playable_now") is not None:
                        n += 1
                        if said == tr["playable_now"]:
                            ok += 1
                        else:
                            wrong.append(f"{qid} {g['title']} as of {run1.TODAY}: graph {'yes' if said else 'no'}, truth "
                                         f"{'yes' if tr['playable_now'] else 'no'}")
                    prev = old.get(q["id"], {})
                    if q.get("kind") == "list":
                        prev = next((x for x in prev.get("games", []) if x["work"] == g["work"]), {})
                    before = {key(r) for r in prev.get("routes", [])}
                    now = {key(r) for r in routes}
                    changed += [f"{qid} + {r}" for r in sorted(now - before)] + [f"{qid} - {r}" for r in sorted(before - now)]
            out[run] = {"ok": ok, "n": n, "wrong": wrong, "changed": changed}
            total_ok += ok
            total_n += n
    finally:
        conn.close()
    for run, r in out.items():
        print(f"{run}: graph {r['ok']}/{r['n']} yes/no right; routes changed vs committed answers: {len(r['changed'])}"
              f"   (reference: {', '.join(f'{k} {v}' for k, v in REFERENCE[run].items())})")
        if a.show:
            for w in r["wrong"]:
                print("   WRONG", w)
            for c in r["changed"]:
                print("   ", c)
    print(f"all: {total_ok}/{total_n}  (seen questions: progress, not accuracy)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
