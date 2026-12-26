/* Builds index.html: one file with the model, fonts, code and stills inside. Works offline and from file://. */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { build } from 'esbuild';
import { pack } from './pack.mjs';

const root = path.join(path.dirname(fileURLToPath(import.meta.url)), '..'), at = (...p) => path.join(root, ...p), b64 = (p) => fs.readFileSync(at(p)).toString('base64'), has = (p) => fs.existsSync(at(p));
const js = await build({ entryPoints: [at('web/src/app.js')], bundle: true, format: 'iife', minify: true, write: false, target: ['es2021', 'safari16'], legalComments: 'none', logLevel: 'warning' });
const css = await build({ entryPoints: [at('web/style.css')], minify: true, write: false, target: ['chrome112', 'safari16'], logLevel: 'warning' });
const fonts = [[400, 'regular'], [700, 'bold']].map(([w]) => `@font-face{font-family:B612;font-weight:${w};font-display:block;src:url(data:font/woff2;base64,${b64(`node_modules/@fontsource/b612/files/b612-latin-${w}-normal.woff2`)}) format("woff2")}`).join('\n');
const model = pack(at('model/flight-deck.glb')).gz.toString('base64'), n = 8, size = Math.ceil(model.length / n / 4) * 4;
const chunks = Array.from({ length: n }, (_, i) => `<script type="application/octet-stream" data-model id="m${i}">${model.slice(i * size, (i + 1) * size)}</script><script>document.documentElement.style.setProperty("--load",${(0.08 + (0.62 * (i + 1)) / n).toFixed(3)})</script>`).join('\n');
const stills = has('renders/stills.json') ? JSON.parse(fs.readFileSync(at('renders/stills.json'))) : [];
const put = (s, k, v) => { if (!s.includes(k)) throw Error('missing ' + k); return s.replace(k, () => v); };
let page = fs.readFileSync(at('web/page.html'), 'utf8');
page = put(page, '/*FONTS*/', fonts); page = put(page, '/*CSS*/', css.outputFiles[0].text.trim());
const uri = (f) => `data:image/webp;base64,${b64('renders/web/' + f)}`;
page = put(page, '<!--HERO-->', has('renders/web/pilot.webp') ? `<picture><source media="(orientation: portrait)" srcset="${uri('tall.webp')}"><img alt="The flight deck from the left seat" src="${uri('pilot.webp')}"></picture>` : '');
page = put(page, '<!--PLAN-->', has('renders/web/plan.webp') ? `<img alt="The cabin from above" src="${uri('plan.webp')}">` : '');
page = put(page, '<!--PROBE-->', b64('model/cabin-probe.jpg')); page = put(page, '<!--MODEL-->', chunks); page = put(page, '/*APP*/', js.outputFiles[0].text.replace(/<\/script/g, '<\\/script'));
page = put(page, '<!--STILLS-->', stills.map((s) => `<script type="application/octet-stream" data-still='${JSON.stringify({ t: s.caption, alt: s.alt, go: s.go, time: s.time, w: s.w, h: s.h, hero: s.hero, trim: s.trim }).replace(/'/g, '&#39;')}'>${s.hero ? '' : b64('renders/web/' + s.file)}</script>`).join('\n'));
fs.writeFileSync(at('index.html'), page); console.log(`index.html ${(page.length / 1048576).toFixed(2)} MB (code ${(js.outputFiles[0].text.length / 1024).toFixed(0)} KB, model ${(model.length / 1048576).toFixed(2)} MB, ${stills.length} stills)`);
