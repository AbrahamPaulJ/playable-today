// Playable Today: the page. All graph work happens in src/worker.js (Relate in WebAssembly); this file owns the UI.
const $ = (s) => document.querySelector(s);
const pad = (n) => String(n).padStart(2, '0');
const isoOf = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
const TODAY = isoOf(new Date());
const MIN_DATE = '2019-01-01';
const DAY = 864e5;
const utc = (iso) => { const [y, m, d] = iso.split('-').map(Number); return Date.UTC(y, m - 1, d); };
const dayIndex = (iso) => Math.round((utc(iso) - utc(MIN_DATE)) / DAY);
const isoFromIndex = (i) => new Date(utc(MIN_DATE) + i * DAY).toISOString().slice(0, 10);
const fmtDate = (iso) => new Date(utc(iso)).toLocaleDateString(undefined, { day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC' });
const nf = new Intl.NumberFormat();
const plural = (n, one, many = `${one}s`) => `${n} ${n === 1 ? one : many}`;

const DEFAULT_OWNED = ['switch', 'nso-expansion', 'ps5', 'pc'];
const DEFAULT_WORK = 'Teenage Mutant Ninja Turtles: Turtles in Time';  // lands on a working compilation hop
const DEMO = ['Teenage Mutant Ninja Turtles: Turtles in Time', 'Super Mario Sunshine', 'F-Zero GX', 'Halo: Combat Evolved', 'Jak and Daxter', "Demon's Souls"];
// Pinned by Wikidata QID: a lookup by key is instant, and titles such as "Demon's Souls" also name a remake.
const DEMO_KEYS = { 'Teenage Mutant Ninja Turtles: Turtles in Time': 'Q2297364', 'Super Mario Sunshine': 'Q639955', 'F-Zero GX': 'Q1940315',
  'Halo: Combat Evolved': 'Q276217', 'Jak and Daxter': 'Q1784103', "Demon's Souls": 'Q1153708' };
const DEMO_SHORT = { 'Teenage Mutant Ninja Turtles: Turtles in Time': 'Turtles in Time' };
// Dates where the demo games change; each is a date in the graph's own OFFERS / SELLS edges.
const MOMENTS = [
  { d: '2020-12-01', label: 'Dec 2020', note: '3D All-Stars on sale' },
  { d: '2022-01-01', label: 'Jan 2022', note: 'after All-Stars left sale' },
  { d: '2022-06-13', label: 'Jun 2022', note: 'PS Plus Premium' },
  { d: '2025-06-05', label: 'Jun 2025', note: 'Switch 2' },
  { d: '2026-08-13', label: 'Aug 2026', note: 'Sunshine on GameCube classics' },
  { d: TODAY, label: 'Today', note: '' },
];

// ---------- DOM helper (text only; data never becomes HTML) ----------
function h(tag, attrs = {}, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v == null || v === false) continue;
    if (k === 'class') el.className = v;
    else if (k.startsWith('on')) el.addEventListener(k.slice(2), v);
    else if (k === 'style') el.style.cssText = v;
    else el.setAttribute(k, v === true ? '' : v);
  }
  for (const c of kids.flat(Infinity)) if (c != null && c !== false) el.append(c instanceof Node ? c : String(c));
  return el;
}
const svg = (markup) => { const t = document.createElement('template'); t.innerHTML = markup.trim(); return t.content.firstChild; };
const ICON = {
  buy: '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M1.5 2h2l1.6 8h7.4l1.5-5.5H4.3"/><circle cx="6.5" cy="13" r="1"/><circle cx="11.5" cy="13" r="1"/></svg>',
  subscription: '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M13 6.5A5 5 0 0 0 3.6 5M3 9.5A5 5 0 0 0 12.4 11"/><path d="M3.3 2.5v2.8h2.8M12.7 13.5v-2.8H9.9"/></svg>',
  copy: '<svg viewBox="0 0 16 16" aria-hidden="true"><circle cx="8" cy="8" r="6"/><circle cx="8" cy="8" r="1.6"/></svg>',
  stream: '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M4.5 12.5h7a3 3 0 0 0 .4-6 4 4 0 0 0-7.7.9A2.6 2.6 0 0 0 4.5 12.5z"/></svg>',
  none: '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="m6 18 12-12"/></svg>',
  graph: '<svg viewBox="0 0 16 16" aria-hidden="true"><circle cx="3.5" cy="8" r="2"/><circle cx="12.5" cy="3.5" r="2"/><circle cx="12.5" cy="12.5" r="2"/><path d="M5.3 7.1 10.7 4.4M5.3 8.9l5.4 2.7"/></svg>',
};

