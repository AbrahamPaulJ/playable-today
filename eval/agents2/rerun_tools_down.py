"""Re-ask claude-relate on d13 and d14, whose first answers ran while data/playable.rl was briefly emptied by
another process (their MCP server status was "failed", so the model had no tools; see report.md, Deviations).

The re-asks use the store exactly as the graph arm used it (data/playable.rl at commit 6231ad7, sha256 checked),
copied to a temporary file so nothing else can touch it, and are appended to raw/claude-relate.rerun.jsonl.
`run.py parse` reads raw/*.jsonl in name order (".rerun" sorts after ".jsonl"), so these rows replace the two failed ones; the originals stay in
raw/claude-relate.jsonl unchanged.
"""
import hashlib, json, shutil, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
STORE_SHA = "0d7a54166b3f12541e8b053aaa7f3b03e37db295663b7045f9894491bcedb39c"
import importlib.util  # noqa: E402
spec = importlib.util.spec_from_file_location("run2", HERE / "run.py")
run2 = importlib.util.module_from_spec(spec); spec.loader.exec_module(run2)  # it imports run 1's harness as `run`
run1 = run2.run1

tmp = Path(tempfile.mkdtemp(prefix="pt2-store-"))
store = tmp / "playable-6231ad7.rl"
store.write_bytes(subprocess.run(["git", "show", "6231ad7:data/playable.rl"], cwd=ROOT, check=True,
                                 capture_output=True).stdout)
assert hashlib.sha256(store.read_bytes()).hexdigest() == STORE_SHA, "not the store the graph arm used"

def mcp_config(scratch: Path) -> Path:
    p = scratch / "mcp.json"
    p.write_text(json.dumps({"mcpServers": {"playable": {
        "command": str(run1.PY), "args": ["-I", "-m", "playable.mcp", "--store", str(store)]}}}), encoding="utf-8")
    return p
run1.mcp_config = mcp_config

qs = {q["id"]: q for q in json.loads((HERE / "questions.json").read_text(encoding="utf-8"))["questions"]}
log = HERE / "raw" / "claude-relate.rerun.jsonl"
for qid in ("d13", "d14"):
    scratch = Path(tempfile.mkdtemp(prefix="pt2-rerun-"))
    try:
        row = run1.ask_one("claude-relate", qs[qid], scratch)
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
    row["kind"], row["asof"] = qs[qid]["kind"], qs[qid]["asof"]
    row["rerun"] = "tools were down on the first ask (store briefly emptied); store = 6231ad7 copy"
    with log.open("a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(qid, f"{row['seconds']:.0f}s tools={row['tool_calls']}", [c["name"] for c in row["calls"]], file=sys.stderr)
shutil.rmtree(tmp, ignore_errors=True)
