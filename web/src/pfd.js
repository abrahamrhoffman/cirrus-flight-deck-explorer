/* Primary flight display. The arrangement follows the real one: tapes either side of the horizon, compass below,
   data strip and twelve softkeys along the bottom, and a second window on the right when it is split. */
import { B, CALL, D2R, K, L, N, O, P, R, SIZE, T, arc, boot, c, clip, clock, cross, f0, fade, hms, now, off, p3, pane, reel, use, wide } from './ink.js';
import { FT, NM, clamp, lerp, wrap180, wrap360, AIRPORTS, terrain } from './world-data.js';
import { note, powered } from './sim.js';
import { map, rangeBy, topo, traffic } from './map.js';
import { checklist, eis } from './mfd.js';

/* ------------------------------------------------------------------ the twelve keys under the glass */
export const newPfd = () => ({ win: 'check', last: 'check', menu: '', inset: 1, traffic: 0, svt: 1, tags: 1, sens: 1 });
export function SOFT(S, D) {
  const p = D.pfd, full = p.win === 'off', go = (m) => () => (p.menu = m), row = (a) => Array.from({ length: 12 }, (_, i) => a[i] || null), back = { l: 'Back', f: go('') }, tm = D.timer, show = (w) => { p.win = w; if (w === 'check' || w === 'map') p.last = w; };
  const mine = (l, k) => ({ l, on: !!p[k], f: () => (p[k] = p[k] ? 0 : 1) }), chart = (l, k) => ({ l, on: !!D.map[k], f: () => (D.map[k] ^= 1) });
  if (p.menu === 'set') return row([mine('Synthetic\nTerrain', 'svt'), mine('Speed\nBugs', 'tags'), { l: 'PFD Mode', v: full ? 'Full' : 'Split', f: () => show(full ? p.last : 'off') }, { l: 'Window', v: full ? 'Closed' : { map: 'Map', check: 'Checklist', traffic: 'Traffic' }[p.win], dim: full, f: () => { if (!full) show(p.win === 'check' ? 'map' : 'check'); } }, { l: 'Timer', v: tm.on ? 'Stop' : tm.t ? 'Reset' : 'Start', f: () => { if (tm.on) tm.on = 0; else if (tm.t) tm.t = 0; else tm.on = 1; } }, null, back]);
  if (p.menu === 'map') return row([{ l: 'Map Layout', v: p.inset ? 'Inset' : 'Off', dim: !full, f: () => { if (full) p.inset ^= 1; } }, chart('Terrain', 'terrain'), chart('Airports', 'airports'), chart('Fixes', 'fixes'), null, null, back]);
  if (p.menu === 'sens') return row([...[1, 2].map((n) => ({ l: 'ADAHRS ' + n, on: sensor(S, D) === n, f: () => { if (powered(S, 'adahrs' + n)) p.sens = n; else note(S, `ADAHRS ${n} has no power.`); } })), null, null, null, null, back]);
  const less = { l: 'Map\nRange \u2212', f: () => rangeBy(D, -1) }, more = { l: 'Map\nRange +', f: () => rangeBy(D, 1) }, mset = { l: 'PFD Map\nSettings', f: go('map') }, set = { l: 'PFD\nSettings', f: go('set') }, sens = { l: 'Sensors', f: go('sens') };
  const tfc = { l: 'Traffic\nMap', on: full ? !!(p.inset && p.traffic) : p.win === 'traffic', f: () => { if (full) { if (p.inset && p.traffic) p.traffic = 0; else p.inset = p.traffic = 1; } else show(p.win === 'traffic' ? p.last : 'traffic'); } };
  const obs = { l: 'OBS', on: !!S.nav.obs, f: () => { S.nav.obs = S.nav.obs ? 0 : 1; note(S, S.nav.obs ? 'OBS on: the flight plan stops changing legs by itself.' : 'OBS off: legs change by themselves again.'); } }, nav = { l: 'Active NAV', v: 'GPS', f: () => note(S, 'GPS is the only navigation source in this airplane model.') };
  return row(full ? [less, more, mset, tfc, set, obs, nav, sens] : [tfc, set, obs, nav, mset]);
}
const sensor = (S, D) => { const p = D.pfd.sens, o = 3 - p; return powered(S, 'adahrs' + p) ? p : powered(S, 'adahrs' + o) ? o : 0; };
function keys(S, D, w) {
  B(0, 700, w, 50, '#000'); clip(0, 700, w, 50, () => SOFT(S, D).forEach((k, i) => {
    const x = i * 100 + 2, m = x + 48; if (x > w) return; R(x, 702, 96, 46, 5, fade(702, 748, '#43474c', '#17191c', '#050506'), '#666c73', 1.4); if (!k) return; const t = k.l.split('\n'), col = k.dim ? '#83898f' : K.txt, bar = k.on !== undefined, y = bar ? 720 : 725;
    if (k.v) t.push(k.v); t.forEach((s, j) => T(s, m, y + (j - (t.length - 1) / 2) * 16, wide(s, 14.5) > 88 ? 12.5 : 14.5, k.v && j === t.length - 1 && !k.dim ? K.cy : col, 'center')); if (bar) R(m - 16, 741, 32, 3.5, 1.5, k.on ? K.gn : '#7d838a');
  }));
}

