// Two tabs of the page in one Chrome profile: both must become ready (the second opens its own copy of the store),
// and the landing answer must be a working route.
import { spawn } from 'node:child_process';
import { existsSync, mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { createServer } from 'node:net';
import { fileURLToPath } from 'node:url';
import { chromium } from 'playwright-core';
const WEB = fileURLToPath(new URL('..', import.meta.url));
const port = await new Promise((res) => { const s = createServer(); s.listen(0, () => { const p = s.address().port; s.close(() => res(p)); }); });
const server = spawn(process.env.PYTHON || 'python', ['-m', 'http.server', String(port), '--bind', '127.0.0.1'], { cwd: WEB, stdio: 'ignore' });
for (let i = 0; i < 150; i++) { try { if ((await fetch(`http://127.0.0.1:${port}/index.html`)).ok) break; } catch { /* not up yet */ } await new Promise((r) => setTimeout(r, 200)); }
const exe = [process.env.CHROME, 'C:/Program Files/Google/Chrome/Application/chrome.exe', '/usr/bin/google-chrome'].filter(Boolean).find(existsSync);
const ctx = await chromium.launchPersistentContext(mkdtempSync(path.join(tmpdir(), 'pt-profile-')), { headless: true, args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'], ...(exe ? { executablePath: exe } : { channel: 'chrome' }) });
let fail = 0;
try {
  const open = async () => { const p = await ctx.newPage(); p.on('pageerror', (e) => console.log('pageerror', e.message)); await p.goto(`http://127.0.0.1:${port}/index.html`); return p; };
  const a = await open();
  await a.waitForSelector('body[data-state="ready"]', { timeout: 240000 });
  const t = Date.now();
  const b = await open();
  await b.waitForSelector('body[data-state="ready"], body[data-state="error"]', { timeout: 240000 });
  const stateB = await b.evaluate(() => document.body.dataset.state);
  console.log(`second tab: ${stateB} after ${((Date.now() - t) / 1000).toFixed(1)} s`);
  if (stateB !== 'ready') fail++;
  await a.waitForFunction(() => document.querySelector('#result')?.dataset.busy === 'false', null, { timeout: 60000 });
  const landing = await a.evaluate(() => ({ title: document.querySelector('.game-head h2')?.textContent, routes: document.querySelector('#result')?.dataset.routes }));
  console.log('landing:', JSON.stringify(landing));
  if (!(Number(landing.routes) > 0)) fail++;
} finally {
  await ctx.close();
  server.kill();
}
console.log(fail ? 'FAIL' : 'ok');
process.exit(fail ? 1 : 0);
