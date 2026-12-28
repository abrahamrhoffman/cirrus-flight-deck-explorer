/* Ties it together: starts the page, runs the airplane, draws the displays, and handles hands, cards and sheets. */
import { Box3, Quaternion, Euler, Raycaster, Vector2, Vector3 } from 'three';
import * as F from './sim.js';
import { SIZE, SOFT, drawGTC, drawMFD, drawPFD, newDisplays } from './avionics.js';
import { CONTROLS, SEATS, ZONES } from './cockpit.js';
import { GUIDES, guide } from './procedures.js';
import { assist, makeU } from './assist.js';
import { gunzip } from './model.js';
import { ACCENTS, CABINS, LEATHERS, Stage } from './stage.js';
import { View } from './view.js';
import { Sound } from './sound.js';
import { clamp, lerp } from './world-data.js';

/* Side rail layout: desktops, and phones held sideways. */
const rail = () => innerWidth >= 860 || (innerWidth > innerHeight && innerHeight < 560), roomy = () => innerWidth >= 1000;
const $ = (s, r = document) => r.querySelector(s), touch = matchMedia('(pointer: coarse)').matches, calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
function h(tag, props, ...kids) { const e = document.createElement(tag); for (const [k, v] of Object.entries(props || {})) if (v === undefined || v === false) continue; else if (k.startsWith('on')) e.addEventListener(k.slice(2), v); else if (k === 'html') e.innerHTML = v; else e.setAttribute(k, v === true ? '' : v); e.append(...kids.flat().filter((k) => k !== null && k !== undefined && k !== false)); return e; }
const bytes = (ids) => { const t = ids.map((i) => document.getElementById(i).textContent), n = t.reduce((a, s) => a + s.length, 0), out = new Uint8Array(Math.floor(n * 0.75)); let p = 0; for (const s of t) { const b = atob(s); for (let i = 0; i < b.length; i++) out[p++] = b.charCodeAt(i); } return out.subarray(0, p); };

/* ------------------------------------------------------------------ the airplane */
const S = F.create(), D = newDisplays(), U = makeU(S, D), sound = new Sound();
D.vent = { l: [0, 0], r: [0, 0], rl: [0, 0], rr: [0, 0] };
U.soft = (i) => { if (S.el.boot.pfd >= 1) SOFT(S, D)[i]?.f?.(); }; U.softName = (i) => { const k = SOFT(S, D)[i]; return k ? k.l.replace('\n', ' ') + (k.v ? ': ' + k.v : k.on === undefined ? '' : k.on ? ': on' : ': off') : ''; };

let stage, view, scr = {}, parts = {}, sel = null, G = null, mode = 'day', padOn = false, ready = false, hold = null; const keys = new Set();

/* The checklist on the displays follows the phase of flight. */
const LIST = { cold: 'power', ramp: 'runup', runway: 'takeoff', cruise: 'lean', final: 'land' };
function startAt(k) { F.preset(S, k); D.ck.list = GUIDES.findIndex((g) => g.key === LIST[k]); D.ck.i = 0; D.pfd.menu = ''; }

/* ------------------------------------------------------------------ parts that move */
const _q = new Quaternion(), _e = new Euler(), _v = new Vector3();
function bindParts() {
  for (const [id, c] of Object.entries(CONTROLS)) { const o = stage.nodes[id]; if (!o) { console.warn('missing part', id); continue; } const b = new Box3(), inv = o.matrixWorld.clone().invert(), t = new Box3(); o.traverse((m) => { if (m.isMesh && m.userData.mat !== 'legend' && (m === o || owner(m) === id)) { t.copy(m.geometry.boundingBox).applyMatrix4(m.matrixWorld.clone().premultiply(inv)); b.union(t); } }); const s = b.getSize(new Vector3()); parts[id] = { id, c, o, now: [0, 0, 0, 0, 0, 0], box: b, mid: b.getCenter(new Vector3()), size: Math.min(s.x, s.y), r: Math.max(s.x, s.y) }; }
}
function owner(o) { for (; o; o = o.parent) if (CONTROLS[o.name]) return o.name; return null; }
function setPose(o, p) { const H = o.userData.home; _e.set(p[0], p[1], p[2], 'XYZ'); o.quaternion.copy(H.q).multiply(_q.setFromEuler(_e)); o.position.set(p[3], p[4], p[5]).applyQuaternion(H.q).add(H.p); }
function movePart(P, want, k) { let d = 0; const n = P.now; for (let i = 0; i < 6; i++) { const e = (want[i] || 0) - n[i]; if (Math.abs(e) > 1e-5) { n[i] += e * k; d = 1; } } if (d) setPose(P.o, n); return d; }
const ex = {};
function moveParts(dt) {
  const k = calm ? 1 : 1 - Math.exp(-dt * 20), slow = calm ? 1 : 1 - Math.exp(-dt * 5);
  for (const P of Object.values(parts)) { const c = P.c; let w; if (c.pose) w = c.pose(S, D); else if (c.kind === 'push') w = [0, 0, 0, 0, 0, S.held === P.id || c.lit?.(S) ? -0.0014 : 0]; else if (c.kind === 'stick') { const on = S.ap.on && !S.ac.ground, r = on ? clamp(S.apRoll || 0, -0.6, 0.6) : S.stick.r, p = on ? 0 : S.stick.p; w = [0, 0, -r * 0.42, 0, 0, p * 0.032]; } else if (c.kind === 'vent') { const a = D.vent[P.id.slice(3)]; w = [a[1], a[0], S.kn[c.k] ? 0 : 0.7]; } else continue; if (movePart(P, w, c.slow ? slow : k) && c.slow) stage.dirty = true; }
  const N = stage.nodes, set = (id, p) => { const P = (ex[id] ||= { o: N[id], now: [0, 0, 0, 0, 0, 0] }); if (P.o) movePart(P, p, 1); }, f = S.flapPos / 100, a = (S.ap.on ? S.apRoll || 0 : S.stick.r) * 0.3;
  set('ex_flap_l', [f * 0.62, 0, 0, 0, -f * 0.09, -f * 0.03]); set('ex_flap_r', [f * 0.62, 0, 0, 0, -f * 0.09, -f * 0.03]); set('ex_ail_l', [a]); set('ex_ail_r', [-a]);
  const air = F.powered(S, 'ecs'), led = (id, on, z = 0) => set('led_' + id, [0, 0, 0, 0, 0, on && air ? z : -0.0050]); for (let i = 1; i < 5; i++) led('vent_' + i, S.kn.vent === i); led('recirc', S.kn.recirc, -0.0016); led('ac', S.kn.ac, -0.0016);
  S.propA = ((S.propA || 0) + S.eng.rpm * 0.10472 * dt) % 6.2832; const fast = clamp((S.eng.rpm - 260) / 500, 0, 1), P = N.ex_prop; if (P) { P.visible = fast < 1; if (P.visible) { setPose(P, [0, 0, S.propA, 0, 0, 0]); } } const du = stage.disc.material.uniforms; du.uA.value = fast; du.uS.value = S.propA * 0.07; du.uC.value.setScalar({ day: 0.9, dusk: 0.42, night: 0.05 }[mode]);
}

