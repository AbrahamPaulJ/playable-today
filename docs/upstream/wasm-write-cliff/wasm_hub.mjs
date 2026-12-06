// relate-wasm: CREATE 1,000 new nodes per batch, each with one edge to the same hub node; time per batch as the hub's degree grows.
import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { initSync, RelateDb } from '@relate/relate-wasm';
const require = createRequire(import.meta.url);
initSync({ module: readFileSync(require.resolve('@relate/relate-wasm/relate_bg.wasm')) });
const ex = (db, q, p) => { const e = JSON.parse(db.execute(q, JSON.stringify(p || {}))); if (e.error) throw new Error(JSON.stringify(e.error)); return e; };
for (const hubs of [1, 16]) {
  const db = new RelateDb();
  ex(db, 'UNWIND range(0, $h - 1) AS i CREATE (:Hub {id: i})', { h: hubs });
  const out = [];
  for (let b = 0; b < 20; b++) {
    const t = performance.now();
    ex(db, 'MATCH (h:Hub) WITH collect(h) AS hs UNWIND range($a, $a + 999) AS i WITH hs[i % size(hs)] AS h, i CREATE (:N {i: i})-[:TO]->(h)', { a: b * 1000 });
    out.push(`${(b + 1)}k:${(performance.now() - t).toFixed(0)}`);
  }
  console.log(`${hubs} hub(s), ms per 1,000 edges (edges so far:ms):\n${out.join(' ')}`);
}