/* ------------------------------------------------------------------ the whole picture */
export function drawPFD(ctx, S, D, t) {
  use(ctx, t); const [W, H] = SIZE.pfd, b = S.el.boot.pfd || 0; if (!S.el.up.pfd) return off(W, H); if (b < 1) return boot(W, H, b, 'Primary flight display'); B(0, 0, W, H, K.bg);
  if (S.bk) { eis(S, 0, 0, 262, H); flight(S, D, 264, W - 264, 262 + 466); return; }
  const full = D.pfd.win === 'off' && !S.al, w = full ? W : 728; flight(S, D, 0, w, full ? 612 : 337);
  if (!full) { const k = S.al ? 'map' : D.pfd.win, q = pane(730, S.al ? 0 : 0, 470, H, { map: 'Navigation Map', check: 'Checklist', traffic: 'Traffic Map' }[k], 0); ({ map: () => map(S, D, ...q, D.range), check: () => checklist(S, D, ...q), traffic: () => traffic(S, D, ...q) })[k](); }
  if (S.al) banner(S, 0, W, ...moves(S)); else keys(S, D, w);
}

export function flight(S, D, X, W, cx) {
  const A = S.ac, cy = 257, ppd = 13.5, src = sensor(S, D), ok = src > 0 && S.el.up.attitude, pitch = A.pitch / D2R, H = 656;
  clip(X, 0, W, 700, () => {
    if (S.al) c.translate(0, 30);
    if (ok) {
      c.save(); c.translate(cx, cy); c.rotate(-A.bank * D2R); c.translate(0, pitch * ppd); B(-1500, -2600, 3000, 2600, fade(-560, 0, '#0a2bb4', '#1f5fe0', '#8fc0f4')); B(-1500, 0, 3000, 2600, fade(0, 460, '#6f8c3c', '#41601f', '#23360f'));
      if (D.pfd.svt && S.el.up.gps) ridges(S, W, ppd); L(-1500, 0, 1500, 0, 'rgba(255,255,255,.9)', 2); if (D.pfd.svt && S.el.up.gps) pathway(S, ppd); c.restore();
      c.save(); c.beginPath(); c.rect(cx - 190, cy - 142, 380, 270); c.clip(); c.translate(cx, cy); c.rotate(-A.bank * D2R);
      for (let p = Math.ceil((pitch - 12) / 2.5) * 2.5; p <= pitch + 11; p += 2.5) { if (!p) continue; const y = (pitch - p) * ppd, w = p % 10 === 0 ? 46 : p % 5 === 0 ? 24 : 11; L(-w, y, w, y, 'rgba(0,0,0,.55)', 4.5); L(-w, y, w, y, '#fff', 2.2); if (p % 5 === 0) for (const s of [-1, 1]) T(String(Math.abs(p)), s * (w + 15), y + 1, 15, '#fff', 'center'); }
      c.restore();
    } else cross(cx - 180, 76, 360, 300, K.rd, 'ATTITUDE FAIL');
    if (!S.al) strip(S, D, X, W, H); if (ok) { roll(S, cx, cy); director(S, D, cx, cy, ppd); } speed(S, D, cx - 304, ok); altitude(S, cx + 226, ok); glide(S, cx + 209, cy);
    compass(S, cx, 538, 133, ok); angle(S, cx - 304, 446); beside(S, D, cx, X + W); if (!S.al) mode(S, X, W, cx); alerts(S, X + W - 226, 500, 222);
    if (ok && src !== D.pfd.sens) { R(cx - 78, 48, 156, 22, 3, 'rgba(0,0,0,.7)'); T('USING ADAHRS ' + src, cx, 60, 14, K.am, 'center'); }
    if (D.pfd.win === 'off' && D.pfd.inset && !S.bk && !S.al) { const q = [X + 14, 404, 236, 246]; if (D.pfd.traffic) traffic(S, D, ...q); else map(S, D, ...q, D.range, 1); R(...q, 0, null, '#aab0b6', 1.6); }
  });
}

