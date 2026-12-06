A correction to how I framed this: reading `relate-planner/src/access.rs`, treating `Clause::CallSubquery` as `Access::WRITE` is deliberate and documented, so this is a design question rather than a bug. I've left the title alone in case you want to triage it either way.

The case I'd still ask you to reconsider is narrow: a *returning* subquery whose body only reads, followed by `RETURN`, for example

```cypher
MATCH (a:A) CALL (a) { MATCH (a)-[:R]->(b:B) RETURN b.id AS y } RETURN y
```

The CE probe cited in the comment (`read_only_call_subquery_*`) covers a subquery that *concludes* the query, which CE rejects at semantic-check time (42N71). The shape above doesn't conclude with `CALL`. It only reads, and under `relate serve --mcp stdio --read-only` there is currently no tool that will run it, because `write_cypher` isn't offered. Folding the body's access into the classification (read if every arm of the body reads; keep the outright write rule for bodies with writes, `IN TRANSACTIONS` and the concluding case) would let these through without loosening anything that writes.

If you'd rather keep the conservative rule, a sentence in the MCP guide saying that read-only servers refuse `CALL { }` would save the next person the surprise.