// ---------- State ----------
const store = {
  get(k, d) { try { const v = localStorage.getItem(`playable.${k}`); return v ? JSON.parse(v) : d; } catch { return d; } },
  set(k, v) { try { localStorage.setItem(`playable.${k}`, JSON.stringify(v)); } catch { /* private mode */ } },
};
const hash = new URLSearchParams(location.hash.slice(1));
const state = {
  owned: hash.get('own') ? hash.get('own').split(',').filter(Boolean) : store.get('owned', DEFAULT_OWNED),
  asof: /^\d{4}-\d\d-\d\d$/.test(hash.get('asof') || '') ? clampDate(hash.get('asof')) : TODAY,
  work: null, // {key, title, year}
  list: store.get('list', []),
  meta: null,
};
function clampDate(iso) { return iso < MIN_DATE ? MIN_DATE : iso > TODAY ? TODAY : iso; }
function writeHash() {
  const p = new URLSearchParams();
  if (state.work) p.set('g', state.work.key);
  if (state.asof !== TODAY) p.set('asof', state.asof);
  if (hash.get('own')) p.set('own', state.owned.join(','));
  history.replaceState(null, '', `${location.pathname}${location.search}${p.toString() ? `#${p}` : ''}`);
}

// ---------- Worker ----------
const worker = new Worker(new URL('./worker.js', import.meta.url), { type: 'module', name: location.hash.includes('debug') ? 'debug' : 'playable' });
let seq = 0;
const pending = new Map();
let resolveReady;
const ready = new Promise((r) => { resolveReady = r; });
const logs = { routes: null, search: null, mylist: null, graph: null };
window.playable = { state, logs };
async function ask(type, payload) {
  await ready;
  return new Promise((resolve) => {
    const id = ++seq;
    pending.set(id, resolve);
    worker.postMessage({ id, type, ...payload });
  });
}
worker.onmessage = (ev) => {
  const m = ev.data;
  if (m.type === 'progress') return showProgress(m.phase, m.frac);
  if (m.type === 'ready') return onReady(m.meta);
  if (m.type === 'fatal') return fatal(m.error);
  const res = pending.get(m.id);
  if (!res) return;
  pending.delete(m.id);
  if (!m.ok) console.warn(`[worker] ${m.type}: ${m.error}`);
  res(m);
};
worker.onerror = (e) => fatal(e.message || 'the worker failed to start');

function showProgress(phase, frac) {
  $('#load-phase').textContent = phase;
  $('#load-fill').style.width = `${Math.round(frac * 100)}%`;
  $('#load-bar').setAttribute('aria-valuenow', String(Math.round(frac * 100)));
}
function fatal(msg) {
  document.body.dataset.state = 'error';
  $('#engine').classList.add('error');
  $('#engine-text').textContent = 'Could not start';
  const result = $('#result');
  result.setAttribute('aria-busy', 'false');
  result.replaceChildren(h('div', { class: 'error-box', role: 'alert' },
    h('strong', {}, 'The graph did not load. '), msg,
    h('p', { class: 'hint' }, 'If you are running this locally, build the store with "python -I -m playable.export" (writes web/public/data/) and serve web/ over HTTP.')));
  console.error(msg);
}

// ---------- Names ----------
const names = () => {
  const n = {};
  for (const p of state.meta.platforms) n[p.id] = p.name;
  for (const s of state.meta.services) n[s.id] = s.name;
  return n;
};

// ---------- What do you own? ----------
function serviceFamilies(services) {
  const buyable = services.filter((s) => !s.included_in.length);
  const byId = Object.fromEntries(buyable.map((s) => [s.id, s]));
  const parent = {};
  const find = (x) => (parent[x] && parent[x] !== x ? (parent[x] = find(parent[x])) : x);
  for (const s of buyable) for (const t of s.includes) if (byId[t]) parent[find(t)] = find(s.id);
  const groups = new Map();
  for (const s of buyable) { const r = find(s.id); if (!groups.has(r)) groups.set(r, []); groups.get(r).push(s); }
  return [...groups.values()].map((tiers) => {
    const words = tiers.map((t) => t.name.split(' '));
    let i = 0;
    while (words.every((w) => w[i] && w[i] === words[0][i])) i++;
    const label = words[0].slice(0, i).join(' ') || tiers[0].name;
    return { label, tiers: tiers.map((t) => ({ ...t, short: t.name.slice(label.length).replace(/^[\s+]+/, (m) => (m.includes('+') ? '+ ' : '')).trim() || 'Base membership' })) };
  });
}
function implied(services) {
  const inc = Object.fromEntries(services.map((s) => [s.id, s.includes]));
  const out = {};
  const walk = (id, via) => { for (const t of inc[id] || []) if (!out[t]) { out[t] = via; walk(t, via); } };
  for (const id of state.owned) walk(id, id);
  return out;
}
function renderOwned() {
  const { platforms, services } = state.meta;
  const n = names();
  const toggle = (id, label, extra) => {
    const imp = extra?.impliedBy;
    return h('label', { class: 'tog' },
      h('input', { type: 'checkbox', value: id, checked: state.owned.includes(id) || !!imp, disabled: !!imp,
        onchange: (e) => setOwned(id, e.target.checked) }),
      h('span', {}, label, imp ? h('small', {}, ' included') : null));
  };
  $('#own-platforms').replaceChildren(...platforms.filter((p) => p.current).map((p) => toggle(p.id, p.name)));
  const imp = implied(services);
  $('#own-services').replaceChildren(...serviceFamilies(services).map((f) =>
    h('div', { class: 'svc-group', role: 'group', 'aria-label': f.label },
      h('div', { class: 'hint', style: 'margin:0 0 6px;font-weight:600;color:var(--text-2)' }, f.label),
      h('div', { class: 'toggles' }, f.tiers.map((t) => toggle(t.id, f.tiers.length > 1 ? t.short : t.name, { impliedBy: !state.owned.includes(t.id) && imp[t.id] }))))));
  $('#own-count').textContent = `${state.owned.length} ticked`;
}
function setOwned(id, on, ...more) {
  const set = new Set(state.owned);
  for (const x of [id, ...more]) on ? set.add(x) : set.delete(x);
  state.owned = [...set];
  store.set('owned', state.owned);
  if (hash.get('own')) writeHash();
  renderOwned();
  refresh();
  refreshList();
}
$('#own-reset').addEventListener('click', () => { state.owned = [...DEFAULT_OWNED]; store.set('owned', state.owned); renderOwned(); refresh(); refreshList(); });
const ownEl = $('#own');
const narrow = matchMedia('(max-width: 900px)');
if (narrow.matches) ownEl.open = false;
ownEl.querySelector('summary').addEventListener('click', (e) => { if (!narrow.matches) e.preventDefault(); });
narrow.addEventListener('change', () => { if (!narrow.matches) ownEl.open = true; });

// ---------- As of ----------
const range = $('#asof-range');
const dateIn = $('#asof-date');
range.max = String(dayIndex(TODAY));
dateIn.max = TODAY;
function renderAsof() {
  range.value = String(dayIndex(state.asof));
  range.style.setProperty('--pct', `${(dayIndex(state.asof) / dayIndex(TODAY)) * 100}%`);
  range.setAttribute('aria-valuetext', fmtDate(state.asof));
  dateIn.value = state.asof;
  $('#asof-out').textContent = state.asof === TODAY ? `Today, ${fmtDate(state.asof)}` : fmtDate(state.asof);
  for (const b of document.querySelectorAll('#moments .chip')) b.setAttribute('aria-pressed', String(b.dataset.d === state.asof));
}
function setAsof(iso) {
  state.asof = clampDate(iso);
  renderAsof();
  writeHash();
  refresh();
  refreshList();
}
range.addEventListener('input', () => setAsof(isoFromIndex(Number(range.value))));
dateIn.addEventListener('change', () => { if (dateIn.value) setAsof(dateIn.value); });
(function buildTicks() {
  const total = dayIndex(TODAY);
  const ticks = $('#ticks');
  for (let y = 2019; y <= Number(TODAY.slice(0, 4)); y++) {
    const i = dayIndex(`${y}-01-01`);
    if (total - i < 120 && y !== 2019) continue;
    ticks.append(h('span', { class: 'yr', style: `left:${(i / total) * 100}%` }, String(y)));
  }
  for (const m of MOMENTS) if (m.d !== TODAY) ticks.append(h('span', { class: 'ev', style: `left:${(dayIndex(m.d) / total) * 100}%` }));
  $('#moments').replaceChildren(...MOMENTS.map((m) => h('button', { type: 'button', class: 'chip', 'data-d': m.d, 'aria-pressed': 'false', title: m.note || null,
    onclick: () => setAsof(m.d) }, m.label, m.note ? h('small', {}, m.note) : null)));
})();

// ---------- Search ----------
const input = $('#search-input');
const list = $('#search-list');
let hits = [];
let active = -1;
let searchSeq = 0;
let searchTimer;
function closeList() { list.hidden = true; input.setAttribute('aria-expanded', 'false'); input.removeAttribute('aria-activedescendant'); active = -1; }
function renderHits(text) {
  list.replaceChildren(...(hits.length ? hits.map((r, i) => h('li', { id: `opt-${i}`, role: 'option', 'aria-selected': String(i === active),
    onmousedown: (e) => { e.preventDefault(); choose(r); } },
    h('span', {}, r.title), h('span', { class: r.how === 'fuzzy' ? 'how' : 'yr' }, r.how === 'fuzzy' ? 'close match' : r.year || '')))
    : [h('li', { class: 'empty', role: 'option', 'aria-disabled': 'true' }, `No game in the graph matches “${text}”.`)]));
  list.hidden = false;
  input.setAttribute('aria-expanded', 'true');
  if (active >= 0) input.setAttribute('aria-activedescendant', `opt-${active}`); else input.removeAttribute('aria-activedescendant');
}
async function runSearch(text) {
  const my = ++searchSeq;
  const m = await ask('search', { text });
  if (my !== searchSeq) return;
  logs.search = m;
  renderCypher();
  hits = m.ok ? m.result.hits : [];
  active = hits.length ? 0 : -1;
  if (document.activeElement === input && input.value.trim()) renderHits(text);
}
input.addEventListener('input', () => {
  clearTimeout(searchTimer);
  const text = input.value.trim();
  if (!text) { searchSeq++; closeList(); return; }
  searchTimer = setTimeout(() => runSearch(text), 110);
});
input.addEventListener('keydown', (e) => {
  if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
    if (!hits.length) return;
    e.preventDefault();
    active = (active + (e.key === 'ArrowDown' ? 1 : -1) + hits.length) % hits.length;
    renderHits(input.value.trim());
  } else if (e.key === 'Enter') {
    e.preventDefault();
    clearTimeout(searchTimer);
    if (hits[active]) choose(hits[active]);
    else if (input.value.trim()) runSearch(input.value.trim()).then(() => hits[0] && choose(hits[0]));
  } else if (e.key === 'Escape') closeList();
});
input.addEventListener('blur', () => setTimeout(closeList, 100));
input.addEventListener('focus', () => { if (input.value.trim() && hits.length && state.work?.title !== input.value) renderHits(input.value.trim()); });
function choose(work) {
  closeList();
  input.value = work.title;
  state.work = { key: work.key, title: work.title, year: work.year };
  writeHash();
  updateDemoPressed();
  refresh();
}
// Demo chips: each resolves to a Work through the same search; a title not in this build of the graph is disabled.
const demoWorks = {};
async function buildDemo() {
  const chips = [];
  for (const title of DEMO) {
    const m = await ask('work', { key: DEMO_KEYS[title] });
    const hit = m.ok ? m.result.work : null;
    if (hit) demoWorks[title] = hit;
    chips.push(h('button', { type: 'button', class: 'chip', disabled: !hit, 'data-key': hit?.key, title: hit ? hit.title : 'Not in this build of the graph',
      onclick: () => hit && choose(hit) }, DEMO_SHORT[title] || title));
  }
  $('#demo-chips').replaceChildren(...chips);
  updateDemoPressed();
}
function updateDemoPressed() {
  for (const b of document.querySelectorAll('#demo-chips .chip')) b.setAttribute('aria-pressed', String(!!state.work && b.dataset.key === state.work.key));
}