/* ------------------------------------------------------------------ the view ahead */
const RINGS = [[24, 0.66], [15, 0.44], [9, 0.26], [5, 0.12], [2.4, 0]];
function ridges(S, W, ppd) {
  const A = S.ac, n = 34, half = W / 2 / ppd + 8, alt = A.z;
  for (const [d, haze] of RINGS) {
    const pts = []; let top = -1e9, sum = 0; for (let i = 0; i <= n; i++) { const az = lerp(-half, half, i / n), a = (A.hdg + az) * D2R, r = d * NM * (0.86 + 0.28 * (((i * 7) % 3) / 3)), h = terrain(A.x + Math.sin(a) * r, A.y + Math.cos(a) * r); top = Math.max(top, h); sum += h; pts.push([az * ppd, (-Math.atan2(h - alt - (r * r) / 1.7e7, r) / D2R) * ppd]); }
    let k = topo(sum / (n + 1) / FT + 500).map((v, i) => Math.round(lerp(v * 0.8, [150, 178, 206][i], haze))); if (!A.ground && d < 6 && !(S.nav.gpok && S.nav.leg >= 4)) { if (top > alt - 30) k = [190, 40, 24]; else if (top > alt - 300 && A.agl > 900) k = [196, 160, 28]; }
    let fill = `rgb(${k})`; if (d < 3) { const y = Math.min(...pts.map((p) => p[1])), g = topo((alt / FT - A.agl) + 200).map((v) => Math.round(v * 0.72)); fill = fade(y, y + 190, fill, `rgb(${g})`, `rgb(${g.map((v) => Math.round(v * 0.62))})`); }
    P([[-half * ppd, 1800], ...pts, [half * ppd, 1800]], fill, 'rgba(255,255,255,.14)', 1.4);
  }
  for (const a of AIRPORTS) {
    const dx = a.x - A.x, dy = a.y - A.y, d = Math.hypot(dx, dy); if (d > 14 * NM) continue; const s = Math.sin(a.hdg * D2R), k = Math.cos(a.hdg * D2R), w = Math.max(a.widM / 2, d * 0.0035), pt = (l, q) => { const x = dx + s * l + k * q, y = dy + k * l - s * q, r = Math.hypot(x, y); return [wrap180(Math.atan2(x, y) / D2R - A.hdg), -Math.atan2(a.elevM - A.z, r) / D2R, r]; }, q = [pt(-a.lenM / 2, -w), pt(-a.lenM / 2, w), pt(a.lenM / 2, w), pt(a.lenM / 2, -w)];
    if (q.some((p) => Math.abs(p[0]) > 62 || p[2] < 120)) continue; P(q.map((p) => [p[0] * ppd, p[1] * ppd]), '#3a3d3c', '#fff', 1.5); T(a.id, q[2][0] * ppd, Math.min(q[2][1], q[3][1]) * ppd - 16, 14, '#fff', 'center');
  }
}
/* Boxes in the sky along the flight plan. */
function pathway(S, ppd) {
  const A = S.ac, G = S.nav, to = G.to; if (A.ground || !to || G.along === undefined) return; const s = Math.sin(G.dtk * D2R), k = Math.cos(G.dtk * D2R), high = G.gpok && G.leg >= 4;
  for (const d of [2.9, 2.1, 1.35, 0.75]) {
    const rem = G.along - d; if (rem < 0) continue; const z = (high ? G.dest.apt.elev + 50 + (G.thr - d) * 318.5 : ['ALT', 'ALTS'].includes(S.ap.ver) ? S.ap.altSel : to.alt || S.ap.altSel) * FT, x0 = to.x - s * rem * NM - A.x, y0 = to.y - k * rem * NM - A.y;
    const q = [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([a, b]) => { const x = x0 + k * a * 118, y = y0 - s * a * 118, r = Math.hypot(x, y); return [wrap180(Math.atan2(x, y) / D2R - A.hdg) * ppd, (-Math.atan2(z + b * 34 - A.z, r) / D2R) * ppd]; }); if (q.some((p) => Math.abs(p[0]) > 420 || Math.abs(p[1]) > 420)) continue; P(q, null, `rgba(255,102,247,${0.9 - d * 0.16})`, 2);
  }
}
function roll(S, cx, cy) {
  const A = S.ac, r = 175; c.save(); c.translate(cx, cy); c.save(); c.rotate(-A.bank * D2R); arc(0, 0, r, -150, -30, '#fff', 2.4);
  for (const a of [10, 20, 30, 45, 60]) for (const s of [-1, 1]) { const q = (s * a - 90) * D2R, l = a === 30 || a === 60 ? 20 : 11; L(Math.cos(q) * r, Math.sin(q) * r, Math.cos(q) * (r + l), Math.sin(q) * (r + l), '#fff', 2.6); }
  if (S.esp.on && A.agl > 200) for (const s of [-1, 1]) for (const e of [-0.9, 0.9]) { const q = (s * (S.esp.act & 1 ? 30 : 45) + e - 90) * D2R; L(Math.cos(q) * (r + 2), Math.sin(q) * (r + 2), Math.cos(q) * (r + 17), Math.sin(q) * (r + 17), S.esp.act & 1 ? K.am : K.gn, 3); }
  P([[0, -r - 1], [-10, -r - 18], [10, -r - 18]], '#fff', '#000', 1); c.restore();
  P([[0, -r + 2], [-10, -r + 19], [10, -r + 19]], S.esp.act & 1 ? K.am : '#fff', '#000', 1); const s = clamp(A.slip * 3.2, -26, 26); P([[-11 + s, -r + 22], [11 + s, -r + 22], [13 + s, -r + 28], [-13 + s, -r + 28]], '#fff', '#000', 1); c.restore();
}
function director(S, D, cx, cy, ppd) {
  const A = S.ac, ap = S.ap;
  if (ap.fd) { c.save(); c.translate(cx, cy); c.rotate((ap.cmdB - A.bank) * D2R); const y = clamp((A.pitch / D2R - ap.cmdP) * ppd, -120, 120); for (const s of [-1, 1]) P([[s * 3, y + 2], [s * 124, y + 24], [s * 124, y + 34], [s * 104, y + 34]], K.mg, 'rgba(60,0,56,.8)', 1.4); c.restore(); }
  for (const s of [-1, 1]) { P([[cx + s * 2, cy + 3], [cx + s * 94, cy + 38], [cx + s * 66, cy + 38]], K.am, '#1a1600', 1.4); P([[cx + s * 2, cy + 3], [cx + s * 66, cy + 38], [cx + s * 58, cy + 38]], '#b89c12'); P([[cx + s * 152, cy - 3], [cx + s * 158, cy - 5], [cx + s * 190, cy - 5], [cx + s * 190, cy + 3], [cx + s * 158, cy + 3]], K.am, '#1a1600', 1.4); }
  if (D.pfd.svt && A.gs > 30 && !A.ground) { const x = clamp(wrap180(A.trk - A.hdg) * ppd, -130, 130), y = clamp(((A.pitch - A.gam) / D2R) * ppd, -120, 150), a = -A.bank * D2R, X = cx + x * Math.cos(a) - y * Math.sin(a), Y = cy + x * Math.sin(a) + y * Math.cos(a); for (const [k, w] of [['rgba(0,0,0,.6)', 5], [K.gn, 2.6]]) { O(X, Y, 8, null, k, w); L(X - 22, Y, X - 8, Y, k, w); L(X + 8, Y, X + 22, Y, k, w); L(X, Y - 8, X, Y - 16, k, w); } }
}