/* ------------------------------------------------------------------ displays */
const DRAW = { pfd: (c, t) => drawPFD(c, S, D, t), mfd: (c, t) => drawMFD(c, S, D, t), gtc1: (c, t) => drawGTC(c, S, D, 1, t, U), gtc2: (c, t) => drawGTC(c, S, D, 2, t, U) }, RATE = { pfd: 1 / 24, mfd: 1 / 10, gtc1: 1 / 5, gtc2: 1 / 5 };
function makeScreens() { for (const k in DRAW) { const c = h('canvas'), [w, hh] = SIZE[k.startsWith('gtc') ? 'gtc' : k]; c.width = w; c.height = hh; scr[k] = { x: c.getContext('2d', { alpha: false }), s: stage.screen(k, c), due: 0 }; } }
function drawScreens(t, all) { // the most overdue one or two, more often when you can see them
  const list = Object.entries(scr).map(([k, s]) => { const o = s.s.mesh; o.getWorldPosition(_v).project(stage.cam); const seen = _v.z < 1 && Math.abs(_v.x) < 1.5 && Math.abs(_v.y) < 1.5; return [k, s, (t - s.due) / (RATE[k] * (seen ? 1 : 12))]; }).sort((a, b) => b[2] - a[2]); let n = 0;
  for (const [k, s, late] of list) if (all || s.now || (late > 1 && n < 1)) { DRAW[k](s.x, t); s.s.t.needsUpdate = true; s.due = t; s.now = 0; n++; }
}
const redraw = () => { for (const k in scr) scr[k].now = 1; };

/* ------------------------------------------------------------------ working a control */
const click = () => sound.click();
function act(id, v, dv) { const c = CONTROLS[id]; c.set(S, v, D, dv); redraw(); }
function step(id, n, fast) { const c = CONTROLS[id], s = (fast && c.big) || c.step || 1; if (c.kind === 'choice') { const i = c.opts.findIndex((o) => o[0] === c.get(S, D)), j = clamp(i + n, 0, c.opts.length - 1); if (j !== i) { act(id, c.opts[j][0]); click(); } return; } if (c.kind === 'toggle') { act(id, n > 0 ? 1 : 0); click(); return; } let v = c.get(S, D) + n * s; if (c.wrap) v = ((v % c.wrap) + c.wrap) % c.wrap; if (c.min !== undefined) v = clamp(v, c.min, c.max); act(id, v, Math.sign(n)); for (let i = 1; i < Math.abs(n) && c.spin; i++) act(id, v, Math.sign(n)); if (/^kn_gtc(\d)_(outer|inner)/.test(id)) { const m = RegExp.$1 + (RegExp.$2 === 'outer'); D['turn' + m] = (D['turn' + m] || 0) + n; } sound.tick(); }
function tap(id, hit) {
  const c = CONTROLS[id], P = parts[id]; let l = null; if (hit) l = P.o.worldToLocal(hit.point.clone());
  if (c.kind === 'toggle') { act(id, c.get(S, D) ? 0 : 1); click(); }
  else if (c.kind === 'choice') { if (id === 'sw_pump' && l) { const w = l.y > 0.004 ? 1 : l.y < -0.004 ? -1 : 0; act(id, S.sw.pump === w ? 0 : w); click(); } else if (id === 'sw_cabin' && l) { act(id, l.x > 0.0045 ? 1 : l.x < -0.0045 ? -1 : 0); click(); } else { const i = c.opts.findIndex((o) => o[0] === c.get(S, D)); act(id, c.opts[(i + 1) % c.opts.length][0]); click(); } }
  else if (c.kind === 'dial') { if (c.push && !c.lever) { c.push[1](S, U); redraw(); click(); } else if (l) step(id, l.x >= P.mid.x ? 1 : -1); }
  else if (c.kind === 'hat') { S.hat = l && l.y < 0 ? 1 : -1; step(id, l && l.y < 0 ? -1 : 1); } else if (c.kind === 'vent') { S.kn[c.k] ^= 1; click(); }
}
/* Press-and-hold parts. */
function down(id, l) {
  const c = CONTROLS[id]; S.held = id; hold = { id, t: 0, long: c.long || 0 }; if (c.why?.(S)) F.note(S, c.why(S)); if (c.hold) c.hold(S, 1); if (c.kind === 'pedal') { const brake = l ? l.y > parts[id].mid.y + 0.012 : false; pedal(c, brake, 1); hold.brake = brake; } if (c.kind === 'push' && !c.long) { c.press?.(S, U); click(); } redraw();
}
function up() { if (!hold) return; const c = CONTROLS[hold.id]; if (c.hold) c.hold(S, 0); if (c.kind === 'pedal') pedal(c, hold.brake, 0); hold = null; ring.style.setProperty('--p', 0); setTimeout(() => { if (!hold) S.held = null; }, 130); }
function pedal(c, brake, on) { if (brake) S.brake[c.side < 0 ? 'L' : 'R'] = on ? 0.8 : 0; else S.rud = on ? c.side * 0.7 : 0; }
function tickHold(dt) { if (!hold) return; hold.t += dt; if (hold.long && !hold.done) { ring.style.setProperty('--p', clamp(hold.t / hold.long, 0, 1)); if (hold.t >= hold.long) { hold.done = 1; CONTROLS[hold.id].press?.(S, U); click(); redraw(); } } }

/* ------------------------------------------------------------------ finding what is under the finger */
const ray = new Raycaster(), ndc = new Vector2(); let solids = [], live = [];
function bindPicking() { stage.model.root.traverse((o) => { if (!o.isMesh) return; const w = owner(o); if (w) { o.userData.own = w; live.push(o); } else if (/^st_(shell|walls|doors|hood|dash|panel|display|switch|touch|afcs|under|console|breakers|armrest|seats|belts|spine|strap|visor)/.test(o.name) && !/glass|smoke|legend/.test(o.userData.mat)) solids.push(o); }); }
const px = (P) => { P.o.getWorldPosition(_v); if (P.c.wide) return (P.r * view.H) / (2 * Math.tan((view.fov * Math.PI) / 360) * Math.max(_v.distanceTo(stage.cam.position), 0.05)); const d = _v.distanceTo(stage.cam.position); return (P.size * view.H) / (2 * Math.tan((view.fov * Math.PI) / 360) * Math.max(d, 0.05)); };
function screenOf(P) { _v.copy(P.mid).applyMatrix4(P.o.matrixWorld).project(stage.cam); return { x: (_v.x * 0.5 + 0.5) * view.W, y: (-_v.y * 0.5 + 0.5) * view.H, front: _v.z < 1 }; }
const blocked = (dist) => { ray.far = dist - 0.012; const b = ray.intersectObjects(solids, false); ray.far = Infinity; blocked.by = b[0]; return b.length > 0; };
function pick(x, y, slack = 0) {
  ndc.set((x / view.W) * 2 - 1, -(y / view.H) * 2 + 1); ray.setFromCamera(ndc, stage.cam); const hits = ray.intersectObjects(live, false); for (const q of hits) { if (blocked(q.distance)) break; const id = q.object.userData.own; if (id === 'hd_caps' && !S.caps.cover) continue; return { id, hit: q }; }
  if (!slack) return null; let best = null; for (const P of Object.values(parts)) { if (P.c.kind === 'screen' || (P.id === 'hd_caps' && !S.caps.cover)) continue; const s = screenOf(P); if (!s.front) continue; const d = Math.hypot(s.x - x, s.y - y); if (d < slack && (!best || d < best.d)) best = { id: P.id, d, P }; }
  if (!best) return null; best.P.o.localToWorld(_v.copy(best.P.mid)); const dist = _v.distanceTo(stage.cam.position); ray.set(stage.cam.position, _v.clone().sub(stage.cam.position).normalize()); return blocked(dist) ? null : { id: best.id, hit: null };
}
function touchScreen(id, uv) {
  const k = id.slice(7), g = k.startsWith('gtc'), [w, hh] = SIZE[g ? 'gtc' : k], x = uv.x * w, y = uv.y * hh; if (k === 'pfd' && y > hh - 52 && !S.bk && !S.al && x < (D.pfd.win === 'off' ? w : 728) && px(parts[id]) > 230) { U.soft(clamp(Math.floor(x / 100), 0, 11)); click(); redraw(); return true; }
  if (g) { const H = D.hits[k]; for (let i = H.length - 1; i >= 0; i--) { const [a, b, c, d, f] = H[i]; if (x >= a && x <= a + c && y >= b && y <= b + d) { f(); click(); redraw(); return true; } } } return false;
}

