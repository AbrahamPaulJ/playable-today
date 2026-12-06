// The browser path gives the same routes as Python: load graph.json into WASM, run queries/routes.cypher, compare.
import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { initSync, RelateDb } from '@relate/relate-wasm';
import { loadGraph } from '../src/load.js';

const require = createRequire(import.meta.url);
initSync({ module: readFileSync(require.resolve('@relate/relate-wasm/relate_bg.wasm')) });
const db = new RelateDb();
const g = JSON.parse(readFileSync(new URL('../public/graph.json', import.meta.url)));
const t0 = performance.now();
loadGraph(db, g);
console.log(`loaded in ${((performance.now() - t0) / 1000).toFixed(1)} s`);
const q = readFileSync(new URL('../../queries/routes.cypher', import.meta.url), 'utf8');
const cases = JSON.parse(readFileSync(new URL('./cases.json', import.meta.url)));
let fail = 0;
for (const c of cases) {
  const t = performance.now();
  const env = JSON.parse(db.execute(q, JSON.stringify({ work: c.work, owned: c.owned, asof: c.asof })));
  if (env.error) { console.log('ERROR', c.name, env.error); fail++; continue; }
  const got = env.rows.map(r => `${r.how} | ${r.release} | ${r.device}`).sort();
  const ok = JSON.stringify(got) === JSON.stringify([...c.expect].sort());
  if (!ok) fail++;
  console.log(`${ok ? 'ok  ' : 'FAIL'} ${c.name} (${(performance.now() - t).toFixed(0)} ms)${ok ? '' : '\n   got ' + JSON.stringify(got) + '\n   want ' + JSON.stringify(c.expect)}`);
}
process.exit(fail ? 1 : 0);