/* ------------------------------------------------------------------ tapes */
const BUGS = [[77, 'R'], [88, 'X'], [92, 'G'], [103, 'Y'], [140, 'O']];
function speed(S, D, x, ok) {
  const A = S.ac, w = 80, y0 = 98, h = 318, cy = 257, v = A.ias, k = 5.2, live = v >= 20; if (!ok) return cross(x, y0, w, h, K.rd, 'IAS FAIL');
  R(x, y0, w, h, [12, 0, 0, 12], K.veil); clip(x, y0, w + 40, h, () => {
    const Y = (s) => cy + (v - s) * k, bar = (a, b, col, q = 8, o = 0) => live && B(x + w - q - o, Y(b), q, (b - a) * k, col); bar(20, 64, K.X); bar(74, S.vno, K.G); bar(S.vno, S.vne, K.Y); bar(S.vne, 420, K.X); for (let s = 0; s < 30; s += 2) bar(S.vne + s * 2, S.vne + s * 2 + 2, '#fff'); bar(64, 110, '#fff', 4, 4);
    if (live) for (let s = Math.max(20, Math.ceil((v - 36) / 5) * 5); s < v + 36; s += 5) { const y = Y(s); if (s % 10 === 0) { L(x + w - 20, y, x + w - 9, y, '#fff', 2.2); T(String(s), x + w - 25, y + 1, 20, '#fff', 'right'); } else L(x + w - 15, y, x + w - 9, y, '#fff', 2); }
    if (D.pfd.tags && live) for (const [s, l] of BUGS) { const y = Y(s); if (Math.abs(y - cy) > 30) { P([[x + w + 1, y], [x + w + 8, y - 9], [x + w + 24, y - 9], [x + w + 24, y + 9], [x + w + 8, y + 9]], 'rgba(0,0,0,.75)'); T(l, x + w + 15, y + 1, 14, K.cy, 'center'); } }
    if (S.ap.ver === 'FLC') { const y = clamp(Y(S.ap.iasRef), y0 + 9, y0 + h - 9); P([[x + w + 8, y - 11], [x + w + 8, y + 11], [x + w, y + 11], [x + w, y + 6], [x + w - 6, y], [x + w, y - 6], [x + w, y - 11]], K.cy, '#000', 1); }
    const tr = clamp((S.accF || 0) * 6, -30, 30); if (Math.abs(tr) > 1.5 && live) B(x + w + 1, Math.min(cy, cy - tr * k), 4, Math.abs(tr) * k, K.mg);
    if (D.pfd.tags && !live) BUGS.forEach(([s, l], i) => { T(String(s), x + w - 32, 310 + (4 - i) * 20, 15, K.cy, 'right'); T(l, x + w - 22, 310 + (4 - i) * 20, 15, K.cy); });
  });
  const red = S.over || S.stallWarn, F = red ? '#c8140a' : '#000', d = v % 10, up = clamp(d - 9, 0, 1); P([[x - 4, cy - 19], [x + 36, cy - 19], [x + 36, cy - 31], [x + 58, cy - 31], [x + 58, cy - 8], [x + 68, cy], [x + 58, cy + 8], [x + 58, cy + 31], [x + 36, cy + 31], [x + 36, cy + 19], [x - 4, cy + 19]], F, '#fff', 1.6);
  if (!live) T('\u2013\u2013\u2013', x + 54, cy + 1, 24, K.txt, 'right'); else { clip(x - 2, cy - 18, 38, 36, () => reel(x + 36, cy + 1, Math.floor(v / 10) + up, 27, 36, (n) => (n > 0 ? String(n) : ''))); clip(x + 36, cy - 30, 21, 60, () => reel(x + 54, cy + 1, d, 27, 26, (n) => String(((n % 10) + 10) % 10))); }
  if (S.ap.ver === 'FLC') { R(x, y0 - 32, w, 29, 4, K.veil); N(String(S.ap.iasRef), 'KT', x + w - 8, y0 - 17, 19, K.cy, 'right'); }
}
function altitude(S, x, ok) {
  const A = S.ac, w = 94, y0 = 98, h = 295, cy = 257, a = A.ind, k = 0.53; if (!ok) return cross(x, y0, w, h, K.rd, 'ALT FAIL');
  R(x, y0, w, h, 0, K.veil); clip(x - 2, y0, w + 4, h, () => { const Y = (v) => cy + (a - v) * k; if (A.agl < 700) { const g = Y(a - A.agl); B(x, g, w, 500, '#6b4c22'); L(x, g, x + w, g, K.am, 2); } for (let v = Math.ceil((a - 330) / 20) * 20; v < a + 330; v += 20) { const y = Y(v); L(x, y, x + (v % 100 ? 8 : 15), y, '#fff', 2); if (v % 100 === 0) { const t = v < 0 ? '\u2212' + Math.abs(v / 100) : String(v / 100); T(t, x + 62, y + 1, 20, '#fff', 'right'); T('00', x + 63, y + 2, 15, '#fff'); } } const sy = clamp(Y(S.ap.altSel), y0 + 13, y0 + h - 13); P([[x, sy - 13], [x + 9, sy - 13], [x + 9, sy - 6], [x + 3, sy], [x + 9, sy + 6], [x + 9, sy + 13], [x, sy + 13]], K.cy, '#000', 1); });
  const v = Math.max(a, -900), q = ((v % 100) + 100) % 100, hu = Math.floor(v / 100), up = clamp((q - 80) / 20, 0, 1); P([[x + 4, cy], [x + 15, cy - 9], [x + 15, cy - 19], [x + 62, cy - 19], [x + 62, cy - 33], [x + w + 1, cy - 33], [x + w + 1, cy + 33], [x + 62, cy + 33], [x + 62, cy + 19], [x + 15, cy + 19], [x + 15, cy + 9]], '#000', '#fff', 1.6); clip(x + 14, cy - 18, 48, 36, () => reel(x + 61, cy + 1, hu + up, 27, 36, (n) => (n ? String(n) : ''))); clip(x + 62, cy - 32, 32, 64, () => reel(x + 64, cy + 1, q / 20, 21, 23, (n) => String((((n % 5) + 5) % 5) * 20).padStart(2, '0'), 'left'));
  const near = Math.abs(a - S.ap.altSel), blink = near < 1000 && near > 200 && !A.ground && Math.floor(now * 2) % 2; R(x, y0 - 31, w, 29, 4, '#07191e'); P([[x + 7, y0 - 25], [x + 14, y0 - 25], [x + 14, y0 - 20], [x + 9, y0 - 16.5], [x + 14, y0 - 13], [x + 14, y0 - 8], [x + 7, y0 - 8]], K.cy); if (!blink) { const s = S.ap.altSel, hh = Math.floor(s / 100); T(String(hh), x + 63, y0 - 16, 23, K.cy, 'right'); T(String(s % 100).padStart(2, '0'), x + 64, y0 - 14.5, 17, K.cy); }
  R(x, y0 + h, w, 44, 4, 'rgba(0,0,0,.86)'); T('FEET', x + w / 2, y0 + h + 13, 12, K.cy, 'center'); if (S.std) T('STD BARO', x + w / 2, y0 + h + 31, 16, K.cy, 'center'); else N(S.baro.toFixed(2), 'IN', x + w / 2, y0 + h + 31, 19, K.cy, 'center');
  const vx = x + w + 3, vy = (f) => cy - clamp(f, -2500, 2500) * 0.063; R(vx, y0 + 6, 50, 306, [0, 10, 10, 0], K.veil); for (const f of [500, 1000, 1500, 2000]) for (const s of [-1, 1]) { const y = vy(s * f); L(vx, y, vx + (f % 1000 ? 8 : 14), y, '#fff', 2); if (f % 1000 === 0) T(String(f / 1000), vx + 22, y + 1, 17, '#fff'); }
  if (S.ap.ver === 'VS') { const s = vy(S.ap.vsRef); P([[vx, s - 9], [vx + 8, s - 9], [vx + 8, s - 4], [vx + 3, s], [vx + 8, s + 4], [vx + 8, s + 9], [vx, s + 9]], K.cy, '#000', 1); } const y = vy(A.vs), lab = Math.abs(A.vs) > 90; P([[vx + 1, y], [vx + 13, y - 11], [vx + 58, y - 11], [vx + 58, y + 11], [vx + 13, y + 11]], '#000', '#fff', 1.4); if (lab) T((A.vs < 0 ? '\u2212' : '') + Math.round(Math.abs(A.vs) / 50) * 50, vx + 55, y + 1, 15, K.txt, 'right');
}
function glide(S, x, cy) {
  const G = S.nav; if (!G.gpok || G.leg < 4) return; R(x - 11, cy - 98, 22, 196, 0, K.veil); R(x - 11, cy - 119, 22, 21, 3, '#000'); T('G', x, cy - 107.5, 15, K.mg, 'center'); for (const i of [-2, -1, 1, 2]) O(x, cy + i * 39, 3.6, null, '#fff', 2); L(x - 10, cy, x + 10, cy, '#fff', 2); const y = cy + clamp(G.gpdev, -2.4, 2.4) * 39; P([[x, y - 11], [x + 9, y], [x, y + 11], [x - 9, y]], K.mg, '#000', 1);
}

