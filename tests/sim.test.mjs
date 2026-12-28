// Run with: node --test tests/
import test from 'node:test';
import assert from 'node:assert/strict';
import * as F from '../web/src/sim.js';
import { runwayEnds, AIRPORTS, terrain, FT, NM } from '../web/src/world-data.js';
const D = Math.PI / 180, run = (S, s, f) => { for (let i = 0; i < s * 30; i++) { f?.(S, i / 30); F.step(S, 1 / 30); } return S; }, has = (S, m) => S.cas.some((c) => c[0] === m);
const started = () => { const S = F.create(); F.preset(S, 'ramp'); run(S, 2); return S; };

test('batteries: BAT 2 alone runs the essential side only', () => {
  const S = F.create(); S.sw.bat2 = 1; run(S, 6); const u = S.el.up; assert.ok(u.pfd && u.gtc1 && u.gtc2); assert.ok(!u.mfd); assert.ok(!u.afcs); assert.ok(S.el.v.mb1 === 0 && S.el.v.eb1 > 22);
  S.sw.bat1 = 1; run(S, 6); assert.ok(S.el.up.mfd && S.el.up.afcs);
});
test('alternators: 27.7 V and 28.7 V, and each needs the right battery', () => {
  const S = started(); S.lv.power = 0.2; run(S, 4); assert.equal(S.el.v.m1, 27.7); assert.equal(S.el.v.m2, 28.7); assert.equal(S.el.v.ess, 28.7);
  S.sw.bat1 = 0; run(S, 1); assert.ok(!S.el.up.a1 && S.el.up.a2); assert.equal(S.el.v.ac1, 0, 'ALT 2 must not feed the A/C bus'); S.sw.bat2 = 0; run(S, 1); assert.ok(!S.el.up.a2);
});
test('losing ALT 2 moves its buses to the other side', () => { const S = started(); S.lv.power = 0.2; run(S, 3); S.sw.alt2 = 0; run(S, 6); assert.ok(S.el.v.ess > 27 && S.el.v.ess < 27.7); assert.ok(has(S, 'ALT 2')); assert.ok(S.el.up.pfd && S.el.up.mfd); });
test('breakers: a display survives one feed and dies with both', () => { const S = started(); S.cb.pfda = 0; run(S, 1); assert.ok(S.el.up.pfd); S.cb.gtc1b = 0; run(S, 1); assert.ok(!S.el.up.pfd); assert.ok(S.el.up.gtc1, 'touch controller 1 still has its A feed'); });
test('engine start needs battery, key, knob, fuel, mixture and boost', () => {
  const setup = () => { const S = F.create(); Object.assign(S.sw, { bat1: 1, bat2: 1, pump: 1 }); S.kn.engine = 3; S.lv.mixture = 1; S.lv.power = 0.1; run(S, 2); return S; }, crank = (S) => { S.btn.start = 1; run(S, 4); S.btn.start = 0; return S.eng.on; };
  assert.ok(crank(setup())); for (const f of [(S) => (S.sw.bat1 = 0), (S) => (S.sw.starter = 0), (S) => (S.kn.engine = 1), (S) => (S.lv.mixture = 0), (S) => { S.fuel.lid = 1; S.fuel.sel = 'OFF'; }, (S) => (S.cb.starter = 0), (S) => { S.sw.pump = 0; S.eng.prime = 0; }]) { const S = setup(); f(S); assert.ok(!crank(S), f.toString()); }
  const S = setup(); crank(S); S.lv.power = 0.06; run(S, 8); assert.ok(S.eng.oilP > 30, 'oil pressure rises'); assert.ok(S.eng.rpm > 850 && S.eng.rpm < 1300, 'idle rpm ' + S.eng.rpm);
});
test('starter cuts out after ten seconds', () => { const S = F.create(); Object.assign(S.sw, { bat1: 1 }); S.kn.engine = 3; S.btn.start = 1; run(S, 10.6); assert.ok(S.eng.cool > 15); });
test('mixture cutoff and ignition off both stop the engine', () => { let S = started(); S.lv.mixture = 0; run(S, 5); assert.ok(!S.eng.on); S = started(); S.kn.engine = 0; run(S, 3); assert.ok(!S.eng.on); });
test('magneto check drops stay inside 150 and 50 rpm', () => { const S = started(); S.lv.power = 0.215; run(S, 12); const b = S.eng.rpm; assert.ok(Math.abs(b - 1700) < 120, 'run-up rpm ' + b); S.kn.engine = 1; run(S, 5); const r = b - S.eng.rpm; S.kn.engine = 3; run(S, 5); S.kn.engine = 2; run(S, 5); const l = b - S.eng.rpm; assert.ok(r > 20 && r < 150 && l > 20 && l < 150 && Math.abs(r - l) < 50, `${r} ${l}`); });
test('takeoff power is 2,500 rpm near 36.5 inches, 315 hp', () => { const S = F.create(); F.preset(S, 'runway'); S.brake.park = 1; S.lv.power = 1; run(S, 6); assert.ok(S.eng.rpm > 2480 && S.eng.rpm <= 2501); assert.ok(S.eng.map > 35.5 && S.eng.map <= 36.6, S.eng.map); assert.ok(S.eng.hp > 303 && S.eng.hp <= 320, S.eng.hp); assert.ok(S.eng.ff > 34 && S.eng.ff < 42, S.eng.ff); });
test('flap protection speeds', () => {
  const S = F.create(), at = (v) => { S.ac.ground = false; S.ac.ias = v; }; at(73); assert.ok(!F.flapAllowed(S, 0)); at(75); assert.ok(F.flapAllowed(S, 0)); at(69); assert.ok(!F.flapAllowed(S, 50)); at(149); assert.ok(F.flapAllowed(S, 50)); at(151); assert.ok(!F.flapAllowed(S, 50)); at(111); assert.ok(!F.flapAllowed(S, 100)); at(109); assert.ok(F.flapAllowed(S, 100));
  const C = F.create(); F.preset(C, 'cruise'); run(C, 1); C.lv.flaps = 50; run(C, 3); assert.equal(C.flapPos, 0); assert.ok(has(C, 'FLAPS AIRSPEED INHIBIT'));
});
test('fuel selector alternates every 5 gallons with the cover shut, holds when open', () => { const S = F.create(); F.preset(S, 'cruise'); run(S, 1); assert.equal(S.fuel.sel, 'L'); S.fuel.used = 4.999; run(S, 3); assert.equal(S.fuel.sel, 'R'); S.fuel.lid = 1; S.fuel.used = 6; run(S, 3); assert.equal(S.fuel.sel, 'R'); assert.ok(has(S, 'FUEL SELECTOR MANUAL')); S.fuel.sel = 'OFF'; run(S, 6); assert.ok(!S.eng.on); });
test('fuel use adds up', () => { const S = F.create(); F.preset(S, 'cruise'); const a = S.fuel.L + S.fuel.R; run(S, 60); const used = a - S.fuel.L - S.fuel.R; assert.ok(Math.abs(used - S.eng.ff / 60) < 0.03, used); assert.ok(used > 0.2 && used < 0.4); });
test('high boost only runs when the manual allows it', () => { const S = started(); S.sw.pump = -1; S.lv.power = 0.1; run(S, 4); assert.equal(S.pumpState, 1); S.brake.park = 1; S.lv.power = 0.9; run(S, 4); assert.equal(S.pumpState, 2); });
test('takeoff, climb and speeds are believable', () => {
  const S = F.create(); F.preset(S, 'runway'); S.lv.power = 1; const x0 = [S.ac.x, S.ac.y]; let lift = null; run(S, 45, (s) => { s.stick.p = s.ac.ias > 78 && s.ac.pitch < 9 * D ? 0.42 : 0; s.stick.r = -s.ac.bank * 0.04; if (!s.ac.ground && !lift) lift = { ias: s.ac.ias, d: Math.hypot(s.ac.x - x0[0], s.ac.y - x0[1]) / FT }; });
  assert.ok(lift, 'never left the ground'); assert.ok(lift.ias > 74 && lift.ias < 96, 'liftoff ' + lift.ias); assert.ok(lift.d > 700 && lift.d < 2600, 'ground roll ' + lift.d); assert.ok(S.ac.agl > 250);
});
test('autopilot climbs in FLC and captures the selected altitude', () => { const S = F.create(); F.preset(S, 'cruise'); run(S, 2); S.ap.altSel = 7000; S.lv.power = 1; S.lv.mixture = 1; F.apKey(S, 'flc'); S.ap.iasRef = 120; run(S, 20); assert.ok(S.ac.vs > 700, 'climb ' + S.ac.vs); run(S, 100); assert.equal(S.ap.ver, 'ALT'); assert.ok(Math.abs(S.ac.ind - 7000) < 40, S.ac.ind); });
test('autopilot turns to a heading and holds altitude', () => { const S = F.create(); F.preset(S, 'cruise'); run(S, 2); S.ap.hdgSel = (S.ap.hdgSel + 90) % 360; F.apKey(S, 'hdg'); let mx = 0; run(S, 60, (s) => (mx = Math.max(mx, Math.abs(s.ac.bank)))); assert.ok(mx > 18 && mx < 26.5, 'bank ' + mx); assert.ok(Math.abs(F_wrap(S.ac.hdg - S.ap.hdgSel)) < 2, S.ac.hdg); assert.ok(Math.abs(S.ac.ind - 5500) < 80, S.ac.ind); });
const F_wrap = (d) => ((((d + 180) % 360) + 360) % 360) - 180;
test('cruise settles at a sensible speed and power', () => { const S = F.create(); F.preset(S, 'cruise'); run(S, 90); assert.ok(S.eng.pct > 68 && S.eng.pct < 86, 'pct ' + S.eng.pct); assert.ok(S.ac.tas > 165 && S.ac.tas < 200, 'tas ' + S.ac.tas); assert.ok(S.eng.cht < 420 && S.eng.cht > 280, S.eng.cht); assert.ok(S.eng.target > 15 && S.eng.target < 20, S.eng.target); assert.ok(S.eng.tit < 1750); });
test('stall warning comes about 5 knots early', () => { const S = F.create(); F.preset(S, 'cruise'); F.disconnect(S); S.esp.on = 0; S.lv.power = 0; let w = null, st = null; run(S, 70, (s) => { s.stick.p = Math.min(1, s.stick.p + 0.0015); s.stick.r = -s.ac.bank * 0.05; const v1g = s.ac.ias / Math.sqrt(Math.max(0.3, s.ac.n)); if (s.stallWarn && w === null) w = v1g; if (s.ac.stall > 0.1 && st === null) st = v1g; }); assert.ok(w > 76 && w < 82, 'warning at the 1 g equivalent of ' + w); assert.ok(st !== null && w - st > 2, 'stall ' + st); });
test('envelope protection engages at 45 degrees and lets go at 30', () => { const S = F.create(); F.preset(S, 'cruise'); F.disconnect(S); run(S, 4, (s) => (s.stick.r = s.ac.bank < 44 ? 0.6 : 0)); S.ac.bank = 47; run(S, 0.2); assert.ok(S.esp.act & 1); run(S, 6); assert.ok(!(S.esp.act & 1)); assert.ok(S.ac.bank <= 30.5 && S.ac.bank > 20, S.ac.bank); });
test('emergency autoland finds a long enough runway, lands and shuts down', () => {
  const S = F.create(); F.preset(S, 'cruise'); run(S, 3); F.autoland(S); const st = new Set(); let minAgl = 9e9, touch = null, spd = 0; for (let i = 0; i < 60 * 25 * 30 && S.al && S.al.stage < 6; i++) { F.step(S, 1 / 30); st.add(S.al?.stage); if (S.al?.stage === 1) { minAgl = Math.min(minAgl, S.ac.agl); } if (S.al?.stage === 2 && S.nav.thr < 2) spd = S.ac.ias; if (S.flags.touch && !touch) touch = { ...S.flags.touch }; }
  assert.ok(S.al, 'autoland was dropped'); assert.equal(S.al.stage, 6, 'reached stage ' + S.al.stage + ' ' + JSON.stringify(S.lastNote)); assert.ok(S.al.r.apt.len >= 4500 && S.al.r.apt.wid >= 75); assert.ok(minAgl > 500, 'terrain clearance ' + minAgl); assert.ok(Math.abs(spd - 95) < 6, 'approach speed ' + spd); assert.ok(touch.rw && touch.fpm < 420, JSON.stringify(touch)); assert.ok(!S.eng.on && S.ac.V < 0.1 && S.com.xpdr === '7700'); assert.ok(F.onRunway(S), 'stopped on the runway');
});
test('autoland cancels from the stick button', () => { const S = F.create(); F.preset(S, 'cruise'); run(S, 2); F.autoland(S); run(S, 15); assert.ok(S.al); F.disconnect(S); assert.equal(S.al, null); assert.equal(S.ap.on, 0); });
test('approach mode follows the glidepath', () => { const S = F.create(); F.preset(S, 'final'); S.ap.on = 1; S.ap.fd = 1; S.ap.lat = 'GPS'; S.ap.ver = 'GP'; let worst = 0; run(S, 70, (s) => { s.lv.power += Math.max(-0.01, Math.min(0.01, (92 - s.ac.ias) * 0.002)); if (s.t > 8) worst = Math.max(worst, Math.abs(s.ac.alt - s.nav.gpalt)); }); assert.ok(worst < 90, 'glidepath error ' + worst); assert.ok(Math.abs(S.nav.xtk) < 0.05, S.nav.xtk); });
test('parachute: about 1,700 fpm down, engine stops', () => { const S = F.create(); F.preset(S, 'cruise'); F.disconnect(S); S.lv.power = 0.3; run(S, 1); assert.ok(F.pullChute(S)); run(S, 15); assert.ok(S.ac.vs < -1500 && S.ac.vs > -1800, S.ac.vs); assert.ok(!S.eng.on); run(S, 200); assert.ok(S.ac.ground && S.chute.down); });
test('approaches to every runway clear the ground', () => { for (const a of AIRPORTS) for (const r of runwayEnds(a)) for (let d = 0.2; d < 7; d += 0.2) { const x = r.x - Math.sin(r.crs * D) * d * NM, y = r.y - Math.cos(r.crs * D) * d * NM, path = a.elev + 50 + d * 318.5; assert.ok(path - terrain(x, y) / FT > 25, `${a.id} ${r.name} at ${d.toFixed(1)} nm: ${Math.round(path - terrain(x, y) / FT)} ft`); } });
test('ice protection flow: normal cycles, high doubles, max quadruples', () => { const S = started(); S.sw.ipon = 1; S.ip.cyc = 0; run(S, 1); assert.equal(S.ip.flow, 4); S.ip.cyc = 60; run(S, 1); assert.equal(S.ip.flow, 0); S.sw.ipmode = 1; run(S, 1); assert.equal(S.ip.flow, 2); S.sw.ipmax = 1; run(S, 0.2); S.sw.ipmax = 0; run(S, 1); assert.equal(S.ip.flow, 4); assert.ok(S.ip.maxT > 115); });

