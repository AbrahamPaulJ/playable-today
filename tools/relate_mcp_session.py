"""Relate's own MCP server on our store: a short scripted session, saved as docs/relate-mcp-transcript.md.

    python -I tools/relate_mcp_session.py            # print the session
    python -I tools/relate_mcp_session.py --write    # rewrite docs/relate-mcp-transcript.md
    python -I tools/relate_mcp_session.py --check    # fail if the transcript differs from a fresh run

Starts `relate serve --database data/playable.rl --mcp stdio --read-only` (the relate CLI from $RELATE_BIN, PATH or
~/.local/bin), sends initialize, tools/list, get_schema and read_cypher with saved queries from queries/saved/
(the statements byte for byte, their `// params:` line as parameters), and the route query, whose CALL subquery
Relate 1.5.0's read tool refused (relatedb/relate#1343, fixed by PR #1434 in 1.6.0). tests/test_relate_mcp.py runs it.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STORE = ROOT / "data" / "playable.rl"
DOC = ROOT / "docs" / "relate-mcp-transcript.md"
SAVED = ["only-inside-a-compilation.cypher", "tiers-by-catalogue.cypher", "graph-type.cypher"]


def relate_bin() -> str | None:
    for c in (os.environ.get("RELATE_BIN"), shutil.which("relate"), str(Path.home() / ".local" / "bin" / "relate.exe"),
              str(Path.home() / ".local" / "bin" / "relate")):
        if c and Path(c).exists():
            return c
    return None


def saved(name: str) -> tuple[str, dict]:
    text = (ROOT / "queries" / "saved" / name).read_text(encoding="utf-8")
    return text, json.loads(re.search(r"// params: (\{.*\})", text).group(1))


def steps() -> list[tuple[str, dict]]:
    """(what it shows, the JSON-RPC request) in order."""
    out = [("Initialize", {"method": "initialize", "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                                                              "clientInfo": {"name": "playable-today", "version": "0"}}}),
           ("List the tools", {"method": "tools/list"}),
           ("The schema, inferred from the whole store", {"method": "tools/call", "params": {
               "name": "get_schema", "arguments": {"sample_size": -1}}})]
    for name in SAVED:
        text, params = saved(name)
        out.append((f"Saved query `queries/saved/{name}`", {"method": "tools/call", "params": {
            "name": "read_cypher", "arguments": {"statement": text, "parameters": params}}}))
    routes = (ROOT / "queries" / "routes.cypher").read_text(encoding="utf-8")
    out.append(("The route query (`queries/routes.cypher`), with its CALL subquery: refused by 1.5.0 (relatedb/relate#1343), answered since 1.6.0",
                {"method": "tools/call", "params": {"name": "read_cypher", "arguments": {
                    "statement": routes, "parameters": {"work": "Q639955", "owned": ["switch2", "nso-expansion"],
                                                        "asof": "2026-12-07"}}}}))
    return out


def run(store: Path = STORE, exe: str | None = None) -> list[tuple[str, dict, dict]]:
    """Run the session; returns (title, request, response) for each step."""
    exe = exe or relate_bin()
    if not exe:
        raise FileNotFoundError("no relate CLI (set RELATE_BIN or put relate on PATH)")
    plan = steps()
    msgs = []
    for i, (_, req) in enumerate(plan, 1):
        msgs.append({"jsonrpc": "2.0", "id": i, **req})
        if req["method"] == "initialize":
            msgs.append({"jsonrpc": "2.0", "method": "notifications/initialized"})
    p = subprocess.run([exe, "serve", "--database", str(store), "--mcp", "stdio", "--read-only"],
                       input="\n".join(json.dumps(m) for m in msgs) + "\n", capture_output=True, text=True,
                       encoding="utf-8", timeout=300)
    replies = {}
    for line in p.stdout.splitlines():
        if line.startswith("{"):
            d = json.loads(line)
            replies[d.get("id")] = d
    return [(title, {"jsonrpc": "2.0", "id": i, **req}, replies.get(i, {})) for i, (title, req) in enumerate(plan, 1)]


def _short(req: dict) -> str:
    """The request as sent, one line, with a long statement shown as its first line and a line count."""
    r = json.loads(json.dumps(req))
    a = (r.get("params") or {}).get("arguments") or {}
    if "statement" in a:
        lines = a["statement"].splitlines()
        a["statement"] = lines[0] + (f" ... ({len(lines)} lines)" if len(lines) > 1 else "")
    return json.dumps(r, ensure_ascii=False)


def _schema(body: dict) -> str:
    """get_schema's answer, one line per label: count, property types, outgoing relationship types."""
    out = []
    for label, v in sorted(body.items()):
        if v.get("type") != "node":
            continue
        props = ", ".join(f"{k} {t.get('type')}" for k, t in sorted((v.get("properties") or {}).items()))
        rels = ", ".join(f"-[:{k}]->({'|'.join(x.get('labels') or [])})" for k, x in sorted((v.get("relationships") or {}).items())
                         if x.get("direction") == "out")
        out.append(f"(:{label}) {v.get('count')}: {props}" + (f"\n    {rels}" if rels else ""))
    return "\n".join(out)