/* ------------------------------------------------------------------ pointer input */
const P = new Map(); let grab = null, moved = 0, pinch = 0, t0 = 0, hoverAt = 0;
function bindPointer(cv) {
  cv.addEventListener('contextmenu', (e) => e.preventDefault());
  cv.addEventListener('pointerdown', (e) => {
    sound.wake(); cv.setPointerCapture(e.pointerId); P.set(e.pointerId, { x: e.clientX, y: e.clientY }); if (P.size === 2) { const [a, b] = [...P.values()]; pinch = Math.hypot(a.x - b.x, a.y - b.y); letGo(); moved = 99; return; } if (P.size > 2) return; moved = 0; t0 = performance.now(); closeSheet(); tip.hidden = true; const q = pick(e.clientX, e.clientY, touch ? 20 : 0); grab = null; if (!q) return; const p = parts[q.id], c = p.c, size = px(p), big = size >= (e.pointerType === 'mouse' ? 7 : 21) && !(c.kind === 'screen' && size < 95);
    grab = { ...q, big, x: e.clientX, y: e.clientY, acc: 0, start: c.get?.(S, D) }; if (big && (c.kind === 'push' || c.kind === 'pedal')) { down(q.id, q.hit && p.o.worldToLocal(q.hit.point.clone())); select(q.id); }
  });
  cv.addEventListener('pointermove', (e) => {
    const o = P.get(e.pointerId); if (!o) { if (e.pointerType === 'mouse') hover(e); return; } const dx = e.clientX - o.x, dy = e.clientY - o.y; o.x = e.clientX; o.y = e.clientY; if (P.size === 2) { const [a, b] = [...P.values()], d = Math.hypot(a.x - b.x, a.y - b.y); if (pinch > 0 && d > 0) view.zoom(pinch / d); pinch = d; return; } moved += Math.abs(dx) + Math.abs(dy);
    if (grab?.big && drag(grab, dx, dy, e)) return; if (grab && moved < 7) return; if (hold) return; if (grab && !grab.used) grab = null; view.look(dx, dy);
  });
  const end = (e) => { if (!P.delete(e.pointerId)) return; if (P.size) return; const quick = moved < 9 && performance.now() - t0 < 700, g = grab; letGo(); if (e.type === 'pointerup' && quick) tapAt(e, g); };
  cv.addEventListener('pointerup', end); cv.addEventListener('pointercancel', end);
  cv.addEventListener('wheel', (e) => { e.preventDefault(); const q = pick(e.clientX, e.clientY), c = q && parts[q.id].c, n = -Math.sign(e.deltaY); if (c && (c.kind === 'dial' || c.kind === 'choice' || c.kind === 'hat') && px(parts[q.id]) > 7) { if (!wheel.id || wheel.id !== q.id) select(q.id); wheel.id = q.id; wheel.d += e.deltaY; if (Math.abs(wheel.d) > 28 || Math.abs(e.deltaY) >= 50) { wheel.d = 0; step(q.id, n, e.shiftKey); } } else view.zoom(Math.exp(clamp(e.deltaY, -120, 120) * 0.0012)); }, { passive: false }); cv.addEventListener('pointerleave', () => { tip.hidden = true; });
}
const wheel = { d: 0, id: null };
function letGo() { up(); if (grab?.kind === 'stick') { S.stick.p = S.stick.r = 0; } grab = null; }
function drag(g, dx, dy, e) {
  const c = parts[g.id].c, fly = c.kind === 'stick'; if (!['dial', 'choice', 'stick', 'vent', 'hat'].includes(c.kind) && !(c.kind === 'toggle' && g.id === 'x')) return c.kind === 'push' || c.kind === 'pedal'; if (moved < 6) return true; g.used = 1; if (sel !== g.id) select(g.id);
  if (fly) { g.kind = 'stick'; if (S.ap.on && !S.ac.ground) { if (!g.told) { g.told = 1; F.note(S, 'The autopilot is flying. Press the red AP DISC button on the yoke first.'); } return true; } S.stick.r = clamp((e.clientX - g.x) / 110, -1, 1); S.stick.p = clamp((e.clientY - g.y) / 110, -1, 1); return true; }
  if (c.kind === 'vent') { const a = D.vent[g.id.slice(3)]; a[0] = clamp(a[0] + dx * 0.006, -0.5, 0.5); a[1] = clamp(a[1] + dy * 0.006, -0.5, 0.5); return true; }
  if (c.lever) { const v = clamp(c.get(S, D) - dy / clamp(px(parts[g.id]) * 3.2, 120, 320), 0, 1); act(g.id, v); return true; }
  g.acc += dx - dy; const cont = c.kind === 'dial' && c.max === 1 && c.min === 0 && !c.fine, per = c.kind === 'choice' ? 34 : cont ? 14 : 11; let n = Math.trunc(g.acc / per); if (n) { g.acc -= n * per; if (cont) n *= 0.5; step(g.id, n, c.big && Math.abs(dx - dy) > 26); } return true;
}
function tapAt(e, g) {
  if (!g) { const q = nearZone(e.clientX, e.clientY); if (q) goto(q); else if (sel && !G) select(null); return; } const p = parts[g.id], c = p.c;
  if (c.kind === 'screen') { if (g.big && g.hit && touchScreen(g.id, g.hit.uv)) { select(null); return; } if (view.at !== c.zone && !(c.zone === 'pfd' && view.at === 'mfd' && false)) goto(c.zone); return; }
  if (!g.big) { if (view.at !== c.zone && !zoneHas(view.at, c.zone)) { goto(c.zone); select(g.id); return; } select(g.id); p.o.localToWorld(_v.copy(p.mid)); view.focus(_v.clone(), p.size); return; }
  select(g.id); if (c.kind !== 'push' && c.kind !== 'pedal' && c.kind !== 'stick') tap(g.id, g.hit);
}
/* Turn towards a control that is outside the free part of the window. */
function bringIn(id) { const p = parts[id], s = screenOf(p), f = view.free; if (s.front && s.x > f.x + 20 && s.x < f.x + f.w - 20 && s.y > f.y + 20 && s.y < f.y + f.h - 20) return; p.o.localToWorld(_v.copy(p.mid)); view.focus(_v.clone(), p.size, 24); }
const zoneHas = (at, z) => (at === 'touch' && z === 'radio') || (at === 'switches' && z === 'ice') || (at === 'panel' && (z === 'pfd' || z === 'mfd'));
function nearZone(x, y) { let best = null; for (const [id, z] of Object.entries(ZONES)) { if (z.eye || id === view.at || id === 'panel' || id === 'copilot') continue; if (z.at) { const H = stage.nodes[z.at].userData.home; _v.set(z.off[0], z.off[1], 0).applyQuaternion(H.q).add(H.p); } else _v.fromArray(z.p); const d3 = _v.distanceTo(stage.cam.position); _v.project(stage.cam); if (_v.z > 1) continue; const sx = (_v.x * 0.5 + 0.5) * view.W, sy = (-_v.y * 0.5 + 0.5) * view.H, k = view.H / (2 * Math.tan((view.fov * Math.PI) / 360) * d3), w = Math.max(26, (z.box[0] * k) / 2), hh = Math.max(26, (z.box[1] * k) / 2); if (Math.abs(sx - x) < w && Math.abs(sy - y) < hh && w < view.W * 0.62) { const s = w * hh; if (!best || s < best.s) best = { id, s }; } } return best?.id; }
function hover(e) { const n = performance.now(); if (n - hoverAt < 60 || !ready) return; hoverAt = n; const q = pick(e.clientX, e.clientY), cv = $('#gl'); if (!q) { tip.hidden = true; cv.style.cursor = 'grab'; return; } const c = parts[q.id].c; cv.style.cursor = c.kind === 'dial' || c.kind === 'stick' ? 'ns-resize' : 'pointer'; if (c.kind === 'screen' && (view.at === c.zone || zoneHas(view.at, c.zone))) { tip.hidden = true; return; } tip.hidden = false; tip.textContent = ''; tip.append(h('b', {}, c.t), readout(q.id) ? h('span', {}, readout(q.id)) : ''); const w = tip.offsetWidth; tip.style.transform = `translate(${clamp(e.clientX + 16, 8, innerWidth - w - 8)}px,${Math.max(8, e.clientY - 46)}px)`; }