test('autoland starts by itself a minute after automatic level mode', () => {
  const S = F.create(); F.preset(S, 'cruise'); F.disconnect(S); let t = 0; while (!S.flags.autoLvl && t < 200) { S.stick.r = S.ac.bank < 52 ? 0.6 : 0; F.step(S, 0.05); t += 0.05; } S.stick.r = 0;
  assert.ok(S.flags.autoLvl, 'protection worked long enough to engage level mode'); for (let i = 0; i < 55 * 20; i++) F.step(S, 0.05); assert.ok(!S.al, 'not yet after 55 s'); for (let i = 0; i < 8 * 20; i++) F.step(S, 0.05); assert.ok(S.al, 'autoland is flying after a minute');
  const Q = F.create(); F.preset(Q, 'cruise'); F.apKey(Q, 'lvl'); for (let i = 0; i < 90 * 20; i++) F.step(Q, 0.05); assert.ok(!Q.al, 'pressing LVL yourself never starts it');
});
test('cabin light switch: on, automatic while a door is open, off', () => { const S = F.create(); assert.equal(F.cabinLit(S), 1); S.sw.cabin = 0; assert.equal(F.cabinLit(S), 0); S.doorL = 1; assert.equal(F.cabinLit(S), 1); S.sw.cabin = -1; assert.equal(F.cabinLit(S), 0); });
