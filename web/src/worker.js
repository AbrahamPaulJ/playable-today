// The page's database thread. Owns one RelateDb (Relate compiled to WebAssembly) opened read-only on the same store
// the Python CLI builds: `python -m playable.export` packs it into Relate's OPFS layout (public/data/store/), this
// worker copies those files into the browser's origin-private file system once per store version, then opens
// `opfs://playable-<version>`. It answers search / routes / unlock / my-list requests with Cypher.
// The route query is public/queries/routes.cypher, a byte-for-byte copy of queries/routes.cypher
// (tools/web_assets.py), so the browser runs the same statement as the Python CLI.
import init, { RelateDb } from 'https://cdn.jsdelivr.net/npm/@relate/relate-wasm@1.5.0/relate.js';

const PUBLIC = new URL('../public/', import.meta.url);
const FIND_EXACT = `MATCH (w:Work) WHERE toLower(w.title) = toLower($t)
RETURN w.key AS key, w.title AS title, w.year AS year, 1.0 AS s`;
const FIND = `MATCH (w:Work) SEARCH w IN (FULLTEXT INDEX work_title FOR $q LIMIT 8) SCORE AS s
RETURN w.key AS key, w.title AS title, w.year AS year, s ORDER BY s DESC`;
const WORK = 'MATCH (w:Work {key: $k}) RETURN w.key AS key, w.title AS title, w.year AS year';

let db, ROUTES, ids, streamKeys, meta;

const post = (m) => self.postMessage(m);

// One query, timed. `log` collects {label, cypher, params, ms, rows} for the "Show the Cypher" panel.
function q(cypher, params, log, label) {
  const t = performance.now();
  const env = JSON.parse(db.execute(cypher, params ? JSON.stringify(params) : null));
  const ms = performance.now() - t;
  if (env.error) throw new Error(typeof env.error === 'string' ? env.error : env.error.message || JSON.stringify(env.error));
  if (log) log.push({ label, cypher, params, ms, rows: env.rows.length });
  return env.rows;
}

async function fetchBytes(url, onBytes) {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`${url.pathname.split('/').pop()}: HTTP ${res.status}`);
  if (!res.body) return new Uint8Array(await res.arrayBuffer());
  const reader = res.body.getReader();
  const chunks = [];
  let got = 0;
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    chunks.push(value);
    got += value.length;
    onBytes(value.length);
  }
  const all = new Uint8Array(got);
  let o = 0;
  for (const c of chunks) { all.set(c, o); o += c.length; }
  return all;
}

// Copy the packed store into OPFS (relate/<name>/catalog, slot-NN), once per version; a `.complete` file written
// last marks a finished copy. Older versions are removed. Returns true when it had to download.
async function installStore(store, onProgress) {
  const root = await navigator.storage.getDirectory();
  const base = await root.getDirectoryHandle('relate', { create: true });
  for await (const [name] of base.entries()) {
    if (name.startsWith('playable-') && name !== store.name) await base.removeEntry(name, { recursive: true }).catch(() => {});
  }
  const dir = await base.getDirectoryHandle(store.name, { create: true });
  try { await dir.getFileHandle('.complete'); return false; } catch { /* not installed yet */ }
  const total = store.files.reduce((n, f) => n + f.bytes, 0);
  let got = 0;
  for (const f of store.files) {
    const bytes = await fetchBytes(new URL(`data/store/${f.served}`, PUBLIC), (n) => { got += n; onProgress(got, total); });
    const handle = await (await dir.getFileHandle(f.opfs, { create: true })).createSyncAccessHandle();
    try { handle.truncate(0); handle.write(bytes, { at: 0 }); handle.flush(); } finally { handle.close(); }
  }
  await dir.getFileHandle('.complete', { create: true });
  return true;
}

// The curated files' order (Nintendo, PlayStation, Xbox, computers), not the export's alphabetical one.
function inOrder(rows, curated) {
  const rank = Object.fromEntries(Object.keys(curated).map((k, i) => [k, i]));
  return [...rows].sort((a, b) => (rank[a.id] ?? 1e9) - (rank[b.id] ?? 1e9));
}