/* ------------------------------------------------------------------ keyboard */
function bindKeys() {
  addEventListener('keydown', (e) => {
    if (e.target.closest?.('input,textarea') || e.metaKey || e.ctrlKey || e.altKey) return; const k = e.key.toLowerCase(), inUi = e.target.closest?.('button,a,[role=slider]'); if (k === 'escape') { if (!$('#stills').hidden) closeStills(); else if (openSheet) closeSheet(true); else if (sel) select(null); else goto(view.seat); return; } if (!$('#stills').hidden) { if (k === 'arrowright' || k === 'arrowleft') { e.preventDefault(); turnStill(k === 'arrowright' ? 1 : -1); } return; } if (inUi && [' ', 'enter', 'arrowup', 'arrowdown', 'arrowleft', 'arrowright'].includes(k)) return;
    const H = { 1: 'left', 2: 'right', 3: 'backleft', 4: 'backright' }; if (H[k]) goto(H[k]); else if (k === ' ') { S.paused = !S.paused; F.note(S, S.paused ? 'Paused. Press space to go on.' : 'Running.'); } else if (k === 'z') { F.disconnect(S); click(); } else if (k === 'f') step('lv_flaps', 1); else if (k === 'v') step('lv_flaps', -1); else keys.add(k); if (k.startsWith('arrow') || k === ' ') e.preventDefault();
  }); addEventListener('keyup', (e) => keys.delete(e.key.toLowerCase())); addEventListener('blur', () => { keys.clear(); letGo(); });
}
function tickKeys(dt) { const on = (a) => keys.has(a) ? 1 : 0, r = on('arrowright') - on('arrowleft'), p = on('arrowdown') - on('arrowup'), y = on('e') - on('q'), w = on('w') - on('s'); if (w) S.lv.power = clamp(S.lv.power + w * 0.45 * dt, 0, 1); if (r || p || tickKeys.was) { if ((r || p) && S.ap.on && !S.ac.ground) { if (!tickKeys.told) { tickKeys.told = 1; F.note(S, 'The autopilot is flying. Press Z to disconnect it.'); } } else { const k = 1 - Math.exp(-dt * 5); S.stick.r += (r * 0.75 - S.stick.r) * k; S.stick.p += (p * 0.6 - S.stick.p) * k; } } else tickKeys.told = 0; if (!r && !p && tickKeys.was && Math.abs(S.stick.r) + Math.abs(S.stick.p) < 0.02) { S.stick.r = S.stick.p = 0; tickKeys.was = 0; } if (r || p) tickKeys.was = 1; if (y || tickKeys.y) S.rud = y * 0.7; tickKeys.y = y; const b = on('b'); if (b || tickKeys.b) S.brake.L = S.brake.R = b * 0.8; tickKeys.b = b; }

/* ------------------------------------------------------------------ cards */
const ring = $('#ring'), tip = $('#tip'), cards = $('#cards'), box = $('#inspect'), gbox = $('#guide');
function readout(id) { const c = CONTROLS[id]; if (c.read) { const r = c.read(S, D, U); if (r) return r; } if (c.kind === 'toggle') return c.opts[c.get(S, D) ? 1 : 0]; if (c.kind === 'choice') return String(c.opts.find((o) => o[0] === c.get(S, D))?.[1] ?? ''); if (c.fmt) return c.fmt(c.get(S, D), S, D); if (c.kind === 'vent') return S.kn[c.k] ? 'Open' : 'Closed'; return ''; }
let refresh = () => {};
function select(id) {
  if (sel === id && id && !box.hidden) return; sel = id; ring.hidden = !id && !G; box.textContent = ''; refresh = () => {}; box.hidden = !id; if (!id) { layout(); return; }
  const c = CONTROLS[id], here = Object.keys(CONTROLS).filter((k) => CONTROLS[k].zone === c.zone && parts[k]), i = here.indexOf(id), out = h('output', { class: 'read' }), row = h('div', { class: 'row' }), hop = (n) => () => { const t = here[(i + n + here.length) % here.length], z = CONTROLS[t].zone; if (view.at !== z && !zoneHas(view.at, z)) goto(z, true); select(t); if (!view.moving) bringIn(t); };
  const pr = (l, a, b, cls = '') => h('button', { class: 'btn ' + cls, type: 'button', onpointerdown: (e) => { e.currentTarget.setPointerCapture(e.pointerId); a(); }, onpointerup: b, onpointercancel: b, onkeydown: (e) => { if ((e.key === ' ' || e.key === 'Enter') && !e.repeat) { e.preventDefault(); a(); } }, onkeyup: (e) => { if (e.key === ' ' || e.key === 'Enter') b(); } }, l), ups = [];
  if (c.kind === 'toggle' || c.kind === 'choice') { const O = c.kind === 'toggle' ? c.opts.map((t, k) => [k, t]) : c.opts, seg = h('div', { class: 'seg', role: 'group', 'aria-label': c.t }); for (const [v, t] of O) { const b = h('button', { type: 'button', onclick: () => { act(id, v); click(); } }, t); ups.push(() => b.setAttribute('aria-pressed', c.get(S, D) == v || (c.kind === 'toggle' && !!c.get(S, D) === !!v))); seg.append(b); } row.append(seg); }
  else if (c.kind === 'dial' || c.kind === 'hat') { const L = c.labels || ['\u2212', '+'], rep = (n) => { let t; return pr(L[n < 0 ? 0 : 1], () => { step(id, n); const go = (d) => { t = setTimeout(() => { step(id, n, d < 70); go(Math.max(60, d * 0.86)); }, d); }; go(380); }, () => clearTimeout(t), c.labels ? '' : 'sq'); }; row.append(rep(-1)); if (c.max === 1 && c.min === 0) { const r = h('input', { type: 'range', min: 0, max: 1, step: 0.005, 'aria-label': c.t, oninput: () => act(id, +r.value) }); ups.push(() => { if (document.activeElement !== r || Math.abs(r.value - c.get(S, D)) > 0.02) r.value = c.get(S, D); r.style.setProperty('--v', c.get(S, D)); }); row.append(r); } row.append(rep(1)); if (c.push) row.append(h('button', { class: 'btn', type: 'button', onclick: () => { c.push[1](S, U); click(); redraw(); } }, c.push[0])); }
  else if (c.kind === 'push') { const b = pr(c.long ? `Hold ${c.long < 1 ? '' : c.long + ' second'}`.trim() : c.hold ? 'Hold' : 'Press', () => down(id), up, 'main'); row.append(b); }
  else if (c.kind === 'pedal') row.append(pr('Rudder', () => { down(id); }, up), pr('Brake', () => { down(id, { y: 99 }); }, up)); else if (c.kind === 'vent') row.append(h('button', { class: 'btn', type: 'button', onclick: () => { S.kn[c.k] ^= 1; click(); } }, 'Open or close')); else if (c.kind === 'stick') row.append(h('button', { class: 'btn', type: 'button', onclick: () => setPad(!padOn) }, 'Thumb stick'));
  box.append(h('div', { class: 'head' }, h('button', { class: 'nav', type: 'button', 'aria-label': 'Previous control here', onclick: hop(-1) }, '\u2039'), h('div', { class: 'name' }, h('h2', {}, c.t), out), h('button', { class: 'nav', type: 'button', 'aria-label': 'Next control here', onclick: hop(1) }, '\u203a')), h('p', {}, c.d), row);
  refresh = () => { const t = readout(id); if (out.textContent !== t) out.textContent = t; ups.forEach((f) => f()); }; refresh(); layout();
}
function tickRing() {
  const id = G && !G.ok && G.g.steps[G.i].id && (!sel || sel === G.g.steps[G.i].id) ? G.g.steps[G.i].id : sel, P = id && parts[id]; if (!P) { ring.hidden = true; return; } const s = screenOf(P), r = clamp(px({ ...P, size: P.r }) * 0.62 + 7, 17, 130); ring.hidden = !s.front || P.c.kind === 'screen' || view.moving; ring.classList.toggle('lead', !!G && id === G.g.steps[G.i]?.id); ring.style.width = ring.style.height = r * 2 + 'px'; ring.style.transform = `translate(${s.x - r}px,${s.y - r}px)`;
}