// ---------- Routes ----------
let busy = false;
let again = false;
async function refresh() {
  if (!state.work || !state.meta) return;
  if (busy) { again = true; return; }
  busy = true;
  const result = $('#result');
  result.dataset.busy = 'true';
  do {
    again = false;
    const ask_ = { work: state.work.key, owned: [...state.owned], asof: state.asof };
    const m = await ask('routes', ask_);
    m.q = ask_;
    logs.routes = m;
    if (!again) { renderResult(ask_, m); updateGraph(); }
    renderCypher();
  } while (again);
  busy = false;
  result.dataset.busy = 'false';
}

const SOURCE_NAMES = [[/wikipedia\.org/, 'Wikipedia'], [/blog\.playstation\.com/, 'PlayStation Blog'], [/wikidata\.org/, 'Wikidata'], [/gamehistory\.org/, 'VGHF']];
function sourceLink(url) {
  if (typeof url === 'string' && /^Q\d+$/.test(url)) url = `https://www.wikidata.org/wiki/${url}`;  // bare QID source
  if (typeof url !== 'string' || !/^https?:\/\//.test(url)) return null;
  let label;
  try { const u = new URL(url); label = SOURCE_NAMES.find(([re]) => re.test(u.hostname))?.[1] || u.hostname.replace(/^www\./, ''); } catch { return null; }
  const rev = url.match(/[?&]oldid=(\d+)/);
  return h('a', { class: 'src', href: url, target: '_blank', rel: 'noopener noreferrer', title: url }, rev ? `${label} rev. ${rev[1]}` : label);
}
// `rel`: the Relate relationship the arrow into this hop follows, drawn on the arrow.
function node(cls, k, v, src, tag, rel) {
  return h('li', { class: 'hop', 'data-rel': rel || null, title: rel ? `follows :${rel}` : null }, h('div', { class: `node ${cls}` },
    h('span', { class: 'k' }, k), h('span', { class: 'v' }, v, tag ? h('span', { class: 'tag' }, ` · ${tag}`) : null), sourceLink(src)));
}
const KIND = { remake: 'Edition', remaster: 'Remaster', port: 'Port', compilation: 'Included in', derivative: 'Edition', edition: 'Edition' };
// A route's headline, as on its card (and on its chip in the graph view).
function routeTitle(r) {
  if (r.how === 'buy') return `Buy from ${r.via}`;
  if (r.how === 'subscription') return `${r.streaming ? 'Stream with' : 'Included with'} ${r.via.split(' > ')[0]}`;
  if (r.how === 'buy (listing not checked)') return `Probably on sale: ${r.via}`;
  return 'Play the copy you already have';
}
// Where a "buy" route can send you: the store page itself when the listing came from the store, else a search there.
const STORE_PAGE = /^https:\/\/(store\.playstation\.com|www\.xbox\.com|www\.nintendo\.com|store\.steampowered\.com|www\.gog\.com)\//;
const STORE_SEARCH = [
  [/playstation/i, (q) => `https://store.playstation.com/en-us/search/${encodeURIComponent(q)}`],
  [/microsoft|xbox/i, (q) => `https://www.xbox.com/en-US/search/results/games?q=${encodeURIComponent(q)}`],
  [/nintendo|eshop/i, (q) => `https://www.nintendo.com/us/search/#q=${encodeURIComponent(q)}`],
  [/steam/i, (q) => `https://store.steampowered.com/search/?term=${encodeURIComponent(q)}`],
  [/gog/i, (q) => `https://www.gog.com/en/games?query=${encodeURIComponent(q)}`],
];
function storeLink(store, release, src) {
  const page = src && STORE_PAGE.test(src) ? src.split(' ')[0] : null;
  const search = STORE_SEARCH.find(([re]) => re.test(store || ''));
  const href = page || (search && search[1](release));
  if (!href) return null;
  return h('a', { class: 'btn sm store-link', href, target: '_blank', rel: 'noopener noreferrer',
    title: page ? `${store}: the listing this route comes from` : `Search ${store} for "${release}" (we have no store page for this listing)` },
    page ? 'Store page ↗' : `Search ${store.replace(/ \(.*\)$/, '')} ↗`);
}
function routeCard(r) {
  const k = r.chain.length - 1;
  const S = r.sources;
  const hops = [node('game', 'Game', r.chain[0])];
  for (let i = 1; i <= k; i++) hops.push(node('', KIND[r.chain_kinds[i - 1]] || 'Version', r.chain[i], S[i - 1], null, 'DERIVED_FROM'));
  const tag = ['original', 'compilation'].includes(r.release_kind) ? null : r.release_kind;
  hops.push(node('', 'Released as', r.release, S[k], tag, 'RELEASE_OF'));
  const svcByName = Object.fromEntries(state.meta.services.map((s) => [s.name, s]));
  const title = routeTitle(r);
  const badges = [];
  if (r.how === 'buy') {
    badges.push(['buy', 'Buy', 'b-buy']);
    hops.push(node('', 'Store', r.via, S[k + 1], null, 'SELLS'));
    hops.push(node('device', 'Your device', r.device, S[k + 2], null, 'ON'));
  } else if (r.how === 'subscription') {
    badges.push(['subscription', 'Subscription', 'b-sub']);
    hops.push(node('', 'Subscription', r.via.replace(' > ', ' › '), S[k + 1], null, 'OFFERS'));
    hops.push(node('device', 'Your device', r.device, svcByName[r.via.split(' > ').pop()]?.source, null, 'ON'));
  } else if (r.how === 'buy (listing not checked)') {
    badges.push(['buy', 'Listing not checked', 'b-unchecked']);
    hops.push(node('', 'Store', `${r.via} (we have no listing data for this release)`, null, null, 'SHOP_FOR'));
    hops.push(node('device', 'Your device', r.device, S[k + 1], null, 'ON'));
  } else {
    badges.push(['copy', 'Your copy (BC)', 'b-copy']);
    hops.push(node('', 'Your copy', 'Disc or earlier purchase'));
    hops.push(node('device', 'Your device', r.device, S[k + 1], null, 'RUNS_ON'));
  }
  if (r.streaming) badges.push(['stream', 'Streaming', 'b-stream']);
  const shop = r.how === 'buy' ? storeLink(r.via, r.release, S[k + 1])
    : r.how === 'buy (listing not checked)' ? storeLink(r.via, r.release, null) : null;
  return h('article', { class: 'card', 'data-how': r.how },
    h('div', { class: 'card-top' },
      h('div', { class: 'badges' }, badges.map(([ic, label, cls]) => h('span', { class: `badge ${cls}` }, svg(ICON[ic]), label))),
      h('span', { class: 'card-title' }, title, h('span', { style: 'color:var(--text-3);font-weight:500' }, ` on ${r.device}`)), shop),
    h('ol', { class: 'chain', 'aria-label': 'Path through the graph' }, hops));
}
function renderResult(q, m) {
  const result = $('#result');
  result.setAttribute('aria-busy', 'false');
  const w = state.work;
  const head = h('div', { class: 'game-head' },
    h('div', {},
      h('h2', {}, w.title, w.year ? h('span', { class: 'yr' }, ` (${w.year})`) : null),
      m.ok ? h('p', {}, m.result.rows.length
        ? [h('span', { class: 'count' }, `${plural(m.result.rows.length, 'way')} to play`), ` on what you own, as of ${fmtDate(q.asof)}.`]
        : `As of ${fmtDate(q.asof)}.`) : null),
    h('div', { class: 'head-actions' },
      graphToggle(),
      h('button', { type: 'button', class: 'btn ghost', disabled: state.list.some((x) => x.key === w.key), onclick: (e) => { addToList(w); e.target.disabled = true; } },
        state.list.some((x) => x.key === w.key) ? 'In my list' : '+ My list')));
  result.dataset.work = q.work;
  result.dataset.asof = q.asof;
  if (!m.ok) {
    result.dataset.routes = '-1';
    result.replaceChildren(head, h('div', { class: 'error-box', role: 'alert' }, `The query failed: ${m.error}`));
    return;
  }
  const { rows, would, related = [] } = m.result;
  result.dataset.routes = String(rows.length);
  const rel = related.length ? h('p', { class: 'related hint', id: 'related' }, 'Not the same game, but related: ',
    related.slice(0, 5).map((x, i) => [i ? '; ' : '', h('a', { href: '#', onclick: (e) => { e.preventDefault(); choose({ key: x.key, title: x.title, year: x.year }); } }, x.title),
      ` (${x.kind}${x.year ? `, ${x.year}` : ''})`])) : null;
  if (rows.length) {
    result.replaceChildren(head, h('div', { class: 'cards' }, rows.map(routeCard)), ...(rel ? [rel] : []));
    return;
  }
  const n = names();
  const empty = h('div', { class: 'empty', id: 'empty' },
    h('h3', {}, svg(ICON.none), 'No legal route on what you own'),
    h('p', {}, `Nothing you ticked plays ${w.title} as of ${fmtDate(q.asof)}.`));
  if (would.length) {
    // Single purchases first, then console + subscription pairs where neither half alone opens a route.
    const shown = [...would.filter((x) => x.buy.length === 1).slice(0, 6), ...would.filter((x) => x.buy.length > 1).slice(0, 4)];
    empty.append(h('div', { class: 'would' }, h('h4', {}, 'What would open a route'),
      h('ul', { id: 'would' }, shown.map((x) => h('li', { 'data-buy': x.buy.join('+') },
        h('span', {}, h('span', { class: 'what' }, x.buy.map((id) => n[id] || id).join(' + ')), h('span', { class: 'n' }, plural(x.routes, 'route'))),
        h('button', { type: 'button', class: 'btn', onclick: () => setOwned(x.buy[0], true, ...x.buy.slice(1)) }, 'I have this'))))));
  } else {
    empty.append(h('p', { class: 'hint' }, 'No console or subscription you could add opens a route on this date: the game was not legally on sale or on a service anywhere the graph tracks. Try another date.'));
  }
  result.replaceChildren(head, empty, ...(rel ? [rel] : []));
}

// ---------- Show the Cypher ----------
const KW = /(\/\/[^\n]*)|('(?:[^'\\]|\\.)*')|(\$[A-Za-z_]\w*)|\b(MATCH|OPTIONAL|WITH|AS|CALL|WHERE|AND|OR|NOT|IS|NULL|RETURN|UNION|CASE|WHEN|THEN|ELSE|END|IN|ORDER|BY|DESC|ASC|SEARCH|FULLTEXT|INDEX|FOR|LIMIT|SCORE|DISTINCT|UNWIND|CREATE)\b/g;
function highlight(src) {
  const pre = h('pre', { class: 'code' });
  const code = h('code');
  let last = 0;
  for (const m of src.matchAll(KW)) {
    code.append(src.slice(last, m.index));
    const cls = m[1] ? 'cm' : m[2] ? 'st' : m[3] ? 'pa' : 'kw';
    code.append(h('span', { class: cls }, m[0]));
    last = m.index + m[0].length;
  }
  code.append(src.slice(last));
  pre.append(code);
  return pre;
}
const ms = (x) => `${x < 10 ? x.toFixed(1) : Math.round(x)} ms`;
function entry(e, open) {
  const title = e.count ? `${e.label} × ${e.count}` : e.label;
  const stats = e.count ? `${ms(e.ms)} total, ${ms(e.ms / e.count)} each` : `${ms(e.ms)} · ${plural(e.rows, 'row')}`;
  const body = [highlight(e.cypher.trim()), h('p', { class: 'schema' }, `params ${JSON.stringify(e.params)}`)];
  if (open) return h('div', { class: 'cy-entry' }, h('h4', {}, title, h('span', { class: 'ms' }, stats)), body);
  return h('details', { class: 'cy-entry' }, h('summary', {}, h('strong', {}, title), ' ', h('span', { class: 'ms', style: 'color:var(--text-3)' }, stats)), body);
}
function renderCypher() {
  const body = $('#cypher-body');
  const parts = [h('p', { class: 'schema' }, '(:Work)<-[:DERIVED_FROM*0..3]-(:Work)<-[:RELEASE_OF]-(:Release)<-[:SELLS|OFFERS]-(:Store|:Service)-[:ON]->(:Platform)<-[:PLAYS*0..1]-(:Platform)')];
  const r = logs.routes;
  if (r) {
    const [main, ...rest] = r.log;
    if (main) parts.push(entry(main, true));
    for (const e of rest) parts.push(entry(e, false));
    $('#cypher-ms').textContent = main ? `· last run ${ms(main.ms)}` : '';
  }
  for (const [label, m] of [['Graph view', logs.graph], ['Search', logs.search], ['My list', logs.mylist]]) {
    if (m?.log?.length) parts.push(h('h4', { style: 'margin:16px 0 0;font-size:12px;text-transform:uppercase;letter-spacing:.06em;color:var(--text-3)' }, label), ...m.log.map((e) => entry(e, false)));
  }
  body.replaceChildren(...parts);
}

