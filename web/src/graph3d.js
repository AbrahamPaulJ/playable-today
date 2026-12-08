// "See the graph": the real neighbourhood of the current game, drawn in 3D with three.js. Loaded only when the view is
// opened. The nodes and relationships are the rows of queries/graph.cypher (run in the worker on the read-only store);
// the lit paths are the rows of routes.cypher the page already shows as cards, each matched hop by hop to the edges
// drawn here. Nothing is drawn that the store did not return. Dated edges (RUNS_ON, SELLS, OFFERS {from, until}) and
// consoles not yet released fade out when the date excludes them.
const V = '0.187.0';
const CDN = `https://cdn.jsdelivr.net/npm/three@${V}`;
let THREE, OrbitControls, CSS2DRenderer, CSS2DObject;
async function loadThree() {
  if (THREE) return;
  const [t, o, c] = await Promise.all([
    import(`${CDN}/+esm`),
    import(`${CDN}/examples/jsm/controls/OrbitControls.js/+esm`),
    import(`${CDN}/examples/jsm/renderers/CSS2DRenderer.js/+esm`),
  ]);
  THREE = t; OrbitControls = o.OrbitControls; CSS2DRenderer = c.CSS2DRenderer; CSS2DObject = c.CSS2DObject;
}

const TYPE_NAME = { Work: 'Game', Release: 'Release', Store: 'Store', Service: 'Subscription', Platform: 'Platform' };
const REL_GLOSS = {
  DERIVED_FROM: 'is a version of', RELEASE_OF: 'is a release of', RUNS_ON: 'runs on', PLAYS: 'plays games for',
  SELLS: 'sells', OFFERS: 'offers', ON: 'is on', INCLUDES_TIER: 'includes', SHOP_FOR: 'is the console store for',
};
// How a hop reads in the text summary, in the direction the route travels (game -> device).
const HOP = {
  DERIVED_FROM: (h) => (h.e.props.kind === 'compilation' ? 'inside' : `${h.e.props.kind || 'version'}:`), RELEASE_OF: () => 'released as',
  SELLS: () => 'sold by', OFFERS: () => 'offered by', ON: () => 'on', RUNS_ON: () => 'runs on', PLAYS: () => 'played on',
};
const MAX_PARENTS = 8;   // games inside a compilation that is itself the game shown
const MAX_RELATED = 6;   // related games that are not the same game
const MAX_NODES = 70;

const nid = (label, p) => `${label}:${p.key ?? p.id}`;
const name = (n) => n.props.title ?? n.props.name ?? n.props.key ?? n.props.id;
const live = (p, asof) => (p.from == null || p.from <= asof) && (p.until == null || asof < p.until);

// ---------- Model: rows -> nodes and edges, capped ----------
function buildModel(rows, workKey) {
  const nodes = new Map();
  const edges = new Map();
  const add = (label, props) => {
    const id = nid(label, props);
    if (!nodes.has(id)) nodes.set(id, { id, label, props, out: [], in: [] });
    return nodes.get(id);
  };
  for (const r of rows) {
    const a = add(r.a_label, r.a);
    if (!r.type) continue;
    const b = add(r.b_label, r.b);
    const id = `${a.id}|${r.type}|${b.id}|${r.rel.mode ?? ''}`;
    if (!edges.has(id)) edges.set(id, { id, type: r.type, a: a.id, b: b.id, props: r.rel });
  }
  const root = `Work:${workKey}`;
  // The walk the route query follows: works that are the same game, reached from the game along incoming edges.
  const depth = new Map([[root, 0]]);
  const queue = [root];
  while (queue.length) {
    const cur = queue.shift();
    for (const e of edges.values()) {
      if (e.type === 'DERIVED_FROM' && e.b === cur && e.props.same && !depth.has(e.a)) { depth.set(e.a, depth.get(cur) + 1); queue.push(e.a); }
    }
  }
  // Cap: drop extra games inside a compilation (edges out of the game) and extra related games first. They are never
  // on a route, so the lit paths are unaffected.
  const omitted = { parents: 0, related: 0, other: 0 };
  const parents = [...edges.values()].filter((e) => e.type === 'DERIVED_FROM' && e.a === root && !depth.has(e.b)).map((e) => nodes.get(e.b));
  const related = [...edges.values()].filter((e) => e.type === 'DERIVED_FROM' && e.b === root && !e.props.same && !depth.has(e.a)).map((e) => nodes.get(e.a));
  const byYear = (x, y) => (x.props.year ?? 9999) - (y.props.year ?? 9999) || name(x).localeCompare(name(y));
  const drop = new Set();
  parents.sort(byYear).slice(MAX_PARENTS).forEach((n) => { drop.add(n.id); omitted.parents++; });
  related.sort(byYear).slice(MAX_RELATED).forEach((n) => { drop.add(n.id); omitted.related++; });
  if (nodes.size - drop.size > MAX_NODES) {  // never reached by the current store (largest neighbourhood: 92 nodes)
    const rest = [...parents, ...related].filter((n) => !drop.has(n.id));
    while (rest.length && nodes.size - drop.size > MAX_NODES) { drop.add(rest.pop().id); omitted.other++; }
  }
  for (const id of drop) nodes.delete(id);
  for (const [id, e] of edges) if (!nodes.has(e.a) || !nodes.has(e.b)) edges.delete(id);
  for (const e of edges.values()) { nodes.get(e.a).out.push(e); nodes.get(e.b).in.push(e); }
  for (const n of nodes.values()) n.depth = depth.get(n.id);
  return { nodes, edges, root, omitted, rowCount: rows.length };
}

