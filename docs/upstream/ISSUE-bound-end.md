**Title:** A quantified pattern whose right end is already bound is expanded from its unbound left end (cost grows with the label count; 250–1000× slower)

**Version:** relate-db 1.5.0 (PyPI), Python 3.11.9, Windows 11 x64. Not checked on `main`: planner changes merged after
1.5.0 (#1306, #1308) may already cover it.

**What happens:** when the right end of a quantified (or `*m..n`) relationship pattern is already bound, by an earlier
`MATCH` or inline by an indexed property, the walk still starts from the unbound left node. So it visits every node of
that label. Writing the same pattern from the bound end gives the same rows in constant time.

**Repro** (stdlib + relate-db only; the full script is below):

```cypher
// 20,000 :N nodes, each (:N {k: i})-[:R]->(:N {k: i / 2}); index on :N(k)
MATCH (w:N {k: $k}) MATCH (v:N)-[:R]->{0,3}(w) RETURN count(v)   // slow
MATCH (w:N {k: $k}) MATCH (w)<-[:R]-{0,3}(v:N) RETURN count(v)   // fast, same result
```

| Form (k = 7, all return n = 15) | 20k nodes |
|---|---|
| right end bound, written left to right | 228.9 ms |
| same pattern written from the bound end | 0.89 ms |
| right end bound inline `(w:N {k: $k})` | 327.8 ms |
| `-[:R*0..3]->`, right end bound | 220.9 ms |

It scales with the node count; the bound-end form does not:

| Nodes | Left to right | From the bound end |
|---|---|---|
| 5,000 | 50.6 ms | 0.69 ms |
| 20,000 | 207.3 ms | 0.73 ms |
| 80,000 | 807.3 ms | 0.76 ms |

**Expected:** the planner seeds the walk at the bound or index-seekable end, as it does when the pattern is written from
that end.

**Nearby, but not the same:**
- #1102 (EXISTS with both ends bound)
- #996 (far-node predicates)
- #1163 (fan-out from a uniquely indexed node)

**Context:** found while building a hackathon entry, where a game's derivation chain is matched as
`(v:Work)-[:DERIVED_FROM]->{0,3}(w)` after binding `w`. We now write every such pattern from the bound end.
The repro was drafted with an AI coding assistant (Claude Code). The numbers come from running the script below.

<details><summary>repro_bound_end.py</summary>

```python
(paste docs/upstream/repro_bound_end.py)
```
</details>