// ---------- Graph view ----------
// Lazy: src/graph3d.js and three.js load on first open. The nodes come from queries/graph.cypher (one statement per
// game, run in the worker); the lit paths are the route rows the cards above show, for the same date and owned set.
const gv = { open: false, view: null, mod: null, work: null, busy: false, again: false };
const gvSec = $('#graph-view');
const reduceMotion = matchMedia('(prefers-reduced-motion: reduce)');
function graphToggle() {
  return h('button', { type: 'button', class: 'btn ghost gv-toggle', 'aria-expanded': String(gv.open), 'aria-controls': 'graph-view',
    onclick: () => setGraphOpen(!gv.open, true) }, svg(ICON.graph), h('span', {}, gv.open ? 'Hide the graph' : 'See the graph'));
}
function setGraphOpen(on, byUser) {
  gv.open = on;
  if (byUser) store.set('graph', on);
  gvSec.hidden = !on;
  for (const b of document.querySelectorAll('.gv-toggle')) {
    b.setAttribute('aria-expanded', String(on));
    if (b.id !== 'gv-close') b.lastChild.textContent = on ? 'Hide the graph' : 'See the graph';
  }
  if (on) {
    updateGraph();
    if (byUser) gvSec.scrollIntoView({ behavior: reduceMotion.matches ? 'auto' : 'smooth', block: 'nearest' });
  } else {
    gv.view?.dispose();
    gv.view = null;
    gv.work = null;
    gvSec.dataset.state = 'closed';
    if (byUser) document.querySelector('#result .gv-toggle')?.focus();
  }
}
async function updateGraph() {
  if (!gv.open || !state.work || !state.meta) return;
  if (gv.busy) { gv.again = true; return; }
  gv.busy = true;
  try {
    do { gv.again = false; await graphOnce(); } while (gv.again && gv.open);
  } finally { gv.busy = false; }
}
async function graphOnce() {
  const stage = $('#gv-stage');
  try {
    if (!gv.view) {
      gvSec.dataset.state = 'loading';
      $('#gv-meta').textContent = 'Loading three.js…';
      const t0 = performance.now();
      gv.mod ||= import('./graph3d.js');
      const mod = await gv.mod;
      if (!gv.open) return;
      const view = await mod.createGraphView(stage, { sourceLink, fmtDate, routeTitle });
      if (!gv.open) { view.dispose(); return; }
      gv.view = view;
      gv.openMs = performance.now() - t0;
      stage.querySelector('canvas').setAttribute('aria-describedby', 'gv-desc');
    }
    const key = state.work.key;
    if (gv.work !== key) {
      const m = await ask('graph', { work: key });
      logs.graph = m;
      renderCypher();
      if (!m.ok) throw new Error(m.error);
      if (!gv.view) return;
      gv.view.setGraph(m.result.rows, state.work);
      gv.work = key;
      gv.queryMs = m.log[0]?.ms ?? m.ms;
    }
    const r = logs.routes;
    if (!r?.ok || r.q.work !== key || !gv.view) return;  // the routes for this game are on their way; refresh() calls again
    const out = gv.view.setRoutes({ rows: r.result.rows, asof: r.q.asof, owned: r.q.owned });
    renderGraphChrome(r, out);
    gvSec.dataset.state = 'ready';
    Object.assign(window.playable, { graph: { openMs: gv.openMs, queryMs: gv.queryMs, view: gv.view } });
  } catch (e) {
    console.warn(`[graph] ${e.message || e}`);
    gv.view?.dispose();
    gv.view = null;
    gv.work = null;
    gvSec.dataset.state = 'error';
    $('#gv-meta').textContent = '';
    stage.replaceChildren(h('p', { class: 'gv-fail' }, `The graph view could not start (${e.message || e}). The route cards above show the same paths, hop by hop.`));
  }
}
function renderGraphChrome(r, out) {
  const rows = r.result.rows;
  const st = $('#gv-stage');
  $('#gv-meta').replaceChildren(
    `${plural(Number(st.dataset.nodes), 'node')} · ${plural(Number(st.dataset.edges), 'relationship')} from graph.cypher in ${ms(gv.queryMs)} · `,
    h('strong', {}, rows.length ? `${plural(out.matched, 'route')} lit` : 'no route'), ` on ${fmtDate(r.q.asof)}`,
    h('span', { class: 'gv-how' }, narrowPhone.matches ? ' · tap a node or line for its source' : ' · drag to turn, click a node or line for its source'));
  $('#gv-routes').replaceChildren(...rows.map((x, i) => h('li', {}, h('button', { type: 'button', class: 'gv-route', 'aria-pressed': 'false',
    onclick: (e) => {
      const s = gv.view?.solo(i);
      for (const b of document.querySelectorAll('#gv-routes .gv-route')) b.setAttribute('aria-pressed', 'false');
      if (s === i) e.currentTarget.setAttribute('aria-pressed', 'true');
    } }, h('span', { class: 'n' }, String(i + 1)), `${routeTitle(x)} on ${x.device}`))));
  $('#gv-desc').textContent = out.summary;
}
const narrowPhone = matchMedia('(max-width: 599px)');
$('#gv-close').addEventListener('click', () => setGraphOpen(false, true));
$('#gv-reset').addEventListener('click', () => { gv.view?.reset(); for (const b of document.querySelectorAll('#gv-routes .gv-route')) b.setAttribute('aria-pressed', 'false'); });
$('#gv-zin').addEventListener('click', () => gv.view?.zoom(0.8));
$('#gv-zout').addEventListener('click', () => gv.view?.zoom(1.25));