/* ------------------------------------------------------------------ guides */
function startGuide(k) { closeSheet(); const g = guide(k); S.auto = null; S.rate = 1; S.paused = false; S.stick.p = S.stick.r = S.rud = 0; F.loadPlan(S); F.preset(S, g.at); D.mfd.page = 'chart'; D.mfd.full = 0; D.pfd.win = D.pfd.last = 'check'; D.pfd.menu = ''; for (let i = 0; i < 3; i++) F.step(S, 1 / 60); g.pre?.(S, U); D.ck.list = GUIDES.indexOf(g); for (const i in g.steps) delete D.ck.done[g.key + i]; G = { g, i: 0, M: {}, ok: 0 }; stage.outside.place(S.ac, true); if (k === 'cabin') goto('backleft'); enter(0); redraw(); }
function enter(i) { const s = G.g.steps[i]; Object.assign(G, { i, ok: 0, wait: 0, seen: 0 }); s.pre?.(S, U, G.M); s.init?.(S, G.M); U.dwell = 0; D.ck.i = i; if (s.zone && view.at !== s.zone) goto(s.zone, true); select(s.id && parts[s.id] && CONTROLS[s.id].kind !== 'screen' && CONTROLS[s.id].kind !== 'stick' ? s.id : null); setPad(s.zone === 'fly' && s.id === 'st_l'); drawGuide(); }
function drawGuide() {
  gbox.textContent = ''; gbox.hidden = !G; document.body.classList.toggle('guiding', !!G); if (!G) { layout(); return; } const { g, i } = G, s = g.steps[i];
  if (G.end) { const n = GUIDES[(GUIDES.indexOf(g) + 1) % GUIDES.length]; gbox.append(h('div', { class: 'head' }, h('h2', {}, g.name + ': done')), h('p', {}, 'Every step is ticked. The airplane is yours, or carry on.'), h('div', { class: 'row' }, h('button', { class: 'btn main', type: 'button', onclick: () => startGuide(n.key) }, 'Next: ' + n.name), h('button', { class: 'btn', type: 'button', onclick: endGuide }, 'Close'))); layout(); return; }
  const dots = h('ol', { class: 'dots', 'aria-hidden': 'true' }, g.steps.map((_, k) => h('li', { class: k < i || (k === i && G.ok) ? 'done' : k === i ? 'now' : '' })));
  gbox.append(h('div', { class: 'head' }, h('span', { class: 'count' }, `${g.name}, ${i + 1} of ${g.steps.length}`), h('button', { class: 'x', type: 'button', 'aria-label': 'Leave this guide', onclick: endGuide }, '\u00d7')), dots, h('h2', { 'aria-live': 'polite' }, s.t), h('p', {}, [s.hint, touch && s.thumb ? s.thumb : s.why].filter(Boolean).join(' ')), h('div', { class: 'row' }, s.go ? h('button', { class: 'btn main', type: 'button', onclick: () => { s.go(S, U, G.M); redraw(); click(); } }, 'Do it for me') : null, h('button', { class: 'btn', type: 'button', onclick: () => { goto(s.zone, true); if (s.id && parts[s.id] && CONTROLS[s.id].kind !== 'screen') select(s.id); } }, 'Show me'), h('button', { class: 'btn', type: 'button', onclick: () => advance() }, 'Skip'))); layout();
}
function advance() { const s = G.g.steps[G.i]; s.done?.(S, U); if (G.i + 1 < G.g.steps.length) enter(G.i + 1); else { G.end = 1; S.rate = 1; select(null); setPad(false); drawGuide(); } }
function endGuide() { G = null; S.auto = null; S.rate = 1; setPad(false); select(null); drawGuide(); }
function tickGuide(dt) { if (!G || G.end) return; const s = G.g.steps[G.i]; if (G.ok) { G.wait -= dt; if (G.wait <= 0) advance(); return; } if (view.at === s.zone && !view.moving) { U.dwell += dt; if (!G.seen) { G.seen = 1; if (s.id && parts[s.id] && !padOn) bringIn(s.id); } } if (s.ok(S, U, G.M)) { G.ok = 1; G.wait = s.done ? 1.6 : 1.1; D.ck.done[G.g.key + G.i] = 1; sound.chime(); gbox.classList.add('tick'); setTimeout(() => gbox.classList.remove('tick'), 900); drawGuide(); } }

/* ------------------------------------------------------------------ going places */
function goto(id, keep) { view.at = id; layout(); view.go(id); if (!keep) select(null); if (location.hash.slice(1) && !G) try { history.replaceState(null, '', '#' + id); } catch { /* not allowed in some frames */ } const z = ZONES[id], b = $('#back'); b.hidden = !z; b.querySelector('span').textContent = SEATS[view.seat].t; $('#where').textContent = z ? z.t : SEATS[id].t; if (z && z.side === 'rear' && !view.seat.startsWith('back')) view.seat = 'backleft'; if (z && z.side === 'front' && view.seat.startsWith('back')) view.seat = 'left'; b.querySelector('span').textContent = SEATS[view.seat].t; }
function layout() { // measured from the bars and cards themselves, so notches and rounded corners are allowed for
  const W = innerWidth, H = innerHeight, wide = rail(), low = H < 560, close = view && !!ZONES[view.at] && !ZONES[view.at].eye, d = $('#dock').getBoundingClientRect(), c = cards.getBoundingClientRect(), any = (!box.hidden || !gbox.hidden) && c.height > 10, foot = d.top - 6; let x = wide ? d.right + (low ? 6 : 8) : 0, y = wide ? (low ? 6 : 12) : $('#top').getBoundingClientRect().bottom + 2, b = wide ? H - 12 : foot;
  if (wide) { if (close && (low || W > 1000)) x = d.right + (low ? 322 : 412); if (openSheet) x = Math.max(x, sheet.getBoundingClientRect().right + 10); } else { const top = any ? c.top : foot; b = (close && !any ? Math.min(top, foot - 172) : top) - 4; document.documentElement.style.setProperty('--pad', `${Math.round(H - top) + 10}px`); }
  if (b - y < 170) b = y + 170; view?.layout(W, H, { x, y, w: W - x, h: b - y });
}

