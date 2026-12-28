/* Aircraft model: electrics, engine, fuel, flaps, ice protection, flight, autopilot, emergency autoland.
   No page code in here, so it can be tested on its own. Sources for the numbers: docs/flight-deck-facts.md */
import { FT, NM, KT, clamp, lerp, smooth, wrap360, wrap180, AIRPORTS, airport, runwayEnds, FIXES, terrain } from './world-data.js';

const G = 9.80665, D = Math.PI / 180, SW = 13.46, MASS = 1633, CLA = 5.0, RHO0 = 1.225;
export const LIM = {
  vne: 205, vno: 176, vo: 140, vfe50: 150, vfe100: 110, vs: 74, vs0: 64, vpd: 140,
  rpm: { min: 0, max: 3000, g: [500, 2550], r: 2550 }, map: { min: 10, max: 40, g: [15, 36.5], y: [36.5, 37.5], r: 37.5 },
  cht: { min: 100, max: 500, g: [240, 420], y: [420, 460], r: 460 }, tit: { min: 1000, max: 1800, g: [1000, 1750], r: 1750 },
  oilT: { min: 75, max: 250, g: [100, 240], r: 240 }, oilP: { min: 0, max: 100, g: [30, 60], y: [10, 30], y2: [60, 100], r: 10 },
  ff: { min: 0, max: 45, g: [10, 38], y: [38, 42], r: 42 }, fuel: { min: 0, max: 46, y: [0, 14], g: [14, 46] },
  ess: { min: 0, max: 36, g: [24.5, 32] }, tank: 46, imbalance: 10, ceiling: 25000, flapsCeiling: 17500,
};
export const BREAKERS = { // name: bus
  starter: 'ness', pitot: 'ness', stallheat: 'ness', flaps: 'ness', navlt: 'ness', strobe: 'ness', fan1: 'ness', conv1: 'cpb', conv2: 'cpb', accond: 'ac1', alt1: 'ac1', accomp: 'ac2', cabfan: 'ac2',
  yaw: 'mb3', fuelvalve: 'mb3', convpwr: 'mb3', evs: 'mb3', fan2: 'mb2', fuelqty: 'mb2', fuelpump: 'mb2', mfda: 'mb2', gia2: 'mb2', com2: 'mb2', adahrs2: 'mb2', stbyb: 'mb2', landlt: 'mb2',
  pitchtrim: 'eb2', rolltrim: 'eb2', stallwarn: 'eb2', ice2: 'eb2', alt2: 'eb2', gea: 'eb2', gtc2a: 'eb2', gtc1a: 'eb1', pfda: 'eb1', gia1: 'eb1', com1: 'eb1', adahrs1: 'eb1', stbya: 'eb1',
  apservo: 'mb1', apctrl: 'mb1', ice1: 'mb1', intlt: 'mb1', ecs: 'mb1', dme: 'mb1', gtc2b: 'mb1', gtc1b: 'mb1', datalink: 'mb1', xpdr: 'mb1', traffic: 'mb1',
};
export const MAGS = ['OFF', 'RIGHT', 'LEFT', 'BOTH'];

/* Cabin light switch: 1 on, 0 automatic (while a door is open), -1 off. */
export const cabinLit = (S) => (S.sw.cabin > 0 || (S.sw.cabin === 0 && (S.doorL || S.doorR)) ? 1 : 0);

export function create() {
  const S = {
    t: 0, rate: 1, paused: false,
    sw: { bat1: 0, bat2: 0, alt1: 0, alt2: 0, strb: 0, land: 0, ice: 0, oxy: 0, ipon: 0, ipmode: 0, ipmax: 0, ipbk: 0, ipws: 0, pump: 0, elt: 0, starter: 1, cabin: 1 },
    cb: Object.fromEntries(Object.keys(BREAKERS).map((k) => [k, 1])),
    kn: { engine: 0, inst: 0.75, fan: 0, temp: 0.45, vent: 1, ac: 0, recirc: 0, taskL: 0, taskR: 0, taskRL: 0, taskRR: 0, accent: 0.6, ventL: 1, ventR: 1, ventRL: 1, ventRR: 1, altstatic: 0, friction: 0.5 },
    lv: { power: 0, mixture: 0, flaps: 0 }, flapPos: 0, flapInhibit: 0,
    fuel: { L: 41, R: 38.5, sel: 'L', lid: 0, valve: 'L', used: 0, burned: 0 },
    brake: { park: 1, L: 0, R: 0 }, stick: { p: 0, r: 0 }, rud: 0, trim: 95, trimR: 0,
    btn: { start: 0, apdisc: 0, ptt: 0 },
    eng: { on: false, rpm: 0, map: 29.9, ff: 0, hp: 0, pct: 0, cht: 78, tit: 78, egt: 78, oilT: 82, oilP: 0, crank: 0, cool: 0, prime: 0, phi: 0, target: 0, starting: false },
    el: { v: {}, a: { bat1: 0, alt1: 0, alt2: 0 }, soc1: 0.92, soc2: 0.95, up: {}, boot: {} },
    ac: { x: 0, y: 0, z: 0, V: 0, hdg: 30, bank: 0, gam: 0, alpha: 0, pitch: 0, slip: 0, vs: 0, ias: 0, gs: 0, trk: 30, agl: 0, ground: true, n: 1, stall: 0, oat: 15, baroAlt: 0 },
    wind: { dir: 290, kt: 9 }, oat0: 21, baro: 29.92, qnh: 29.92, std: 0,
    ap: { on: 0, fd: 0, lat: '', ver: '', latArm: '', verArm: '', altSel: 5000, hdgSel: 30, vsRef: 0, iasRef: 120, pitRef: 0, altRef: 0, yd: 0, disc: 0, cmdB: 0, cmdP: 0, bankRef: 0 },
    esp: { on: 1, act: 0, hist: [] }, shaker: 0,
    nav: { src: 'GPS', plan: [], leg: 1, appr: null, xtk: 0, dtk: 30, dis: 0, gpdev: 0, gpok: false },
    ip: { L: 4.1, R: 4.0, flow: 0, maxT: 0, wsT: 0, cyc: 0, on: false }, oxy: 1650,
    bk: 0, al: null, chute: null, com: { act1: 119.9, stb1: 125.3, act2: 121.5, stb2: 124.0, nav1: 111.7, nstb1: 110.5, xpdr: '1200', mode: 'ALT' },
    cas: [], msg: [], ck: {}, flags: {}, timer: 0, foldL: 0, foldR: 0, caps: { cover: 0 }, hint: '',
  };
  loadPlan(S); preset(S, 'cold'); return S;
}

/* ------------------------------------------------------------------ presets */
export function loadPlan(S, dest = 'XBRS', end = 0) {
  const a = airport('XSPR'), b = airport(dest), r = runwayEnds(b)[end], s = Math.sin(r.crs * D), c = Math.cos(r.crs * D);
  const at = (nm) => ({ x: r.x - s * nm * NM, y: r.y - c * nm * NM }), h = (nm) => Math.round((b.elev + 50 + nm * 318.5) / 10) * 10;
  S.nav.plan = [
    { id: a.id, x: a.x, y: a.y, alt: a.elev, kind: 'dep' }, { ...FIXES[0], alt: 5500 }, { ...FIXES[1], alt: 5500 },
    { id: 'COPPR', ...at(9), alt: 4000, kind: 'iaf' }, { id: 'FINAL', ...at(5), alt: h(5), kind: 'faf' }, { id: 'RW' + r.name, x: r.x, y: r.y, alt: b.elev + 50, kind: 'map' },
  ];
  S.nav.dest = r; S.nav.leg = 1; S.nav.apprLoaded = true;
}

