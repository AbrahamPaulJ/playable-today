// The browser path gives the same routes as Python: open the packed store with relate-wasm, run
// queries/routes.cypher on each demo case, compare with test/cases.json (written by tools/flip_cases.py from Python).
import { readFileSync } from 'node:fs';
import { openPackedStore } from './wasm-node.mjs';

const { db, meta, openMs } = await openPackedStore();
console.log(`opened opfs://${meta.store.name} read-only in ${(openMs / 1000).toFixed(1)} s (${meta.nodes} nodes, ${meta.rels} relationships)`);
const q = readFileSync(new URL('../../queries/routes.cypher', import.meta.url), 'utf8');
const cases = JSON.parse(readFileSync(new URL('./cases.json', import.meta.url)));
let fail = 0;
for (const c of cases) {
  const t = performance.now();
  const env = JSON.parse(db.execute(q, JSON.stringify({ work: c.work, owned: c.owned, asof: c.asof })));
  if (env.error) { console.log('ERROR', c.name, env.error); fail++; continue; }
  const got = env.rows.map(r => `${r.how} | ${r.release} | ${r.device}`).sort();
  const ok = JSON.stringify(got) === JSON.stringify([...c.expect].sort());
  if (!ok) { fail++; console.log(`FAIL ${c.name}\n  want ${JSON.stringify(c.expect)}\n  got  ${JSON.stringify(got)}`); }
  else console.log(`ok   ${c.name} (${(performance.now() - t).toFixed(0)} ms)`);
}
process.exit(fail ? 1 : 0);
