"""Agents eval, run 4: run 3's protocol on new games (seed 20261210), arms graph / claude-relate / claude-web /
gpt-web only. See PLAN.md.

    python -I eval/agents4/run.py draw          # draw.json: seeded "today" sample + 10 game lists from VGHF rows (no graph)
    python -I eval/agents4/run.py wikidata      # sources/wikidata.json: label, P577, P400 of the drawn QIDs (wording; cached)
    python -I eval/agents4/run.py build         # questions.json from draw.json + descriptors.py + dated.py (frozen)
    python -I eval/agents4/run.py hashes        # sha256 of PLAN.md and questions.json, LF line endings
    python -I eval/agents4/run.py ask --arm claude-web [--ids t01,d01,l01] [--limit N]
    python -I eval/agents4/run.py parse         # parsed.json
    python -I eval/agents4/run.py graph         # graph_answers.json: the CLI's route walk / my_list, as of each date
    python -I eval/agents4/run.py store         # copy data/playable.rl at the pinned commit to the frozen copy, check sha256

Run 3's code is imported, not copied (eval/agents3/run.py, which imports run 2's and through it run 1's harness:
prompts, owned sets, quotas, commands, ask loop, parser, graph walk). This file changes only: the seed, the date in
the prompts, the exclusions (runs 1, 2 and 3, including run 3's list games), the folder, and the store path. The
graph and claude-relate arms read a frozen copy of `data/playable.rl` as committed at STORE_COMMIT (sha256 checked
before every graph or claude-relate call), so a later data commit in the working tree cannot leak into this run.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RUN3_DIR = ROOT / "eval" / "agents3"


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


run3 = _load("run3", RUN3_DIR / "run.py")  # loads run 2 (as run2) and run 1 (as run)
run2, run1 = run3.run2, run3.run1

SEED = 20261210
TODAY = "2026-12-08"  # the day the arms run (Adelaide); the prompts say this date
TODAY_TEXT = "December 8, 2026"
ARMS = ["graph", "claude-relate", "claude-web", "gpt-web"]  # claude-alone / gpt-alone not run (PLAN.md)

STORE_COMMIT = "00b9cd32d200df6975fee645ebf1e94bf9581091"
STORE_SHA256 = "fd2bc60bc62eb45b42cb9b09f75c15483265c5a4bf0843d656b66e177db47c49"
STORE = Path(os.environ.get("LOCALAPPDATA", str(HERE))) / "playable-eval4" / f"playable-{STORE_COMMIT[:7]}.rl"


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def store(_a=None) -> int:
    """Write the store file as committed at STORE_COMMIT to STORE (outside the repo) and check its sha256."""
    if STORE.exists() and _sha(STORE) == STORE_SHA256:
        print(f"{STORE} ok ({STORE_SHA256})", file=sys.stderr)
        return 0
    STORE.parent.mkdir(parents=True, exist_ok=True)
    blob = subprocess.run(["git", "-C", str(ROOT), "show", f"{STORE_COMMIT}:data/playable.rl"], capture_output=True,
                          check=True).stdout
    STORE.write_bytes(blob)
    got = _sha(STORE)
    print(f"wrote {STORE} sha256 {got}", file=sys.stderr)
    return 0 if got == STORE_SHA256 else 1


def _check_store() -> None:
    if not STORE.exists() or _sha(STORE) != STORE_SHA256:
        raise SystemExit(f"frozen store missing or changed: run `run.py store` ({STORE})")


def _conn():
    import relate
    _check_store()
    return relate.connect(str(STORE), read_only=True)


def _mcp_config(scratch: Path) -> Path:
    _check_store()
    p = scratch / "mcp.json"
    p.write_text(json.dumps({"mcpServers": {"playable": {
        "command": str(run1.PY), "args": ["-I", "-m", "playable.mcp", "--store", str(STORE)]}}}), encoding="utf-8")
    return p


def norm_title(t: str) -> str:
    return run3.norm_title(t)


def excluded() -> tuple[set[str], set[str]]:
    """Every work QID and folded title asked in runs 1, 2 or 3 (today, dated, VGHF-row titles and run 3's list
    games): none may appear in run 4."""
    works, titles = _excluded_run12()  # runs 1 and 2 (run 3's own function)
    for q in json.loads((RUN3_DIR / "questions.json").read_text(encoding="utf-8"))["questions"]:
        items = q["games"] if q["kind"] == "list" else [q]
        for g in items:
            works.add(g["work"])
            titles.update(norm_title(g[k]) for k in ("title", "vghf_title") if g.get(k))
    return works, titles


# point run 3's functions (draw, wikidata, build, hashes, ask, parse, graph) at this folder and these settings
run3.HERE, run3.RAW = HERE, HERE / "raw"
run3.SEED, run3.TODAY, run3.TODAY_TEXT = SEED, TODAY, TODAY_TEXT
_excluded_run12 = run3.excluded
run3.excluded = excluded
run1._conn = _conn
run1.mcp_config = _mcp_config


def main(argv=None) -> int:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    sys.path.insert(0, str(ROOT / "src"))
    sys.path.insert(0, str(HERE))  # descriptors.py / dated.py of run 4
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for c in ("draw", "wikidata", "build", "hashes", "parse", "store"):
        sub.add_parser(c)
    sub.add_parser("graph").add_argument("--out", default="graph_answers.json")
    p = sub.add_parser("ask")
    p.add_argument("--arm", required=True, choices=["claude-relate", "claude-web", "gpt-web"])
    p.add_argument("--ids", default="")
    p.add_argument("--limit", type=int, default=0)
    a = ap.parse_args(argv)
    if a.cmd in ("graph",) or (a.cmd == "ask" and a.arm == "claude-relate"):
        _check_store()
    return {"draw": run3.draw, "wikidata": run3.wikidata, "build": run3.build, "hashes": run3.hashes,
            "ask": run3.ask, "parse": run3.parse, "graph": run3.graph, "store": store}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
