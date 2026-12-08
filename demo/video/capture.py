"""Runs the three non-browser surfaces of Playable Today for real and saves what they print, for the video's
terminal panels: our CLI, Relate's own CLI running queries/routes.cypher on the same file, and our MCP server over
stdio. record.mjs renders these captures in a terminal-styled panel; it never types output of its own.
Writes work/term.json.

usage: .venv\\Scripts\\python -I demo/video/capture.py      (from the repo root; needs relate.exe on PATH or in
       %USERPROFILE%\\.local\\bin for the Relate CLI panel)
"""

import datetime as dt
import json
import os
import pathlib
import shutil
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TODAY = dt.date.today().isoformat()
BIN = pathlib.Path(sys.executable).parent
RELATE = shutil.which("relate") or str(pathlib.Path(os.environ["USERPROFILE"]) / ".local" / "bin" / "relate.exe")


def run(argv, stdin=None):
    out = subprocess.run(argv, cwd=ROOT, input=stdin, capture_output=True, text=True, encoding="utf-8", check=True)
    return out.stdout.rstrip("\n")


term = {"date": TODAY}

# 1. Our CLI (the console script that `pip install -e .` puts on PATH).
term["cli"] = {"cmd": 'playable "Super Mario Sunshine" --own switch2,nso-expansion',
               "out": run([str(BIN / "playable"), "Super Mario Sunshine", "--own", "switch2,nso-expansion"])}

# 2. Relate's own CLI, the same statement on the same file (the README's one-liner).
params = ["--param", 'work="Q639955"', "--param", 'owned=["switch2","nso-expansion"]', "--param", f'asof="{TODAY}"']
term["relate"] = {"cmd": "relate query --toon --database data/playable.rl --read-only --param work='\"Q639955\"' "
                         "--param 'owned=[\"switch2\",\"nso-expansion\"]' --param asof='\"%s\"' < queries/routes.cypher" % TODAY,
                  "out": run([RELATE, "query", "--database", "data/playable.rl", "--read-only", *params],
                             stdin=(ROOT / "queries" / "routes.cypher").read_text(encoding="utf-8"))}

# 3. Our MCP server: initialize, then one tool call, as an MCP client sends them.
call = {"jsonrpc": "2.0", "id": 2, "method": "tools/call",
        "params": {"name": "what_to_buy", "arguments": {"game": "Super Mario Sunshine", "own": ["switch", "nso-expansion"]}}}
lines = [{"jsonrpc": "2.0", "id": 1, "method": "initialize",
          "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "demo", "version": "1"}}},
         {"jsonrpc": "2.0", "method": "notifications/initialized"}, call]
replies = [json.loads(x) for x in run([sys.executable, "-I", "-m", "playable.mcp"],
                                      stdin="".join(json.dumps(x) + "\n" for x in lines)).splitlines() if x.strip()]
reply = next(r for r in replies if r.get("id") == 2)
term["mcp"] = {"cmd": "python -m playable.mcp   (stdio, read-only)",
               "request": json.dumps(call),
               "reply": json.dumps(reply),
               "text": reply["result"]["content"][0]["text"]}

(HERE / "work").mkdir(exist_ok=True)
(HERE / "work" / "term.json").write_text(json.dumps(term, indent=1), encoding="utf-8")
for k in ("cli", "relate"):
    print("$ " + term[k]["cmd"] + "\n" + term[k]["out"] + "\n")
print(term["mcp"]["request"] + "\n" + term["mcp"]["reply"])