function place(S, o) {
  const A = S.ac; Object.assign(A, { bank: 0, gam: 0, alpha: 2 * D, pitch: 2 * D, slip: 0, vs: 0, n: 1, stall: 0, ground: false }, o); A.trk = A.hdg; S.al = null; S.chute = null; S.ap.on = 0; S.ap.fd = 0; S.ap.lat = S.ap.ver = S.ap.latArm = S.ap.verArm = ''; S.esp.act = 0; S.esp.hist = []; S.stick.p = S.stick.r = S.rud = 0; S.nav.direct = null; S.caps.cover = 0; S.caps.t = 0; S.shaker = 0; S.bk = 0;
}
export function preset(S, name) {
  const a = airport('XSPR'), s = Math.sin(a.hdg * D), c = Math.cos(a.hdg * D), run = (on) => {
    Object.assign(S.sw, { bat1: on, bat2: on, alt1: on, alt2: on, strb: on, land: 0, ice: 0, oxy: 0, ipon: 0, ipmode: 0, ipbk: 0, pump: 0, elt: 0, starter: 1 }); S.kn.engine = on ? 3 : 0; for (const k in S.cb) S.cb[k] = 1;
    const e = S.eng; e.on = !!on; e.crank = 0; e.cool = 0; e.prime = on ? 1 : 0; Object.assign(e, on ? { rpm: 1000, oilT: 178, oilP: 42, cht: 300, tit: 1300, egt: 1260 } : { rpm: 0, oilT: 82, oilP: 0, cht: 84, tit: 84, egt: 84, ff: 0, hp: 0, pct: 0 });
    if (on) e.ff = 4; S.el.boot = {}; if (on) for (const k of ['pfd', 'mfd', 'gtc1', 'gtc2']) S.el.boot[k] = 1; S.fuel.lid = 0; S.kn.altstatic = 0;
  };
  S.flags = {}; S.flapInhibit = 0; S.nav.leg = 1; S.name = name;
  if (name === 'cold' || name === 'ramp') {
    run(name === 'ramp' ? 1 : 0); S.lv = { power: name === 'ramp' ? 0.06 : 0, mixture: name === 'ramp' ? 1 : 0, flaps: 0 }; S.flapPos = 0; S.brake.park = 1; S.trim = 95;
    place(S, { x: a.x - s * a.lenM * 0.47 + c * 165, y: a.y - c * a.lenM * 0.47 - s * 165, z: a.elevM, V: 0, hdg: 300, ground: true, alpha: 0, pitch: 0 }); S.ap.hdgSel = 30; S.ap.altSel = 5500; if (name === 'cold') { S.fuel.L = 41; S.fuel.R = 38.5; S.fuel.burned = 0; }
  } else if (name === 'runway') {
    run(1); S.lv = { power: 0.06, mixture: 1, flaps: 50 }; S.flapPos = 50; S.sw.pump = 1; S.sw.land = 1; S.brake.park = 0; S.trim = 95;
    place(S, { x: a.x - s * a.lenM * 0.48, y: a.y - c * a.lenM * 0.48, z: a.elevM, V: 0, hdg: a.hdg, ground: true, alpha: 0, pitch: 0 }); S.ap.hdgSel = 30; S.ap.altSel = 5500;
  } else if (name === 'cruise') {
    run(1); S.eng.rpm = 2500; S.lv = { power: 0.748, mixture: 0.6, flaps: 0 }; S.flapPos = 0; S.brake.park = 0; S.trim = 160; S.eng.cht = 336; S.eng.tit = 1610; S.eng.oilT = 188;
    const p = S.nav.plan[1], q = S.nav.plan[2], h = Math.atan2(q.x - p.x, q.y - p.y) / D; place(S, { x: p.x + (q.x - p.x) * 0.08, y: p.y + (q.y - p.y) * 0.08, z: 5500 * FT, V: 172 * KT, hdg: wrap360(h) });
    S.nav.leg = 2; Object.assign(S.ap, { on: 1, fd: 1, lat: 'GPS', ver: 'ALT', altRef: 5500, altSel: 5500, hdgSel: Math.round(wrap360(h)) });
  } else if (name === 'final') {
    run(1); S.eng.rpm = 2300; S.lv = { power: 0.36, mixture: 1, flaps: 50 }; S.flapPos = 50; S.sw.pump = 1; S.sw.land = 1; S.brake.park = 0; S.trim = 92;
    const r = S.nav.dest, k = 4.6 * NM; place(S, { x: r.x - Math.sin(r.crs * D) * k, y: r.y - Math.cos(r.crs * D) * k, z: (r.apt.elev + 50 + 4.6 * 318.5) * FT, V: 96 * KT, hdg: r.crs, gam: -3 * D }); S.nav.leg = 5; S.ap.hdgSel = Math.round(r.crs); S.ap.altSel = 3000;
  }
  air(S); electrics(S, 0); navigate(S, 0); S.lastT = S.t;
}

/* ------------------------------------------------------------------ electrics */
const hot = (S, k) => (S.el.v[BREAKERS[k]] || 0) > 18 && S.cb[k] === 1;
export const powered = hot;
function electrics(S, dt) {
  const { sw, cb, el, eng } = S, v = el.v, turning = eng.rpm > 820;
  const vb1 = el.soc1 > 0.02 ? lerp(23.2, 26.4, smooth(0, 0.5, el.soc1)) - (eng.starting ? 3.2 : 0) : 0, vb2 = el.soc2 > 0.02 ? lerp(22.5, 24.6, smooth(0, 0.5, el.soc2)) : 0;
  const a1 = sw.alt1 && sw.bat1 && cb.alt1 && turning && !S.flags.alt1fail, a2 = sw.alt2 && (sw.bat1 || sw.bat2) && cb.alt2 && turning && !S.flags.alt2fail;
  const m1 = a1 ? 27.7 : sw.bat1 ? vb1 : 0, m2 = a2 ? 28.7 : m1 ? m1 - 0.4 : 0, ed = Math.max(m2, m1 ? m1 - 0.4 : 0), e1 = Math.max(ed, sw.bat2 ? vb2 - 0.2 : 0);
  Object.assign(v, { m1, m2, mb1: m2, mb2: m2, mb3: m1, ness: m2, ac1: m1, ac2: m1, eb1: e1, eb2: Math.max(ed, e1 ? e1 - 0.2 : 0), cpb: vb1, ess: e1 });
  const L = (k, a) => (hot(S, k) ? a : 0); let l1 = 0, l2 = 0, le = 0;
  l1 += L('fuelvalve', 0.4) + L('yaw', 1) + (S.kn.fan && hot(S, 'cabfan') ? 3 + S.kn.fan * 3 : 0) + (S.kn.ac && eng.on ? L('accond', 13) + L('accomp', 4) : 0) + (sw.land && m1 ? 6 : 0);
  l2 += (S.probeAuto ? L('pitot', 6) + L('stallheat', 5) : 0) + L('navlt', 1.6) + (sw.strb ? L('strobe', 3.4) : 0) + (sw.pump ? L('fuelpump', sw.pump < 0 ? 4 : 2.6) : 0) + L('mfda', 4) + L('fan1', 1) + L('fan2', 1) + (sw.land ? L('landlt', 4) : 0) + L('gia2', 2) + L('com2', 1.2) + L('adahrs2', 0.6) + L('apctrl', 0.6) + (S.ap.on ? L('apservo', 2) : 0) + L('intlt', 1.5) + (S.ip.on ? L('ice1', 3) : 0) + L('xpdr', 1) + L('datalink', 0.8) + L('traffic', 1);
  le += L('pfda', 4) + L('gtc1a', 1.4) + L('gtc2a', 1.4) + L('gia1', 2) + L('com1', S.btn.ptt ? 5 : 1.2) + L('adahrs1', 0.6) + L('gea', 0.8) + L('stbya', 0.5);
  if (eng.starting) l1 += 140;
  const chg = a1 ? clamp((1 - el.soc1) * 60, 0, 22) : 0; let b1 = 0;
  if (a1 && a2) { el.a.alt1 = l1 + chg; el.a.alt2 = l2 + le; b1 = chg; } else if (a1) { el.a.alt1 = l1 + l2 + le + chg; el.a.alt2 = 0; b1 = chg; } else if (a2) { el.a.alt2 = l2 + le; el.a.alt1 = 0; b1 = sw.bat1 ? -l1 : 0; } else { el.a.alt1 = el.a.alt2 = 0; b1 = sw.bat1 ? -(l1 + l2 + le) : 0; }
  el.a.bat1 = b1; el.soc1 = clamp(el.soc1 + (b1 * dt) / 3600 / 11.7, 0, 1); if (!a1 && !a2 && !sw.bat1 && sw.bat2) el.soc2 = clamp(el.soc2 - (le * dt) / 3600 / 7, 0, 1); else if (ed > 27 && sw.bat2) el.soc2 = clamp(el.soc2 + dt / 1800, 0, 1);
  const up = el.up; up.pfd = hot(S, 'pfda') || hot(S, 'gtc1b'); up.mfd = hot(S, 'mfda') || hot(S, 'gtc2b'); up.gtc1 = hot(S, 'gtc1a') || hot(S, 'gtc1b'); up.gtc2 = hot(S, 'gtc2a') || hot(S, 'gtc2b');
  for (const k of ['pfd', 'mfd', 'gtc1', 'gtc2']) el.boot[k] = up[k] ? Math.min(1, (el.boot[k] || 0) + dt / (k === 'mfd' ? 5 : 4)) : 0;
  up.attitude = hot(S, 'adahrs1') || hot(S, 'adahrs2'); up.engine = hot(S, 'gea'); up.gps = hot(S, 'gia1') || hot(S, 'gia2'); up.standby = hot(S, 'stbya') || hot(S, 'stbyb'); up.afcs = hot(S, 'apctrl') && hot(S, 'apservo') && up.attitude; up.stall = hot(S, 'stallwarn'); up.panel = hot(S, 'intlt'); up.a1 = !!a1; up.a2 = !!a2;
}

