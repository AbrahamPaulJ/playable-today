"""MCP read_cypher refuses read-only CALL { } subqueries (Relate 1.5.0).

    pip install relate-db==1.5.0
    python repro_mcp_call_subquery.py /path/to/relate        # the relate CLI binary

Builds a two-node store with the Python package, then sends read_cypher calls to `relate serve --mcp stdio`.
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import relate

exe = sys.argv[1] if len(sys.argv) > 1 else "relate"
store = Path(tempfile.mkdtemp()) / "mini.rl"
c = relate.connect(str(store))
c.execute("CREATE (:A {id: 1})-[:R]->(:B {id: 2})").fetchall()
c.commit()
c.close()

tests = [
    "MATCH (a:A) RETURN a.id AS x",
    "MATCH (a:A) CALL (a) { MATCH (a)-[:R]->(b:B) RETURN b.id AS y } RETURN y",
    "MATCH (a:A) CALL { MATCH (b:B) RETURN b.id AS y } RETURN y",
    "MATCH (a:A) OPTIONAL CALL (a) { MATCH (a)-[:R]->(b:B) RETURN b.id AS y } RETURN y",
    "MATCH (a:A) RETURN a.id AS x UNION MATCH (b:B) RETURN b.id AS x",
    "MATCH (a:A) RETURN COUNT { (a)-[:R]->() } AS n",
    "MATCH (a:A) WHERE EXISTS { (a)-[:R]->() } RETURN a.id AS x",
]
msgs = [{"jsonrpc": "2.0", "id": 1, "method": "initialize",
         "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "repro", "version": "0"}}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"}]
msgs += [{"jsonrpc": "2.0", "id": 10 + i, "method": "tools/call",
          "params": {"name": "read_cypher", "arguments": {"statement": s}}} for i, s in enumerate(tests)]
for flags in ([], ["--read-only"]):
    print(f"--- relate serve --mcp stdio {' '.join(flags)}")
    p = subprocess.run([exe, "serve", "--database", str(store), "--mcp", "stdio", *flags],
                       input="\n".join(json.dumps(m) for m in msgs) + "\n",
                       capture_output=True, text=True, encoding="utf-8", timeout=120)
    for line in p.stdout.splitlines():
        d = json.loads(line)
        if d.get("id", 0) >= 10:
            r = d["result"]
            text = r["content"][0]["text"]
            shown = text if r.get("isError") else f"rows={json.loads(text)['rows']}"
            print(f"{'REFUSED' if r.get('isError') else 'ok     '} {tests[d['id'] - 10]}\n          -> {shown}")
