/* Drawing helpers shared by every display. c is the canvas in use, now the time in seconds. */
export let c, now = 0;
export const use = (ctx, t) => { c = ctx; if (t !== undefined) now = t; };
export const D2R = Math.PI / 180;
/* Colours keep the usual cockpit meaning: green active, cyan chosen by the pilot, magenta GPS, yellow caution, red warning. */
export const K = { bg: '#000', pan: '#15181b', pan2: '#262b30', line: '#5d646b', txt: '#fff', dim: '#b7bdc4', cy: '#3ae8f2', mg: '#ff66f7', gn: '#2ee63c', am: '#ffe22e', rd: '#ff3524', blue: '#74b4ff', veil: 'rgba(12,16,22,.64)', bg2: '#0a0c0e', G: '#12c31c', Y: '#f0dc10', X: '#e4200f' };
export const SIZE = { pfd: [1200, 750], mfd: [1200, 750], gtc: [1024, 607] };

export const font = (px, b = 1) => `${b ? 700 : 400} ${px}px B612, "Segoe UI", sans-serif`;
export const T = (s, x, y, px, col = K.txt, al = 'left', b = 1) => { c.font = font(px, b); c.fillStyle = col; c.textAlign = al; c.textBaseline = 'middle'; c.fillText(s, x, y); };
export const wide = (s, px, b = 1) => { c.font = font(px, b); return c.measureText(s).width; };
/* A number with a small unit after it, as the displays write them. */
export const N = (v, u, x, y, px, col = K.txt, al = 'left', b = 1) => { const q = px * 0.62, a = wide(v, px, b), z = wide(u, q, b), l = al === 'left' ? x : al === 'right' ? x - a - z - 1 : x - (a + z) / 2; T(v, l, y, px, col, 'left', b); T(u, l + a + 1, y + px * 0.13, q, col, 'left', b); };
export const R = (x, y, w, h, r, fill, st, lw = 2) => { c.beginPath(); c.roundRect(x, y, w, h, r); if (fill) { c.fillStyle = fill; c.fill(); } if (st) { c.strokeStyle = st; c.lineWidth = lw; c.stroke(); } };
export const B = (x, y, w, h, fill) => { c.fillStyle = fill; c.fillRect(x, y, w, h); };
export const P = (pts, fill, st, lw = 2, open) => { c.beginPath(); pts.forEach((p, i) => (i ? c.lineTo(p[0], p[1]) : c.moveTo(p[0], p[1]))); if (!open) c.closePath(); if (fill) { c.fillStyle = fill; c.fill(); } if (st) { c.strokeStyle = st; c.lineWidth = lw; c.lineJoin = 'round'; c.stroke(); } };
export const L = (x0, y0, x1, y1, st = K.line, lw = 2) => { c.beginPath(); c.moveTo(x0, y0); c.lineTo(x1, y1); c.strokeStyle = st; c.lineWidth = lw; c.stroke(); };
export const O = (x, y, r, fill, st, lw = 2) => { c.beginPath(); c.arc(x, y, r, 0, 7); if (fill) { c.fillStyle = fill; c.fill(); } if (st) { c.strokeStyle = st; c.lineWidth = lw; c.stroke(); } };
export const arc = (x, y, r, a, b, st, lw = 2) => { c.beginPath(); c.arc(x, y, r, a * D2R, b * D2R); c.strokeStyle = st; c.lineWidth = lw; c.stroke(); };
export const clip = (x, y, w, h, f) => { c.save(); c.beginPath(); c.rect(x, y, w, h); c.clip(); f(); c.restore(); };
export const fade = (y0, y1, ...cols) => { const g = c.createLinearGradient(0, y0, 0, y1); cols.forEach((k, i) => g.addColorStop(i / (cols.length - 1), k)); return g; };
export const cross = (x, y, w, h, col, label) => { R(x, y, w, h, 3, 'rgba(6,8,10,.6)', col, 3); L(x, y, x + w, y + h, col, 3); L(x + w, y, x, y + h, col, 3); if (label) { const q = wide(label, 19) + 16; R(x + w / 2 - q / 2, y + h / 2 - 15, q, 30, 3, K.bg); T(label, x + w / 2, y + h / 2 + 1, 19, col, 'center'); } };
/* One column of a drum counter: larger numbers come down from above. */
export const reel = (x, y, pos, px, row, name, al = 'right', col = K.txt) => { const n0 = Math.floor(pos); for (let n = n0 - 2; n <= n0 + 2; n++) T(name(n), x, y - (n - pos) * row, px, col, al); };

export const f0 = (v) => Math.round(v).toLocaleString('en-US'), p3 = (v) => { const n = Math.round(((v % 360) + 360) % 360); return String(n === 0 ? 360 : n).padStart(3, '0'); };
const pad = (n) => String(n).padStart(2, '0');
export const hms = (s) => { s = Math.max(0, Math.round(s)); const h = Math.floor(s / 3600), m = Math.floor(s / 60) % 60; return h ? `${h}:${pad(m)}:${pad(s % 60)}` : `${m}:${pad(s % 60)}`; };
export const clock = (s) => { s = Math.floor(50580 + s) % 86400; return `${pad(Math.floor(s / 3600))}:${pad(Math.floor(s / 60) % 60)}:${pad(s % 60)}`; };

export const off = (W, H) => B(0, 0, W, H, '#010202');
export function boot(W, H, k, name) { B(0, 0, W, H, '#000'); T(name, W / 2, H * 0.44, W * 0.026, K.txt, 'center'); T(k < 0.5 ? 'Self-test' : 'Loading databases', W / 2, H * 0.51, W * 0.018, K.dim, 'center', 0); R(W * 0.36, H * 0.57, W * 0.28, 8, 2, K.pan2); R(W * 0.36, H * 0.57, Math.max(8, W * 0.28 * k), 8, 2, K.G); }
/* A window with a title bar. The one the touch controller is working on has a cyan edge. Returns the space inside. */
export function pane(x, y, w, h, title, sel) { B(x, y, w, h, '#000'); B(x, y, w, 21, sel ? '#27cdd8' : '#2c3136'); T(title, x + w / 2, y + 11.5, 14, sel ? '#001416' : K.txt, 'center'); R(x + 1.2, y + 1.2, w - 2.4, h - 2.4, 0, null, sel ? '#27cdd8' : '#7b828a', 2.4); return [x + 3, y + 21, w - 6, h - 24]; }
/* A grey box with a label over a value, as on the system pages. */
export const tag = (x, y, w, l, v, col = K.txt, h = 44) => { R(x, y, w, h, 3, '#3c4248'); T(l, x + w / 2, y + 13, 13, K.dim, 'center', 0); T(v, x + w / 2, y + 31, 16, col, 'center'); };
export const CALL = 'N07SR'; // no real airplane can carry a number that starts with zero
