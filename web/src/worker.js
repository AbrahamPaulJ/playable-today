// The page's database thread. Owns one RelateDb (Relate compiled to WebAssembly) opened read-only on the same store
// the Python CLI builds: `python -m playable.export` packs it into Relate's OPFS layout (public/data/store/), this
// worker copies those files into the browser's origin-private file system once per store version, then opens
// `opfs://playable-<version>`. It answers search / routes / unlock / my-list requests with Cypher.
// The route query is public/queries/routes.cypher, a byte-for-byte copy of queries/routes.cypher
// (tools/web_assets.py), so the browser runs the same statement as the Python CLI.
import init, { RelateDb } from 'https://cdn.jsdelivr.net/npm/@relate/relate-wasm@1.6.0/relate.js';

const PUBLIC = new URL('../public/', import.meta.url);
const FIND_EXACT = `MATCH (w:Work) WHERE toLower(w.title) = toLower($t)
RETURN w.key AS key, w.title AS title, w.year AS year, 1.0 AS s`;
const FIND = `MATCH (w:Work) SEARCH w IN (FULLTEXT INDEX work_title FOR $q LIMIT 8) SCORE AS s
RETURN w.key AS key, w.title AS title, w.year AS year, s ORDER BY s DESC`;
const WORK = 'MATCH (w:Work {key: $k}) RETURN w.key AS key, w.title AS title, w.year AS year';

let db, ROUTES, RELATED, PURCHASES, GRAPH, ids, streamKeys, meta, titles;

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

// Relate's OPFS layer reads its files through FileSystemSyncAccessHandle.read in many small reads; each call costs
// far more in a browser than a plain file read (opening this store took ~36 s in Chrome against ~8 s in Node). The
// store is opened read-only, so each file is read once into memory and later reads are served from that copy;
// any write or truncate drops the copy.
function cacheOpfsReads() {
  const P = FileSystemSyncAccessHandle.prototype;
  if (P.__playableCached) return P.__playableCached;
  const read = P.read, write = P.write, truncate = P.truncate;
  const cache = new WeakMap();
  const io = { reads: 0, files: 0 };
  P.read = function (buf, opts) {
    let c = cache.get(this);
    if (!c) {
      c = new Uint8Array(this.getSize());
      if (c.length) read.call(this, c, { at: 0 });
      cache.set(this, c);
      io.files++;
    }
    io.reads++;
    const at = opts?.at ?? 0;
    const n = Math.max(0, Math.min(buf.byteLength, c.length - at));
    if (n) new Uint8Array(buf.buffer, buf.byteOffset, n).set(c.subarray(at, at + n));
    return n;
  };
  P.write = function (...a) { cache.delete(this); return write.apply(this, a); };
  P.truncate = function (...a) { cache.delete(this); return truncate.apply(this, a); };
  P.__playableCached = io;
  return io;
}