/* ------------------------------------------------------------------ sheets */
let openSheet = null, opener = null; const sheet = $('#sheet'), body = $('#sheet .body');
function closeSheet(focus) { if (!openSheet) return; $(`#dock [data-s=${openSheet}]`)?.setAttribute('aria-expanded', 'false'); openSheet = null; sheet.hidden = true; if (focus) opener?.focus(); layout(); }
function showSheet(k) { if (openSheet === k) { closeSheet(true); return; } closeSheet(); opener = document.activeElement; if (k === 'stills') { openStills(0); return; } openSheet = k; $(`#dock [data-s=${k}]`)?.setAttribute('aria-expanded', 'true'); body.textContent = ''; $('#sheet h2').textContent = { cabin: 'Move around the cabin', guides: 'Guided procedures', flight: 'Flight', light: 'Light and interior', about: 'About' }[k]; SHEETS[k](body); sheet.hidden = false; sheet.scrollTop = 0; $('#sheet .x').focus({ preventScroll: true }); layout(); }
const list = (items) => h('ul', { class: 'list' }, items.map(([t, d, f, cur]) => h('li', {}, h('button', { type: 'button', onclick: f, 'aria-current': cur ? 'true' : undefined }, h('b', {}, t), d ? h('span', {}, d) : ''))));
const seg = (label, opts, get, set) => { const s = h('div', { class: 'seg', role: 'group', 'aria-label': label }); const up = () => [...s.children].forEach((b, i) => b.setAttribute('aria-pressed', get() === opts[i][0])); opts.forEach(([v, t]) => s.append(h('button', { type: 'button', onclick: () => { set(v); up(); } }, t))); up(); return s; };
const slide = (label, k) => { const o = h('output', {}, Math.round(S.kn[k] * 100) + '%'), r = h('input', { type: 'range', min: 0, max: 1, step: 0.01, value: S.kn[k], 'aria-label': label, oninput: () => { S.kn[k] = +r.value; r.style.setProperty('--v', r.value); o.textContent = Math.round(S.kn[k] * 100) + '%'; redraw(); } }); r.style.setProperty('--v', S.kn[k]); return h('label', { class: 'slide' }, h('span', {}, label), o, r); };
/* Cabin, leather and accent, offered the way they are sold: each cabin comes with three leathers. */
function interior() {
  const box = h('div', { class: 'trim' }), chip = (t, cols, on, f) => h('button', { type: 'button', class: 'chip', 'aria-pressed': on, onclick: () => { f(); draw(); } }, h('i', { style: `background:linear-gradient(115deg,${cols[0]} 0 50%,${cols[1]} 50% 100%)`, 'aria-hidden': 'true' }), t), row = (label, kids) => [h('h3', {}, label), h('div', { class: 'chips', role: 'group', 'aria-label': label }, kids)];
  const draw = () => { const [c, l, a] = trim; box.replaceChildren(...row('Cabin', Object.entries(CABINS).map(([k, v]) => chip(v.t, [v.suede, v.skin], k === c, () => setTrim(k, v.with.includes(l) ? l : v.with[v.with.length > 1 ? 1 : 0], a)))), ...row('Seat leather', CABINS[c].with.map((k) => chip(LEATHERS[k].t, [LEATHERS[k].hide, LEATHERS[k].hide], k === l, () => setTrim(c, k, a)))), ...row('Accents', Object.entries(ACCENTS).map(([k, v]) => chip(v.t, k === 'leather' ? [LEATHERS[l].hide, '#242426'] : ['#1d1d1f', '#1d1d1f'], k === a, () => setTrim(c, l, k)))), h('p', { class: 'after' }, 'The cabins, leathers and accents Cirrus offers for this airplane. The shades are close, not exact.')); };
  draw(); return box;
}
const START = [['cruise', 'Cruising at 5,500 feet', 'Autopilot on, following the flight plan'], ['cold', 'Cold and dark', 'Parked at Spruce Field, everything off'], ['ramp', 'Engine running', 'Parked, ready for the run-up'], ['runway', 'Lined up for takeoff', 'Runway 03, flaps 50'], ['final', 'On final approach', '4.6 miles from Brass Basin']];
const FAIL = [['alt1fail', 'ALT 1'], ['alt2fail', 'ALT 2'], ['engfail', 'Engine']];
const SHEETS = {
  cabin(b) {
    const m = h('div', { class: 'plan' }), im = document.getElementById('planimg'); if (im) m.append(im.content ? im.content.cloneNode(true) : im); const pin = (id, t, x, z, cls) => m.append(h('button', { type: 'button', class: 'pin ' + (cls || ''), style: `left:${((x + 0.75) / 1.5) * 100}%;top:${((z + 0.42) / 3.3) * 100}%`, 'aria-current': view.at === id ? 'true' : undefined, onclick: () => { goto(id); if (!roomy()) closeSheet(); else showCurrent(); } }, h('span', {}, t)));
    const showCurrent = () => m.querySelectorAll('.pin').forEach((p) => p.removeAttribute('aria-current')); pin('left', 'Left seat', -0.35, 0.86, 'seat'); pin('right', 'Right seat', 0.35, 0.86, 'seat'); pin('backleft', 'Back left', -0.33, 1.62, 'seat'); pin('backright', 'Back right', 0.33, 1.62, 'seat');
    const go = (id) => [ZONES[id].t, '', () => { goto(id); if (!roomy()) closeSheet(); }, view.at === id]; b.append(h('div', { class: 'cabin' }, m, h('div', { class: 'stops' }, h('h3', {}, 'Front'), list(['fly', 'across', 'acrossr', 'panel', 'pfd', 'mfd', 'touch', 'radio', 'autopilot', 'switches', 'ice', 'engine', 'levers', 'climate', 'fuel', 'breakers', 'lock', 'stick', 'pedals', 'park', 'door', 'friction', 'spots', 'overhead', 'parachute', 'copilot', 'pedalsr', 'doorr'].map(go)), h('h3', {}, 'Back'), list(['rear', 'rearlights', 'rearports', 'rearleft', 'rearright'].map(go)))));
  },
  guides(b) { b.append(h('p', {}, 'Each one points at the control to use and waits for you. "Do it for me" works any step.'), list(GUIDES.map((g) => [g.name, `${g.blurb} ${g.steps.length} steps.`, () => startGuide(g.key), G?.g === g]))); },
  flight(b) {
    b.append(h('h3', {}, 'Start from'), list(START.map(([k, t, d]) => [t, d, () => { if (G) endGuide(); S.auto = null; S.rate = 1; S.paused = false; F.loadPlan(S); startAt(k); stage.outside.place(S.ac, true); redraw(); if (!roomy()) closeSheet(); }, S.name === k])), h('h3', {}, 'Time'), seg('Speed of time', [[0, 'Pause'], [1, '1\u00d7'], [2, '2\u00d7'], [4, '4\u00d7'], [8, '8\u00d7']], () => (S.paused ? 0 : S.rate), (v) => { S.paused = !v; if (v) S.rate = v; }),
      h('h3', {}, 'Fly by hand'), h('p', {}, touch ? 'Shows a thumb stick and a power slider over the view. Turn the autopilot off first.' : 'Arrow keys move the yoke, W and S the power lever, Q and E the rudder, B the brakes, F and V the flaps, Z disconnects the autopilot.'), seg('Thumb stick', [[false, 'Hidden'], [true, 'Thumb stick']], () => padOn, (v) => { setPad(v); if (v && !roomy()) closeSheet(); if (v && !G) goto('fly'); }),
      h('h3', {}, 'Break something'), h('div', { class: 'seg', role: 'group', 'aria-label': 'Failures' }, FAIL.map(([k, t]) => { const e = h('button', { type: 'button', 'aria-pressed': !!S.flags[k], onclick: () => { S.flags[k] = S.flags[k] ? 0 : 1; e.setAttribute('aria-pressed', !!S.flags[k]); F.note(S, S.flags[k] ? t + ' has failed.' : t + ' is repaired.'); } }, t); return e; })));
  },
  light(b) { b.append(h('h3', {}, 'Time of day'), seg('Time of day', [['day', 'Day'], ['dusk', 'Dusk'], ['night', 'Night']], () => mode, setMode), h('h3', {}, 'Cabin lights'), seg('Cabin light switch', [[1, 'On'], [0, 'Auto'], [-1, 'Off']], () => S.sw.cabin, (v) => (S.sw.cabin = v)), slide('Accent and footwell', 'accent'), slide('Instrument legends', 'inst'), slide('Task light, left', 'taskL'), slide('Task light, right', 'taskR'), slide('Reading light, back left', 'taskRL'), slide('Reading light, back right', 'taskRR'), interior()); },
  about(b) { const t = document.getElementById('about'); b.append(t.content.cloneNode(true)); b.querySelector('[data-sound]')?.replaceWith(seg('Sound', [[false, 'Sound off'], [true, 'Sound on']], () => sound.on, (v) => sound.set(v))); },
};
function setMode(m) { mode = m; fade = calm ? 1 : 0.0001; if (m === 'night' && S.kn.accent < 0.2) S.kn.accent = 0.6; redraw(); } let fade = 0; let trim = ['grey', 'lunar', 'alcantara']; function setTrim(c, l, a = trim[2]) { trim = [c, l, a]; stage.trim(c, l, a); }
function setPad(v) { padOn = v; $('#pad').hidden = !v; layout(); if (!v) S.stick.p = S.stick.r = 0; }
function bindPad() {
  const st = $('#thumb'), nub = $('#thumb i'), pw = $('#pow'); let id = null; const mv = (e) => { const r = st.getBoundingClientRect(), x = clamp((e.clientX - r.left - r.width / 2) / (r.width * 0.42), -1, 1), y = clamp((e.clientY - r.top - r.height / 2) / (r.height * 0.42), -1, 1); nub.style.transform = `translate(${x * 42}px,${y * 42}px)`; if (S.ap.on && !S.ac.ground) { if (!mv.t) { mv.t = 1; F.note(S, 'The autopilot is flying. Turn it off to use the stick.'); } return; } mv.t = 0; S.stick.r = Math.sign(x) * x * x * 0.9; S.stick.p = Math.sign(y) * Math.abs(y) ** 1.5 * 0.7; };
  st.addEventListener('pointerdown', (e) => { id = e.pointerId; st.setPointerCapture(id); mv(e); }); st.addEventListener('pointermove', (e) => { if (e.pointerId === id) mv(e); }); const off = (e) => { if (e.pointerId !== id) return; id = null; nub.style.transform = ''; S.stick.p = S.stick.r = 0; }; st.addEventListener('pointerup', off); st.addEventListener('pointercancel', off); pw.addEventListener('input', () => { S.lv.power = +pw.value; });
}