/* ------------------------------------------------------------------ engine and fuel */
function engine(S, dt) {
  const { eng: e, lv, kn, fuel: f, ac } = S, alt = ac.z / FT, amb = 29.92 * (1 - 6.8756e-6 * alt) ** 5.2559;
  // tank selector: automatic with the cover shut
  const pow = hot(S, 'fuelvalve');
  if (!f.lid) { if (f.sel === 'OFF') f.sel = f.valve === 'OFF' ? 'L' : f.valve; if (pow && e.on && f.used >= 5) { const o = f.sel === 'L' ? 'R' : 'L'; if (f[o] > 0.4) f.sel = o; f.used = 0; } if (pow && f[f.sel] < 0.3 && f[f.sel === 'L' ? 'R' : 'L'] > 0.4) { f.sel = f.sel === 'L' ? 'R' : 'L'; f.used = 0; } }
  f.valve = f.sel; S.fuelAutoFail = !f.lid && !pow && S.el.v.ess > 0;
  const fuelOn = f.sel !== 'OFF' && f[f.sel] > 0.05, mags = [0, 1, 1, 2][kn.engine];
  const pumpOn = S.sw.pump && hot(S, 'fuelpump'), high = S.sw.pump < 0 && (e.map >= 24 || alt >= 10000 || e.rpm < 500); S.pumpState = !pumpOn ? 0 : S.sw.pump > 0 ? 1 : high ? 2 : 1;
  const m = clamp((lv.mixture - 0.06) / 0.94, 0, 1);
  if (S.pumpState && fuelOn && m > 0.3) e.prime = Math.min(1, e.prime + dt * (S.pumpState === 2 ? 0.8 : 0.28)); else if (!e.on) e.prime = Math.max(0, e.prime - dt * 0.05);
  // starter
  e.cool = Math.max(0, e.cool - dt); const want = S.btn.start && S.sw.bat1 && S.sw.starter && kn.engine === 3 && hot(S, 'starter') && !e.on && ac.ground && !S.flags.engfail;
  e.why = S.btn.start && !e.on ? (!S.sw.bat1 ? 'BAT 1 is off' : !S.sw.starter ? 'The starter key is set to disable' : kn.engine !== 3 ? 'Engine knob is not at BOTH' : !hot(S, 'starter') ? 'The STARTER breaker has no power' : e.cool > 0 ? 'Starter is cooling' : '') : '';
  e.starting = !!want && e.cool <= 0;
  if (e.starting) {
    e.crank += dt; e.rpm += (215 - e.rpm) * Math.min(1, dt * 5);
    if (e.crank > 10) { e.cool = 20; e.crank = 0; e.starting = false; note(S, 'Starter stopped after 10 seconds. Let it cool for 20 seconds.'); }
    else if (e.crank > 1.6 && fuelOn && m > 0.6 && mags && lv.power > 0.02 && e.prime > 0.25) { e.on = true; e.crank = 0; S.flags.oilT0 = S.t; }
  } else if (!e.on) e.crank = Math.max(0, e.crank - dt * 0.4);
  const V = ac.V, p = lv.power;
  if (e.on) {
    const mapT = Math.min(36.5 * Math.min(1, amb / 13.2 + 0.02), 9.2 + 27.3 * p ** 0.86) + (S.eng.oilT < 120 && p > 0.95 ? 0.7 : 0);
    e.map += (mapT - e.map) * Math.min(1, dt * 2.5);
    const rich = 38 * (e.map / 36.5) ** 1.15 * Math.max(0.24, e.rpm / 2500), pf = S.pumpState ? 1 : alt > 18000 ? 0.94 : 1; e.ff += (rich * m * pf + 0.0 - e.ff) * Math.min(1, dt * 4); e.phi = e.ff / Math.max(rich, 1); e.rich = rich;
    const airHp = 315 * Math.max(0, (e.map - 6.5) / 30) ** 1.06 * Math.min(1, e.rpm / 2500) * (mags === 1 ? 0.95 : 1), fuelHp = 13.75 * e.ff, k = 14;
    const raw = -k * Math.log(Math.exp(-airHp / k) + Math.exp(-fuelHp / k)); e.hp = clamp(raw + 4, 0, 315); const taxiLean = e.rpm < 1400 && e.phi > 0.45 && e.phi < 0.85 ? 35 : 0;
    const drop = mags === 2 ? 0 : kn.engine === 1 ? 82 : 64, rT = Math.min(2500, 630 + 2650 * p ** 0.62 + V * 7.5 * (0.35 + p) + taxiLean - drop * smooth(900, 1700, e.rpm) * (e.rpm < 2490 ? 1 : 0.2)); e.rpm += (rT - e.rpm) * Math.min(1, dt * 2.2);
    e.leanT = e.phi < 0.30 ? (e.leanT || 0) + dt : 0;
    if (!mags || !fuelOn || m < 0.02 || e.leanT > 1.2 || S.flags.engfail) { e.on = false; e.leanT = 0; e.stopWhy = S.flags.engfail ? 'failure' : !mags ? 'ignition off' : !fuelOn ? 'no fuel' : 'mixture too lean'; }
    const burn = (e.ff * dt) / 3600; if (fuelOn) { f[f.sel] = Math.max(0, f[f.sel] - burn); f.used += burn; f.burned += burn; }
  } else {
    e.map += (Math.min(29.9, amb) - e.map) * Math.min(1, dt * 2); e.ff *= Math.exp(-dt * 3); e.hp = 0; e.phi = 0; const wind = !ac.ground && V > 38 ? Math.min(2500, 520 + V * 22) : 0; if (!e.starting) e.rpm += (wind - e.rpm) * Math.min(1, dt * (wind ? 0.8 : 1.3)); if (e.rpm < 4 && !e.starting) e.rpm = 0;
  }
  e.pct = e.hp / 3.15; const q = e.pct / 100, amF = ac.oat * 1.8 + 32, peak = Math.exp(-(((e.phi - 0.74) / 0.16) ** 2)), near = Math.exp(-(((e.phi - 0.62) / 0.13) ** 2)), ias = ac.ias;
  const chtT = e.on ? amF * 0.5 + 172 + 172 * q ** 0.8 + 46 * peak * q - clamp((ias - 105) * 0.42, -24, 34) : amF, titPk = 1170 + 490 * smooth(0, 0.6, q) + 80 * smooth(0.6, 1, q), titT = e.on ? titPk - (e.phi > 0.62 ? 820 * (e.phi - 0.62) ** 1.05 : 1500 * (0.62 - e.phi)) : amF;
  e.cht += (chtT - e.cht) * Math.min(1, dt / (e.on ? 16 : 60)); e.tit += (titT - e.tit) * Math.min(1, dt / (e.on ? 2.6 : 25)); e.egt = e.tit - 45 - 20 * near; e.oilT += ((e.on ? 122 + 78 * q ** 0.7 + (amF - 60) * 0.25 : amF) - e.oilT) * Math.min(1, dt / (e.on ? 38 : 240));
  const oilT = e.rpm > 90 ? clamp(16 + e.rpm * 0.0165 + (190 - e.oilT) * 0.17, 0, 92) * smooth(80, 600, e.rpm) : 0; e.oilP += (oilT - e.oilP) * Math.min(1, dt * 0.9);
  // lean-of-peak target, shown when the manual allows leaning
  e.target = e.on && e.map <= 30.9 && e.pct >= 50 ? 0.575 * 38 * (e.map / 36.5) ** 1.15 * (e.rpm / 2500) : 0;
}

