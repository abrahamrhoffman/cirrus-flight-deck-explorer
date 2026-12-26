/* Hands for the "Do it for me" button: small pilots that finish one step, then let go. */
import { clamp, wrap180 } from './world-data.js';
import { apKey, disconnect, autoland, pullChute } from './sim.js';
const D = Math.PI / 180;
export function assist(S, dt, U) {
  const a = S.auto; if (!a) return; const A = S.ac; a.t = (a.t || 0) + dt;
  if (a.start) { S.btn.start = a.t < 9 && !S.eng.on ? 1 : 0; if (S.eng.on || a.t > 9) S.auto = null; return; }
  if (a.rotate) { S.stick.p = A.ground ? (A.ias > 77 ? 0.45 : 0) : clamp((7.5 - A.pitch / D) * 0.12, -0.3, 0.5); S.stick.r = clamp(-A.bank * 0.05, -0.5, 0.5); S.rud = A.ground ? clamp(wrap180(30 - A.hdg) * 0.1, -0.4, 0.4) : 0; if (A.agl > 60) { a.rotate = 0; a.hold = 1; } }
  if (a.hold) { S.stick.p = clamp((7 - A.pitch / D) * 0.12, -0.35, 0.5); S.stick.r = clamp(-A.bank * 0.05, -0.5, 0.5); if (a.ap && A.agl > 420) { U.key('ap'); a.ap = 0; } if (S.ap.on) { S.stick.p = S.stick.r = 0; S.auto = null; } }
  if (a.spd) { const e = a.spd - A.ias; a.i = clamp((a.i ?? S.lv.power - 0.2) + e * 0.0016 * dt * 6, 0, 0.7); if (!(a.flare && A.agl < 45)) S.lv.power = clamp(a.i + 0.2 + e * 0.02, 0, 0.9); S.trim += clamp(a.spd - S.trim, -4 * dt, 4 * dt); }
  if (a.fly && !A.ground) { const N = S.nav, r = N.dest, want = (N.gpalt ?? r.apt.elev + 50) - A.alt, vs = -(A.gs * 5.31) + clamp(want * 7, -500, 600), low = a.flare && A.agl < 45, tgt = low ? -clamp(A.agl * 8 + 70, 90, 420) : vs; if (low) S.lv.power = Math.max(0, S.lv.power - 0.25 * dt); S.stick.p = clamp((tgt - A.vs) * 0.0011 + (low ? 0.10 : 0), -0.4, 0.7); const cut = clamp(-N.xtk * 60, -30, 30), h = wrap180(N.dtk + cut - A.trk); S.stick.r = clamp((clamp(h * 1.2, -18, 18) - A.bank) * 0.06, -0.6, 0.6); S.rud = low ? clamp(wrap180(r.crs - A.hdg) * 0.1, -0.6, 0.6) : 0; }
  if (a.brake || (a.fly && A.ground)) { S.stick.p = S.stick.r = 0; const r = S.nav.dest; S.rud = A.V > 3 ? clamp(wrap180(r.crs - A.hdg) * 0.1, -0.5, 0.5) : 0; if (a.brake) { S.lv.power = 0; S.brake.L = S.brake.R = 0.75; if (A.V < 0.3) { S.brake.L = S.brake.R = 0; S.rud = 0; S.auto = null; } } }
}
/* What a guide step may call. dwell = seconds spent looking at the step's view. */
export const makeU = (S, D) => ({ D, dwell: 0, key: (k) => apKey(S, k), disc: () => disconnect(S), autoland: () => autoland(S), chute: () => pullChute(S), direct: (p) => { S.nav.direct = { id: p.id, x: p.x, y: p.y, alt: p.alt, from: { x: S.ac.x, y: S.ac.y } }; } });