// ---------- My list ----------
function saveList() { store.set('list', state.list); renderListChips(); refreshList(); }
function addToList(w) { if (!state.list.some((x) => x.key === w.key)) { state.list.push({ key: w.key, title: w.title }); saveList(); } }
function renderListChips() {
  $('#ml-list').replaceChildren(...state.list.map((w) => h('li', {}, w.title,
    h('button', { type: 'button', 'aria-label': `Remove ${w.title}`, onclick: () => { state.list = state.list.filter((x) => x.key !== w.key); saveList(); if (state.work) refresh(); } }, '×'))));
  $('#ml-clear').hidden = !state.list.length;
}
$('#ml-add').addEventListener('click', () => { if (state.work) { addToList(state.work); refresh(); } });
$('#ml-demo').addEventListener('click', () => { for (const t of DEMO) if (demoWorks[t]) addToList(demoWorks[t]); if (state.work) refresh(); });
$('#ml-clear').addEventListener('click', () => { state.list = []; saveList(); if (state.work) refresh(); });
let listTimer;
let listSeq = 0;
function refreshList() {
  clearTimeout(listTimer);
  $('#ml-out').dataset.ready = 'false';
  listTimer = setTimeout(async () => {
    const out = $('#ml-out');
    if (!state.list.length || !state.meta) { out.replaceChildren(h('p', { class: 'hint' }, 'Your list is empty.')); out.dataset.ready = 'true'; return; }
    const my = ++listSeq;
    out.dataset.ready = 'false';
    const m = await ask('mylist', { works: state.list.map((w) => w.key), owned: [...state.owned], asof: state.asof });
    if (my !== listSeq) return;
    logs.mylist = m;
    renderCypher();
    if (!m.ok) { out.replaceChildren(h('p', { class: 'hint' }, `The query failed: ${m.error}`)); return; }
    const title = Object.fromEntries(state.list.map((w) => [w.key, w.title]));
    const n = names();
    const { already, locked, ranked } = m.result;
    const total = state.list.length;
    const parts = [h('p', { class: 'ml-sum' },
      h('strong', {}, `${already.length} of ${total}`), ` already playable on what you own, as of ${fmtDate(state.asof)}`,
      already.length ? ` (${already.map((k) => title[k]).join(', ')}).` : '.')];
    if (ranked.length) {
      parts.push(h('ol', { class: 'bars', id: 'ml-bars', 'aria-label': 'Purchases ranked by games unlocked' }, ranked.slice(0, 8).map((x) =>
        h('li', { title: `${n[x.buy]} opens: ${x.opens.map((k) => title[k]).join(', ')}` },
          h('span', { class: 'lbl' }, n[x.buy] || x.buy),
          h('span', { class: 'track' }, h('span', { class: 'fill', style: `width:${(x.opens.length / total) * 100}%` }), h('span', { class: 'val' }, `+${x.opens.length} of ${total}`)),
          h('span', { class: 'games' }, x.opens.map((k) => title[k]).join(' · '))))));
    } else if (locked.length) {
      parts.push(h('p', { class: 'hint' }, 'No single console or subscription opens any of the rest on this date.'));
    }
    parts.push(h('p', { class: 'hint' }, `One Cypher statement for all ${total} games (purchases.cypher, in "Show the Cypher" below) in ${ms(m.ms)}.`));
    out.replaceChildren(...parts);
    out.dataset.ready = 'true';
  }, 250);
}