// ---------- Layout: layers along the route's reading order, relaxed in the other two axes ----------
// game and its versions -> releases -> stores and subscriptions -> platforms. Deterministic for a given graph.
function layout(model, flat) {
  const { nodes, edges } = model;
  const D = Math.max(0, ...[...nodes.values()].map((n) => n.depth ?? 0));
  const layerOf = (n) => (n.label === 'Work' ? (n.depth ?? -1) : n.label === 'Release' ? D + 1 : n.label === 'Platform' ? D + 3
    : n.label === 'Service' && !n.out.some((e) => e.type === 'OFFERS') ? D + 2.5 : D + 2);
  const layers = new Map();
  for (const n of nodes.values()) {
    n.layer = layerOf(n);
    if (!layers.has(n.layer)) layers.set(n.layer, []);
    layers.get(n.layer).push(n);
  }
  const keys = [...layers.keys()].sort((a, b) => a - b);
  const order = { Work: 0, Service: 1, Store: 2, Release: 3, Platform: 4 };
  for (const k of keys) layers.get(k).sort((a, b) => order[a.label] - order[b.label] || name(a).localeCompare(name(b)));
  // Barycentre sweeps to cut crossings.
  const idx = new Map();
  const setIdx = () => { for (const k of keys) layers.get(k).forEach((n, i, arr) => idx.set(n.id, arr.length > 1 ? i / (arr.length - 1) : 0.5)); };
  setIdx();
  const nb = (n) => [...n.out.map((e) => e.b), ...n.in.map((e) => e.a)].filter((x) => nodes.get(x).layer !== n.layer);
  for (let sweep = 0; sweep < 4; sweep++) {
    for (const k of (sweep % 2 ? [...keys].reverse() : keys)) {
      const arr = layers.get(k);
      const bc = new Map(arr.map((n) => { const ns = nb(n); return [n.id, ns.length ? ns.reduce((s, x) => s + idx.get(x), 0) / ns.length : idx.get(n.id)]; }));
      arr.sort((a, b) => bc.get(a.id) - bc.get(b.id));
      setIdx();
    }
  }
  const G = flat ? 13 : 24;   // between layers
  const S = flat ? 6.5 : 9;   // within a layer
  const mid = (keys[0] + keys[keys.length - 1]) / 2;
  for (const k of keys) {
    const arr = layers.get(k);
    arr.forEach((n, i) => {
      const off = (i - (arr.length - 1) / 2) * S;
      if (flat) {
        n.x = off * Math.min(1, 7 / Math.max(arr.length, 1)) * 1.1;
        n.y = -(k - mid) * G + (arr.length > 4 && i % 2 ? -G * 0.22 : 0);
        n.z = 0;
      } else {
        n.x = (k - mid) * G;
        n.y = -off;
        n.z = ((i * 7) % 5 - 2) * 3.4;
      }
    });
  }
  if (flat) return;
  // Relax in y/z: repulsion inside a layer, springs along edges, a little gravity. x stays on the layer.
  const all = [...nodes.values()];
  for (let it = 0; it < 220; it++) {
    const cool = 1 - it / 240;
    for (const n of all) { n.vy = 0; n.vz = 0; }
    for (let i = 0; i < all.length; i++) {
      for (let j = i + 1; j < all.length; j++) {
        const a = all[i], b = all[j];
        if (Math.abs(a.x - b.x) > G * 0.6) continue;
        let dy = a.y - b.y, dz = a.z - b.z;
        let d2 = dy * dy + dz * dz;
        if (d2 < 0.01) { dy = 0.1 * (i - j); dz = 0.1; d2 = dy * dy + dz * dz; }
        const f = Math.min(4, 70 / d2);
        const d = Math.sqrt(d2);
        a.vy += (dy / d) * f; a.vz += (dz / d) * f * 0.8;
        b.vy -= (dy / d) * f; b.vz -= (dz / d) * f * 0.8;
      }
    }
    for (const e of edges.values()) {
      const a = nodes.get(e.a), b = nodes.get(e.b);
      if (a.layer === b.layer) continue;
      const dy = b.y - a.y, dz = b.z - a.z;
      a.vy += dy * 0.03; a.vz += dz * 0.03;
      b.vy -= dy * 0.03; b.vz -= dz * 0.03;
    }
    for (const n of all) {
      n.vy -= n.y * 0.012; n.vz -= n.z * 0.008;
      n.y += Math.max(-2, Math.min(2, n.vy)) * cool;
      n.z += Math.max(-2, Math.min(2, n.vz)) * cool;
    }
  }
}

// ---------- Route rows -> paths through the drawn edges ----------
// Each route row (routes.cypher, as the cards show it) names the chain of works by title, the release, the store or
// top tier (via_id) and the device (device_id). Walk those through the drawn edges, checking each dated edge is in
// effect on the date; the first matching release wins. `main` hops carry the pulse; `side` edges are lit as support.
function resolveRoute(model, row, asof) {
  const { nodes, root } = model;
  const N = (id) => nodes.get(id);
  const hops = [];
  let cur = root;
  for (let i = 1; i < row.chain.length; i++) {
    const e = N(cur).in.find((x) => x.type === 'DERIVED_FROM' && x.props.same && name(N(x.a)) === row.chain[i] && (x.props.kind ?? null) === (row.chain_kinds[i - 1] ?? null));
    if (!e) return null;
    hops.push({ e, from: cur, to: e.a });
    cur = e.a;
  }
  const hw = `Platform:${row.device_id}`;
  if (!N(hw)) return null;
  const playsOn = (p) => (p === hw ? [] : (N(hw).out.filter((x) => x.type === 'PLAYS' && x.b === p)));
  const reach = (r, ok) => {  // RUNS_ON edges from r, in effect, that the device can play (itself or through PLAYS)
    for (const ru of N(r).out) {
      if (ru.type !== 'RUNS_ON' || !live(ru.props, asof) || !ok(ru)) continue;
      if (ru.b === hw) return { ru, pl: null };
      const pl = playsOn(ru.b)[0];
      if (pl) return { ru, pl };
    }
    return null;
  };
  for (const ro of N(cur).in) {
    if (ro.type !== 'RELEASE_OF') continue;
    const rel = N(ro.a);
    if (name(rel) !== row.release || (rel.props.kind ?? null) !== (row.release_kind ?? null)) continue;
    const r = rel.id;
    const main = [...hops, { e: ro, from: cur, to: r }];
    const side = [];
    if (row.how === 'buy') {
      const st = `Store:${row.via_id}`;
      const sells = N(st)?.out.find((x) => x.type === 'SELLS' && x.b === r && live(x.props, asof));
      const on = N(st)?.out.find((x) => x.type === 'ON' && x.b === hw);
      const run = reach(r, (x) => ['native', 'bc'].includes(x.props.mode));
      if (!sells || !on || !run) continue;
      main.push({ e: sells, from: r, to: st }, { e: on, from: st, to: hw });
      side.push(run.ru, run.pl);
    } else if (row.how === 'buy (listing not checked)') {
      const st = `Store:${row.via_id}`;
      const on = N(st)?.out.find((x) => x.type === 'ON' && x.b === hw);
      const run = reach(r, (x) => x.props.mode === 'native' && N(st).out.some((s) => s.type === 'SHOP_FOR' && s.b === x.b));
      if (!on || !run) continue;
      main.push({ e: run.ru, from: r, to: run.ru.b });
      if (run.pl) main.push({ e: run.pl, from: run.ru.b, to: hw });
      side.push(N(st).out.find((s) => s.type === 'SHOP_FOR' && s.b === run.ru.b), on);
    } else if (row.how === 'subscription') {
      const top = `Service:${row.via_id}`;
      if (!N(top)) continue;
      const tierName = row.via.startsWith(`${name(N(top))} > `) ? row.via.slice(name(N(top)).length + 3) : name(N(top));
      // top -INCLUDES_TIER*0..2-> svc, svc -OFFERS-> r, svc -ON-> hw
      const paths = [[top, []]];
      for (const [s, p] of paths) if (p.length < 2) for (const x of N(s).out) if (x.type === 'INCLUDES_TIER') paths.push([x.b, [...p, x]]);
      let hit = null;
      for (const [s, p] of paths) {
        if (name(N(s)) !== tierName) continue;
        const of = N(s).out.find((x) => x.type === 'OFFERS' && x.b === r && live(x.props, asof));
        const on = N(s).out.find((x) => x.type === 'ON' && x.b === hw);
        if (of && on) { hit = { s, p, of, on }; break; }
      }
      if (!hit) continue;
      main.push({ e: hit.of, from: r, to: hit.s }, { e: hit.on, from: hit.s, to: hw });
      side.push(...hit.p);
      const run = reach(r, () => true);
      if (run) side.push(run.ru, run.pl);
    } else {  // your copy: backward compatible, or on its own console
      const run = reach(r, (x) => x.props.mode === 'bc' || (x.props.mode === 'native' && !N(x.b).props.current));
      if (!run) continue;
      main.push({ e: run.ru, from: r, to: run.ru.b });
      if (run.pl) main.push({ e: run.pl, from: run.ru.b, to: hw });
    }
    return { row, main, side: side.filter(Boolean) };
  }
  return null;
}