/* ------------------------------------------------------------------ flaps, ice, oxygen */
export function flapAllowed(S, to) { const v = S.ac.ias; if (S.ac.ground && v < 40) return true; if (to === 0) return v >= 74; if (to === 50) return v >= 70 && v <= 150; return v <= 110; }
function systems(S, dt) {
  const t = S.lv.flaps; S.flapInhibit = 0;
  if (Math.abs(S.flapPos - t) > 0.05) {
    const next = S.flapPos < t ? (S.flapPos < 50 && t === 100 ? 50 : t) : (S.flapPos > 50 && t === 0 ? 50 : t);
    if (!flapAllowed(S, next)) S.flapInhibit = 1; else if (hot(S, 'flaps')) S.flapPos = Math.abs(next - S.flapPos) < 14 * dt ? next : S.flapPos + Math.sign(next - S.flapPos) * 14 * dt;
  }
  const ip = S.ip, sw = S.sw; ip.maxT = sw.ipmax && hot(S, 'ice1') ? 120 : Math.max(0, ip.maxT - dt); ip.wsT = sw.ipws && hot(S, 'ice1') ? 3 : Math.max(0, ip.wsT - dt); ip.cyc = (ip.cyc + dt) % 120;
  let flow = 0; if (hot(S, 'ice1') && sw.ipon) flow = sw.ipmode ? 2 : ip.cyc < 30 ? 4 : 0; if (ip.maxT > 0 && hot(S, 'ice1')) flow = 4; if (sw.ipbk && hot(S, 'ice2')) flow = Math.max(flow, 2); ip.on = !!(flow || (sw.ipon && hot(S, 'ice1'))); ip.flow = flow;
  const use = ((flow + (ip.wsT > 0 ? 1 : 0)) * 3.05 * dt) / 3600, tk = ip.sel || (ip.L >= ip.R ? 'L' : 'R'); ip[tk] = Math.max(0, ip[tk] - use); ip.tank = tk;
  if (sw.oxy && hot(S, 'intlt')) S.oxy = Math.max(0, S.oxy - dt * 0.05);
  S.probeAuto = !S.ac.ground && S.ac.oat <= 5 && hot(S, 'pitot') ? 1 : 0; S.probeOn = S.probeAuto;
}

/* ------------------------------------------------------------------ flight */
export function air(S) {
  const A = S.ac, h = Math.max(A.z, 0), T = 288.15 + (S.oat0 - 15) - 0.0065 * h, rho = 1.225 * Math.max(0.1, 1 - 2.25577e-5 * h) ** 4.2559 * (288.15 / (288.15 + S.oat0 - 15)); A.rho = rho; A.oat = T - 273.15;
  const st = S.kn.altstatic ? 1.035 : 1; A.ias = (A.V * Math.sqrt(rho / RHO0) / KT) * st; A.tas = A.V / KT; A.agl = Math.max(0, (A.z - terrain(A.x, A.y)) / FT); if (A.ground) A.agl = 0;
  A.alt = A.z / FT + (S.kn.altstatic ? 45 : 0); A.ind = A.alt + (S.std ? 29.92 - S.qnh : S.baro - S.qnh) * 1000 * (S.std ? 1 : 1); A.pa = A.alt + (29.92 - S.qnh) * 1000;
  const u = A.V * Math.cos(A.gam), wx = -Math.sin(S.wind.dir * D) * S.wind.kt * KT, wy = -Math.cos(S.wind.dir * D) * S.wind.kt * KT, k = A.ground ? 0 : 1; A.vx = u * Math.sin(A.hdg * D) + wx * k; A.vy = u * Math.cos(A.hdg * D) + wy * k; A.gs = Math.hypot(A.vx, A.vy) / KT; A.trk = A.gs > 3 ? wrap360(Math.atan2(A.vx, A.vy) / D) : A.hdg;
}
const flapCL = (f) => 0.42 * Math.min(1, f / 50) * 0.55 + 0.42 * 0.45 * clamp((f - 50) / 50, 0, 1) + 0.03 * (f / 100), clMax = (f) => lerp(lerp(1.345, 1.56, clamp(f / 50, 0, 1)), 1.795, clamp((f - 50) / 50, 0, 1)), CL0 = 0.21;
export const stallIas = (S, n = 1) => Math.sqrt((2 * MASS * G * n) / (RHO0 * SW * clMax(S.flapPos))) / KT;