async function boot() {
  const t0 = performance.now();
  post({ type: 'progress', phase: 'Starting Relate (WebAssembly)', frac: 0.02 });
  const [, routesText, idsText, m] = await Promise.all([
    init(),
    fetch(new URL('queries/routes.cypher', PUBLIC)).then((r) => { if (!r.ok) throw new Error(`routes.cypher: HTTP ${r.status}`); return r.text(); }),
    fetch(new URL('ids.json', PUBLIC)).then((r) => { if (!r.ok) throw new Error(`ids.json: HTTP ${r.status}`); return r.json(); }),
    fetch(new URL('data/meta.json', PUBLIC)).then((r) => { if (!r.ok) throw new Error(`meta.json: HTTP ${r.status}`); return r.json(); }),
  ]);
  ROUTES = routesText;
  ids = idsText;
  const downloaded = await installStore(m.store, (got, total) => post({
    type: 'progress', phase: `Downloading the Relate store (${(got / 1e6).toFixed(1)} of ${(total / 1e6).toFixed(1)} MB)`,
    frac: 0.05 + 0.45 * (total ? got / total : 0),
  }));
  const tDl = performance.now();
  post({ type: 'progress', phase: `Opening the store (opfs://${m.store.name}, read-only)`, frac: 0.55 });
  try {
    db = await RelateDb.open(`opfs://${m.store.name}`, true);
  } catch (e) {
    const msg = String(e?.message || e);
    throw new Error(msg.includes('locked') ? 'Playable Today is already open in another tab of this browser: close it and reload.' : msg);
  }
  q('MATCH (w:Work {key: $k}) RETURN w.key AS k', { k: 'Q639955' });  // warm the plan cache and indexes
  streamKeys = new Set(m.stream_releases);
  meta = {
    generated: m.generated,
    nodes: m.nodes, rels: m.rels, works: m.works,
    store: m.store.name, storeBytes: m.store.bytes, downloaded,
    downloadMs: tDl - t0,
    loadMs: performance.now() - tDl,
    totalMs: performance.now() - t0,
    platforms: inOrder(m.platforms, ids.platforms).map((p) => ({ ...p, current: ids.platforms[p.id]?.current ?? p.current })),
    services: inOrder(m.services, ids.services).map((s) => ({ ...s, included_in: ids.services[s.id]?.included_in || [] })),
    routesCypher: ROUTES,
  };
  post({ type: 'ready', meta });
}