// ---------- Small helpers ----------
function el(tag, attrs = {}, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v == null || v === false) continue;
    if (k === 'class') e.className = v;
    else if (k.startsWith('on')) e.addEventListener(k.slice(2), v);
    else e.setAttribute(k, v === true ? '' : v);
  }
  for (const c of kids.flat(Infinity)) if (c != null && c !== false) e.append(c instanceof Node ? c : String(c));
  return e;
}
function glowTexture() {
  const c = document.createElement('canvas');
  c.width = c.height = 128;
  const g = c.getContext('2d');
  const grd = g.createRadialGradient(64, 64, 0, 64, 64, 64);
  grd.addColorStop(0, 'rgba(255,255,255,1)');
  grd.addColorStop(0.18, 'rgba(255,255,255,.55)');
  grd.addColorStop(0.45, 'rgba(255,255,255,.14)');
  grd.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = grd;
  g.fillRect(0, 0, 128, 128);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
}
function ringTexture() {
  const c = document.createElement('canvas');
  c.width = c.height = 128;
  const g = c.getContext('2d');
  g.strokeStyle = 'white';
  g.lineWidth = 8;
  g.lineCap = 'round';
  g.setLineDash([22, 12]);
  g.beginPath(); g.arc(64, 64, 52, 0, Math.PI * 2); g.stroke();
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
}
// A long name loses a long trailing parenthesis on its label ("Nintendo Classics: GameCube (Expansion Pack, Switch 2
// only)"); the info card shows the full name.
const short = (t) => (t.length > 28 ? t.replace(/\s*\([^)]{12,}\)$/, '') : t);
// Long names break onto two lines at the space nearest the middle, so a label is as narrow as its longer line.
function twoLines(t) {
  if (t.length <= 22) return [t];
  let best = -1;
  for (let i = t.indexOf(' '); i > 0; i = t.indexOf(' ', i + 1)) if (best < 0 || Math.abs(i - t.length / 2) < Math.abs(best - t.length / 2)) best = i;
  return best < 0 ? [t] : [t.slice(0, best), document.createElement('br'), t.slice(best + 1)];
}
const ease = (t) => (t < 0.5 ? 4 * t * t * t : 1 - (-2 * t + 2) ** 3 / 2);