function flight(S, dt) {
  const A = S.ac, e = S.eng, q = 0.5 * A.rho * A.V * A.V, W = MASS * G, ap = S.ap, f = S.flapPos;
  if (S.chute) return canopy(S, dt);
  const v = Math.max(A.V, 1), eta = 0.83, thrust = e.on ? (e.hp * 745.7 * eta * (1 - Math.exp(-v / 33))) / v : e.rpm > 300 ? -0.012 * q * SW * 0.6 : 0;
  const cdf = 0.018 * clamp(f / 50, 0, 1) + 0.042 * clamp((f - 50) / 50, 0, 1), clNow = CL0 + flapCL(f) + CLA * A.alpha, cd = 0.0258 + cdf + 0.043 * clNow * clNow + 0.05 * Math.abs(Math.sin(A.slip * D * 2)), drag = q * SW * cd; S.dbg = { thrust, drag };
  const climbAng = clamp((thrust - drag) / W, -0.4, 0.4);
  // commands
  let aCmd, bankCmd = null; const aMax = (clMax(f) - CL0 - flapCL(f)) / CLA, clFor = (vi) => W / (0.5 * RHO0 * (vi * KT) ** 2 * SW), stickP = S.stick.p, stickR = S.stick.r;
  const servo = ap.on && !A.ground;
  if (servo) {
    const g = guidance(S, climbAng), gd = clamp((g.gam - A.gam) * 0.9, -0.05, 0.05); bankCmd = g.bank; const Lf = MASS * (A.V * gd + G * Math.cos(A.gam)) / Math.max(0.5, Math.cos(A.bank * D)); aCmd = clamp((Lf / Math.max(q * SW, 1) - CL0 - flapCL(f)) / CLA, -0.12, aMax - 0.012); S.trim += (clamp(A.ias, 70, 190) - S.trim) * Math.min(1, dt * 0.15);
  } else {
    const at = (clFor(S.trim) - CL0 - flapCL(f)) / CLA; aCmd = at + (stickP > 0 ? stickP * 0.20 : stickP * 0.13) - (A.ground ? 0 : 0.55 * (A.gam - climbAng) * (1 - 0.6 * Math.abs(stickP)));
    if (S.esp.act & 2) aCmd = Math.min(aCmd, at - 0.02 * (A.pitch / D - 12)); if (S.esp.act & 4) aCmd = Math.max(aCmd, at + 0.02); if (S.esp.act & 8) aCmd = Math.max(aCmd, at + 0.03);
  }
  const over = Math.max(0, aCmd - aMax); A.stall += ((over > 0 && !A.ground ? 1 : 0) - A.stall) * Math.min(1, dt * 1.6);
  if (A.ground) {
    // rolling: nose stays down until there is enough speed to lift it
    const lift = q * SW * (CL0 + flapCL(f) + CLA * A.alpha), nose = smooth(52, 70, A.ias), pT = clamp(stickP * 0.17 + clamp((S.trim < 110 ? 0.012 : 0) + (A.ias > 92 ? 0.05 : 0), 0, 0.05), 0, 0.19) * nose; A.alpha += (pT - A.alpha) * Math.min(1, dt * 1.6); A.pitch = A.alpha;
    const load = Math.max(0, W - lift), rollRes = (A.V > 0.15 ? 0.022 : 0) * load, br = Math.max(S.brake.park, (S.brake.L + S.brake.R) / 2) * 0.42 * load, slope = 0;
    let acc = (thrust - drag - slope) / MASS; const res = (rollRes + br) / MASS; if (A.V < 0.4 && acc < res + 0.18) { A.V = Math.max(0, A.V - 1.5 * dt); acc = 0; } else acc -= Math.sign(A.V) * res; A.V = Math.max(0, A.V + acc * dt);
    const steer = S.rud + (S.brake.R - S.brake.L) * 0.7 + stickR * 0.35; A.hdg = wrap360(A.hdg + steer * smooth(0.3, 4, A.V) * lerp(26, 5, clamp(A.V / 45, 0, 1)) * dt); A.bank += (0 - A.bank) * Math.min(1, dt * 4); A.gam = 0; A.vs = 0; A.n = 1; A.slip = 0;
    const a = groundAt(S); A.z += (a - A.z) * Math.min(1, dt * 6); if (lift > W * 1.005 && A.V > 30) { A.ground = false; A.gam = 0.004; S.flags.airborne = S.t; }
  } else {
    aCmd = Math.min(aCmd, aMax + 0.05); A.alpha += (aCmd - A.alpha) * Math.min(1, dt / 0.34); const st = Math.max(0, A.alpha - aMax), cl = CL0 + flapCL(f) + CLA * Math.min(A.alpha, aMax) - st * 6 - A.stall * 0.28, L = q * SW * cl; A.n = L / W;
    const loadLim = clamp(A.n, -1.6, 4); A.gam += ((loadLim * G * Math.cos(A.bank * D) - G * Math.cos(A.gam)) / Math.max(A.V, 18)) * dt; A.gam = clamp(A.gam, -0.8, 0.7); A.V = Math.max(12, A.V + ((thrust - drag - A.stall * 350) / MASS - G * Math.sin(A.gam)) * dt);
    if (bankCmd !== null) { const r = clamp((bankCmd - A.bank) * 1.6, -9, 9); A.bank += r * dt; S.apRoll = r / 9; } else { let r = stickR * 52 * smooth(35, 85, A.ias) + S.trimR * 2; if (S.esp.act & 1) r = lerp(r, -Math.sign(A.bank) * 9, 0.82); if (A.stall > 0.4) r += Math.sin(S.t * 1.7) * 7 * A.stall; A.bank = clamp(A.bank + r * dt, -178, 178); S.apRoll = 0; }
    const pfac = (e.pct / 100) * clamp((130 - A.ias) / 60, 0, 1) * 5, yd = S.ap.yd ? 0 : 1; const sT = (S.rud * 9 - pfac * yd) * 1; A.slip += (sT - A.slip) * Math.min(1, dt * 1.4); A.hdg = wrap360(A.hdg + ((G * Math.tan(clamp(A.bank, -75, 75) * D)) / Math.max(A.V, 25) / D) * dt + S.rud * 1.6 * dt); A.pitch = A.gam * Math.cos(A.bank * D) + A.alpha - 0.01; A.vs = (A.V * Math.sin(A.gam)) / FT * 60;
    A.z += A.V * Math.sin(A.gam) * dt; const gz = groundAt(S);
    if (A.z <= gz) { const fpm = -A.vs, rw = onRunway(S); A.z = gz; A.ground = true; A.gam = 0; A.vs = 0; S.flags.touch = { t: S.t, fpm, ias: A.ias, rw }; if (!rw || fpm > 1100 || Math.abs(A.bank) > 25) { note(S, rw ? `Hard arrival at ${Math.round(fpm)} feet per minute. Back on final to try again.` : 'That was terrain, not a runway. Back on final to try again.'); preset(S, 'final'); return; } note(S, `Touchdown at ${Math.round(A.ias)} knots, ${Math.round(fpm / 10) * 10} feet per minute.`); if (ap.on && !S.al) { ap.on = 0; } A.bank = 0; }
  }
  A.x += A.vx * dt; A.y += A.vy * dt;
}
function groundAt(S) { const r = onRunway(S); return r ? r.elevM : terrain(S.ac.x, S.ac.y); }
export function onRunway(S, pad = 1) { for (const a of AIRPORTS) { const dx = S.ac.x - a.x, dy = S.ac.y - a.y, s = Math.sin(a.hdg * D), c = Math.cos(a.hdg * D); if (Math.abs(dx * s + dy * c) < a.lenM / 2 + 150 * pad && Math.abs(dx * c - dy * s) < 230 * pad) return a; } return null; }

function canopy(S, dt) {
  const c = S.chute, A = S.ac; c.t += dt; S.eng.on = S.eng.on && c.t < 3.5; const open = smooth(1.2, 5.5, c.t), hang = smooth(8, 9.2, c.t);
  A.V = Math.max(0.5, A.V * Math.exp(-dt * open * 1.1)); const vsT = lerp(A.V * Math.sin(A.gam), -8.4, open); c.vs = (c.vs ?? 0) + (vsT - (c.vs ?? 0)) * Math.min(1, dt * 1.3); A.vs = (c.vs / FT) * 60; A.bank *= Math.exp(-dt * 0.8); A.gam *= Math.exp(-dt); A.pitch = lerp(lerp(A.pitch, 0.16, dt), lerp(-0.42 * open, -0.03, hang), Math.min(1, dt * 2.4)) + Math.sin(S.t * 1.3) * 0.004 * open;
  A.n = 1 + (c.t > 1.5 && c.t < 3.5 ? 1.4 : 0); A.stall = 0; A.x += A.vx * dt; A.y += A.vy * dt; A.z += c.vs * dt; const g = groundAt(S); if (A.z <= g) { A.z = g; c.vs = 0; A.vs = 0; A.V = 0; A.pitch = -0.01; A.ground = true; if (!c.down) { c.down = 1; note(S, 'On the ground under the parachute. Everyone out, away from the canopy.'); } }
}

