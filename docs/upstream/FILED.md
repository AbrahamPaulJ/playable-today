- #1339 (filed 2026-12-07): quantified pattern expanded from the unbound end. https://github.com/relatedb/relate/issues/1339
- #1343 (filed 2026-12-07): MCP read_cypher refuses read-only CALL { } subqueries; a --read-only server cannot run them. https://github.com/relatedb/relate/issues/1343 (repro: repro_mcp_call_subquery.py)
- #1343 follow-up comment (2026-12-07): reframed as a design question; text in COMMENT-1343.md
- (filed 2026-12-08, Abraham OK'd): read_only connection accepts writes inside an explicit transaction; only COMMIT refuses. https://github.com/relatedb/relate/issues/1389 (repro: repro_readonly_txn_write.py; text ISSUE-readonly-txn-write.md)
- (filed 2026-12-08, Abraham OK'd): writable open + close rewrites a .rl with nothing committed. https://github.com/relatedb/relate/issues/1390 (repro: repro_writable_close_rewrites.py; text ISSUE-writable-close-rewrites.md)
- Outcome (checked 2026-12-08): all four confirmed by maintainer jexp on main 68f5a0fcb and closed as completed by merged PRs:
  #1339 -> PR #1427 (merged 2026-12-08T02:56Z; also duplicate #1370), #1343 -> PR #1434 (04:03Z, ADR-0820),
  #1389 -> PR #1437 (04:24Z), #1390 -> PR #1411 (01:24Z). Latest release still v1.5.0, so the fixes are unreleased.
