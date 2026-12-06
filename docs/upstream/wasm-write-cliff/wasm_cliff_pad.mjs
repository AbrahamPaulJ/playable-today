// relate-wasm: time each committed 2,000-node CREATE batch while an in-memory graph grows to 60,000 nodes.
import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { initSync, RelateDb } from '@relate/relate-wasm';
const require = createRequire(import.meta.url);
initSync({ module: readFileSync(require.resolve('@relate/relate-wasm/relate_bg.wasm')) });
const db = new RelateDb();
const out = [];
for (let b = 0; b < 30; b++) {
  const t = performance.now();
  const e = JSON.parse(db.execute("UNWIND range($a, $a + 1999) AS i CREATE (:A {key: 'k' + i, t: $pad})", JSON.stringify({ a: b * 2000, pad: 'x'.repeat(200) })));
  if (e.error) throw new Error(JSON.stringify(e.error));
  out.push(`${(b + 1) * 2}k:${(performance.now() - t).toFixed(0)}`);
}
console.log('ms per 2,000-node batch (nodes after batch:ms):\n' + out.join(' '));