/* ------------------------------------------------------------------ navigation */
function navigate(S) {
  const A = S.ac, N = S.nav, P = N.plan; N.gpok = false;
  const to = N.direct || P[N.leg], fr = N.direct ? N.direct.from : P[N.leg - 1]; if (!to || !fr) return;
  const dx = to.x - fr.x, dy = to.y - fr.y, L = Math.hypot(dx, dy) || 1, crs = N.direct || to.kind === 'map' && !N.direct ? (N.direct ? Math.atan2(dx, dy) / D : N.dest.crs) : Math.atan2(dx, dy) / D, s = Math.sin(crs * D), c = Math.cos(crs * D), rx = A.x - to.x, ry = A.y - to.y;
  N.dtk = wrap360(crs); N.xtk = (rx * c - ry * s) / NM; N.dis = Math.hypot(rx, ry) / NM; N.along = -(rx * s + ry * c) / NM; N.to = to; N.brg = wrap360(Math.atan2(-rx, -ry) / D); N.ete = A.gs > 25 ? (N.dis / A.gs) * 3600 : 0; N.full = to.kind === 'map' ? 0.3 : N.leg >= 4 ? 1 : 2;
  const next = P[N.leg + 1], turn = next && !N.direct ? Math.abs(wrap180(Math.atan2(next.x - to.x, next.y - to.y) / D - N.dtk)) : 0, lead = clamp((A.gs / 60) * 0.18 * Math.tan((turn / 2) * D) + 0.05, 0.05, 2);
  if (!A.ground && !N.obs && N.along < lead && N.dis < 4) { if (N.direct) { N.direct = null; } else if (to.kind !== 'map') N.leg = Math.min(P.length - 1, N.leg + 1); }
  // glidepath to the destination runway
  const r = N.dest, ax = A.x - r.x, ay = A.y - r.y, d = -(ax * Math.sin(r.crs * D) + ay * Math.cos(r.crs * D)); N.thr = d / NM; if (d > 200 && d < 14 * NM && Math.abs(wrap180(A.hdg - r.crs)) < 80 && N.apprLoaded && N.leg >= 4) { const want = r.apt.elev + 50 + (d / NM) * 318.5; N.gpdev = (A.alt - want) / Math.max(60, (d / NM) * 72); N.gpok = true; N.gpalt = want; }
}

/* ------------------------------------------------------------------ autopilot */
const latOf = (S) => S.ap.lat, SPD = { min: (f) => (f > 60 ? 75 : f > 10 ? 80 : 85), max: (f) => (f > 60 ? 110 : f > 10 ? 150 : 185) };
function guidance(S, climbAng) {
  const A = S.ac, ap = S.ap, N = S.nav, gs = Math.max(A.V, 30); let bank = 0, vs = null, gam = 0; const f = S.flapPos;
  const hdgTo = (h, lim = 25) => clamp(wrap180(h - A.hdg) * 1.15, -lim, lim);
  if (ap.lat === 'ROL') bank = Math.abs(ap.bankRef) < 6 ? 0 : clamp(ap.bankRef, -25, 25); else if (ap.lat === 'HDG') bank = hdgTo(ap.hdgSel);
  else if (ap.lat === 'GPS' || ap.lat === 'APR') { const k = N.to?.kind === 'map' || S.al?.stage > 2 ? 60 : 34, cut = clamp(-N.xtk * k, -45, 45), t = wrap180(N.dtk + cut - A.trk); bank = clamp(t * 1.25, -25, 25); }
  if (ap.ver === 'ALT') vs = clamp((ap.altRef - A.ind) * 5.5, -900, 900); else if (ap.ver === 'VS') vs = ap.vsRef; else if (ap.ver === 'ALTS') { const er = ap.altSel - A.ind; vs = clamp(er * 5, -1500, 1500); if (Math.abs(er) < 40) { ap.ver = 'ALT'; ap.altRef = ap.altSel; ap.verArm = ''; } } else if (ap.ver === 'GP') vs = -(A.gs * 101.27 * Math.tan(3 * D)) - clamp((A.alt - N.gpalt) * 6, -500, 700);
  else if (ap.ver === 'VNV') { const want = vnavAlt(S); vs = clamp((want.alt - A.ind) * 7 - want.fpm, -1600, 600); } else if (ap.ver === 'LVL') vs = clamp(-A.vs * 0.2, -200, 200); else if (ap.ver === 'AL') vs = S.al.vs;
  if (vs !== null) gam = clamp((vs * FT) / 60 / gs, -0.16, 0.2); else if (ap.ver === 'FLC') gam = clamp(climbAng + (A.ias - ap.iasRef) * 0.011, -0.16, 0.24); else if (ap.ver === 'PIT' || ap.ver === 'TO' || ap.ver === 'GA') { const p = ap.ver === 'PIT' ? ap.pitRef : 7.5; gam = p * D - A.alpha + 0.01; }
  const lo = SPD.min(f), hi = SPD.max(f); if (!S.al) { if (A.ias < lo) gam = Math.min(gam, climbAng - (lo - A.ias) * 0.012); if (A.ias > hi) gam = Math.max(gam, climbAng + (A.ias - hi) * 0.01); }
  ap.cmdB = bank; ap.cmdP = (gam + A.alpha - 0.01) / D; return { bank, gam };
}
function vnavAlt(S) { // 3-degree path down to the next altitude in the plan
  const N = S.nav, P = N.plan; let d = N.dis; for (let i = N.leg; i < P.length; i++) { const w = P[i]; if (i > N.leg) d += Math.hypot(w.x - P[i - 1].x, w.y - P[i - 1].y) / NM; if (w.alt < S.ac.ind - 60) { const a = w.alt + d * 318.5; return a < S.ap.altRef ? { alt: Math.max(a, w.alt), fpm: S.ac.gs * 5.3 } : { alt: S.ap.altRef, fpm: 0 }; } } return { alt: S.ap.altRef, fpm: 0 };
}
export function apKey(S, k) {
  const ap = S.ap, A = S.ac, on = S.el.up.afcs; if (!on) { note(S, 'The autopilot has no power. Turn on BAT 1 and check the AP breakers.'); return; } if (S.al && k !== 'lvl') { note(S, 'Emergency autoland is flying. Press AP DISC on the side yoke to take over.'); return; }
  const fd = () => { if (!ap.fd) { ap.fd = 1; ap.lat = ap.lat || 'ROL'; ap.bankRef = A.bank; ap.ver = ap.ver || 'PIT'; ap.pitRef = Math.round(A.pitch / D / 0.5) * 0.5; } }, arm = () => { if (!['ALT', 'GP', 'LVL', 'ALTS'].includes(ap.ver)) ap.verArm = 'ALTS'; };
  if (k === 'ap') { if (ap.on) return disconnect(S); if (A.ground) { note(S, 'The autopilot engages in the air, above 400 feet after takeoff.'); fd(); return; } fd(); ap.on = 1; }
  else if (k === 'fd') { if (ap.on) return; if (ap.fd) { ap.fd = 0; ap.lat = ap.ver = ap.latArm = ap.verArm = ''; } else fd(); }
  else if (k === 'lvl') { S.al = null; ap.fd = 1; ap.on = A.ground ? 0 : 1; ap.lat = ap.ver = 'LVL'; ap.latArm = ap.verArm = ''; }
  else if (k === 'hdg') { fd(); ap.lat = ap.lat === 'HDG' ? 'ROL' : 'HDG'; ap.latArm = ''; } else if (k === 'nav') { fd(); if (Math.abs(S.nav.xtk) < 2.2) { ap.lat = ap.lat === 'GPS' ? 'ROL' : 'GPS'; ap.latArm = ''; } else ap.latArm = 'GPS'; }
  else if (k === 'apr') { fd(); if (S.nav.leg < 3 && !S.nav.direct) note(S, 'Approach mode is armed. It joins once you are near the final approach course.'); if (Math.abs(S.nav.xtk) < 2.2) ap.lat = 'GPS'; else ap.latArm = 'GPS'; ap.verArm = 'GP'; }
  else if (k === 'alt') { fd(); ap.ver = 'ALT'; ap.altRef = Math.round(A.ind / 10) * 10; ap.verArm = ''; } else if (k === 'vs') { fd(); ap.ver = 'VS'; ap.vsRef = Math.round(A.vs / 100) * 100; arm(); } else if (k === 'flc') { fd(); ap.ver = 'FLC'; ap.iasRef = clamp(Math.round(A.ias), 85, 180); arm(); } else if (k === 'vnv') { fd(); if (ap.ver === 'ALT' || ap.ver === 'VNV') { ap.altRef = ap.ver === 'VNV' ? Math.round(A.ind / 10) * 10 : ap.altRef; ap.ver = ap.ver === 'VNV' ? 'ALT' : 'VNV'; } else note(S, 'Vertical navigation follows from altitude hold. Press ALT first.'); }
  else if (k === 'toga') { ap.fd = 1; ap.lat = 'ROL'; ap.bankRef = 0; ap.ver = A.ground ? 'TO' : 'GA'; ap.latArm = ap.verArm = ''; if (!A.ground && ap.on) { ap.on = 1; } arm(); }
}
export function disconnect(S) { const ap = S.ap; if (S.al) { S.al = null; note(S, 'Emergency autoland cancelled. You have control.'); } if (ap.on) { ap.on = 0; ap.disc = 3; if (ap.ver === 'AL') { ap.ver = 'PIT'; ap.pitRef = Math.round(S.ac.pitch / D * 2) / 2; ap.lat = 'ROL'; ap.bankRef = 0; } } else ap.disc = 0; }
export function pitchWheel(S, n) { const ap = S.ap; if (ap.ver === 'PIT') ap.pitRef = clamp(ap.pitRef + n * 0.5, -15, 20); else if (ap.ver === 'VS') ap.vsRef = clamp(ap.vsRef + n * 100, -2000, 2000); else if (ap.ver === 'FLC') ap.iasRef = clamp(ap.iasRef - n, 80, 185); else if (ap.ver === 'ALT') ap.altRef += n * 10; }