/* ------------------------------------------------------------------ compass and what stands around it */
export const phase = (G) => (G.obs ? 'OBS' : G.direct ? 'ENR' : G.leg >= 4 ? 'LPV' : G.leg === 3 && G.dis < 30 ? 'TERM' : 'ENR');
function compass(S, x, y, r, ok) {
  const A = S.ac, G = S.nav, gps = S.el.up.gps; O(x, y, r + 5, 'rgba(6,8,18,.60)'); c.save(); c.translate(x, y); for (let a = 45; a < 360; a += 45) { const q = (a - 90) * D2R; L(Math.cos(q) * (r + 7), Math.sin(q) * (r + 7), Math.cos(q) * (r + 18), Math.sin(q) * (r + 18), '#fff', 2); }
  c.save(); c.rotate(-A.hdg * D2R); for (let a = 0; a < 360; a += 5) { c.save(); c.rotate(a * D2R); L(0, -r, 0, -r + (a % 10 ? 8 : 15), '#fff', a % 10 ? 1.8 : 2.4); if (a % 30 === 0) T({ 0: 'N', 90: 'E', 180: 'S', 270: 'W' }[a] || String(a / 10), 0, -r + 29, a % 90 ? 17 : 21, '#fff', 'center'); c.restore(); }
  c.save(); c.rotate(S.ap.hdgSel * D2R); P([[-14, -r - 2], [-6, -r - 2], [0, -r + 7], [6, -r - 2], [14, -r - 2], [14, -r + 11], [-14, -r + 11]], K.cy, '#000', 1); c.restore();
  if (gps) { c.save(); c.rotate(A.trk * D2R); P([[0, -r - 2], [6, -r + 7], [0, -r + 16], [-6, -r + 7]], null, K.mg, 2.2); c.restore(); c.save(); c.rotate(G.dtk * D2R); P([[0, -r + 17], [-9, -r + 38], [9, -r + 38]], K.mg); L(0, -r + 34, 0, -78, K.mg, 5); L(0, 78, 0, r - 16, K.mg, 5); for (const i of [-2, -1, 1, 2]) O(i * 29, 0, 4, null, '#fff', 1.8); P([[0, -62], [-9, -46], [9, -46]], K.mg); const d = clamp((-G.xtk / (G.full || 2)) * 58, -68, 58 + 10); L(d, -73, d, 73, K.mg, 5); c.restore(); }
  c.restore(); O(0, 0, 77, null, '#fff', 2); if (gps) { T('GPS', -38, -30, 15, K.mg, 'center'); T(phase(G), 38, -30, 15, K.mg, 'center'); if (Math.abs(G.xtk) >= (G.full || 2)) N(Math.abs(G.xtk).toFixed(1), 'NM', 0, 42, 15, K.mg, 'center'); }
  P([[0, -13], [3.5, -4], [19, 3], [19, 7], [3.5, 5], [2.5, 13], [8, 17], [8, 20], [-8, 20], [-8, 17], [-2.5, 13], [-3.5, 5], [-19, 7], [-19, 3], [-3.5, -4]], '#fff', '#000', 1); c.restore();
  if (!ok) cross(x - 60, y - 30, 120, 60, K.rd, 'HDG'); P([[x, y - r + 3], [x - 8, y - r - 11], [x + 8, y - r - 11]], '#fff', '#000', 1); R(x - 37, y - r - 44, 74, 34, 3, '#000', '#fff', 1.6); T(p3(A.hdg) + '\u00b0', x + 2, y - r - 26, 25, K.txt, 'center');
}
function angle(S, x, y) { // angle of attack: 1.0 is the stall
  const A = S.ac, v = clamp((0.21 + 5 * A.alpha + S.flapPos * 0.0042) / (1.345 + S.flapPos * 0.0045), 0, 1.1), live = !A.ground || A.ias > 40, m = [x + 42, y + 37], r = 30, a = (q) => 90 - q * 180; R(x, y, 82, 74, 5, K.veil); arc(...m, r, -90, -72, K.X, 6); arc(...m, r, -72, -54, K.Y, 6); arc(...m, r, -54, 90, '#fff', 3); for (const q of [0.2, 0.4, 0.6, 0.8]) { const z = a(q) * D2R; L(m[0] + Math.cos(z) * (r - 5), m[1] + Math.sin(z) * (r - 5), m[0] + Math.cos(z) * r, m[1] + Math.sin(z) * r, '#fff', 2); }
  T('AOA', x + 5, y + 27, 14, K.txt); T(live ? v.toFixed(2).replace(/^0/, '') : '\u2013\u2013', x + 5, y + 45, 16, live && v > 0.87 ? K.am : K.txt); if (live) { const z = a(Math.min(v, 1.04)) * D2R; P([[m[0] + Math.cos(z) * (r - 2), m[1] + Math.sin(z) * (r - 2)], [m[0] + Math.cos(z + 0.42) * (r - 15), m[1] + Math.sin(z + 0.42) * (r - 15)], [m[0] + Math.cos(z - 0.42) * (r - 15), m[1] + Math.sin(z - 0.42) * (r - 15)]], '#fff', '#000', 1); }
}
function beside(S, D, cx, right) {
  const A = S.ac, G = S.nav, gps = S.el.up.gps; let x = cx - 172; R(x, 394, 88, 26, 4, K.veil); T('HDG', x + 6, 407.5, 13, K.txt); T(p3(S.ap.hdgSel) + '\u00b0', x + 84, 407.5, 17, K.cy, 'right');
  x = cx - 214; const fly = !A.ground && gps; R(x, 425, 84, 43, 4, K.veil); if (fly) { c.save(); c.translate(x + 18, 446); c.rotate(wrap360(S.wind.dir + 180 - A.hdg) * D2R); L(0, 13, 0, -6, '#fff', 3.2); P([[0, -14], [6, -3], [-6, -3]], '#fff'); c.restore(); T(p3(S.wind.dir) + '\u00b0', x + 36, 437, 15); N(String(S.wind.kt), 'KT', x + 36, 456, 15); } else { T('No wind', x + 42, 437, 14, K.txt, 'center'); T('data', x + 42, 455, 14, K.txt, 'center'); }
  if (G.leg >= 3 && !G.direct) { const m = G.dest.apt.elev + 250, low = !A.ground && A.ind < m; R(cx + 116, 416, 105, 26, 4, K.veil); T('MIN', cx + 123, 429, 13, K.dim); N(f0(m), 'FT', cx + 217, 429, 14, low ? K.am : K.cy, 'right'); }
  x = right - 226; if (!gps) { R(x, 445, 222, 50, 4, K.veil); T('No GPS position', x + 111, 470, 17, K.am, 'center'); return; } R(x, 445, 222, 50, 4, K.veil); const from = G.direct ? '' : G.plan[G.leg - 1]?.id, a = from || '', b = G.to?.id || '', z = wide(a, 15), q = wide(b, 15), s = x + 111 - (z + q + 34) / 2; T(a, s, 459, 15, K.mg); L(s + z + 7, 459, s + z + 22, 459, K.mg, 2.4); P([[s + z + 28, 459], [s + z + 20, 454.5], [s + z + 20, 463.5]], K.mg); T(b, s + z + 34, 459, 15, K.mg); T('DIS', x + 14, 482, 13, K.dim); N(G.dis.toFixed(1), 'NM', x + 44, 481, 16, K.mg); T('ETE', x + 122, 482, 13, K.dim); T(G.ete ? hms(G.ete) : '\u2013\u2013:\u2013\u2013', x + 154, 481, 16, K.mg);
}
export function alerts(S, x, y, w) { S.cas.slice(0, 5).forEach(([m, l], i) => { const Y = y + i * 30, hot = l === 'w' && Math.floor(now * 2) % 2; R(x, Y, w, 27, 3, l === 'w' ? (hot ? K.rd : '#000') : 'rgba(0,0,0,.72)', l === 'w' ? K.rd : null, 1.4); T(m, x + 9, Y + 14.5, wide(m, 16) > w - 14 ? 13.5 : 16, l === 'w' ? (hot ? '#fff' : K.rd) : l === 'c' ? K.am : K.txt); }); if (S.cas.length > 5) T(`${S.cas.length - 5} more`, x + w - 6, y + 134, 13, K.txt, 'right'); }