// Copy the packed store into OPFS (relate/<name>/catalog, slot-NN), once per version; a `.complete` file written
// last marks a finished copy. Older versions are removed. Returns true when it had to download.
async function installStore(store, onProgress, dirName = store.name) {
  const root = await navigator.storage.getDirectory();
  const base = await root.getDirectoryHandle('relate', { create: true });
  for await (const [name] of base.entries()) {  // older versions, and other tabs' copies no longer in use
    if (name.startsWith('playable-') && name !== store.name && name !== dirName) {
      await base.removeEntry(name, { recursive: true }).catch(() => { /* still open in another tab */ });
    }
  }
  const dir = await base.getDirectoryHandle(dirName, { create: true });
  try { await dir.getFileHandle('.complete'); return false; } catch { /* not installed yet */ }
  const total = store.files.reduce((n, f) => n + f.bytes, 0);
  let got = 0;
  for (const f of store.files) {
    const handle = await (await dir.getFileHandle(f.opfs, { create: true })).createSyncAccessHandle();
    try {
      handle.truncate(0);
      let at = 0;
      for (const part of f.parts || [f.served]) {  // big files are served in parts (static hosts cap file size)
        const bytes = await fetchBytes(new URL(`data/store/${part}`, PUBLIC), (n) => { got += n; onProgress(got, total); });
        handle.write(bytes, { at });
        at += bytes.byteLength;
      }
      if (at !== f.bytes) throw new Error(`${f.opfs}: got ${at} bytes, expected ${f.bytes}`);
      handle.flush();
    } finally { handle.close(); }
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
  const [, routesText, relatedText, purchasesText, graphText, idsText, m] = await Promise.all([
    init(),
    fetch(new URL('queries/routes.cypher', PUBLIC)).then((r) => { if (!r.ok) throw new Error(`routes.cypher: HTTP ${r.status}`); return r.text(); }),
    fetch(new URL('queries/related.cypher', PUBLIC)).then((r) => { if (!r.ok) throw new Error(`related.cypher: HTTP ${r.status}`); return r.text(); }),
    fetch(new URL('queries/purchases.cypher', PUBLIC)).then((r) => { if (!r.ok) throw new Error(`purchases.cypher: HTTP ${r.status}`); return r.text(); }),
    fetch(new URL('queries/graph.cypher', PUBLIC)).then((r) => { if (!r.ok) throw new Error(`graph.cypher: HTTP ${r.status}`); return r.text(); }),
    fetch(new URL('ids.json', PUBLIC)).then((r) => { if (!r.ok) throw new Error(`ids.json: HTTP ${r.status}`); return r.json(); }),
    fetch(new URL('data/meta.json', PUBLIC)).then((r) => { if (!r.ok) throw new Error(`meta.json: HTTP ${r.status}`); return r.json(); }),
  ]);
  ROUTES = routesText;
  RELATED = relatedText;
  PURCHASES = purchasesText;
  GRAPH = graphText;
  ids = idsText;
  const downloaded = await installStore(m.store, (got, total) => post({
    type: 'progress', phase: `Downloading the Relate store (${(got / 1e6).toFixed(1)} of ${(total / 1e6).toFixed(1)} MB)`,
    frac: 0.05 + 0.45 * (total ? got / total : 0),
  }));
  const tDl = performance.now();
  post({ type: 'progress', phase: `Opening the store (opfs://${m.store.name}, read-only; about 10 s on a first visit)`, frac: 0.55 });
  const io = cacheOpfsReads();
  const tOpen = performance.now();
  // OPFS access handles are exclusive. A tab that just reloaded may hold them for a moment, so retry briefly; if
  // another tab really has the store open, this tab installs its own copy (from the HTTP cache) and opens that.
  let opened = m.store.name;
  for (let attempt = 0; ; attempt++) {
    try {
      db = await RelateDb.open(`opfs://${opened}`, true);
      break;
    } catch (e) {
      const msg = String(e?.message || e);
      if (!msg.includes('locked') || opened !== m.store.name && attempt > 8) throw e;
      if (attempt === 8 && opened === m.store.name) {
        opened = `${m.store.name}-tab${Math.random().toString(36).slice(2, 8)}`;
        post({ type: 'progress', phase: 'Already open in another tab: making this tab its own copy', frac: 0.5 });
        await installStore(m.store, () => {}, opened);
        attempt = 0;
        continue;
      }
      await new Promise((r) => setTimeout(r, 250));
    }
  }
  const openMs = performance.now() - tOpen;
  const tWarm = performance.now();
  q('MATCH (w:Work {key: $k}) RETURN w.key AS k', { k: 'Q639955' });  // warm the plan cache and indexes
  console.log(`[playable] opened opfs://${m.store.name} in ${openMs.toFixed(0)} ms (${io.reads} OPFS reads served from ${io.files} cached files), first query ${(performance.now() - tWarm).toFixed(0)} ms`);
  if (self.name === 'debug') fetch(new URL(`../beacon?open=${openMs.toFixed(0)}&first=${(performance.now() - tWarm).toFixed(0)}&total=${(performance.now() - t0).toFixed(0)}`, PUBLIC)).catch(() => {});
  streamKeys = new Set(m.stream_releases);
  meta = {
    generated: m.generated,
    nodes: m.nodes, rels: m.rels, works: m.works,
    store: opened, storeBytes: m.store.bytes, downloaded,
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
  const fold = (t) => (t || '').normalize('NFKD').replace(/[̀-ͯ]/g, '').toLowerCase().replace(/[^a-z0-9']+/g, ' ').trim();
  if (!out.length) {  // same title up to accents and punctuation ("Pokemon Red" is "Pokémon Red")
    titles ||= q('MATCH (w:Work) RETURN w.key AS key, w.title AS title, w.year AS year', null, log, 'all titles (once)');
    const f = fold(text);
    add(titles.filter((r) => fold(r.title) === f).sort((a, b) => (a.year ?? 9999) - (b.year ?? 9999)), 'exact');
  }
  const words = text.toLowerCase().replace(/[^\p{L}\p{N}']+/gu, ' ').split(' ').filter((w) => w && !OPS.has(w));
  if (words.length) {
    const typing = words.map((w, i) => (i === words.length - 1 ? `${w}*` : w)).join(' AND ');
    // Titles starting with what was typed first, and among those the original (earliest) before sequels and
    // re-releases, as the CLI ranks them (src/playable/cli.py `find`).
    const norm = (t) => (t || '').normalize('NFKD').replace(/[̀-ͯ]/g, '').toLowerCase().replace(/[^a-z0-9']+/g, ' ').trim();
    const typed = norm(text);
    try {
      const hits = q(FIND, { q: typing }, log, 'full-text, every word');
      hits.sort((a, b) => (norm(b.title).startsWith(typed) - norm(a.title).startsWith(typed))
        || (a.year ?? 9999) - (b.year ?? 9999) || a.title.length - b.title.length);
      add(hits, 'prefix');
    } catch (e) { /* a term the parser refuses */ }
    if (out.length < 3) {
      const fuzzy = words.map((w) => (w.length > 4 ? `${w}~` : w)).join(' ');
      try { add(q(FIND, { q: fuzzy }, log, 'full-text, fuzzy (as the CLI)'), 'fuzzy'); } catch (e) { /* ignore */ }
    }
  }
  return out.slice(0, 8);
}

// One route per (how, where, device, release), keeping the shortest chain; checked routes first (as the CLI does).
const ORDER = { subscription: 0, buy: 1, 'your copy (backward compatible)': 2, 'your copy (on its own console)': 2, 'buy (listing not checked)': 3 };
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

// Purchases, as in the CLI (src/playable/cli.py `purchases`): queries/purchases.cypher (generated from routes.cypher)
// runs the route walk for a whole list of games with every current console and subscription tier counted as owned,
// and groups in Cypher, per game, by what each route needs beyond what you own now. One statement per request.
function purchases(works, owned, asof, log) {
  const plats = Object.entries(ids.platforms).filter(([, v]) => v.current).map(([k]) => k);
  const buyable = Object.entries(ids.services).filter(([, v]) => !(v.included_in || []).length).map(([k]) => k);
  const every = [...new Set([...plats, ...buyable, ...owned])].sort();
  const out = new Map(works.map((w) => [w, []]));
  const rows = q(PURCHASES, { works, owned: every, have: owned, asof }, log,
    `purchases.cypher: routes.cypher for ${works.length === 1 ? 'this game' : `${works.length} games`} with every console and tier owned, grouped by what each route needs`);
  for (const r of rows) out.get(r.work).push({ need: [...r.need].sort(svcFirst), routes: r.routes });
  return out;
}
const svcFirst = (a, b) => (a in ids.services) - (b in ids.services) || a.localeCompare(b);

// How many lower tiers a subscription includes (cli.py `tier_depth`): the cheaper of two equal tiers is listed first.
const tierDepth = (k) => ((ids.services[k] || {}).includes || []).reduce((n, x) => n + 1 + tierDepth(x), 0);

// The purchases that would open a route for one game (cli.py `unlocks`): each single purchase, then each console +
// subscription pair where neither half alone opens one (purchases.cypher drops the others). Singles first, then most
// routes, then the lower tier, then by id.
function unlocks(work, owned, asof, log) {
  const counts = new Map();
  for (const { need, routes: n } of purchases([work], owned, asof, log).get(work)) {
    if (!need.length) continue;
    const k = need.join('+');
    counts.set(k, (counts.get(k) || 0) + n);
  }
  const depth = (buy) => buy.reduce((n, k) => n + tierDepth(k), 0);
  return [...counts].map(([k, n]) => ({ buy: k.split('+'), routes: n })).sort((a, b) =>
    a.buy.length - b.buy.length || b.routes - a.routes || depth(a.buy) - depth(b.buy)
    || (a.buy.join('+') < b.buy.join('+') ? -1 : a.buy.join('+') > b.buy.join('+') ? 1 : 0));
}

// "Which one purchase opens the most of my list?" (cli.py `my_list`): one statement for the whole list.
function myList(works, owned, asof, log) {
  const already = [], locked = [], opensBy = new Map();
  for (const [w, opts] of purchases(works, owned, asof, log)) {
    if (opts.some((o) => !o.need.length)) { already.push(w); continue; }
    locked.push(w);
    for (const o of opts) {
      if (o.need.length !== 1) continue;
      if (!opensBy.has(o.need[0])) opensBy.set(o.need[0], []);
      opensBy.get(o.need[0]).push(w);
    }
  }
  const ranked = [...opensBy].map(([buy, opens]) => ({ buy, opens }))
    .sort((a, b) => b.opens.length - a.opens.length || a.buy.localeCompare(b.buy));
  return { already, locked, ranked };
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
      if (!rows.length) would = unlocks(work, owned, asof, log);
      result = { rows, would, related: q(RELATED, { work }, log, 'related.cypher (not the same game)') };
    } else if (type === 'graph') {
      // The graph view: the game's neighbourhood (queries/graph.cypher) as edge rows, every dated edge with its
      // from/until. Not filtered by date: the page fades edges as the date moves and lights the routes it already has.
      result = { rows: q(GRAPH, { work: ev.data.work }, log, 'graph.cypher (the graph view)') };
    } else if (type === 'cypher') {
      // Your own query, on the store opened read-only (RelateDb.open(..., true)): Relate refuses writes.
      const rows = q(ev.data.cypher, ev.data.params || {}, log, 'your query');
      result = { rows: rows.slice(0, 500), total: rows.length };
    } else if (type === 'mylist') {
      result = myList(ev.data.works, ev.data.owned, ev.data.asof, log);
    } else {
      throw new Error(`unknown request ${type}`);
    }
    post({ id, type, ok: true, result, log, ms: performance.now() - t });
  } catch (e) {
    post({ id, type, ok: false, error: String(e.message || e), log, ms: performance.now() - t });
  }
};

boot().catch((e) => post({ type: 'fatal', error: String(e.message || e) }));