/* ------------------------------------------------------------------ stills */
let heroPic = null;
function openStills(i) { closeSheet(); const s = $('#stills'), t = $('#strip'); if (!t.children.length) { document.querySelectorAll('script[data-still]').forEach((d) => { const m = JSON.parse(d.dataset.still); t.append(h('figure', {}, m.hero ? heroPic || $('#load picture')?.cloneNode(true) || '' : h('img', { src: 'data:image/webp;base64,' + d.textContent, alt: m.alt, width: m.w, height: m.h, decoding: 'async' }), h('figcaption', {}, h('span', {}, m.t), m.go && !$('#load.bad') ? h('button', { class: 'btn', type: 'button', onclick: () => { closeStills(); if (!ready) return; if (m.time) setMode(m.time); if (m.trim) setTrim(...m.trim); goto(m.go); } }, 'Stand here') : null))); }); } if (!t.children.length) { say('The stills are still loading. Try again in a moment.'); return; } s.hidden = false; S.wasPaused = S.paused; S.paused = true; t.children[i]?.scrollIntoView(); s.querySelector('.x').focus(); }
function turnStill(n) { const t = $('#strip'), w = t.children[1] ? t.children[1].offsetLeft - t.children[0].offsetLeft : innerWidth; t.scrollBy({ left: n * w, behavior: calm ? 'auto' : 'smooth' }); }
function closeStills() { $('#stills').hidden = true; S.paused = S.wasPaused; opener?.focus?.(); }

/* ------------------------------------------------------------------ messages */
let said = 0, spoke = '', toastT = 0; const toast = $('#toast');
function say(m, hot) { toast.textContent = m; toast.classList.toggle('hot', !!hot); toast.hidden = false; toastT = 4.2 + m.length * 0.035; }
function tickNotes(dt) { if (S.lastNote && S.lastNote.id !== said) { said = S.lastNote.id; say(S.lastNote.m); } if (S.al && S.al.say !== spoke) { spoke = S.al.say; say(S.al.say, 1); } if (!S.al) spoke = ''; if (!toast.hidden && (toastT -= dt) < 0) toast.hidden = true; }

/* ------------------------------------------------------------------ frame */
let last = 0, slow = 0, acc = 0, dpr = 1, cap = 1, ui = 0, cloudT = 0;
function resize() { stage.size(innerWidth, innerHeight, dpr); layout(); }
function quality(dt) { acc = acc ? acc * 0.94 + dt * 0.06 : dt; if (++slow < 50) return; slow = 0; const o = dpr; if (acc > 0.030 && dpr > 0.75) dpr = Math.max(0.75, dpr * 0.84); else if (acc < 0.0175 && dpr < cap) dpr = Math.min(cap, dpr * 1.12); if (Math.abs(o - dpr) > 0.02) stage.size(innerWidth, innerHeight, dpr); }
function lights(dt) {
  if (fade) { const k = fade === 1 ? 1 : 1 - Math.exp(-dt * 4); fade += dt; stage.setTime(mode, fade >= 1 || fade > 1.6 ? (fade > 1.6 || calm ? 1 : k) : k); if (fade > 1.6 || calm) fade = 0; stage.dirty = true; }
  const u = S.el.up, on = u.panel, any = (S.el.v.m1 || S.el.v.eb1) > 18 && S.sw.cabin >= 0 ? 1 : 0, k = S.kn, glow = ['pfd', 'mfd', 'gtc1', 'gtc2'].reduce((a, n) => a + (u[n] ? [0.4, 0.4, 0.1, 0.1][['pfd', 'mfd', 'gtc1', 'gtc2'].indexOf(n)] : 0), 0); stage.light({ task: [k.taskL * any, k.taskR * any, k.taskRL * any, k.taskRR * any], accent: k.accent * (on ? F.cabinLit(S) : 0), glow, legend: on ? k.inst : 0 });
  const g = stage.glowing, lens = (id, v) => { if (g[id]) g[id].emissive.setRGB(1 * v * 2.4, 0.82 * v * 2.4, 0.6 * v * 2.4); }; lens('lt_task_l', k.taskL * any); lens('lt_task_r', k.taskR * any); lens('lt_task_rl', k.taskRL * any); lens('lt_task_rr', k.taskRR * any); const beat = 0.5 + 0.5 * Math.sin(S.t * 5); if (g.bt_autoland) g.bt_autoland.emissive.setRGB(...(S.al ? [1.6 * beat + 0.4, 0.10, 0.04] : on ? [0.30, 0.03, 0.012] : [0.02, 0.002, 0.001])); if (g.bt_backup) g.bt_backup.emissive.setRGB(...(S.bk ? [1.5, 0.12, 0.05] : on ? [0.22, 0.02, 0.01] : [0.02, 0.002, 0.001]));
  const m = stage.mix.screen; for (const n in scr) scr[n].s.u.uOn.value = m;
}
/* Full speed while someone is doing something, half speed when they only watch: easier on a phone's battery. */
let touched = 0, paced = 0; for (const e of ['pointerdown', 'pointermove', 'wheel', 'keydown']) addEventListener(e, () => { touched = performance.now(); }, { passive: true });
function frame(t) {
  requestAnimationFrame(frame); if (document.hidden || !ready || !$('#stills').hidden) { last = t; paced = 0; return; }
  const lively = t - touched < 4000 || view.moving || hold || padOn || keys.size > 0, gap = t - last; if (gap < (lively ? 14 : 30)) return; last = t; tick(Math.min(0.12, gap / 1000 || 0.016));
  if (lively && gap < 500) { if (paced++ > 3) quality(gap / 1000); } else paced = 0;
}
function tick(dt) {
  tickKeys(dt); tickHold(dt); if (!S.paused) assist(S, dt, U); F.step(S, dt); if (D.timer.on && !S.paused) D.timer.t += dt * S.rate; const tr = S.ac.ias; S.accF = lerp(S.accF || 0, clamp((tr - (S.ias0 ?? tr)) / Math.max(dt, 1e-3), -12, 12), 0.03); S.ias0 = tr;
  const N = S.nav; if (!G && !S.al && S.ap.on && S.ap.ver === 'ALT' && !N.direct && N.leg === N.plan.length - 1 && N.along < -2) { N.leg = 1; F.note(S, 'End of the flight plan. Starting it again.'); }
  tickGuide(dt); moveParts(dt); view.update(dt); lights(dt); drawScreens(S.t0 = (S.t0 || 0) + dt); if ((cloudT -= dt) < 0) { cloudT = 3; stage.outside.sortClouds(); } stage.lift = view.lift; stage.render(stage.cam, S.ac); tickRing(); tickNotes(dt); if ((ui -= dt) < 0) { ui = 0.12; refresh(); if (padOn) { $('#pow').value = S.lv.power; $('#pow').style.setProperty('--v', S.lv.power); $('#pad output').textContent = `${Math.round(S.ac.ias)} kt  ${Math.round(S.ac.ind / 10) * 10} ft`; } } sound.tickEngine(S, dt, view.pos.z);
}

