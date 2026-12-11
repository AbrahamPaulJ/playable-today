// Headless smoke test of the page: serves web/ with `python -m http.server`, drives the installed Chrome
// (playwright-core, no bundled browser), checks the demo flips and the unlock suggestions, fails on any console
// error, and writes screenshots to test/screens/.
//   node test/smoke.mjs            (needs web/public/data/ from `python -m playable.export` and internet access to cdn.jsdelivr.net)
//   CHROME=/path/to/chrome node test/smoke.mjs
import { spawn } from 'node:child_process';
import { existsSync, mkdirSync, readFileSync } from 'node:fs';
import { createServer } from 'node:net';
import { fileURLToPath } from 'node:url';
import { chromium } from 'playwright-core';

const WEB = fileURLToPath(new URL('..', import.meta.url));
const SCREENS = fileURLToPath(new URL('./screens/', import.meta.url));
mkdirSync(SCREENS, { recursive: true });
const fails = [];
const check = (ok, what) => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${what}`); if (!ok) fails.push(what); };

// The browser must run the same route query as Python.
const same = readFileSync(new URL('../../queries/routes.cypher', import.meta.url), 'utf8') === readFileSync(new URL('../public/queries/routes.cypher', import.meta.url), 'utf8');
check(same, 'public/queries/routes.cypher matches queries/routes.cypher (else run: python -I tools/web_assets.py)');
const sameGraph = readFileSync(new URL('../../queries/graph.cypher', import.meta.url), 'utf8') === readFileSync(new URL('../public/queries/graph.cypher', import.meta.url), 'utf8');
check(sameGraph, 'public/queries/graph.cypher matches queries/graph.cypher');

const port = await new Promise((res) => { const s = createServer(); s.listen(0, () => { const p = s.address().port; s.close(() => res(p)); }); });
// SMOKE_URL runs the same checks against a deployed copy (e.g. the GitHub Pages site) instead of a local server.
const server = process.env.SMOKE_URL ? { kill() {} } : spawn(process.env.PYTHON || 'python', ['-m', 'http.server', String(port), '--bind', '127.0.0.1'], { cwd: WEB, stdio: 'ignore' });
const BASE = process.env.SMOKE_URL || `http://127.0.0.1:${port}/`;
for (let i = 0; i < 50; i++) { try { if ((await fetch(BASE)).ok) break; } catch { /* not up yet */ } await new Promise((r) => setTimeout(r, 100)); }

const CANDIDATES = [process.env.CHROME, 'C:/Program Files/Google/Chrome/Application/chrome.exe', 'C:/Program Files (x86)/Google/Chrome/Application/chrome.exe',
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '/usr/bin/google-chrome', '/usr/bin/chromium'].filter(Boolean);
const executablePath = CANDIDATES.find((p) => existsSync(p));
const browser = await chromium.launch({ headless: true, args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] /* software WebGL on GPU-less CI runners */, ...(executablePath ? { executablePath } : { channel: 'chrome' }) });
const timings = {};

async function open(hash, { width = 1440, height = 900, scheme = 'light', mobile = false, motion = 'reduce' } = {}) {
  const ctx = await browser.newContext({ viewport: { width, height }, deviceScaleFactor: mobile ? 3 : 1, isMobile: mobile, hasTouch: mobile, colorScheme: scheme, reducedMotion: motion });
  const page = await ctx.newPage();
  page.on('console', (m) => { if (m.type() === 'error') fails.push(`console error (${hash}): ${m.text()}`); });
  page.on('pageerror', (e) => fails.push(`page error (${hash}): ${e.message}`));
  const t = Date.now();
  await page.goto(`${BASE}index.html#${hash}`);
  await page.waitForSelector('body[data-state="ready"]', { timeout: 90000 });
  timings.pageReadyMs ??= Date.now() - t;
  return page;
}
// Wait for the route query for this date to finish rendering; returns the number of routes.
async function routesAt(page, asof) {
  await page.waitForFunction((d) => { const r = document.querySelector('#result'); return r.dataset.asof === d && r.dataset.busy === 'false'; }, asof, { timeout: 20000 });
  return Number(await page.getAttribute('#result', 'data-routes'));
}
// The graph view (open by default at this width) has drawn this date: returns its dataset (lit, matched, routes, nodes).
async function graphAt(page, asof) {
  await page.waitForFunction((d) => document.querySelector('#graph-view').dataset.state === 'ready' && document.querySelector('#gv-stage').dataset.asof === d, asof, { timeout: 60000 });
  return page.evaluate(() => ({ ...document.querySelector('#gv-stage').dataset }));
}
async function setDate(page, iso) { await page.fill('#asof-date', iso); await page.dispatchEvent('#asof-date', 'change'); }
const shot = (page, name, full = false) => page.screenshot({ path: `${SCREENS}${name}.png`, fullPage: full });

