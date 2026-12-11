"""Agents eval, run 6: list questions only (seed 20261212), arms graph / claude-relate / claude-web / gpt-web, on
the store frozen at STORE_COMMIT. See PLAN.md.

    python -I eval/agents6/run.py store         # copy data/playable.rl at STORE_COMMIT out of git, check sha256
    python -I eval/agents6/run.py draw          # draw.json: 12 game lists from VGHF rows (no graph, no "today" sample)
    python -I eval/agents6/run.py wikidata      # sources/wikidata.json: label, P577, P400 of the drawn QIDs (wording)
    python -I eval/agents6/run.py enwiki        # sources/enwiki.json: English Wikipedia lead + revision id (wording)
    python -I eval/agents6/run.py build         # questions.json from draw.json + descriptors.py (frozen)
    python -I eval/agents6/run.py hashes        # sha256 of PLAN.md and questions.json, LF line endings
    python -I eval/agents6/run.py ask --arm claude-web [--ids l01] [--limit N]
    python -I eval/agents6/run.py parse         # parsed.json
    python -I eval/agents6/run.py graph         # graph_answers.json: the CLI's route walk and my_list per list

Run 5's code is imported, not copied (eval/agents5/run.py, which imports runs 4, 3, 2 and 1). This file changes
only: the folder, the seed, the date in the prompts, the exclusions (runs 1-5), lists only (run 3's "today" quota
set to nothing, no dated questions), 12 lists, and the store (commit and sha256).
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RUN5_DIR = ROOT / "eval" / "agents5"


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


run5 = _load("run5", RUN5_DIR / "run.py")
run3, run1 = run5.run3, run5.run1

SEED = 20261212
TODAY = "2026-12-11"
TODAY_TEXT = "December 11, 2026"
N_LISTS = 12
STORE_COMMIT = "561eb59"  # the commit after the PlayStation Store check (set before any arm answers)
STORE_SHA256 = "a3084d499a4f66662283a375a0d8cbf5ea15ef73afc85d71995e3d31d4ff7abf"
STORE = run5.STORE.parent / f"playable-run6-{STORE_COMMIT[:7]}.rl"


def excluded() -> tuple[set[str], set[str]]:
    """Every work QID and folded title asked in runs 1-5 (run 5's own function covers runs 1-4)."""
    works, titles = run5.excluded()
    for q in json.loads((RUN5_DIR / "questions.json").read_text(encoding="utf-8"))["questions"]:
        items = q["games"] if q["kind"] == "list" else [q]
        for g in items:
            works.add(g["work"])
            titles.update(run3.norm_title(g[k]) for k in ("title", "vghf_title") if g.get(k))
    return works, titles


# run 5's store helpers, pointed at this run's frozen store
run5.STORE_COMMIT, run5.STORE_SHA256, run5.STORE = STORE_COMMIT, STORE_SHA256, STORE
run5.HERE = HERE  # its enwiki fetch writes under this folder
# run 3's functions, pointed at this folder and these settings
run3.HERE, run3.RAW = HERE, HERE / "raw"
run3.SEED, run3.TODAY, run3.TODAY_TEXT = SEED, TODAY, TODAY_TEXT
run3.N_LISTS = N_LISTS
run3.TODAY_QUOTA = {}  # lists only
run3.excluded = excluded


def main(argv=None) -> int:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    sys.path.insert(0, str(ROOT / "src"))
    sys.path.insert(0, str(HERE))  # this run's descriptors.py and dated.py (no dated questions)
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for c in ("draw", "wikidata", "enwiki", "build", "hashes", "parse", "store"):
        sub.add_parser(c)
    sub.add_parser("graph").add_argument("--out", default="graph_answers.json")
    p = sub.add_parser("ask")
    p.add_argument("--arm", required=True, choices=["claude-relate", "claude-web", "gpt-web"])
    p.add_argument("--ids", default="")
    p.add_argument("--limit", type=int, default=0)
    a = ap.parse_args(argv)
    if "FILL" in (STORE_COMMIT, STORE_SHA256) and a.cmd in ("store", "graph", "ask"):
        raise SystemExit("set STORE_COMMIT and STORE_SHA256 first")
    if a.cmd in ("graph",) or (a.cmd == "ask" and a.arm == "claude-relate"):
        run5._check_store()
    return {"draw": run3.draw, "wikidata": run3.wikidata, "enwiki": run5.enwiki, "build": run3.build,
            "hashes": run3.hashes, "ask": run3.ask, "parse": run3.parse, "graph": run3.graph,
            "store": run5.store}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