// ---------- Query the graph yourself ----------
const SAVED = new URL('../public/queries/saved/', import.meta.url);
let savedList = null;
async function loadSaved() {
  if (savedList) return;
  savedList = await fetch(new URL('index.json', SAVED)).then((r) => r.json());
  $('#cx-saved').replaceChildren(h('option', { value: '' }, 'Write your own…'),
    ...savedList.map((x) => h('option', { value: x.file }, x.title)));
  $('#cx-saved').value = savedList[0]?.file || '';
  await pickSaved();
}
async function pickSaved() {
  const f = $('#cx-saved').value;
  const x = savedList.find((s) => s.file === f);
  if (!x) { $('#cx-desc').textContent = ''; return; }
  $('#cx-text').value = await fetch(new URL(x.file, SAVED)).then((r) => r.text());
  // A saved query's `asof` follows the page's date slider.
  $('#cx-params').value = JSON.stringify('asof' in x.params ? { ...x.params, asof: state.asof } : x.params);
  $('#cx-desc').textContent = x.description;
}
const cell = (v) => (v == null ? '' : Array.isArray(v) && v.every((x) => typeof x !== 'object') ? v.join('; ') : typeof v === 'object' ? JSON.stringify(v) : String(v));
async function runConsole() {
  const out = $('#cx-out');
  let params;
  try { params = JSON.parse($('#cx-params').value || '{}'); } catch { out.replaceChildren(h('p', { class: 'cx-err' }, 'Parameters must be JSON, like {"since": "2024-01-01"}.')); return; }
  out.dataset.ready = 'false';
  const m = await ask('cypher', { cypher: $('#cx-text').value, params });
  $('#cx-ms').textContent = ms(m.ms);
  if (!m.ok) { out.replaceChildren(h('p', { class: 'cx-err' }, m.error)); out.dataset.ready = 'true'; return; }
  const { rows, total } = m.result;
  const cols = [...new Set(rows.flatMap((r) => Object.keys(r)))];
  out.replaceChildren(
    h('p', { class: 'hint' }, `${plural(total, 'row')} in ${ms(m.ms)}${total > rows.length ? ` (first ${rows.length} shown)` : ''}.`),
    rows.length ? h('div', { class: 'cx-scroll' }, h('table', { class: 'cx-table' },
      h('thead', {}, h('tr', {}, cols.map((c) => h('th', {}, c)))),
      h('tbody', {}, rows.map((r) => h('tr', {}, cols.map((c) => h('td', {}, cell(r[c])))))))) : null);
  out.dataset.ready = 'true';
}
$('#console').addEventListener('toggle', () => { if ($('#console').open) loadSaved().catch((e) => { $('#cx-out').textContent = String(e); }); });
$('#cx-saved').addEventListener('change', () => pickSaved());
$('#cx-run').addEventListener('click', () => runConsole());
$('#cx-text').addEventListener('keydown', (e) => { if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') { e.preventDefault(); runConsole(); } });

// ---------- Start ----------
async function onReady(meta) {
  state.meta = meta;
  const valid = new Set([...meta.platforms.map((p) => p.id), ...meta.services.map((s) => s.id)]);
  state.owned = state.owned.filter((x) => valid.has(x));
  resolveReady();
  const secs = (meta.totalMs / 1000).toFixed(1);
  $('#engine').classList.add('ready');
  $('#engine-text').replaceChildren(h('span', {}, 'Relate 1.5.0 in WebAssembly'), h('span', { class: 'e2' }, ` · the CLI's own store, opened read-only from opfs://${meta.store} · ${nf.format(meta.nodes)} nodes · ${nf.format(meta.rels)} relationships · ready in ${secs} s`));
  $('#graph-built').textContent = `graph built ${meta.generated}`;
  renderOwned();
  renderAsof();
  renderListChips();
  await buildDemo();
  const key = hash.get('g');
  let w = null;
  if (key) w = (await ask('work', { key })).result?.work;
  w ||= demoWorks[DEFAULT_WORK] || Object.values(demoWorks)[0];
  if (w) choose(w);
  input.value = '';
  refreshList();
  Object.assign(window.playable, { meta, timings: { downloadMs: meta.downloadMs, loadMs: meta.loadMs, totalMs: meta.totalMs } });
  document.body.dataset.state = 'ready';
  // The graph view opens by default on wide screens (or as last left), once the page is idle, so it never delays
  // the first answer.
  if (store.get('graph', null) ?? matchMedia('(min-width: 1100px)').matches) {
    const go = () => setGraphOpen(true, false);
    if ('requestIdleCallback' in window) requestIdleCallback(go, { timeout: 1500 }); else setTimeout(go, 300);
  }
}
renderAsof();