function autopilot(S, dt) {
  const ap = S.ap, A = S.ac, N = S.nav; ap.disc = Math.max(0, ap.disc - dt); ap.yd = !A.ground && A.agl > 200 && S.el.up.afcs && hot(S, 'yaw') ? 1 : 0;
  if (!S.el.up.attitude && ap.fd) { ap.fd = 0; ap.lat = ap.ver = ap.latArm = ap.verArm = ''; }
  if (ap.on && !S.el.up.afcs) { ap.on = 0; ap.disc = 3; ap.fail = 1; note(S, 'Autopilot lost power and let go.'); }
  if (ap.latArm === 'GPS' && Math.abs(N.xtk) < 1.3) { ap.lat = 'GPS'; ap.latArm = ''; } if (ap.verArm === 'ALTS' && ap.ver !== 'ALT') { const er = ap.altSel - A.ind, cap = Math.max(120, Math.abs(A.vs) * 0.22); if (Math.abs(er) < cap && Math.sign(er) === Math.sign(A.vs || er)) { ap.ver = 'ALTS'; } } if (ap.verArm === 'GP' && N.gpok && N.gpdev > -0.12 && Math.abs(N.xtk) < 0.5) { ap.ver = 'GP'; ap.verArm = ''; }
  if (ap.fd && !ap.on) guidance(S, S.dbg ? clamp((S.dbg.thrust - S.dbg.drag) / (MASS * G), -0.4, 0.4) : 0);
  // electronic stability and protection
  const E = S.esp; if (E.on && !ap.on && A.agl > 200 && S.el.up.afcs && !S.btn.apdisc && !S.chute) { const b = Math.abs(A.bank), p = A.pitch / D; let m = E.act; if (b > 45 && b < 75) m |= 1; if (b < 30 || b > 75) m &= ~1; if (p > 17.5 && p < 25) m |= 2; if (p < 12.5) m &= ~2; if (p < -15.5) m |= 4; if (p > -10) m &= ~4; if (A.ias > 200) m |= 8; if (A.ias < 195) m &= ~8; E.act = m; } else E.act = 0;
  E.acc = (E.acc || 0) + dt; if (E.acc > 1) { E.acc -= 1; E.hist.push(E.act ? 1 : 0); if (E.hist.length > 120) E.hist.shift(); if (!ap.on && E.hist.reduce((a, b) => a + b, 0) >= 24) { E.hist = []; apKey(S, 'lvl'); S.flags.autoLvl = S.t; note(S, 'Protection worked for 24 of the last 120 seconds, so the autopilot engaged in level mode.'); } }
  // nobody took over for a minute after that: assume the pilot cannot
  if (S.flags.autoLvl) { if (!ap.on || ap.lat !== 'LVL') S.flags.autoLvl = 0; else if (S.t - S.flags.autoLvl > 60 && !S.al && !A.ground) { S.flags.autoLvl = 0; note(S, 'No one took over for a minute after level mode. Emergency autoland is starting by itself.'); autoland(S); } }
}

/* ------------------------------------------------------------------ emergency autoland */
export function autoland(S) {
  if (S.al) return; if (!S.el.up.afcs) { note(S, 'Emergency autoland needs power and a working autopilot.'); return; } if (S.ac.ground) { note(S, 'Emergency autoland only starts in flight.'); return; }
  S.al = { stage: 0, t: 0, vs: 0, log: [] }; const ap = S.ap; ap.on = 1; ap.fd = 1; ap.lat = 'LVL'; ap.ver = 'LVL'; ap.latArm = ap.verArm = ''; alog(S, 'Level mode. Ten seconds to change your mind.');
}
const alog = (S, m) => { S.al.log.push({ t: S.al.t, m }); S.al.say = m; };
export function pickRunway(S) {
  let best = null; for (const a of AIRPORTS) { if (a.len < 4500 || a.wid < 75) continue; for (const r of runwayEnds(a)) { const d = Math.hypot(S.ac.x - r.x, S.ac.y - r.y) / NM, head = Math.cos(wrap180(S.wind.dir - r.crs) * D) * S.wind.kt, sx = Math.sin(r.crs * D), sy = Math.cos(r.crs * D), ahead = -((S.ac.x - r.x) * sx + (S.ac.y - r.y) * sy) / NM; const cost = d - head * 0.25 + (ahead < 6 ? (6 - ahead) * 0.7 : 0); if (!best || cost < best.cost) best = { ...r, cost, d }; } } return best;
}
function land(S, dt) {
  const L = S.al, A = S.ac, ap = S.ap, N = S.nav; if (!L) return; L.t += dt; const spd = (ias) => { const er = ias - A.ias, tgt = clamp(0.30 + er * 0.03 + (L.i || 0), 0, 1); L.i = clamp((L.i || 0) + er * 0.0016 * dt * 6, -0.35, 0.6); S.lv.power += clamp(tgt - S.lv.power, -0.35 * dt, 0.35 * dt); };
  if (L.stage === 0) { spd(Math.min(A.ias, 150)); if (L.t > 10) { const r = pickRunway(S); L.r = r; L.stage = 1; S.com.xpdr = '7700'; S.lv.mixture = 1; alog(S, `Going to ${r.apt.name}, runway ${r.name}. Transponder 7700, radio calls sent.`);
    const sx = Math.sin(r.crs * D), sy = Math.cos(r.crs * D); let top = 0; for (let i = 0; i <= 40; i++) { const k = i / 40, tx = lerp(A.x, r.x - sx * 7 * NM, k), ty = lerp(A.y, r.y - sy * 7 * NM, k); top = Math.max(top, terrain(tx, ty)); } L.safe = Math.max(r.apt.elev + 1900, top / FT + 1000); const dn = Math.max(7, (L.safe - r.apt.elev) / 318.5 + 0.6); const at = (nm) => ({ x: r.x - sx * nm * NM, y: r.y - sy * nm * NM });
    N.plan = [{ id: 'PPOS', x: A.x, y: A.y, alt: Math.round(A.alt), kind: 'dep' }, { id: 'JOIN', ...at(dn), alt: Math.round(L.safe / 100) * 100, kind: 'iaf' }, { id: 'FINAL', ...at(5), alt: Math.round(r.apt.elev + 1640), kind: 'faf' }, { id: 'RW' + r.name, x: r.x, y: r.y, alt: r.apt.elev + 50, kind: 'map' }]; N.leg = 1; N.dest = r; N.direct = null; ap.lat = 'GPS'; ap.ver = 'AL'; navigate(S); } return; }
  const r = L.r, d = N.thr ?? 9, gpAlt = r.apt.elev + 50 + Math.max(0, d) * 318.5, on = N.leg >= 2 && Math.abs(wrap180(A.hdg - r.crs)) < 60; L.dist = N.leg === 1 ? N.dis + Math.hypot(N.plan[1].x - r.x, N.plan[1].y - r.y) / NM : Math.max(0, d); L.eta = A.gs > 20 ? (L.dist / A.gs) * 60 : 0;
  if (L.stage === 1) { spd(145); L.vs = clamp((Math.max(L.safe, on ? gpAlt : 0) - A.alt) * 4, -800, 700); if (on && d < 14) { L.stage = 2; alog(S, 'Joining the final approach.'); } }
  else if (L.stage === 2) { spd(d > 6 ? 130 : 95); L.vs = clamp(-(A.gs * 5.31) - clamp((A.alt - gpAlt) * 6, -500, 700), -1300, 500); if (d < 5.6 && S.lv.flaps !== 50 && A.ias < 148) { S.lv.flaps = 50; alog(S, 'Flaps 50 percent, slowing to 95 knots.'); } if (A.alt - r.apt.elev < 200 && !L.c200) { L.c200 = 1; alog(S, 'Landing in moments. Feet clear of the pedals.'); } if (A.alt - r.apt.elev < 62) { L.stage = 3; alog(S, 'Power to idle. Flaring.'); } }
  else if (L.stage === 3) { S.lv.power = Math.max(0, S.lv.power - 0.12 * dt); const h = A.alt - r.apt.elev; L.vs = -clamp(h * 9 + 70, 90, 480); if (A.ground) { L.stage = 4; ap.lat = ap.ver = ''; alog(S, 'Touchdown. Braking.'); } }
  else if (L.stage === 4) { S.lv.power = 0; ap.on = 1; const er = wrap180(r.crs - clamp(((A.x - r.x) * Math.cos(r.crs * D) - (A.y - r.y) * Math.sin(r.crs * D)) * 0.6, -8, 8) - A.hdg); S.rud = clamp(er * 0.12, -0.5, 0.5); S.brake.L = S.brake.R = 0.62; if (A.V < 28) S.lv.flaps = 0; if (A.V < 0.3) { L.stage = 5; L.t5 = L.t; S.sw.pump = 0; S.rud = 0; alog(S, 'Stopped. Shutting the engine down.'); } }
  else if (L.stage === 5) { S.brake.L = S.brake.R = 1; S.lv.mixture = Math.max(0, S.lv.mixture - 0.5 * dt); if (!S.eng.on && S.eng.rpm < 30) { L.stage = 6; S.brake.park = 1; S.brake.L = S.brake.R = 0; ap.on = 0; ap.fd = 0; alog(S, 'Propeller stopped. Open the door and leave towards the back of the wing.'); } }
}
export function pullChute(S) { if (S.chute) return; if (S.ac.ground) { note(S, 'The parachute is for use in flight. Nothing happens here on the ground.'); return false; } S.al = null; S.ap.on = 0; S.ap.fd = 0; S.chute = { t: 0, vs: (S.ac.V * Math.sin(S.ac.gam)), ias: S.ac.ias }; note(S, S.ac.ias > LIM.vpd ? `Parachute away at ${Math.round(S.ac.ias)} knots, above the 140 knots it was demonstrated to.` : 'Parachute away. Mixture to cutoff, fuel off, then brace.'); return true; }