try {
  // 1. Super Mario Sunshine on a Switch with Expansion Pack: a route in Dec 2020, none in Jan 2022.
  let page = await open('g=Q639955&asof=2020-12-01&own=switch,nso-expansion');
  timings.meta = await page.evaluate(() => window.playable.timings);
  let n = await routesAt(page, '2020-12-01');
  check(n >= 1, `Sunshine, Switch + Expansion, Dec 2020: ${n} route(s)`);
  check((await page.textContent('#result')).includes('Super Mario 3D All-Stars'), 'the Dec 2020 route is through Super Mario 3D All-Stars');
  timings.routesMs = await page.evaluate(() => window.playable.logs.routes.log[0].ms);
  // The graph view opens by default on a wide screen and lights one path per route.
  let g = await graphAt(page, '2020-12-01');
  check(Number(g.lit) === n && Number(g.matched) === n, `graph view, Sunshine Dec 2020: ${g.lit} lit path(s) for ${n} route(s) (${g.nodes} nodes, ${g.edges} relationships)`);
  timings.graph = await page.evaluate(() => ({ openMs: window.playable.graph.openMs, queryMs: window.playable.graph.queryMs }));
  check((await page.textContent('#gv-desc')).includes('sold by Nintendo eShop (Switch) (SELLS)'), 'graph view text summary names the route hop by hop');
  // Click the 3D All-Stars release: the info card names it and links its source.
  await page.locator('#graph-view').scrollIntoViewIfNeeded();
  const xy = await page.evaluate(() => window.playable.graph.view.screenOf('Release:Q98844677'));
  await page.mouse.click(xy.x, xy.y);
  await page.waitForSelector('.gv-info:not([hidden])', { timeout: 5000 });
  const card = await page.textContent('.gv-info');
  check(card.includes('Super Mario 3D All-Stars') && card.includes('On route 1') && await page.isVisible('.gv-info .gv-src a'), 'clicking a node shows its label, type, route and source link');
  // The card sits in front: no node label (CSS2DRenderer gives each its own z-index) is drawn over any part of it.
  const covered = await page.evaluate(() => {
    // Labels ignore the pointer, so elementFromPoint would skip them: let them take it for this check only.
    const st = document.head.appendChild(Object.assign(document.createElement('style'), { textContent: '.gv-labels, .gv-label { pointer-events: auto !important; }' }));
    const info = document.querySelector('.gv-info'), r = info.getBoundingClientRect(), bad = [];
    for (let i = 1; i < 10; i++) for (let j = 1; j < 10; j++) {
      const x = r.left + (r.width * i) / 10, y = r.top + (r.height * j) / 10, hit = document.elementFromPoint(x, y);
      if (hit && !info.contains(hit)) bad.push(hit.className || hit.tagName);
    }
    st.remove();
    return bad;
  });
  check(covered.length === 0, `the info card is in front of the graph labels${covered.length ? ` (covered by ${[...new Set(covered)].join(', ')})` : ''}`);
  await page.keyboard.press('Escape');
  await page.locator('#graph-view').screenshot({ path: `${SCREENS}desktop-graph-light-sunshine-2020.png` });
  await page.click('#cypher summary');
  check((await page.textContent('#cypher-body')).includes('MATCH (w:Work {key: $work})'), 'Show the Cypher shows routes.cypher');
  await shot(page, 'desktop-sunshine-2020', true);
  await page.click('#moments .chip[data-d="2022-01-01"]');
  n = await routesAt(page, '2022-01-01');
  check(n === 0 && await page.isVisible('#empty'), `Sunshine, Jan 2022: no route (${n}) and the empty state shows`);
  g = await graphAt(page, '2022-01-01');
  check(Number(g.lit) === 0, `graph view, Sunshine Jan 2022: ${g.lit} lit paths`);
  await page.locator('#graph-view').screenshot({ path: `${SCREENS}desktop-graph-light-sunshine-2022.png` });
  await shot(page, 'desktop-sunshine-2022');
  // From Aug 13 2026 it is a GameCube classic on Switch 2: the empty state should offer a Switch 2.
  await setDate(page, '2026-08-13');
  n = await routesAt(page, '2026-08-13');
  check(n === 0 && await page.isVisible('#would li[data-buy="switch2"]'), 'Sunshine, Aug 2026, Switch 1: suggests buying a Switch 2');
  await page.click('#would li[data-buy="switch2"] button');
  await page.waitForFunction(() => document.querySelector('#result').dataset.busy === 'false' && Number(document.querySelector('#result').dataset.routes) > 0, null, { timeout: 20000 });
  check((await page.textContent('#result')).includes('Nintendo Switch 2'), 'after "I have this": a route on Nintendo Switch 2');
  n = Number(await page.getAttribute('#result', 'data-routes'));
  g = await graphAt(page, '2026-08-13');
  check(Number(g.lit) === n && (await page.textContent('#gv-desc')).includes('Nintendo Classics: GameCube'), `graph view, Sunshine Aug 2026 with a Switch 2: ${g.lit} lit path(s) for ${n} route(s), through GameCube classics`);
  await setDate(page, '2026-08-12');
  n = await routesAt(page, '2026-08-12');
  check(n === 0, `Sunshine, Switch 2 + Expansion, Aug 12 2026 (day before): ${n} routes`);
  await page.context().close();

  // 2. F-Zero GX on Switch 1 + Expansion: no route; buying a Switch 2 opens one.
  page = await open('g=Q1940315&own=switch,nso-expansion');
  n = await routesAt(page, await page.evaluate(() => window.playable.state.asof));
  check(n === 0 && await page.isVisible('#would li[data-buy="switch2"]'), 'F-Zero GX, Switch 1 + Expansion: suggests Nintendo Switch 2');
  await shot(page, 'desktop-fzero-unlock');
  // Search, then my list.
  await page.fill('#search-input', 'sunsh');
  await page.waitForSelector('#search-list li[role="option"]:has-text("Super Mario Sunshine")', { timeout: 10000 });
  check(true, 'search "sunsh" lists Super Mario Sunshine');
  await shot(page, 'desktop-search');
  await page.keyboard.press('Escape');
  await page.click('#ml-demo');
  await page.waitForSelector('#ml-out[data-ready="true"]', { timeout: 30000 });
  const bars = await page.$$('#ml-bars li');
  check(bars.length > 0, `my list ranks ${bars.length} purchase(s)`);
  await page.locator('#mylist').scrollIntoViewIfNeeded();
  await page.locator('#mylist').screenshot({ path: `${SCREENS}desktop-mylist.png` });
  // Query the graph yourself: a saved query returns rows; a write is refused on the read-only store.
  await page.click('#console summary');
  await page.waitForFunction(() => document.querySelector('#cx-saved').options.length > 1 && document.querySelector('#cx-text').value.includes('MATCH'), null, { timeout: 15000 });
  await page.click('#cx-run');
  await page.waitForSelector('#cx-out[data-ready="true"]', { timeout: 30000 });
  const cxRows = await page.$$('#cx-out tbody tr');
  check(cxRows.length > 0, `saved query "${await page.$eval('#cx-saved', (s) => s.selectedOptions[0].text)}": ${cxRows.length} row(s)`);
  await page.locator('#console').screenshot({ path: `${SCREENS}desktop-console.png` });
  await page.fill('#cx-text', "CREATE (:Work {key: 'smoke-test'}) RETURN 1 AS x");
  await page.click('#cx-run');
  await page.waitForSelector('#cx-out[data-ready="true"]', { timeout: 30000 });
  check(await page.isVisible('#cx-out .cx-err'), `a write is refused: ${(await page.textContent('#cx-out')).slice(0, 90)}`);
  await page.context().close();

  // 2b. The graph view in dark mode with motion on: Halo through Game Pass (a compilation inside a subscription), then
  // Turtles in Time through the Cowabunga Collection. Hide and reopen it from the keyboard.
  page = await open('g=Q276217&own=xboxseries,gamepass-ultimate,pc', { scheme: 'dark', motion: 'no-preference' });
  n = await routesAt(page, await page.evaluate(() => window.playable.state.asof));
  g = await graphAt(page, await page.evaluate(() => window.playable.state.asof));
  check(n >= 1 && Number(g.lit) === n && (await page.textContent('#gv-desc')).includes('Halo: The Master Chief Collection'), `graph view, Halo with Game Pass Ultimate: ${g.lit} lit path(s) for ${n} route(s), through the Master Chief Collection`);
  await page.locator('#graph-view').scrollIntoViewIfNeeded();
  await page.waitForTimeout(2200);  // let the hops grow and a pulse travel
  await page.locator('#graph-view').screenshot({ path: `${SCREENS}desktop-graph-dark-halo.png` });
  await page.focus('#result .gv-toggle');
  await page.keyboard.press('Enter');
  check(await page.isHidden('#graph-view') && await page.getAttribute('#result .gv-toggle', 'aria-expanded') === 'false', 'the graph toggle hides the view from the keyboard');
  await page.keyboard.press('Enter');
  check(await page.isVisible('#graph-view'), 'and opens it again');
  await page.click('#demo-chips .chip:has-text("Turtles in Time")');
  n = await page.waitForFunction(() => { const r = document.querySelector('#result'); return r.dataset.work === 'Q2297364' && r.dataset.busy === 'false' && Number(r.dataset.routes); }, null, { timeout: 20000 }).then((x) => x.jsonValue());
  await page.waitForFunction(() => document.querySelector('#gv-desc').textContent.includes('Turtles in Time'), null, { timeout: 20000 });
  g = await page.evaluate(() => ({ ...document.querySelector('#gv-stage').dataset }));
  check(Number(g.lit) === n && (await page.textContent('#gv-desc')).includes('inside Teenage Mutant Ninja Turtles: The Cowabunga Collection'), `graph view, Turtles in Time: ${g.lit} lit path(s) for ${n} route(s), inside the Cowabunga Collection`);
  await page.waitForTimeout(2200);
  await page.locator('#graph-view').screenshot({ path: `${SCREENS}desktop-graph-dark-turtles.png` });
  await page.context().close();

  // 2c. Tuff E Nuff on a PC: Antstream alone opens a route, and so does a Switch with Nintendo Switch Online: both shown.
  page = await open('g=Q5968677&own=pc');
  n = await routesAt(page, await page.evaluate(() => window.playable.state.asof));
  check(n === 0 && await page.isVisible('#would li[data-buy="antstream"]') && await page.isVisible('#would li[data-buy="switch+nso"]'),
    'Tuff E Nuff, PC: suggests Antstream and also a Switch + Nintendo Switch Online');
  await page.context().close();

  // 3. Dark mode, and a streaming route.
  page = await open('g=Q1153708&own=ps5,psplus-premium', { scheme: 'dark' });
  n = await routesAt(page, await page.evaluate(() => window.playable.state.asof));
  check(n >= 1 && await page.isVisible('.badge.b-stream'), `Demon's Souls, PS5 + Premium: ${n} route(s) with a streaming badge`);
  await shot(page, 'desktop-dark-demons-souls');
  await page.context().close();

  // 4. Phone width, light and dark.
  for (const scheme of ['light', 'dark']) {
    page = await open('g=Q639955&asof=2020-12-01&own=switch,nso-expansion', { width: 390, height: 844, scheme, mobile: true });
    await routesAt(page, '2020-12-01');
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
    check(overflow <= 0, `phone ${scheme}: no horizontal overflow (${overflow}px)`);
    await shot(page, `phone-${scheme}`, true);
    check(await page.isHidden('#graph-view'), `phone ${scheme}: the graph view is closed until asked for`);
    await page.click('#result .gv-toggle');
    const pg = await graphAt(page, '2020-12-01');
    const over2 = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
    check(Number(pg.lit) === 1 && over2 <= 0, `phone ${scheme}: graph view lights ${pg.lit} path, no horizontal overflow (${over2}px)`);
    await page.locator('#graph-view').screenshot({ path: `${SCREENS}phone-graph-${scheme}.png` });
    await page.context().close();
  }
} catch (e) {
  fails.push(`exception: ${e.message}`);
} finally {
  await browser.close();
  server.kill();
}
if (timings.meta) console.log(`page ready ${timings.pageReadyMs} ms (graph download ${Math.round(timings.meta.downloadMs)} ms, load into Relate ${Math.round(timings.meta.loadMs)} ms); routes query ${timings.routesMs?.toFixed(1)} ms`);
if (timings.graph) console.log(`graph view: three.js + view ready in ${Math.round(timings.graph.openMs)} ms, graph.cypher ${timings.graph.queryMs?.toFixed(1)} ms`);
console.log(fails.length ? `\n${fails.length} failure(s):\n${fails.join('\n')}` : '\nall checks passed');
process.exit(fails.length ? 1 : 0);