/* ------------------------------------------------------------------ top and bottom rows */
const LAT = { ROL: 'ROL', HDG: 'HDG', GPS: 'GPS', LVL: 'LVL' }, VER = { PIT: 'PIT', ALT: 'ALT', VS: 'VS', FLC: 'FLC', ALTS: 'ALTS', VNV: 'VPTH', GP: 'GP', LVL: 'LVL', TO: 'TO', GA: 'GA', AL: 'VS' };
export const station = (f) => { for (const a of AIRPORTS) { if (Math.abs(a.com - f) < 0.004) return `${a.name} ${a.len > 8000 ? 'Tower' : 'Traffic'}`; if (Math.abs(a.atis - f) < 0.004) return a.name + ' Weather'; } return Math.abs(f - 121.5) < 0.004 ? 'Emergency' : 'No station here'; };
function mode(S, X, W, cx) {
  const ap = S.ap, up = S.el.up.engine, x = cx - 160, w = 322, veil = 'rgba(48,53,61,.88)'; R(X, 0, 60, 50, [0, 0, 6, 0], veil); N(up ? String(Math.round(S.eng.pct)) : '\u2013\u2013', '%', X + 30, 17, 22, up ? K.txt : K.am, 'center'); T('Power', X + 30, 38, 14, K.txt, 'center', 0);
  R(x, 0, w, 44, [0, 0, 6, 6], veil); L(x + 96, 5, x + 96, 39, '#8b9198', 1.4); L(x + 152, 5, x + 152, 39, '#8b9198', 1.4);
  if (ap.fd || ap.on || ap.disc) { T(LAT[ap.lat] || '', x + 90, 15, 21, K.gn, 'right'); if (ap.latArm) T(LAT[ap.latArm], x + 90, 34, 14, K.txt, 'right'); if (ap.disc) { if (Math.floor(now * 3) % 2) { R(x + 104, 5, 40, 34, 3, K.rd); T('AP', x + 124, 23, 21, '#fff', 'center'); } } else { T(ap.on ? 'AP' : 'FD', x + 124, 15, 21, K.gn, 'center'); if (ap.yd) T('YD', x + 124, 34, 14, K.gn, 'center'); }
    const v = VER[ap.ver] || '', ref = { ALT: [f0(ap.altRef), 'FT'], VS: [(ap.vsRef > 0 ? '+' : '') + ap.vsRef, 'FPM'], FLC: [String(ap.iasRef), 'KT'], PIT: [ap.pitRef.toFixed(1) + '\u00b0', ''], ALTS: [f0(ap.altSel), 'FT'] }[ap.ver]; T(v, x + 162, 15, 21, K.gn); if (ref) N(ref[0], ref[1], x + w - 10, 15, 18, K.gn, 'right'); if (ap.verArm) T(VER[ap.verArm], x + 162, 34, 14, K.txt); }
  const f = S.com.act1, q = X + W - 158; R(q, 0, 158, 62, [0, 0, 0, 6], veil); T('COM1', q + 8, 14, 13, K.txt); T(powered(S, 'com1') ? f.toFixed(3) : 'no power', q + 150, 14, 17, powered(S, 'com1') ? K.gn : K.am, 'right'); const n = station(f); T(n, q + 150, 34, wide(n, 13.5, 0) > 142 ? 12 : 13.5, K.txt, 'right', 0); if (S.btn.ptt) { R(q + 8, 43, 26, 16, 3, K.gn); T('TX', q + 21, 51.5, 12, '#000', 'center'); } T(CALL, q + 150, 52, 13.5, K.txt, 'right');
}
function strip(S, D, X, W, y) {
  const A = S.ac, g = S.el.up.gps, t = D.timer, r = X + W; B(X, y, W, 44, 'rgba(0,0,0,.80)'); const cell = (l, v, u, x, z, row, col) => { T(l, x, y + 12 + row * 21, 13, K.dim, 'left', 0); N(v, u, z, y + 12 + row * 21, 16, col || K.txt, 'right'); };
  cell('OAT', String(Math.round(A.oat)), '\u00b0C', X + 12, X + 88, 0); cell('OAT', String(Math.round(A.oat * 1.8 + 32)), '\u00b0F', X + 12, X + 88, 1); cell('TAS', S.el.up.attitude ? String(Math.round(A.tas)) : '\u2013', 'KT', X + 104, X + 186, 0); cell('GS', g ? String(Math.round(A.gs)) : '\u2013', 'KT', X + 104, X + 186, 1);
  cell('GAGL', g ? f0(A.agl < 200 ? Math.round(A.agl / 5) * 5 : Math.round(A.agl / 10) * 10) : '\u2013', 'FT', r - 246, r - 128, 0, K.mg); if (t.on || t.t) cell('TMR', hms(t.t), '', r - 246, r - 128, 1); cell('FLT', hms(S.timer), '', r - 112, r - 8, 0); cell('UTC', clock(S.t), '', r - 112, r - 8, 1);
}