/* ------------------------------------------------------------------ alerts */
export function note(S, m) { S.msg.push({ t: S.t, m }); if (S.msg.length > 30) S.msg.shift(); S.lastNote = { m, id: (S.lastNote?.id || 0) + 1 }; }
function alerts(S, dt) {
  const { eng: e, ac: A, fuel: f, el, sw } = S, c = [], T = (S.casT = S.casT || {}), hold = (k, on, s) => { T[k] = on ? (T[k] || 0) + dt : 0; return T[k] >= s; }, W = (m) => c.push([m, 'w']), C = (m) => c.push([m, 'c']), I = (m) => c.push([m, 'a']);
  const run = e.on, up = el.up;
  if (up.engine) {
    if (run && hold('oil', e.oilP < 10, 6)) W('OIL PRESS'); else if (run && e.oilP < 30 && e.rpm > 1000 && hold('oil2', true, 4)) C('OIL PRESS'); if (e.cht > 460) W('CHT'); else if (e.cht > 420) C('CHT'); if (e.tit > 1750) W('TIT'); if (e.oilT > 240) W('OIL TEMP'); if (e.map > 37.5) W('MAN PRESSURE'); else if (e.map > 36.9) C('MAN PRESSURE'); if (e.rpm > 2550) W('RPM');
    if (el.v.ess < 24.5 && el.v.ess > 0) (run ? W : C)('ESS BUS LOW'); if (hold('a1', !up.a1 && run, 4)) C('ALT 1'); if (hold('a2', !up.a2 && run, 4)) C('ALT 2'); if (hold('b1', el.a.bat1 < -4 && run, 8)) C('BAT 1 DISCHARGE');
  } else if (up.pfd) C('ENGINE DATA');
  if (S.fuelAutoFail) C('FUEL VALVE AUTO FAIL'); if (f.sel === 'OFF') W('FUEL OFF'); if (f.L + f.R < 14) W('FUEL QTY'); else if (Math.min(f.L, f.R) < 14) C('FUEL QTY'); if (Math.abs(f.L - f.R) > 10) C('FUEL IMBALANCE'); if (f.lid) I('FUEL SELECTOR MANUAL');
  if (S.flapInhibit) C('FLAPS AIRSPEED INHIBIT'); if (e.starting) C('STARTER ENGAGED'); if (S.brake.park && (e.rpm > 1500 || !A.ground)) C('PARK BRAKE'); else if (S.brake.park) I('PARK BRAKE SET'); if (!A.ground && A.oat <= 5 && !S.probeOn) C('PROBE HEAT OFF'); if (S.probeOn) I('PROBE HEAT AUTO'); if (S.kn.altstatic) I('ALT STATIC'); if (!up.stall) C('STALL WARN FAIL'); if (sw.elt) W('ELT ON');
  if (!S.esp.on) I('ESP OFF'); if (S.esp.act) C('ESP'); if (S.ip.maxT > 0) I('ICE PROTECT MAX'); if (S.ip.L + S.ip.R < 1.5) C('ICE FLUID LOW'); if (S.bk) I('DISPLAY BACKUP'); if (S.chute) W('PARACHUTE'); if (S.al) W('AUTOLAND ACTIVE');
  if (!A.ground && A.alt > LIM.flapsCeiling && S.flapPos > 1) C('FLAPS ALTITUDE');
  const cm = clMax(S.flapPos), warnA = (cm * 0.877 - CL0 - flapCL(S.flapPos)) / CLA, warn = up.stall && !A.ground && A.tas > 50 && A.alpha > warnA && !S.chute; S.stallWarn = warn || (A.ground && up.stall && e.rpm < 500 && S.flapPos > 99 && S.flags.stallTest); S.shaker = S.stallWarn ? 1 : 0; const k = clamp((A.alt - 17500) / 7500, 0, 1); S.vne = lerp(205, 175, k); S.vno = lerp(176, 150, k); S.over = A.ias > S.vne; S.vfe = S.flapPos > 60 ? 110 : S.flapPos > 5 ? 150 : 0;
  if (S.stallWarn) W('STALL'); if (S.over) W('OVERSPEED'); if (S.vfe && A.ias > S.vfe + 1) C('FLAPS OVERSPEED');
  const pr = { w: 0, c: 1, a: 2 }; S.cas = c.sort((a, b) => pr[a[1]] - pr[b[1]]);
}

/* ------------------------------------------------------------------ step */
export function step(S, dt) {
  if (S.paused) return; S.lv.power = clamp(S.lv.power, 0, 1); S.lv.mixture = clamp(S.lv.mixture, 0, 1); const n = Math.max(1, Math.ceil((dt * S.rate) / 0.034)), h = (dt * S.rate) / n;
  for (let i = 0; i < n; i++) { S.t += h; air(S); electrics(S, h); engine(S, h); systems(S, h); navigate(S); autopilot(S, h); land(S, h); flight(S, h); }
  air(S); alerts(S, dt * S.rate); if (!S.ac.ground) S.timer += dt * S.rate;
}