// ---------- The view ----------
export async function createGraphView(host, opts) {
  // Probe first: three.js logs console errors before it throws when there is no WebGL (no GPU, blocklisted driver).
  const probe = document.createElement('canvas');
  if (!(probe.getContext('webgl2') || probe.getContext('webgl'))) throw new Error('WebGL is not available in this browser');
  await loadThree();
  const { sourceLink, fmtDate, routeTitle, onSelect } = opts;
  const reduce = matchMedia('(prefers-reduced-motion: reduce)');
  const dark = matchMedia('(prefers-color-scheme: dark)');
  const phone = matchMedia('(max-width: 599px)');
  let flat = phone.matches;

  let renderer;
  try {
    renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: 'high-performance' });
  } catch (e) {
    throw new Error('WebGL is not available in this browser');
  }
  renderer.setPixelRatio(Math.min(devicePixelRatio || 1, 2));
  const canvas = renderer.domElement;
  canvas.className = 'gv-canvas';
  canvas.tabIndex = 0;
  canvas.setAttribute('role', 'img');
  const labels = new CSS2DRenderer();
  labels.domElement.className = 'gv-labels';
  labels.domElement.setAttribute('aria-hidden', 'true');
  const info = el('div', { class: 'gv-info', hidden: true, role: 'dialog', 'aria-label': 'Selected node or relationship' });
  const note = el('p', { class: 'gv-note', 'aria-hidden': 'true' });
  const stamp = el('div', { class: 'gv-stamp', 'aria-hidden': 'true' });
  host.replaceChildren(canvas, labels.domElement, stamp, note, info);

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(38, 1, 0.5, 2000);
  camera.position.set(0, 0, 120);
  scene.add(new THREE.HemisphereLight(0xffffff, 0x6b6b80, 1.6));
  const sun = new THREE.DirectionalLight(0xffffff, 1.6);
  sun.position.set(30, 60, 80);
  scene.add(sun);
  const world = new THREE.Group();
  scene.add(world);
  scene.fog = new THREE.Fog(0xffffff, 60, 400);
  const setFog = (d) => { scene.fog.near = d * 0.75; scene.fog.far = d * 2.1; };

  const controls = new OrbitControls(camera, canvas);
  controls.enableDamping = true;
  controls.dampingFactor = 0.08;
  controls.enableZoom = false;  // only while the canvas has focus, so the page scrolls past the view
  controls.rotateSpeed = 0.7;
  controls.listenToKeyEvents(canvas);
  canvas.addEventListener('focus', () => { controls.enableZoom = true; });
  canvas.addEventListener('blur', () => { controls.enableZoom = false; });
  canvas.addEventListener('pointerdown', () => { userMoved = true; canvas.focus({ preventScroll: true }); });

  const GLOW = glowTexture();
  const RING = ringTexture();
  let colors = {};
  const readColors = () => {
    const cs = getComputedStyle(host);
    const v = (k) => cs.getPropertyValue(k).trim() || '#888';
    colors = {
      Work: v('--gv-work'), Release: v('--gv-release'), Store: v('--gv-store'), Service: v('--gv-service'), Platform: v('--gv-platform'),
      edge: v('--gv-edge'), lit: v('--gv-lit'), pulse: v('--gv-pulse'), own: v('--gv-own'), fog: v('--gv-fog'), dark: dark.matches,
    };
    scene.fog?.color.setStyle(colors.fog);
  };
  readColors();

  let model = null;
  let state = { asof: null, rows: [], owned: new Set() };
  let paths = [];          // resolved routes
  let solo = -1;           // index of a route shown alone (route chips)
  let selected = null;     // {kind: 'node'|'edge', id}
  const nodeObj = new Map();  // id -> {mesh, glow, ring, label, node}
  const edgeObj = new Map();  // id -> {curve, base, hit, edge}
  const litObj = new Map();   // `${edgeId}>${fromId}` -> {mesh, start, dur, target, op}
  let pulses = [];
  let raf = 0, visible = true, userMoved = false, pulseT0 = 0;
  let camTween = null;
  let disposed = false;

  const geoCache = {};
  const sphere = (r) => (geoCache[r] ||= new THREE.SphereGeometry(r, 40, 24));
  const radius = (n) => (n.id === model.root ? 2.7 : n.label === 'Work' ? 1.7 : n.label === 'Release' ? 1.25 : n.label === 'Platform' ? 1.75 : 1.55);

  function clearScene() {
    for (const o of nodeObj.values()) { o.mesh.material.dispose(); o.glow.material.dispose(); o.ring?.material.dispose(); o.label.element.remove(); }
    for (const o of edgeObj.values()) { o.base.geometry.dispose(); o.base.material.dispose(); o.hit.geometry.dispose(); }
    for (const o of litObj.values()) { o.mesh.geometry.dispose(); o.mesh.material.dispose(); }
    for (const p of pulses) p.group.removeFromParent();
    nodeObj.clear(); edgeObj.clear(); litObj.clear(); pulses = [];
    world.clear();
  }

  function curveOf(a, b, e) {
    const A = new THREE.Vector3(a.x, a.y, a.z), B = new THREE.Vector3(b.x, b.y, b.z);
    const M = A.clone().add(B).multiplyScalar(0.5);
    const d = A.distanceTo(B);
    if (a.layer === b.layer) {  // within a layer (PLAYS, INCLUDES_TIER): bow outwards
      if (flat) M.y += d * 0.35 + 2; else M.x += d * 0.45 + 3;
    } else if (!flat) {
      M.z += d * 0.08;
    } else {
      M.x += (e.type.length % 2 ? 1 : -1) * d * 0.06;
    }
    return new THREE.QuadraticBezierCurve3(A, M, B);
  }

  function build() {
    clearScene();
    layout(model, flat);
    const titles = new Map();
    for (const n of model.nodes.values()) if (n.label === 'Release') titles.set(name(n), (titles.get(name(n)) || 0) + 1);
    const hint = (n) => {
      if (n.label !== 'Release') return null;
      const bits = [];
      if (n.props.kind && !['original', 'compilation'].includes(n.props.kind)) bits.push(n.props.kind);
      if (titles.get(name(n)) > 1) bits.push(n.out.filter((e) => e.type === 'RUNS_ON' && e.props.mode === 'native').map((e) => name(model.nodes.get(e.b))).slice(0, 2).join(', ') || 'no platform listed');
      return bits.length ? bits.join(' · ') : null;
    };
    for (const n of model.nodes.values()) {
      const r = radius(n);
      const mat = new THREE.MeshStandardMaterial({ color: colors[n.label], roughness: 0.32, metalness: 0.08, emissive: colors[n.label], emissiveIntensity: colors.dark ? 0.35 : 0.08, transparent: true });
      const mesh = new THREE.Mesh(sphere(r), mat);
      mesh.position.set(n.x, n.y, n.z);
      mesh.userData = { kind: 'node', id: n.id };
      const glow = new THREE.Sprite(new THREE.SpriteMaterial({ map: GLOW, color: colors[n.label], transparent: true, depthWrite: false, blending: colors.dark ? THREE.AdditiveBlending : THREE.NormalBlending, opacity: colors.dark ? 0.55 : 0.3 }));
      glow.scale.setScalar(r * 5);
      mesh.add(glow);
      let ring = null;
      const owned = state.owned.has(n.props.id);
      if (owned) {
        ring = new THREE.Sprite(new THREE.SpriteMaterial({ map: RING, color: colors.own, transparent: true, depthWrite: false }));
        ring.scale.setScalar(r * 3.1);
        mesh.add(ring);
      }
      const lab = el('div', { class: `gv-label t-${n.label}${n.id === model.root ? ' is-root' : ''}${owned ? ' is-owned' : ''}` },
        el('span', { class: 'dot' }), el('span', { class: 'nm' }, twoLines(short(name(n)))), hint(n) ? el('span', { class: 'sub' }, hint(n)) : null);
      const label = new CSS2DObject(lab);
      label.position.set(0, -(r + (flat ? 1.1 : 1.5)), 0);
      label.center.set(0.5, 0);
      mesh.add(label);
      world.add(mesh);
      nodeObj.set(n.id, { mesh, glow, ring, label, node: n, op: 1, target: 1 });
    }
    for (const e of model.edges.values()) {
      const a = model.nodes.get(e.a), b = model.nodes.get(e.b);
      const curve = curveOf(a, b, e);
      const related = e.type === 'DERIVED_FROM' && !e.props.same;
      const base = new THREE.Mesh(new THREE.TubeGeometry(curve, 24, related ? 0.07 : 0.12, 6, false),
        new THREE.MeshBasicMaterial({ color: colors.edge, transparent: true, opacity: 0.6, depthWrite: false }));
      const hit = new THREE.Mesh(new THREE.TubeGeometry(curve, 10, 0.9, 5, false), new THREE.MeshBasicMaterial({ transparent: true, opacity: 0, depthWrite: false, colorWrite: false }));
      hit.userData = { kind: 'edge', id: e.id };
      world.add(base, hit);
      edgeObj.set(e.id, { curve, base, hit, edge: e, op: 0.6, target: 0.6 });
    }
    canvas.setAttribute('aria-label', `Graph of ${name(model.nodes.get(model.root))}: ${model.nodes.size} nodes and ${model.edges.size} relationships from graph.cypher`);
  }

  // Dated edges and unreleased consoles fade when the date excludes them.
  function edgeLive(e) {
    if (!live(e.props, state.asof)) return false;
    for (const id of [e.a, e.b]) { const n = model.nodes.get(id); if (n.label === 'Platform' && n.props.released && n.props.released > state.asof) return false; }
    return true;
  }
  function nodeLive(n) { return !(n.label === 'Platform' && n.props.released && n.props.released > state.asof); }

  function applyState(animate) {
    const shown = solo >= 0 ? [paths[solo]].filter(Boolean) : paths;
    const litNodes = new Set(), litEdges = new Set(), mainKeys = new Set();
    for (const p of shown) {
      for (const h of p.main) { litNodes.add(h.from); litNodes.add(h.to); litEdges.add(h.e.id); mainKeys.add(`${h.e.id}>${h.from}`); }
      for (const e of p.side) { litNodes.add(e.a); litNodes.add(e.b); litEdges.add(e.id); }
    }
    const anyLit = litNodes.size > 0;
    const mainNodes = new Set(shown.flatMap((p) => p.main.flatMap((h) => [h.from, h.to])));
    for (const [id, o] of nodeObj) {
      const n = o.node;
      const on = nodeLive(n);
      const lit = litNodes.has(id);
      o.target = !on ? 0.22 : anyLit && !lit && id !== model.root ? 0.55 : 1;
      o.mesh.material.emissiveIntensity = colors.dark ? (lit ? 0.75 : 0.3) : (lit ? 0.22 : 0.06);
      o.glow.scale.setScalar(radius(n) * (lit ? 7 : 4.5));
      const lab = o.label.element;
      lab.classList.toggle('is-lit', lit);
      lab.classList.toggle('is-off', !on);
      lab.classList.toggle('is-dim', anyLit && !lit && id !== model.root);
      lab.classList.toggle('is-sel', selected?.kind === 'node' && selected.id === id);
      o.prio = id === model.root ? 6 : mainNodes.has(id) ? 5 : lit || state.owned.has(n.props.id) ? 4 : !on ? 1 : n.label === 'Work' || n.label === 'Platform' ? 3 : 2;
      o.size = null;
      if (!animate) { o.op = o.target; setNodeOpacity(o); }
    }
    for (const [id, o] of edgeObj) {
      const lit = litEdges.has(id);
      o.target = !edgeLive(o.edge) ? 0.07 : lit ? 0.25 : anyLit ? 0.32 : 0.6;
      if (selected?.kind === 'edge' && selected.id === id) o.target = 1;
      if (!animate) { o.op = o.target; o.base.material.opacity = o.op; }
    }
    // Lit tubes: one per (edge, direction of travel); grown hop by hop when they appear.
    const now = performance.now();
    const want = new Map();
    for (const p of shown) {
      p.main.forEach((h, i) => { const k = `${h.e.id}>${h.from}`; if (!want.has(k) || want.get(k).i > i) want.set(k, { h, i, main: true }); });
      for (const e of p.side) { const k = `${e.id}>${e.a}`; if (!want.has(k) && !mainKeys.has(`${e.id}>${e.b}`)) want.set(k, { h: { e, from: e.a, to: e.b }, i: 2, main: false }); }
    }
    for (const [k, o] of litObj) if (!want.has(k)) { o.target = 0; o.dying = true; if (!animate) { o.mesh.removeFromParent(); o.mesh.geometry.dispose(); o.mesh.material.dispose(); litObj.delete(k); } }
    for (const [k, w] of want) {
      let o = litObj.get(k);
      if (!o || o.dying) {
        if (o) { o.mesh.removeFromParent(); o.mesh.geometry.dispose(); o.mesh.material.dispose(); }
        const eo = edgeObj.get(w.h.e.id);
        const c = eo.curve;
        const curve = w.h.from === w.h.e.a ? c : new THREE.QuadraticBezierCurve3(c.v2, c.v1, c.v0);
        const geo = new THREE.TubeGeometry(curve, 48, w.main ? 0.34 : 0.2, 8, false);
        const mat = new THREE.MeshBasicMaterial({ color: colors.lit, transparent: true, opacity: animate ? 0 : (w.main ? 1 : 0.55), depthWrite: false,
          blending: colors.dark ? THREE.AdditiveBlending : THREE.NormalBlending });
        const mesh = new THREE.Mesh(geo, mat);
        mesh.renderOrder = 2;
        world.add(mesh);
        o = { mesh, curve, main: w.main, start: now + w.i * 260, dur: 300, target: w.main ? 1 : 0.55, op: animate ? 0 : (w.main ? 1 : 0.55) };
        if (!animate) geo.setDrawRange(0, Infinity);
        else geo.setDrawRange(0, 0);
        litObj.set(k, o);
      }
    }
    // Pulses travel each lit route from the game to the device, hop by hop.
    for (const p of pulses) p.group.removeFromParent();
    pulses = [];
    if (!reduce.matches) {
      shown.forEach((p, i) => {
        const group = new THREE.Group();
        const parts = [];
        for (let k = 0; k < 5; k++) {
          const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: GLOW, color: colors.pulse, transparent: true, depthWrite: false, blending: colors.dark ? THREE.AdditiveBlending : THREE.NormalBlending, opacity: 1 - k * 0.18 }));
          s.scale.setScalar((colors.dark ? 4.2 : 3.4) * (1 - k * 0.15));
          s.renderOrder = 3;
          group.add(s); parts.push(s);
        }
        const curves = p.main.map((h) => litObj.get(`${h.e.id}>${h.from}`)?.curve).filter(Boolean);
        group.visible = false;
        world.add(group);
        pulses.push({ group, parts, curves, offset: 0.9 + i * 0.45 + p.main.length * 0.26 });
      });
    }
    pulseT0 = performance.now();
    stamp.replaceChildren(el('b', {}, fmtDate(state.asof)),
      el('span', {}, !paths.length ? 'no route lights up' : solo >= 0 ? `route ${solo + 1} of ${paths.length}` : `${paths.length} ${paths.length === 1 ? 'route' : 'routes'} lit`));
    stamp.classList.toggle('none', !paths.length);
    host.dataset.lit = String(shown.length);
    requestRender(animate);
  }
  function setNodeOpacity(o) {
    o.mesh.material.opacity = o.op;
    o.glow.material.opacity = (colors.dark ? 0.55 : 0.3) * o.op;
    if (o.ring) o.ring.material.opacity = o.op;
  }

  // ---------- Camera ----------
  function frame(ids, animate) {
    const pts = ids.map((id) => nodeObj.get(id)?.mesh.position).filter(Boolean);
    if (!pts.length) return;
    const box = new THREE.Box3().setFromPoints(pts);
    const center = box.getCenter(new THREE.Vector3());
    center.y -= 1.2;  // labels hang below their nodes
    const aspect = Math.max(0.3, (canvas.clientWidth || 1) / (canvas.clientHeight || 1));
    const tanV = Math.tan(THREE.MathUtils.degToRad(camera.fov) / 2);
    const tanH = tanV * aspect;
    let dir;
    if (flat) dir = new THREE.Vector3(0, 0, 1);
    else if (userMoved) dir = camera.position.clone().sub(controls.target).normalize();
    else dir = new THREE.Vector3(0.42, 0.26, 1).normalize();
    const right = new THREE.Vector3().crossVectors(new THREE.Vector3(0, 1, 0), dir).normalize();
    const up = new THREE.Vector3().crossVectors(dir, right).normalize();
    // Camera at center + dir * d: a point v (from the center) is in view when |v.right| <= (d - v.dir) tanH.
    let dist = 30;
    const padX = flat ? 5 : 9, padY = flat ? 4 : 5;  // room for labels
    for (const p of pts) {
      const v = p.clone().sub(center);
      const x = Math.abs(v.dot(right)) + padX, y = Math.abs(v.dot(up)) + padY, z = v.dot(dir);
      dist = Math.max(dist, x / (tanH * 0.92) + z, y / (tanV * 0.9) + z);
    }
    const to = center.clone().add(dir.clone().multiplyScalar(dist));
    setFog(dist);
    if (!animate) {
      camera.position.copy(to); controls.target.copy(center); controls.update(); camTween = null; requestRender(false);
      return;
    }
    camTween = { t0: performance.now(), dur: 1300, p0: camera.position.clone(), p1: to, c0: controls.target.clone(), c1: center };
    requestRender(true);
  }
  let frameTimer;
  function frameLit(animate) {
    clearTimeout(frameTimer);
    const shown = solo >= 0 ? [paths[solo]].filter(Boolean) : paths;
    const ids = new Set();
    for (const p of shown) for (const h of p.main) { ids.add(h.from); ids.add(h.to); }
    if (!ids.size) for (const [id, o] of nodeObj) if (nodeLive(o.node)) ids.add(id);
    ids.add(model.root);
    frameTimer = setTimeout(() => frame([...ids], animate), animate ? 120 : 0);
  }

  // ---------- Render loop ----------
  function requestRender() { if (!raf && visible && !disposed) raf = requestAnimationFrame(tick); }
  function tick(t) {
    raf = 0;
    if (disposed) return;
    let busy = false;
    if (camTween) {
      const k = Math.min(1, (t - camTween.t0) / camTween.dur);
      const e = ease(k);
      camera.position.lerpVectors(camTween.p0, camTween.p1, e);
      controls.target.lerpVectors(camTween.c0, camTween.c1, e);
      if (k >= 1) camTween = null; else busy = true;
    }
    if (controls.update()) busy = true;
    const step = reduce.matches ? 1 : 0.12;
    for (const o of nodeObj.values()) if (Math.abs(o.op - o.target) > 0.003) { o.op += (o.target - o.op) * step; setNodeOpacity(o); busy = true; }
    for (const o of edgeObj.values()) if (Math.abs(o.op - o.target) > 0.003) { o.op += (o.target - o.op) * step; o.base.material.opacity = o.op; busy = true; }
    for (const [k, o] of litObj) {
      if (o.dying) {
        o.op += (0 - o.op) * step; o.mesh.material.opacity = o.op;
        if (o.op < 0.01) { o.mesh.removeFromParent(); o.mesh.geometry.dispose(); o.mesh.material.dispose(); litObj.delete(k); } else busy = true;
        continue;
      }
      const g = o.mesh.geometry;
      const total = g.index.count;
      if (g.drawRange.count < total) {
        const k2 = Math.max(0, Math.min(1, (t - o.start) / o.dur));
        const seg = Math.floor(ease(k2) * 48);
        g.setDrawRange(0, k2 >= 1 ? total : seg * 8 * 6);
        busy = true;
      }
      if (Math.abs(o.op - o.target) > 0.003) { o.op += (o.target - o.op) * (reduce.matches ? 1 : 0.2); o.mesh.material.opacity = o.op; busy = true; }
    }
    if (pulses.length) {
      busy = true;
      const s = (t - pulseT0) / 1000;
      for (const p of pulses) {
        const n = p.curves.length;
        const cycle = n * 0.5 + 1.1;
        const u = (s - p.offset) / 0.5;  // hops travelled
        const phase = ((u % (cycle / 0.5)) + cycle / 0.5) % (cycle / 0.5);
        if (s < p.offset || phase > n + 0.05) { p.group.visible = false; continue; }
        p.group.visible = true;
        p.parts.forEach((sp, k) => {
          const q = Math.max(0, Math.min(n - 1e-4, phase - k * 0.06));
          const i = Math.floor(q);
          sp.position.copy(p.curves[i].getPointAt(q - i));
          sp.visible = phase - k * 0.06 >= 0;
        });
      }
    }
    for (const o of nodeObj.values()) if (o.ring && !reduce.matches) { o.ring.material.rotation = t / 2400; }
    renderer.render(scene, camera);
    labels.render(scene, camera);
    if (declutter()) busy = true;
    if (busy && visible && !raf) raf = requestAnimationFrame(tick);
  }
  // Each label sits below its node, or above it if below would overlap a more important label; if both would, it is
  // hidden (importance: the game > route nodes > what you own or support a route > the rest). Hover shows any label.
  const tmp = new THREE.Vector3();
  function declutter() {
    const W = host.clientWidth, H = host.clientHeight;
    const hov = (o) => o.label.element.classList.contains('is-hover');
    const list = [...nodeObj.values()].sort((a, b) => hov(b) - hov(a) || (b.prio ?? 0) - (a.prio ?? 0) || a.node.id.localeCompare(b.node.id));
    const placed = [];
    let moved = false;
    for (const o of list) {
      const e = o.label.element;
      if (!o.size) o.size = [e.offsetWidth, e.offsetHeight];
      const gap = radius(o.node) + (flat ? 1.1 : 1.5);
      const at = (up) => {
        tmp.copy(o.mesh.position);
        tmp.y += up ? gap : -gap;
        tmp.project(camera);
        const x = (tmp.x + 1) / 2 * W, y = (1 - tmp.y) / 2 * H, [w, h] = o.size;
        return { up, behind: tmp.z > 1, r: up ? [x - w / 2 - 2, y - h - 2, x + w / 2 + 2, y + 2] : [x - w / 2 - 2, y - 2, x + w / 2 + 2, y + h + 2] };
      };
      const free = (c) => !c.behind && !placed.some((q) => c.r[0] < q[2] && q[0] < c.r[2] && c.r[1] < q[3] && q[1] < c.r[3]);
      let pick = [at(!!o.up), at(!o.up)].find(free) || null;
      if (!pick && hov(o)) pick = at(!!o.up);
      if (pick) {
        placed.push(pick.r);
        if (!!o.up !== pick.up) {
          o.up = pick.up;
          o.label.position.y = pick.up ? gap : -gap;
          o.label.center.set(0.5, pick.up ? 1 : 0);
          moved = true;
        }
      }
      if (e.classList.contains('is-hidden') !== !pick) e.classList.toggle('is-hidden');
    }
    return moved;
  }
  controls.addEventListener('change', () => requestRender(false));
  controls.addEventListener('start', () => { userMoved = true; camTween = null; });

  function resize() {
    const w = host.clientWidth, h = host.clientHeight;
    if (!w || !h) return;
    renderer.setSize(w, h, false);
    canvas.style.width = '100%'; canvas.style.height = '100%';
    labels.setSize(w, h);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    requestRender(false);
  }
  const ro = new ResizeObserver(() => resize());
  ro.observe(host);
  const io = new IntersectionObserver((es) => { visible = es.some((e) => e.isIntersecting); if (visible) requestRender(true); });
  io.observe(host);
  const onTheme = () => { readColors(); if (model) { build(); applyState(false); frameLit(false); } };
  dark.addEventListener('change', onTheme);
  const onPhone = () => { flat = phone.matches; controls.enabled = !flat; canvas.style.touchAction = flat ? 'pan-y' : 'none'; if (model) { build(); applyState(false); frameLit(false); } };
  phone.addEventListener('change', onPhone);
  controls.enabled = !flat;
  if (flat) canvas.style.touchAction = 'pan-y';

  // ---------- Picking and the info card ----------
  const ray = new THREE.Raycaster();
  const ndc = new THREE.Vector2();
  function pick(ev) {
    const r = canvas.getBoundingClientRect();
    ndc.set(((ev.clientX - r.left) / r.width) * 2 - 1, -((ev.clientY - r.top) / r.height) * 2 + 1);
    ray.setFromCamera(ndc, camera);
    const nodesHit = ray.intersectObjects([...nodeObj.values()].map((o) => o.mesh), false);
    if (nodesHit.length) return nodesHit[0].object.userData;
    const edgesHit = ray.intersectObjects([...edgeObj.values()].map((o) => o.hit), false);
    return edgesHit[0]?.object.userData || null;
  }
  let down = null;
  canvas.addEventListener('pointerdown', (ev) => { down = [ev.clientX, ev.clientY]; });
  canvas.addEventListener('click', (ev) => {
    if (down && Math.hypot(ev.clientX - down[0], ev.clientY - down[1]) > 5) return;  // a drag, not a click
    select(pick(ev));
  });
  let hoverT = 0;
  canvas.addEventListener('pointermove', (ev) => {
    if (ev.buttons || performance.now() - hoverT < 40) return;
    hoverT = performance.now();
    const p = pick(ev);
    canvas.style.cursor = p ? 'pointer' : flat ? 'default' : 'grab';
    for (const o of nodeObj.values()) o.label.element.classList.toggle('is-hover', p?.kind === 'node' && p.id === o.node.id);
    requestRender(false);
  });
  canvas.addEventListener('keydown', (ev) => { if (ev.key === 'Escape') select(null); });

  const routesUsing = (pred) => paths.map((p, i) => [p, i]).filter(([p]) => p.main.some((h) => pred(h.e, h)) || p.side.some((e) => pred(e)));
  function row(k, v) { return v == null || v === '' ? null : el('div', { class: 'gv-row' }, el('dt', {}, k), el('dd', {}, v)); }
  function select(p) {
    selected = p;
    if (!p) { info.hidden = true; applyState(false); onSelect?.(null); return; }
    const kids = [];
    if (p.kind === 'node') {
      const n = model.nodes.get(p.id);
      const owned = state.owned.has(n.props.id);
      kids.push(el('p', { class: 'gv-kick' }, el('span', { class: `sw t-${n.label}` }), `${TYPE_NAME[n.label]} · :${n.label}`),
        el('h3', {}, name(n)),
        el('dl', {},
          row(n.label === 'Work' || n.label === 'Release' ? 'key' : 'id', n.props.key ?? n.props.id),
          row('year', n.props.year),
          row('kind', n.props.kind),
          row('released', n.props.released ? fmtDate(n.props.released) : null),
          row('status', n.label === 'Platform' && !nodeLive(n) ? `not released yet on ${fmtDate(state.asof)}` : null),
          row('you own it', owned ? 'yes (ticked)' : null),
          row('relationships', `${n.out.length + n.in.length} drawn`)));
      const used = routesUsing((e) => e.a === n.id || e.b === n.id);
      if (used.length) kids.push(el('p', { class: 'gv-on' }, `On ${used.length === 1 ? 'route' : 'routes'} ${used.map(([, i]) => i + 1).join(', ')} for ${fmtDate(state.asof)}`));
      const src = sourceLink(n.props.source);
      if (src) kids.push(el('p', { class: 'gv-src' }, 'Source: ', src));
    } else {
      const e = model.edges.get(p.id);
      const a = model.nodes.get(e.a), b = model.nodes.get(e.b);
      const dated = 'from' in e.props || 'until' in e.props;
      const note = typeof e.props.note === 'string' && e.props.note.length > 240 ? `${e.props.note.slice(0, 237)}…` : e.props.note;
      kids.push(el('p', { class: 'gv-kick mono' }, `:${e.type}`),
        el('h3', {}, name(a), el('span', { class: 'gv-gloss' }, ` ${REL_GLOSS[e.type] || '→'} `), name(b)),
        el('dl', {},
          row('kind', e.props.kind),
          row('same game', e.type === 'DERIVED_FROM' ? (e.props.same ? 'yes (routes follow it)' : 'no (related, not followed)') : null),
          row('mode', e.props.mode === 'bc' ? 'bc (backward compatible)' : e.props.mode),
          row('via', e.props.via),
          row('from', e.props.from ? `${fmtDate(e.props.from)}${e.props.from_is_harvest_day ? ' (first seen in our first harvest)' : ''}` : null),
          row('until', e.props.until ? `${fmtDate(e.props.until)}${e.props.until_is_harvest_day ? ' (gone at a harvest)' : ''}` : null),
          row(`on ${fmtDate(state.asof)}`, dated || !edgeLive(e) ? (edgeLive(e) ? 'in effect' : 'not in effect') : null),
          row('note', note)));
      const used = routesUsing((x) => x.id === e.id);
      if (used.length) kids.push(el('p', { class: 'gv-on' }, `On ${used.length === 1 ? 'route' : 'routes'} ${used.map(([, i]) => i + 1).join(', ')}`));
      const src = sourceLink(e.props.source);
      if (src) kids.push(el('p', { class: 'gv-src' }, 'Source: ', src));
    }
    info.replaceChildren(el('button', { type: 'button', class: 'gv-x', 'aria-label': 'Close', onclick: () => { select(null); canvas.focus({ preventScroll: true }); } }, '×'), ...kids);
    info.hidden = false;
    applyState(false);
    onSelect?.(p);
  }

  // ---------- Public API ----------
  function summary() {
    const d = fmtDate(state.asof);
    if (!model) return '';
    const parts = [`Graph of ${name(model.nodes.get(model.root))} from graph.cypher: ${model.nodes.size} nodes and ${model.edges.size} relationships.`];
    const off = [...model.edges.values()].filter((e) => !edgeLive(e)).length;
    if (off) parts.push(`${off} of them ${off === 1 ? 'is' : 'are'} not in effect on ${d} and ${off === 1 ? 'is' : 'are'} faded.`);
    if (!paths.length) parts.push(`No route lights up on ${d}.`);
    else {
      parts.push(`${paths.length} ${paths.length === 1 ? 'route lights' : 'routes light'} up on ${d}:`);
      paths.forEach((p, i) => {
        const steps = p.main.map((h, j) => `${j ? '' : `${name(model.nodes.get(h.from))}, `}${HOP[h.e.type](h)} ${name(model.nodes.get(h.to))} (${h.e.type})`).join(', ');
        parts.push(`${i + 1}. ${routeTitle(p.row)} on ${p.row.device}: ${steps}.`);
      });
    }
    return parts.join(' ');
  }
  return {
    setGraph(rows, work) {
      model = buildModel(rows, work.key);
      paths = []; solo = -1; selected = null; info.hidden = true; userMoved = false;
      build();
      const om = model.omitted;
      const bits = [];
      if (om.parents) bits.push(`${om.parents} more ${om.parents === 1 ? 'game' : 'games'} inside this collection`);
      if (om.related) bits.push(`${om.related} more related ${om.related === 1 ? 'game' : 'games'}`);
      if (om.other) bits.push(`${om.other} more nodes`);
      note.textContent = bits.length ? `and ${bits.join(', ')}, not drawn` : '';
      note.hidden = !bits.length;
      host.dataset.nodes = String(model.nodes.size);
      host.dataset.edges = String(model.edges.size);
      host.dataset.omitted = String(om.parents + om.related + om.other);
    },
    setRoutes({ rows, asof, owned }) {
      if (!model) return;
      const first = state.asof == null;
      const ownedChanged = [...owned].sort().join() !== [...state.owned].sort().join();
      state = { asof, rows, owned: new Set(owned) };
      if (ownedChanged) build();
      const before = paths.map((p) => p.main.map((h) => h.e.id).join()).join('|');
      paths = rows.map((r) => resolveRoute(model, r, asof)).filter(Boolean);
      if (paths.length !== rows.length) console.warn(`[graph] ${rows.length - paths.length} route(s) could not be matched to drawn edges`);
      if (solo >= paths.length) solo = -1;
      const animate = !reduce.matches && !first && !ownedChanged;
      applyState(animate);
      if (first || ownedChanged || before !== paths.map((p) => p.main.map((h) => h.e.id).join()).join('|')) frameLit(!reduce.matches && !first);
      host.dataset.routes = String(rows.length);
      host.dataset.matched = String(paths.length);
      host.dataset.asof = asof;
      if (selected) select(selected);
      return { matched: paths.length, summary: summary() };
    },
    solo(i) { solo = i === solo ? -1 : i; applyState(!reduce.matches); frameLit(!reduce.matches); return solo; },
    reset() { userMoved = false; solo = -1; select(null); frameLit(!reduce.matches); },
    // Where a node is drawn, in client pixels (for tests that click it).
    screenOf(id) {
      const o = nodeObj.get(id);
      if (!o) return null;
      const r = canvas.getBoundingClientRect();
      tmp.copy(o.mesh.position).project(camera);
      return { x: r.left + (tmp.x + 1) / 2 * r.width, y: r.top + (1 - tmp.y) / 2 * r.height };
    },
    zoom(f) { const d = camera.position.clone().sub(controls.target); camera.position.copy(controls.target).add(d.multiplyScalar(f)); requestRender(false); },
    summary,
    dispose() {
      disposed = true;
      cancelAnimationFrame(raf);
      clearTimeout(frameTimer);
      ro.disconnect(); io.disconnect();
      dark.removeEventListener('change', onTheme);
      phone.removeEventListener('change', onPhone);
      clearScene();
      controls.dispose();
      for (const g of Object.values(geoCache)) g.dispose();
      GLOW.dispose(); RING.dispose();
      renderer.dispose();
      renderer.forceContextLoss?.();
      host.replaceChildren();
    },
  };
}
