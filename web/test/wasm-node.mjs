// Open the page's packed store (public/data/store) with relate-wasm in Node, as the browser does.
// Browsers keep `opfs://` stores in the origin-private file system; Node has none, so this copies the package to
// test/.relate-wasm-node/ with its OPFS functions swapped for test/opfs-node-shim.js (same functions, backed by
// files), and lays the store's files out under a temporary directory exactly as the page writes them into OPFS.
import { cpSync, mkdirSync, readFileSync, rmSync, mkdtempSync, copyFileSync, readdirSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath, pathToFileURL } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const require = createRequire(import.meta.url);

export async function openPackedStore() {
  const pkg = path.dirname(require.resolve('@relate/relate-wasm/relate_bg.wasm'));
  const copy = path.join(here, '.relate-wasm-node');
  rmSync(copy, { recursive: true, force: true });
  cpSync(pkg, copy, { recursive: true });
  const snippets = path.join(copy, 'snippets');
  for (const d of readdirSync(snippets)) copyFileSync(path.join(here, 'opfs-node-shim.js'), path.join(snippets, d, 'js', 'opfs.js'));
  const meta = JSON.parse(readFileSync(path.join(here, '..', 'public', 'data', 'meta.json'), 'utf8'));
  process.env.OPFS_DIR = mkdtempSync(path.join(tmpdir(), 'playable-opfs-'));
  const dir = path.join(process.env.OPFS_DIR, 'relate', meta.store.name);
  mkdirSync(dir, { recursive: true });
  for (const f of meta.store.files) {  // big files are served in parts: join them
    writeFileSync(path.join(dir, f.opfs), Buffer.concat((f.parts || [f.served]).map((p) => readFileSync(path.join(here, '..', 'public', 'data', 'store', p)))));
  }
  const { initSync, RelateDb } = await import(pathToFileURL(path.join(copy, 'relate.js')).href);
  initSync({ module: readFileSync(path.join(copy, 'relate_bg.wasm')) });
  const t = performance.now();
  const db = await RelateDb.open(`opfs://${meta.store.name}`, true);
  return { db, meta, openMs: performance.now() - t };
}