/* ------------------------------------------------------------------ start */
async function boot() {
  const bar = (p, t) => { document.documentElement.style.setProperty('--load', p); if (t) $('#load p').textContent = t; }, next = () => new Promise((r) => setTimeout(r, 16));
  try {
    bar(0.72, 'Unpacking the cabin'); await next(); const raw = await gunzip(bytes([...document.querySelectorAll('script[data-model]')].map((e) => e.id))); bar(0.8, 'Fitting the panel'); await next();
    cap = Math.min(devicePixelRatio || 1, touch ? 2 : 2); dpr = Math.min(cap, touch ? 1.6 : 1.5); stage = new Stage($('#gl'), { mobile: touch }); await stage.load(raw, new Blob([bytes(['probe'])], { type: 'image/jpeg' })); document.querySelectorAll('script[data-model]').forEach((e) => e.remove()); bar(0.9, 'Powering the displays'); await next();
    await Promise.all(['700 20px B612', '400 20px B612'].map((f) => document.fonts.load(f).catch(() => 0))); bindParts(); bindPicking(); makeScreens(); view = new View(stage.cam, stage.nodes, calm); view.W = 0; const H = hash(); if (!H.guide) startAt(H.start || 'cruise'); for (let i = 0; i < 90; i++) F.step(S, 1 / 30); mode = H.time || 'day'; stage.setTime(mode, 1); { const l = H.leather || 'lunar', c = H.cabin || (CABINS.grey.with.includes(l) ? 'grey' : 'tan'); setTrim(c, CABINS[c].with.includes(l) ? l : CABINS[c].with[1], H.accent || 'alcantara'); } resize(); view.go(H.at || 'left', true); goto(H.at || 'left'); view.update(1); stage.outside.place(S.ac, true); stage.outside.sortClouds(); drawScreens(0, true); await next();
    bindPointer($('#gl')); bindKeys(); bindPad(); ready = true; tick(0.016); document.body.classList.add('ready'); addEventListener('resize', resize); setTimeout(() => { heroPic = $('#load picture'); $('#load').remove(); }, 900); last = performance.now(); if (!window.HOLD) requestAnimationFrame(frame); if (H.guide) startGuide(H.guide); else if (!H.any) welcome();
    $('#gl').addEventListener('webglcontextlost', (e) => { e.preventDefault(); ready = false; say('The graphics were reset by your device. Reload the page to go on.', 1); toastT = 1e9; });
  } catch (e) { console.error(e); bar(1, ''); $('#load p').textContent = /WebGL|context/i.test(e.message) ? 'This browser cannot show 3D graphics. The stills below show the cabin.' : e.message; $('#load').classList.add('bad'); $('#load').append(h('button', { class: 'btn main', type: 'button', onclick: () => openStills(0) }, 'See the stills')); }
}
function hash() { const o = {}; for (const p of location.hash.slice(1).split('&').filter(Boolean)) { o.any = 1; if (SEATS[p] || ZONES[p]) o.at = p; else if (/^guide-/.test(p) && guide(p.slice(6))) o.guide = p.slice(6); else if (['day', 'dusk', 'night'].includes(p)) o.time = p; else if (CABINS[p]) o.cabin = p; else if (LEATHERS[p]) o.leather = p; else if (p === 'alcantara' || p === 'all-leather') o.accent = p === 'alcantara' ? p : 'leather'; else if (START.some((s) => s[0] === p)) o.start = p; else delete o.any; } return o; }
function welcome() {
  gbox.textContent = ''; gbox.hidden = false; const bye = (f) => () => { gbox.hidden = true; gbox.textContent = ''; layout(); f?.(); };
  gbox.append(h('div', { class: 'head' }, h('h2', {}, 'You are in the left seat at 5,500 feet'), h('button', { class: 'x', type: 'button', 'aria-label': 'Close', onclick: bye() }, '\u00d7')), h('p', {}, touch ? 'Drag to look around, pinch to zoom. Tap a control to work it. If it is small, the first tap takes you closer.' : 'Drag to look around, scroll to zoom. Click a control to work it, or drag knobs and levers.'), h('div', { class: 'row' }, h('button', { class: 'btn main', type: 'button', onclick: bye(() => startGuide('power')) }, 'Start it from cold'), h('button', { class: 'btn', type: 'button', onclick: bye(() => startGuide('autoland')) }, 'Watch it land itself'))); layout(); const once = () => { if (!G && !gbox.hidden && !gbox.querySelector('.count')) bye()(); removeEventListener('wheel', once); }; $('#gl').addEventListener('pointerup', once, { once: true });
}
document.querySelectorAll('#dock [data-s]').forEach((b) => b.addEventListener('click', () => { if (ready || b.dataset.s === 'stills') showSheet(b.dataset.s); })); $('#sheet .x').addEventListener('click', () => closeSheet(true)); $('#info').addEventListener('click', () => { if (ready) showSheet('about'); }); $('#back').addEventListener('click', () => goto(view.seat, !!G)); $('#stills .x').addEventListener('click', closeStills); $('#stills .prev').addEventListener('click', () => turnStill(-1)); $('#stills .next').addEventListener('click', () => turnStill(1));
window.__deck = { blocked, S, D, U, F, CONTROLS, ZONES, SEATS, GUIDES, get stage() { return stage; }, get view() { return view; }, get parts() { return parts; }, get G() { return G; }, get sel() { return sel; }, setTrim, tick, goto, select, startGuide, setMode, pick, px, screenOf, tap, step, act, showSheet, closeSheet, redraw, advance, setPad };
/* For making the stills: one display at any scale, and the scenery as six square views (right, left, up, down, back, ahead). */
window.__deckDraw = (k, q) => { const [w, hh] = SIZE[k.startsWith('gtc') ? 'gtc' : k], c = h('canvas'); c.width = w * q; c.height = hh * q; const x = c.getContext('2d', { alpha: false }); x.scale(q, q); DRAW[k](x, S.t0 || 0); return c.toDataURL('image/png'); };
window.__deckFace = (f, n) => stage.face(f, n);
boot();
