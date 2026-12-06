### MCP `read_cypher` refuses read-only `CALL { }` subqueries, so a `--read-only` server cannot run them at all

**Version:** relate 1.5.0 (Windows x64 binary; the classification code is the same on `main`).

**What happens.** Any statement containing a `CALL { … }` / `CALL (vars) { … }` subquery is refused by the MCP
`read_cypher` tool with `Only MATCH queries are allowed for read-query`, even when every clause in it only reads.
Under `relate serve --mcp stdio --read-only` the `write_cypher` tool is not offered, so these read queries cannot be
run through MCP at all. `UNION`, `COUNT { }` and `EXISTS { }` subqueries are accepted.

```
ok      MATCH (a:A) RETURN a.id AS x
REFUSED MATCH (a:A) CALL (a) { MATCH (a)-[:R]->(b:B) RETURN b.id AS y } RETURN y
REFUSED MATCH (a:A) CALL { MATCH (b:B) RETURN b.id AS y } RETURN y
REFUSED MATCH (a:A) OPTIONAL CALL (a) { MATCH (a)-[:R]->(b:B) RETURN b.id AS y } RETURN y
ok      MATCH (a:A) RETURN a.id AS x UNION MATCH (b:B) RETURN b.id AS x
ok      MATCH (a:A) RETURN COUNT { (a)-[:R]->() } AS n
ok      MATCH (a:A) WHERE EXISTS { (a)-[:R]->() } RETURN a.id AS x
```

Same result with and without `--read-only`.

<details><summary>Repro script (builds a two-node store with <code>relate-db==1.5.0</code>, then drives <code>relate serve --mcp stdio</code>)</summary>

```python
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
```
</details>

**Why it looks unintended for this shape.** `relate-planner/src/access.rs` classifies `Clause::CallSubquery` as
`Access::WRITE` outright, citing a Neo4j CE probe (`read_only_call_subquery_*`) where CE rejects a read-only
*concluding* `CALL { … }` (42N71: a query may not conclude with `CALL`). That probe covers subqueries that end the
query. A *returning* read subquery followed by `RETURN`, as above, only reads; as far as I can tell Neo4j runs it in a read
transaction, and the reference `mcp-neo4j-cypher` read tool (which screens for write keywords) accepts it. Happy to be
corrected if the outright rule is meant to cover this shape too.

**Impact.** Cypher 25 idioms lean on `CALL (x) { … UNION … }` for per-row alternatives, and agents generate them.
Our hackathon project's main query (every legal way to play a game: one `CALL (r, asof) { … UNION … UNION … }`) runs
fine embedded and in WASM, but an agent connected to a read-only MCP server gets this refusal. Workaround today: run
the server without `--read-only` and send reads through `write_cypher`, which defeats the read-only guard.

**Suggestion.** Fold the body of a `CALL { }` subquery into the access computation (read iff every arm of the body
reads), keeping the outright-write rule for bodies with writes or `IN TRANSACTIONS`, and for the concluding case.

Found while building an entry for the Relate hackathon.