/* ------------------------------------------------------------------ emergency autoland: plain words for a passenger */
export function moves(S) { const G = S.nav, A = S.ac, t = wrap180(G.dtk - A.trk), vs = A.vs; return [Math.abs(t) > 8 && !A.ground ? [`Turning ${t < 0 ? 'left' : 'right'}`, `to ${p3(G.dtk)}\u00b0`] : A.ground ? ['On the', 'ground'] : ['Flying', 'straight'], A.ground ? ['Speed', `${Math.round(A.gs)} knots`] : vs < -250 ? ['Descending', `through ${f0(Math.round(A.ind / 100) * 100)} ft`] : vs > 250 ? ['Climbing', `through ${f0(Math.round(A.ind / 100) * 100)} ft`] : ['Level at', `${f0(Math.round(A.ind / 100) * 100)} ft`]]; }
export function banner(S, X, W, a, b) {
  const q = S.al, m = X + W / 2, H = SIZE.pfd[1], pre = q.stage === 0, eta = Math.max(1, Math.round(q.eta || 0)); B(X, 0, W, 62, '#e3e0d4'); [[a, X + 18, 'left'], [b, X + W - 18, 'right']].forEach(([l, x, al]) => { T(l[0], x, 20, 18, '#16181a', al); T(l[1], x, 43, 18, '#16181a', al); });
  P([[m - 232, 8], [m + 232, 8], [m + 216, 50], [m - 216, 50]], '#0b0c0d', '#fff', 1.6); T(pre ? `AUTOLAND STARTS IN ${Math.max(0, Math.ceil(10 - q.t))} SECONDS` : 'EMERGENCY AUTOLAND ACTIVE', m, 30, 22, K.am, 'center'); const s = pre ? 'Red button on the side yoke cancels' : q.stage >= 6 ? 'You can get out now' : q.stage >= 4 ? 'On the runway, braking' : `Landing in ${eta} minute${eta > 1 ? 's' : ''}`; P([[m - 190, 50], [m + 190, 50], [m + 174, 82], [m - 174, 82]], '#0b0c0d', '#fff', 1.6); T(s, m, 67, 18, '#fff', 'center');
  B(X, H - 50, W, 50, '#e3e0d4'); R(X + 12, H - 43, W - 24, 36, 14, '#0b0c0d'); T(q.say || '', m, H - 24, 18, '#fff', 'center');
}
