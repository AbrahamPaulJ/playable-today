// Records the demo video: drives the real page (web/, Relate in WebAssembly, the store opened from OPFS) in Chrome,
// with no edits to what it computes, and captures every frame the browser paints through the DevTools screencast.
// Each beat of script.json starts its action and its narration together, and the next beat waits for both, so
// nothing the page shows is sped up or staged. The recorder adds only presentation on top: a pointer, a camera (a
// CSS zoom of the whole page toward what is being talked about), and full-frame cards. Card figures are read from
// eval/report.md and eval/came-back-check.md; terminal panels show work/term.json, the captured output of real
// commands (capture.py). The store's first open in Chrome is slow on some machines, so the page is loaded and made
// ready before the screencast starts (a persistent profile in work/profile keeps the OPFS copy between runs).
// Writes work/frames/*.jpg and work/timeline.json for assemble.py.
// usage: node demo/video/record.mjs      (after tts.py and capture.py; needs web/public/data from playable.export)
import { spawn } from 'node:child_process';
import { existsSync, mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { createServer } from 'node:net';
import { fileURLToPath, pathToFileURL } from 'node:url';

const here = new URL('.', import.meta.url);
const path = (p) => fileURLToPath(new URL(p, here));
const { chromium } = await import(pathToFileURL(path('../../web/node_modules/playwright-core/index.mjs')).href);
const script = JSON.parse(readFileSync(path('script.json'), 'utf8'));
const { seconds } = JSON.parse(readFileSync(path('work/durations.json'), 'utf8'));
const term = JSON.parse(readFileSync(path('work/term.json'), 'utf8'));

// ---------- The figures on the cards come from the generated reports, never typed here. ----------
const grab = (text, re, what) => { const m = text.match(re); if (!m) throw new Error(`no ${what} in the report`); return m; };
const report = readFileSync(path('../../eval/report.md'), 'utf8');
const headline = report.split('## All sheets')[0];
const row = (label) => grab(headline, new RegExp(`\\| \\**${label}[^|]*\\| (\\d+)% \\| (\\d+)% \\| (\\d+) \\| (\\d+) \\| (\\d+) \\| (\\d+) \\|`), label);
const direct = row('Direct lookup'), graph = row('Graph walk\\*\\* \\(checked');
const ev = {
  n: grab(headline, /whole-game sheets \(Historical games \+ PlayStation 2, n = ([\d,]+)\)/, 'sheet size')[1],
  surveyDate: grab(report, /Survey labels are as of \*\*(\d{4}-\d\d-\d\d)\*\*/, 'survey date')[1],
  directRecall: direct[1], directPrec: direct[2], graphRecall: graph[1], graphPrec: graph[2],
};
const checkMd = readFileSync(path('../../eval/came-back-check.md'), 'utf8');
const back = {
  confirmed: grab(checkMd, /\*\*Summary: (\d+) CONFIRMED/, 'confirmed count')[1],
  total: grab(checkMd, /CONFIRMED, \d+ AVAILABLE-BUT-NOT-NEW, \d+ WRONG, \d+ UNSURE \((\d+) games\)/, 'checked count')[1],
  titles: [...checkMd.matchAll(/^\| \d+ \| ([^|]+?) \| Q\d+ \|[^|]*\| CONFIRMED \|/gm)].map((m) => m[1]),
};
// Fresh pre-registered AI run 5 (eval/agents5): yes/no on single questions and wrong routes, per arm.
const run5 = JSON.parse(readFileSync(path('../../eval/agents5/scores.json'), 'utf8')).summary;
const arm = (a) => ({ ok: run5[a].all.yesno_correct, n: run5[a].all.yesno_n, wrong: run5[a].all.wrong_routes, claimed: run5[a].all.claimed_routes });
const ai = { relate: arm('claude-relate'), cweb: arm('claude-web'), gweb: arm('gpt-web'), graph: arm('graph') };
// The four upstream issues and the pull requests that fixed them (docs/upstream/FILED.md, outcome line).
const filed = readFileSync(path('../../docs/upstream/FILED.md'), 'utf8');
const fixes = [...filed.matchAll(/#(\d{4}) -> PR #(\d{4})/g)].map((m) => ({ issue: m[1], pr: m[2] }));
if (fixes.length !== 4) throw new Error('docs/upstream/FILED.md: expected four issue -> PR lines');
// The narration says these numbers out loud: stop rather than record a video that disagrees with the reports.
const said = (id) => script.beats.find((b) => b.id === id).text;
for (const [id, want] of [['eval', `${ev.directRecall}%`], ['eval', `${ev.graphRecall}%`], ['eval', `${ev.graphPrec}%`],
  ['agents', `${ai.relate.ok} of ${ai.relate.n}`], ['agents', `search: ${ai.cweb.ok}`], ['upstream', 'four bugs']]) {
  if (!said(id).includes(want)) throw new Error(`beat ${id} does not say ${want}, which the report has`);
}
if (ai.cweb.ok !== ai.gweb.ok) throw new Error('the narration gives one figure for both web-search arms');
if (ai.graph.wrong !== 0 || ai.relate.wrong !== 0) throw new Error('the narration says the graph named no wrong route');

// ---------- Serve web/ and open the page; wait until it is ready before anything is recorded. ----------
rmSync(path('work/frames'), { recursive: true, force: true });
mkdirSync(path('work/frames'), { recursive: true });
const VIEW = { width: 1440, height: 810 }; // 1920 x 1080 on screen
const GAP_MS = 250;
const font = (f) => readFileSync(path(`fonts/${f}`)).toString('base64');
const port = await new Promise((res) => { const s = createServer(); s.listen(0, '127.0.0.1', () => { const p = s.address().port; s.close(() => res(p)); }); });
const server = spawn(process.env.PYTHON || 'python', ['-m', 'http.server', String(port), '--bind', '127.0.0.1'], { cwd: path('../../web/'), stdio: 'ignore' });
const BASE = `http://127.0.0.1:${port}/index.html`;
for (let i = 0; i < 80; i++) { try { if ((await fetch(BASE)).ok) break; } catch { /* not up yet */ } await new Promise((r) => setTimeout(r, 100)); }
const CHROME = [process.env.CHROME, 'C:/Program Files/Google/Chrome/Application/chrome.exe', 'C:/Program Files (x86)/Google/Chrome/Application/chrome.exe',
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '/usr/bin/google-chrome'].filter(Boolean).find((p) => existsSync(p));
const context = await chromium.launchPersistentContext(path('work/profile'), {
  headless: true, executablePath: CHROME, viewport: VIEW, deviceScaleFactor: 4 / 3, colorScheme: 'light', locale: 'en-US', timezoneId: 'Australia/Adelaide',
});
let exitCode = 0;
const done = async () => { try { await context.close(); } catch { /* closed */ } server.kill(); };
process.on('uncaughtException', async (e) => { console.error(e); await done(); process.exit(1); });
const page = context.pages()[0] || await context.newPage();
page.on('pageerror', async (e) => { console.error('page error', e); await done(); process.exit(1); });
page.on('console', (m) => { if (m.type() === 'error') console.error('console error:', m.text()); });

const ready = () => page.waitForSelector('body[data-state="ready"]', { timeout: 300000 });
const idle = () => page.waitForFunction(() => document.querySelector('#result').dataset.busy === 'false', null, { timeout: 60000 });
// A clean slate: no saved owned set or wish list from an earlier run, PS5 owned, landing on the default game.
await page.goto(BASE);
await ready();
await page.evaluate(() => localStorage.clear());
await page.goto(`${BASE}#own=ps5`);
await page.reload();
await ready();
await idle();
console.log('page ready:', await page.textContent('#engine-text'));

// ---------- Presentation layer: outside <body>, or a transform of it. The page's code and numbers are untouched. ----------
await page.addStyleTag({ content: `
  @font-face { font-family: Geist; src: url(data:font/ttf;base64,${font('Geist.ttf')}) format('truetype'); font-weight: 100 900; }
  @font-face { font-family: GeistMono; src: url(data:font/ttf;base64,${font('GeistMono.ttf')}) format('truetype'); font-weight: 100 900; }
  html { overflow: hidden; }
  html.rec-carded #rec-cursor { opacity: 0; }
  body { transform-origin: 0 0; transition: transform var(--cam-ms, 900ms) cubic-bezier(.65, 0, .35, 1); }
  #rec-cursor { position: fixed; left: 0; top: 0; width: 26px; height: 26px; z-index: 99; pointer-events: none; }
  #rec-card { position: fixed; inset: 0; z-index: 90; background: radial-gradient(1200px 700px at 50% 38%, #221d4a 0%, #0e0c1d 72%); color: #f1effa;
    display: flex; flex-direction: column; align-items: center; justify-content: center; text-align: center; padding: 0 110px 110px;
    opacity: 0; transition: opacity .5s; pointer-events: none; font-family: Geist, sans-serif; }
  #rec-card.on { opacity: 1; }
  #rec-card .in { opacity: 0; transform: translateY(26px); animation: rec-in .7s cubic-bezier(.2, .7, .2, 1) forwards; animation-delay: var(--d, 0s); }
  @keyframes rec-in { to { opacity: 1; transform: none; } }
  #rec-card .kicker { font: 500 21px Geist; letter-spacing: .16em; text-transform: uppercase; color: #a49fd0; margin: 0 0 18px; }
  #rec-card .big { font: 700 170px/1 GeistMono; letter-spacing: -.03em; font-variant-numeric: tabular-nums; margin: 0; color: #fff; }
  #rec-card .line { font: 600 46px/1.2 Geist; letter-spacing: -.01em; margin: 10px 0; }
  #rec-card .dim { color: #a49fd0; }
  #rec-card .q { font: 650 60px/1.2 Geist; color: #b9adff; margin-top: 30px; }
  #rec-card .mark { font: 750 150px/1 Geist; letter-spacing: -.045em; margin: 0; }
  #rec-card .sub { font: 500 36px/1.3 Geist; color: #d3cfee; margin: 22px 0 0; max-width: 1100px; }
  #rec-card .fine { position: absolute; left: 0; right: 0; bottom: 30px; font: 400 16px/1.55 Geist; color: #8d88b4; padding: 0 140px; }
  #rec-card .logo { width: 92px; height: 92px; margin-bottom: 26px; }
  #rec-card .logo rect { fill: #6d5dfc; } #rec-card .logo circle { fill: #fff; } #rec-card .logo path { stroke: #fff; stroke-width: 2; fill: none; }
  #rec-card .bars { width: 1040px; display: grid; gap: 30px; text-align: left; }
  #rec-card .bars .lbl { font: 600 30px Geist; color: #e4e1f7; display: flex; justify-content: space-between; align-items: baseline; margin-bottom: 10px; }
  #rec-card .bars .lbl b { font: 700 58px GeistMono; color: #fff; }
  #rec-card .bars .track { height: 30px; border-radius: 15px; background: #2a2550; overflow: hidden; }
  #rec-card .bars .fill { height: 100%; width: 0; border-radius: 15px; background: #7d7aa8; transition: width 1.3s cubic-bezier(.2, .7, .2, 1); }
  #rec-card .bars .g .fill { background: linear-gradient(90deg, #6d5dfc, #a594ff); }
  #rec-card .prec { font: 600 34px Geist; color: #d3cfee; margin-top: 40px; }
  #rec-card .prec b { font-family: GeistMono; color: #fff; }
  #rec-card .titles { font: 500 24px/1.6 Geist; color: #b8b3da; max-width: 1180px; margin-top: 34px; }
  #rec-card.term { justify-content: flex-start; padding: 40px 56px 0; text-align: left; align-items: stretch; }
  #rec-card .tgrid { display: grid; grid-template-columns: 1fr 1fr; gap: 18px; }
  #rec-card .tw { background: #0b0a14; border: 1px solid #2d2a48; border-radius: 12px; overflow: hidden; box-shadow: 0 18px 50px #0008; }
  #rec-card .tw.wide { grid-column: 1 / -1; }
  #rec-card .tw .tbar { display: flex; align-items: center; gap: 8px; padding: 9px 14px; background: #181629; font: 600 15px Geist; color: #a49fd0; }
  #rec-card .tw .tbar i { width: 11px; height: 11px; border-radius: 50%; background: #3a3657; display: inline-block; }
  #rec-card .tw .tbar span { margin-left: 8px; }
  #rec-card .tw pre { margin: 0; padding: 12px 16px 14px; font: 400 13.5px/1.5 GeistMono; color: #d9d6ec; white-space: pre-wrap; word-break: break-all; }
  #rec-card .tw pre .p { color: #8ee6a8; } #rec-card .tw pre .c { color: #fff; font-weight: 600; } #rec-card .tw pre .k { color: #b9adff; }
  #rec-card .tw pre .hl { background: #6d5dfc33; color: #fff; }
  #rec-card .tnote { font: 500 19px Geist; color: #a49fd0; margin-top: 18px; text-align: center; }
  .rec-focus { outline: 4px solid #6d5dfc !important; outline-offset: 5px; border-radius: 10px; }
` });
await page.evaluate(() => {
  const root = document.documentElement;
  root.style.background = getComputedStyle(document.body).backgroundColor;
  const c = document.createElement('div');
  c.id = 'rec-cursor';
  c.innerHTML = '<svg viewBox="0 0 22 22" width="26" height="26"><path d="M2 1 L2 18 L7 13.5 L10.5 21 L13.5 19.6 L10 12.3 L17 12 Z" fill="#111" stroke="#fff" stroke-width="1.4"/></svg>';
  root.append(c);
  const card = document.createElement('div');
  card.id = 'rec-card';
  root.append(card);
  window.addEventListener('mousemove', (e) => { c.style.transform = `translate(${e.clientX}px, ${e.clientY}px)`; }, true);
  window.recCount = () => {
    for (const el of document.querySelectorAll('#rec-card [data-to]')) {
      const to = Number(el.dataset.to), ms = Number(el.dataset.ms || 1500), delay = Number(el.dataset.delay || 0) * 1000;
      const t0 = performance.now() + delay;
      const tick = (now) => {
        const t = Math.min(1, Math.max(0, (now - t0) / ms));
        el.textContent = Math.round(to * (1 - Math.pow(1 - t, 3))).toLocaleString('en-US');
        if (t < 1) requestAnimationFrame(tick);
      };
      el.textContent = '0';
      requestAnimationFrame(tick);
    }
    for (const el of document.querySelectorAll('#rec-card [data-w]')) setTimeout(() => { el.style.width = el.dataset.w; }, Number(el.dataset.delay || 0) * 1000);
  };
});
let mouse = { x: 1000, y: 600 };
await page.mouse.move(mouse.x, mouse.y);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

// Where a phrase falls in a beat's narration, in seconds, by its share of the characters spoken.
function when(id, phrase) {
  const beat = script.beats.find((b) => b.id === id);
  const s = beat.say ?? beat.text;
  const at = s.indexOf(phrase);
  if (at < 0) throw new Error(`"${phrase}" is not in beat ${id}`);
  return (seconds[id] * at) / s.length;
}
// Sleep until a phrase of the beat that started at `t0` (ms) is being said.
const until = (t0, id, phrase, lead = 0) => sleep(Math.max(0, t0 + (when(id, phrase) - lead) * 1000 - Date.now()));

async function glide(x, y, ms = 340) {
  const steps = Math.max(6, Math.round(ms / 16));
  const from = mouse;
  for (let i = 1; i <= steps; i++) {
    const t = i / steps;
    const e = t * t * (3 - 2 * t);
    await page.mouse.move(from.x + (x - from.x) * e, from.y + (y - from.y) * e);
    await sleep(ms / steps);
  }
  mouse = { x, y };
}
async function point(selector, ms) {
  const box = await page.locator(selector).first().boundingBox();
  if (!box) throw new Error(`nothing to point at: ${selector}`);
  await glide(box.x + Math.min(box.width / 2, 60), box.y + box.height / 2, ms);
}
async function click(selector, settle = 250) {
  await point(selector);
  await sleep(100);
  await page.mouse.down();
  await page.mouse.up();
  await sleep(settle);
}

// The camera: a scale and translate on <body>, framing the union of the elements (see Tensile's recorder).
let view = { s: 1, x: 0, y: 0 };
async function cam(selectors, { ms = 900, max = 2.0, fill = 0.8, s: fixed, top: topIn = false } = {}) {
  let top = topIn;
  let next = { s: 1, x: 0, y: 0 };
  if (selectors) {
    const list = Array.isArray(selectors) ? selectors : [selectors];
    const r = await page.evaluate((sels) => {
      const boxes = sels.map((s) => { const el = document.querySelector(s); if (!el) throw new Error(`cam: no ${s}`); return el.getBoundingClientRect(); });
      const x = Math.min(...boxes.map((b) => b.left)), y = Math.min(...boxes.map((b) => b.top));
      const r = Math.max(...boxes.map((b) => b.right)), b = Math.max(...boxes.map((b) => b.bottom));
      return { x, y, w: r - x, h: b - y, docH: document.body.scrollHeight };
    }, list);
    const u = { x: (r.x - view.x) / view.s, y: (r.y - view.y) / view.s, w: r.w / view.s, h: r.h / view.s };
    // Never zoom out past the page itself: something taller than the frame is framed from its top instead.
    const s = fixed ?? Math.max(1, Math.min(max, (VIEW.width * fill) / u.w, (VIEW.height * 0.7) / u.h));
    if (!fixed && u.h * s > VIEW.height * 0.9) top = true;
    const cx = u.x + u.w / 2, cy = u.y + u.h / 2;
    const docH = Math.max(VIEW.height, r.docH); // layout height: transforms do not change it
    const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));
    next = {
      s,
      x: clamp(VIEW.width / 2 - s * cx, VIEW.width - s * VIEW.width, 0),
      // `top`: the element's top edge near the top of the frame (for something taller than the frame).
      y: clamp(top ? 40 - s * u.y : VIEW.height * 0.42 - s * cy, VIEW.height - s * docH, 0),
    };
  }
  await page.evaluate(([v, ms]) => {
    document.body.style.setProperty('--cam-ms', `${ms}ms`);
    document.body.style.transform = `translate(${v.x}px, ${v.y}px) scale(${v.s})`;
  }, [next, ms]);
  view = next;
  await sleep(ms + 60);
}

const card = (html, cls = '') => page.evaluate(([h, c]) => {
  const el = document.getElementById('rec-card');
  if (h === null) el.classList.remove('on');
  else { el.className = `on ${c}`; el.innerHTML = h; window.recCount(); }
  document.documentElement.classList.toggle('rec-carded', h !== null);
}, [html, cls]);
// Wait for the route query for a date to finish; returns the number of routes on the page.
async function routesAt(asof) {
  await page.waitForFunction((d) => { const r = document.querySelector('#result'); return r.dataset.asof === d && r.dataset.busy === 'false'; }, asof, { timeout: 30000 });
  return Number(await page.getAttribute('#result', 'data-routes'));
}
const today = await page.evaluate(() => window.playable.state.asof);
const expect = (ok, what) => { if (!ok) throw new Error(`the page does not show what the narration says: ${what}`); };
const textOf = (sel) => page.textContent(sel);
const SUNSHINE = 'Q639955', HALO = 'Q276217';
const esc = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const LOGO = '<svg class="logo in" viewBox="0 0 32 32"><rect width="32" height="32" rx="8"/><circle cx="9" cy="16" r="3.5"/><circle cx="23" cy="9" r="3.5"/><circle cx="23" cy="23" r="3.5"/><path d="M12 14.5 20 10M12 17.5l8 4.5"/></svg>';

// Terminal panels: the captured text, with only colour added (prompt, command, the route line).
const shell = (cmd, out, mark) => `<span class="p">$</span> <span class="c">${esc(cmd)}</span>\n${esc(out).split('\n').map((l) => (mark && mark.test(l) ? `<span class="hl">${l}</span>` : l)).join('\n')}`;
const mcpPanel = `<span class="k">→</span> ${esc(term.mcp.request)}\n<span class="k">←</span> ${esc(term.mcp.reply)}`;

// ---------- What each beat does on screen. Its narration starts at the same moment. ----------
const ACT = {
  hook: () => card(`
    <p class="kicker in">Video Game History Foundation study, 2023</p>
    <p class="big in" style="--d:.2s"><span data-to="87" data-ms="1600" data-delay="0.3">0</span>%</p>
    <p class="line in" style="--d:.5s">of classic games are out of release.</p>
    <p class="q in" style="--d:${when('hook', 'But out').toFixed(2)}s">Out of release where? And how?</p>`),
  title: async (t0) => {
    await card(null);
    await sleep(600);
    await cam(['.brand', '.intro'], { max: 1.5, fill: 0.9, ms: 900 });
    await until(t0, 'title', 'right here', 1.0);
    await cam(['#engine'], { max: 1.9, fill: 0.92, ms: 900 });
    await point('#engine-text', 500);
  },
  turtles: async (t0) => {
    expect((await textOf('#result h2')).includes('Turtles in Time'), 'Turtles in Time is the landing game');
    expect(Number(await page.getAttribute('#result', 'data-routes')) >= 1, 'Turtles has a route on PS5');
    await cam(['#result .game-head', '#result .cards'], { max: 1.6, fill: 0.9, ms: 900 });
    await until(t0, 'turtles', 'it lives inside', 0.2);
    await point('#result .chain .hop:nth-child(2) .node');
    expect((await textOf('#result .cards')).includes('Cowabunga Collection'), 'the route is through the Cowabunga Collection');
    await until(t0, 'turtles', 'with a source', 0.2);
    await point('#result .chain .src');
  },
  own: async () => {
    const t = Date.now(), lap = (w) => console.log(`  own: ${w} at ${Date.now() - t} ms`);
    await cam(['#own', '.search'], { s: 1.15, ms: 700, top: true });
    lap('cam');
    await click('#own-platforms label:has(input[value="switch"]) span', 120);
    lap('switch');
    await click('#own-services label:has(input[value="nso-expansion"]) span', 200);
    lap('expansion');
    await click(`#demo-chips .chip[data-key="${SUNSHINE}"]`, 150);
    lap('chip');
    await routesAt(today);
    lap('routes');
  },
  sun2020: async () => {
    await cam(['.timebar', '#result .game-head'], { max: 1.4, fill: 0.9, ms: 700 });
    await click('#moments .chip[data-d="2020-12-01"]', 100);
    const n = await routesAt('2020-12-01');
    expect(n >= 1 && (await textOf('#result')).includes('Super Mario 3D All-Stars'), 'Dec 2020: buy inside 3D All-Stars');
    await cam(['#result .game-head', '#result .cards'], { max: 1.6, fill: 0.9, ms: 800 });
    await point('#result .chain .hop:nth-child(2) .node');
  },
  sun2022: async () => {
    await cam(['.timebar', '#result .game-head'], { max: 1.4, fill: 0.9, ms: 700 });
    await click('#moments .chip[data-d="2022-01-01"]', 100);
    const n = await routesAt('2022-01-01');
    expect(n === 0, 'Jan 2022: no route');
    await cam(['#result .game-head', '#empty'], { max: 1.7, fill: 0.85, ms: 800 });
    await point('#empty h3');
  },
  suntoday: async (t0) => {
    await cam(['.timebar', '#result .game-head'], { max: 1.4, fill: 0.9, ms: 700 });
    await click(`#moments .chip[data-d="${today}"]`, 100);
    const n = await routesAt(today);
    expect(n === 0 && await page.isVisible('#would li[data-buy="switch2"]'), 'today on Switch 1: none, and a Switch 2 would open a route');
    await cam(['#result .game-head', '#empty'], { max: 1.7, fill: 0.85, ms: 800 });
    await until(t0, 'suntoday', 'But the page', 0);
    await point('#would li[data-buy="switch2"] .what');
  },
  unlock: async (t0) => {
    await click('#would li[data-buy="switch2"] button', 100);
    await page.waitForFunction(() => document.querySelector('#result').dataset.busy === 'false' && Number(document.querySelector('#result').dataset.routes) > 0, null, { timeout: 30000 });
    const text = await textOf('#result .cards');
    expect(text.includes('Nintendo Switch 2') && text.includes('GameCube'), 'after "I have this": GameCube library on Switch 2');
    await cam(['#result .game-head', '#result .cards'], { max: 1.6, fill: 0.9, ms: 800 });
    await point('#result .card .chain .hop:nth-last-child(2) .node');
    await until(t0, 'unlock', 'One query', 0.3);
    await point('#result .card .chain .hop:last-child .node', 500);
  },
  halo: async (t0) => {
    await cam(['#own'], { max: 1.3, fill: 0.95, ms: 700 });
    await click('#own-platforms label:has(input[value="xboxseries"]) span', 150);
    await click('#own-services label:has(input[value="gamepass-ultimate"]) span', 200);
    await cam(['.search'], { max: 1.3, fill: 0.9, ms: 600 });
    await click(`#demo-chips .chip[data-key="${HALO}"]`, 100);
    const n = await routesAt(today);
    const text = await textOf('#result');
    expect(n >= 1 && text.includes('Anniversary') && text.includes('Master Chief Collection') && text.includes('Game Pass Ultimate'), 'Halo via Anniversary in the MCC with Game Pass Ultimate');
    await cam(['#result .game-head', '#result .card:first-child'], { max: 1.6, fill: 0.92, ms: 800 });
    await point('#result .card:first-child .chain .hop:nth-child(2) .node');
    await until(t0, 'halo', 'inside the Master', 0.2);
    await point('#result .card:first-child .chain .hop:nth-child(3) .node');
    await until(t0, 'halo', 'inside the subscription', 0.2);
    await point('#result .card:first-child .chain .hop:nth-last-child(2) .node');
  },
  cypher: async (t0) => {
    await cam(['#cypher'], { max: 1.4, fill: 0.9, ms: 600 });
    await click('#cypher summary', 300);
    await cam(['#cypher summary', '#cypher-body .schema'], { s: 1.45, ms: 800, top: true });
    await until(t0, 'cypher', 'then one branch', 0.2);
    const pre = await page.evaluate(() => { const r = document.querySelector('#cypher-body .code').getBoundingClientRect(); return r.height; });
    // Pan down the statement, from the quantified path to the UNION branches.
    await page.evaluate(([v, dy]) => {
      document.body.style.setProperty('--cam-ms', '4200ms');
      document.body.style.transform = `translate(${v.x}px, ${v.y - dy}px) scale(${v.s})`;
    }, [view, Math.min(pre * view.s * 0.55, 900)]);
    await sleep(4300);
    view = await page.evaluate(() => { const m = document.body.style.transform.match(/translate\(([-\d.]+)px, ([-\d.]+)px\) scale\(([\d.]+)\)/); return { x: +m[1], y: +m[2], s: +m[3] }; });
  },
  mylist: async (t0) => {
    // The Cypher panel stays open: closing it would shorten the page under the camera for a moment.
    await cam(['#mylist'], { max: 1.4, fill: 0.92, ms: 700 });
    await click('#ml-demo', 100);
    await page.waitForSelector('#ml-out[data-ready="true"]', { timeout: 60000 });
    await cam(['#mylist'], { max: 1.5, fill: 0.92, ms: 700 });
    await point('#ml-bars li:first-child .fill');
    await sleep(1200); // let the ranking be read before the next card
  },
  eval: () => card(`
    <p class="kicker in">Replaying the study's date, ${ev.surveyDate}: ${ev.n} games it labelled</p>
    <div class="bars">
      <div class="in" style="--d:${when('eval', 'A direct').toFixed(2)}s"><div class="lbl">Direct lookup: the game sold as itself <b>${ev.directRecall}%</b></div>
        <div class="track"><div class="fill" data-w="${ev.directRecall}%" data-delay="${(when('eval', 'A direct') + 0.3).toFixed(2)}"></div></div></div>
      <div class="in g" style="--d:${when('eval', 'The graph walk').toFixed(2)}s"><div class="lbl">Graph walk: remasters, ports, compilations, tiers <b>${ev.graphRecall}%</b></div>
        <div class="track"><div class="fill" data-w="${ev.graphRecall}%" data-delay="${(when('eval', 'The graph walk') + 0.3).toFixed(2)}"></div></div></div>
    </div>
    <p class="prec in" style="--d:${when('eval', 'at ninety').toFixed(2)}s">of the games the study found available; the walk at <b>${ev.graphPrec}%</b> precision (direct lookup ${ev.directPrec}%)</p>
    <p class="fine in" style="--d:.4s">VGHF / Software Preservation Network survey (CC BY 4.0), whole-game sheets: Historical games and PlayStation 2. Recall = survey-available games we find; precision = our "available" answers the survey agrees with. Full table: eval/report.md.</p>`),
  back: () => card(`
    <p class="kicker in">Since the study</p>
    <p class="big in" style="--d:.1s"><span data-to="${back.confirmed}" data-ms="1200" data-delay="0.2">0</span></p>
    <p class="line in" style="--d:.4s">games it marked out of release are back.</p>
    <p class="line dim in" style="--d:${when('back', 'have come').toFixed(2)}s">Checked by hand: ${back.confirmed} of the ${back.total} the graph found.</p>
    <p class="titles in" style="--d:1.2s">${back.titles.map(esc).join(' · ')}</p>
    <p class="fine in" style="--d:.4s">eval/came-back-check.md: each route checked against a store page, a catalogue, an announcement or a dated Wikipedia revision.</p>`),
  agents: () => card(`
    <p class="kicker in">Fresh questions, written before any answer (eval run 5)</p>
    <div class="bars">
      ${[['Claude + this graph (MCP)', ai.relate, true, 'Claude with this graph'], ['Claude + live web search', ai.cweb, false, 'Claude or GPT'], ['GPT + live web search', ai.gweb, false, 'Claude or GPT']]
        .map(([label, a, hi, phrase]) => `<div class="in${hi ? ' g' : ''}" style="--d:${when('agents', phrase).toFixed(2)}s"><div class="lbl">${label} <b>${a.ok} / ${a.n}</b></div>
        <div class="track"><div class="fill" data-w="${(100 * a.ok / a.n).toFixed(1)}%" data-delay="${(when('agents', phrase) + 0.3).toFixed(2)}"></div></div></div>`).join('')}
    </div>
    <p class="prec in" style="--d:${when('agents', 'And the graph').toFixed(2)}s">routes named that do not exist: graph <b>${ai.graph.wrong} of ${ai.graph.claimed}</b> · GPT + web ${ai.gweb.wrong} of ${ai.gweb.claimed}</p>
    <p class="fine in" style="--d:.4s">yes/no right on ${ai.relate.n} scored questions, each disagreement graded by hand against store pages and archives. eval/agents5/report.md (runs 2 to 4 in the README).</p>`),
  upstream: () => card(`
    <p class="kicker in">Found while building, reported to relatedb/relate</p>
    ${fixes.map((f, i) => `<p class="line in" style="--d:${(0.3 + 0.35 * i).toFixed(2)}s; font-size:40px">issue #${f.issue} <span style="color:#a49fd0">fixed in</span> PR #${f.pr}</p>`).join('')}
    <p class="q in" style="--d:${when('upstream', 'All four').toFixed(2)}s">All four fixed upstream.</p>
    <p class="fine in" style="--d:.4s">Planner slow path, MCP read-only CALL subqueries, read-only transactions, store rewritten on close. Repro scripts: docs/upstream/.</p>`),
  everywhere: async () => {
    await card(`
      <div class="tgrid">
        <div class="tw in"><div class="tbar"><i></i><i></i><i></i><span>our CLI (Python, relate-db)</span></div><pre>${shell(term.cli.cmd, term.cli.out, /^1\. /)}</pre></div>
        <div class="tw in" style="--d:${when('everywhere', 'Relate\'s own').toFixed(2)}s"><div class="tbar"><i></i><i></i><i></i><span>Relate's own CLI, same file, same statement</span></div><pre>${shell(term.relate.cmd, term.relate.out, /^ {2}subscription,/)}</pre></div>
        <div class="tw wide in" style="--d:${when('everywhere', 'and an M C P').toFixed(2)}s"><div class="tbar"><i></i><i></i><i></i><span>our MCP server for agents: ${esc(term.mcp.cmd)}</span></div><pre>${mcpPanel}</pre></div>
      </div>
      <p class="tnote in" style="--d:${when('everywhere', 'A nightly').toFixed(2)}s">Real output, captured ${term.date}. Nightly: Game Pass changes written in one Relate transaction (src/playable/live.py).</p>`, 'term');
  },
  close: () => card(`
    ${LOGO}
    <p class="mark in" style="--d:.1s">Playable Today</p>
    <p class="sub in" style="--d:${when('close', 'Every').toFixed(2)}s">Every legal way to play, on what you own.</p>
    <p class="sub in" style="--d:${(when('close', 'Every') + 0.6).toFixed(2)}s; font-size:26px; color:#a49fd0">Relate 1.5 · one store: CLI, browser (WebAssembly, OPFS), MCP</p>
    <p class="fine in" style="--d:.8s">The page was recorded in real time in Chrome; the zoom, pointer and cards are added by the recorder. Narration: Kokoro, a synthetic voice. Music: generated from sine waves. Captions: ffmpeg-skill.</p>`),
};

// --------------------------------------------------------------------------------------------------
const cdp = await context.newCDPSession(page);
const frames = [];
cdp.on('Page.screencastFrame', async ({ data, metadata, sessionId }) => {
  const file = `f${String(frames.length).padStart(6, '0')}.jpg`;
  frames.push({ file, t: metadata.timestamp });
  writeFileSync(path(`work/frames/${file}`), Buffer.from(data, 'base64'));
  try { await cdp.send('Page.screencastFrameAck', { sessionId }); } catch { /* closing */ }
});
try {
  await card('');
  await sleep(600);
  await cdp.send('Page.startScreencast', { format: 'jpeg', quality: 92, maxWidth: 1920, maxHeight: 1080, everyNthFrame: 1 });
  await sleep(300);
  const beats = [];
  for (const beat of script.beats) {
    const started = Date.now();
    const action = ACT[beat.id];
    if (!action) throw new Error(`no action for beat ${beat.id}`);
    await Promise.all([action(started), sleep(seconds[beat.id] * 1000)]);
    const ended = Date.now();
    beats.push({ id: beat.id, text: beat.text, start: started / 1000, end: ended / 1000, speech: seconds[beat.id] });
    console.log(`${beat.id.padEnd(10)} speech ${seconds[beat.id].toFixed(1)} s, on screen ${((ended - started) / 1000).toFixed(1)} s`);
    await sleep(beat.id === 'hook' || beat.id === 'back' ? 600 : GAP_MS);
  }
  await sleep(1800);
  const finished = Date.now() / 1000;
  await cdp.send('Page.stopScreencast');
  await sleep(300);
  // Frame timestamps and Date.now() share the wall clock; assemble.py places the narration with both.
  writeFileSync(path('work/timeline.json'), JSON.stringify({ frames, beats, finished }, null, 0));
  console.log(`${frames.length} frames, ${(finished - frames[0].t).toFixed(1)} s`);
} catch (e) {
  console.error(e);
  exitCode = 1;
} finally {
  await done();
}
process.exit(exitCode);