def _result(resp: dict) -> str:
    if "error" in resp:
        return json.dumps(resp["error"], ensure_ascii=False)
    res = resp.get("result", {})
    if "tools" in res:
        return "\n".join(f"- {t['name']} ({'read-only' if t.get('annotations', {}).get('readOnlyHint') else 'writes'}):"
                         f" {t.get('description', '').split('. ')[0]}." for t in res["tools"])
    if "content" in res:
        text = res["content"][0]["text"]
        if res.get("isError"):
            return "isError: " + text
        try:
            body = json.loads(text)
        except ValueError:
            return text
        if isinstance(body, dict) and "rows" in body:
            rows = body["rows"]
            if len(rows) == 1 and len(rows[0]) == 1:  # one long value (the graph type): show it as text
                return str(next(iter(rows[0].values())))
            lines = [json.dumps(x, ensure_ascii=False, default=str) for x in rows[:8]]
            return "\n".join(lines) + (f"\n... {len(rows)} rows in all" if len(rows) > 8 else f"\n({len(rows)} rows)")
        if isinstance(body, dict) and all(isinstance(v, dict) and "type" in v for v in body.values()):
            return _schema(body)
        return json.dumps(body, ensure_ascii=False, default=str)
    return json.dumps(res, ensure_ascii=False)


def transcript(session) -> str:
    out = ["# Relate's own MCP server on the Playable Today store",
           "",
           "A scripted session with `relate serve --database data/playable.rl --mcp stdio --read-only` (Relate 1.5.0),",
           "generated by [`tools/relate_mcp_session.py`](../tools/relate_mcp_session.py) and checked against a fresh run",
           "by `tests/test_relate_mcp.py`. Requests are shown as sent, except that a Cypher statement is cut to its first",
           "line (each is a file in `queries/`, sent byte for byte); responses are trimmed to their first rows, and",
           "`get_schema`'s JSON is shown one line per label.",
           "Our own MCP server (`playable-mcp`) answers the route questions; this one is for ad-hoc Cypher.",
           ""]
    for title, req, resp in session:
        out += [f"## {req['id']}. {title}", "", "```json", _short(req), "```", "", "```text", _result(resp), "```", ""]
    out[-1:] = []
    return "\n".join(out)


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    text = transcript(run())
    if "--check" in sys.argv:
        ok = DOC.exists() and DOC.read_text(encoding="utf-8") == text
        print("docs/relate-mcp-transcript.md matches a fresh run" if ok else
              "docs/relate-mcp-transcript.md is stale: run tools/relate_mcp_session.py --write")
        return 0 if ok else 1
    if "--write" in sys.argv:
        DOC.write_text(text, encoding="utf-8", newline="\n")
        print(f"wrote {DOC.relative_to(ROOT).as_posix()}")
        return 0
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
