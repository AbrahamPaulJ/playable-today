// The page's database thread. Owns one in-memory RelateDb (Relate compiled to WebAssembly), replays
// public/graph.json into it, then answers search / routes / unlock / my-list requests with Cypher.
// The route query is public/queries/routes.cypher, a byte-for-byte copy of queries/routes.cypher
// (tools/web_assets.py), so the browser runs the same statement as the Python CLI.
import init, { RelateDb } from 'https://cdn.jsdelivr.net/npm/@relate/relate-wasm@1.5.0/relate.js';
import { loadGraph } from './load.js';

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

async function fetchWithProgress(url, onBytes) {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`${url.pathname.split('/').pop()}: HTTP ${res.status}`);
  const encoded = res.headers.get('content-encoding');
  const total = encoded ? 0 : Number(res.headers.get('content-length')) || 0;
  if (!res.body) return res.text();
  const reader = res.body.getReader();
  const chunks = [];
  let got = 0;
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    chunks.push(value);
    got += value.length;
    onBytes(got, total);
  }
  const all = new Uint8Array(got);
  let o = 0;
  for (const c of chunks) { all.set(c, o); o += c.length; }
  return new TextDecoder().decode(all);
}

// The curated files' order (Nintendo, PlayStation, Xbox, computers), not the export's alphabetical one.
function inOrder(rows, curated) {
  const rank = Object.fromEntries(Object.keys(curated).map((k, i) => [k, i]));
  return [...rows].sort((a, b) => (rank[a.id] ?? 1e9) - (rank[b.id] ?? 1e9));
}

async function boot() {
  const t0 = performance.now();
  post({ type: 'progress', phase: 'Starting Relate (WebAssembly)', frac: 0.02 });
  const [, routesText, idsText] = await Promise.all([
    init(),
    fetch(new URL('queries/routes.cypher', PUBLIC)).then((r) => { if (!r.ok) throw new Error(`routes.cypher: HTTP ${r.status}`); return r.text(); }),
    fetch(new URL('ids.json', PUBLIC)).then((r) => { if (!r.ok) throw new Error(`ids.json: HTTP ${r.status}`); return r.json(); }),
  ]);
  ROUTES = routesText;
  ids = idsText;
  const text = await fetchWithProgress(new URL('graph.json', PUBLIC), (got, total) => {
    const mb = (got / 1e6).toFixed(1);
    post({ type: 'progress', phase: `Downloading the graph (${mb} MB)`, frac: total ? 0.05 + 0.35 * (got / total) : 0.2 });
  });
  const tDl = performance.now();
  const g = JSON.parse(text);
  db = new RelateDb();
  loadGraph(db, g, (step, f) => post({ type: 'progress', phase: `Loading into Relate: ${step.replace('_', ' ')}`, frac: 0.4 + 0.6 * f }));
  // The route rows carry release titles; a release is a streaming route when its key starts with `stream:`.
  streamKeys = new Set(g.releases.filter((r) => r.key.startsWith('stream:')).map((r) => `${r.title}|${r.kind}`));
  const nodes = g.platforms.length + g.services.length + g.stores.length + g.works.length + g.releases.length;
  const rels = Object.values(g.rels).reduce((n, v) => n + v.length, 0);
  const includes = {};
  for (const { a, b } of g.rels.INCLUDES_TIER) (includes[a] ||= []).push(b);
  meta = {
    generated: g.generated,
    nodes, rels,
    works: g.works.length,
    downloadMs: tDl - t0,
    loadMs: performance.now() - tDl,
    totalMs: performance.now() - t0,
    platforms: inOrder(g.platforms, ids.platforms).map((p) => ({ ...p, current: ids.platforms[p.id]?.current ?? p.current })),
    services: inOrder(g.services, ids.services).map((s) => ({ ...s, includes: includes[s.id] || [], included_in: ids.services[s.id]?.included_in || [] })),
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