// Title search, as the CLI does it: an exact title wins; then a full-text SEARCH where every word must match
// (the word being typed matches as a prefix); then the CLI's fuzzy query (words over 4 letters get `~`).
const OPS = new Set(['and', 'or', 'not', 'to']);
function search(text, log) {
  text = text.trim();
  if (!text) return [];
  const out = [];
  const seen = new Set();
  const add = (rows, how) => { for (const r of rows) if (!seen.has(r.key)) { seen.add(r.key); out.push({ ...r, how }); } };
  add(q(FIND_EXACT, { t: text }, log, 'exact title'), 'exact');
  const words = text.toLowerCase().replace(/[^\p{L}\p{N}']+/gu, ' ').split(' ').filter((w) => w && !OPS.has(w));
  if (words.length) {
    const typing = words.map((w, i) => (i === words.length - 1 ? `${w}*` : w)).join(' AND ');
    try { add(q(FIND, { q: typing }, log, 'full-text, every word'), 'prefix'); } catch (e) { /* a term the parser refuses */ }
    if (out.length < 3) {
      const fuzzy = words.map((w) => (w.length > 4 ? `${w}~` : w)).join(' ');
      try { add(q(FIND, { q: fuzzy }, log, 'full-text, fuzzy (as the CLI)'), 'fuzzy'); } catch (e) { /* ignore */ }
    }
  }
  return out.slice(0, 8);
}

// One route per (how, where, device, release), keeping the shortest chain; checked routes first (as the CLI does).
const ORDER = { subscription: 0, buy: 1, 'your copy (backward compatible)': 2, 'buy (listing not checked)': 3 };
function routes(work, owned, asof, log, label = 'routes.cypher') {
  const best = new Map();
  for (const r of q(ROUTES, { work, owned, asof }, log, label)) {
    const k = [r.how, r.via, r.device, r.release].join('|');
    if (!best.has(k) || r.chain.length < best.get(k).chain.length) best.set(k, r);
  }
  const rows = [...best.values()].sort((a, b) => (ORDER[a.how] ?? 9) - (ORDER[b.how] ?? 9)
    || a.chain.length - b.chain.length || a.via.localeCompare(b.via) || a.release.localeCompare(b.release));
  for (const r of rows) r.streaming = streamKeys.has(`${r.release}|${r.release_kind}`);
  return rows;
}

// The CLI's unlock logic (src/playable/cli.py `unlocks`): each single purchase (a current platform, or a service
// that is not a sub-catalogue of a tier) that opens at least one route; if none does, console + subscription pairs.
function candidates() {
  const plats = Object.entries(ids.platforms).filter(([, v]) => v.current).map(([k]) => k);
  const buyable = Object.entries(ids.services).filter(([, v]) => !(v.included_in || []).length).map(([k]) => k);
  return { plats, buyable };
}

function unlocks(work, owned, asof, probe) {
  const { plats, buyable } = candidates();
  const out = [];
  for (const c of [...plats, ...buyable]) {
    if (owned.includes(c)) continue;
    const n = routes(work, [...owned, c], asof, probe).length;
    if (n) out.push({ buy: [c], routes: n });
  }
  if (!out.length) {
    for (const pl of plats.filter((p) => !owned.includes(p))) {
      for (const sv of buyable.filter((s) => !owned.includes(s))) {
        const n = routes(work, [...owned, pl, sv], asof, probe).length;
        if (n) out.push({ buy: [pl, sv], routes: n });
      }
    }
  }
  return out.sort((a, b) => b.routes - a.routes);
}

// "Which one purchase unlocks the most?": for each single purchase, how many games in the list go from no route
// to at least one.
function myList(works, owned, asof, probe) {
  const { plats, buyable } = candidates();
  const already = works.filter((w) => routes(w, owned, asof, probe).length > 0);
  const locked = works.filter((w) => !already.includes(w));
  const ranked = [];
  for (const c of [...plats, ...buyable]) {
    if (owned.includes(c)) continue;
    const opens = locked.filter((w) => routes(w, [...owned, c], asof, probe).length > 0);
    if (opens.length) ranked.push({ buy: c, opens });
  }
  ranked.sort((a, b) => b.opens.length - a.opens.length);
  return { already, locked, ranked };
}

// Probes (the many reruns of routes.cypher behind unlocks and my list) are summarised in the log, not listed one by one.
function probeLog() {
  const p = { label: 'routes.cypher, once per candidate purchase', count: 0, ms: 0, cypher: null, params: null };
  return { p, push(e) { p.count++; p.ms += e.ms; if (!p.cypher) { p.cypher = e.cypher; p.params = e.params; } } };
}

self.onmessage = (ev) => {
  const { id, type } = ev.data;
  const t = performance.now();
  const log = [];
  try {
    let result;
    if (type === 'search') {
      result = { hits: search(ev.data.text, log) };
    } else if (type === 'work') {
      result = { work: q(WORK, { k: ev.data.key }, log, 'work by key')[0] || null };
    } else if (type === 'routes') {
      const { work, owned, asof } = ev.data;
      const rows = routes(work, owned, asof, log);
      let would = [];
      if (!rows.length) {
        const pl = probeLog();
        would = unlocks(work, owned, asof, pl);
        if (pl.p.count) log.push(pl.p);
      }
      result = { rows, would };
    } else if (type === 'mylist') {
      const pl = probeLog();
      result = myList(ev.data.works, ev.data.owned, ev.data.asof, pl);
      log.push(pl.p);
    } else {
      throw new Error(`unknown request ${type}`);
    }
    post({ id, type, ok: true, result, log, ms: performance.now() - t });
  } catch (e) {
    post({ id, type, ok: false, error: String(e.message || e), log, ms: performance.now() - t });
  }
};

boot().catch((e) => post({ type: 'fatal', error: String(e.message || e) }));
