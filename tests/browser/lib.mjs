/* Opens index.html from disk in headless Chrome with the draw loop held, so tests step time themselves. */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { chromium } from 'playwright-core';

export const root = path.join(path.dirname(fileURLToPath(import.meta.url)), '..', '..');
const chrome = process.env.CHROME_BIN || ['/usr/bin/google-chrome', '/usr/bin/chromium', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'].find((p) => fs.existsSync(p));
export const PHONE = { w: 390, h: 844, phone: true }, DESK = { w: 1280, h: 760, phone: false }, SIDE = { w: 844, h: 390, phone: true, safe: { left: 47, right: 47, bottom: 21 } };

export async function open({ w, h, phone, hash = '', calm = false, dpr = 1, live = false, safe } = PHONE) {
  const b = await chromium.launch({ executablePath: chrome, args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const c = await b.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: dpr, hasTouch: phone, isMobile: phone, reducedMotion: calm ? 'reduce' : 'no-preference', offline: true }), p = await c.newPage(); p.errs = []; p.reqs = [];
  p.on('pageerror', (e) => p.errs.push(e.message)); p.on('console', (m) => { if (['error', 'warning'].includes(m.type()) && !/GPU stall|GL Driver/.test(m.text())) p.errs.push(m.text().slice(0, 400)); }); p.on('request', (r) => { if (!/^(file|data|blob):/.test(r.url())) p.reqs.push(r.url()); });
  if (safe) await (await c.newCDPSession(p)).send('Emulation.setSafeAreaInsetsOverride', { insets: safe }).catch((e) => console.log('  no notch:', e.message.split('\n')[0]));
  if (!live) await p.addInitScript(() => { window.HOLD = true; }); await p.goto(pathToFileURL(path.join(root, 'index.html')).href + (hash ? '#' + hash : '')); await p.waitForFunction(() => document.body.classList.contains('ready') || document.querySelector('#load.bad'), null, { timeout: 180000 }); await p.waitForTimeout(1000);
  await p.evaluate(() => { const k = window.__deck, R = k.stage.render.bind(k.stage), skip = () => k.stage.scene.updateMatrixWorld(); window.fwd = (secs = 1, dt = 0.05) => { k.stage.render = skip; for (let i = Math.max(1, Math.round(secs / dt)); i > 0; i--) k.tick(dt); k.stage.render = R; }; window.shutCards = () => document.querySelector('#guide:not([hidden]) .x')?.click(); });
  p.shot = async (file) => { await p.evaluate(() => new Promise((r) => requestAnimationFrame(() => { window.__deck.tick(0.001); requestAnimationFrame(r); }))); await p.screenshot({ path: file, type: 'jpeg', quality: 88 }); };
  p.close2 = () => b.close(); return p;
}
export function report(title) { let bad = 0; return { ok(name, pass, extra = '') { if (!pass) bad++; console.log(pass ? '  ok  ' : '  FAIL', name, extra); }, get bad() { return bad; }, title }; }
