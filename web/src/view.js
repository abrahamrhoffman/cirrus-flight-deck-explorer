/* The visitor's head: four seats, close-up stops for every group of controls, and free looking around. */
import { Vector3 } from 'three';
import { clamp, lerp } from './world-data.js';
import { SEATS, ZONES } from './cockpit.js';
const D = Math.PI / 180, ease = (t) => t * t * t * (t * (t * 6 - 15) + 10), V = (a) => new Vector3(...a);

export class View {
  constructor(cam, nodes, calm) { Object.assign(this, { cam, nodes, calm, pos: V(SEATS.left.eye), yaw: 0, pitch: -0.2, fov: 60, sx: 0, sy: 0, at: 'left', seat: 'left', anim: null, own: false, free: { x: 0, y: 0, w: 1, h: 1 }, W: 1, H: 1, lift: 1 }); }
  angles(p, q) { const d = q.clone().sub(p).normalize(); return { yaw: Math.atan2(-d.x, -d.z), pitch: Math.asin(clamp(d.y, -1, 1)) }; }
  /* Where the camera has to stand to see a stop inside the part of the window the cards leave free. */
  solve(id) {
    const { W, H, free: f } = this, tall = W / H < 0.85, s = SEATS[id], z = ZONES[id];
    if (s || z.eye) { const o = s || z, p = V((tall && o.back) || o.eye), a = this.angles(p, V((tall && o.tall) || o.look)); return { p, ...a, fov: tall ? clamp((2 * Math.atan(Math.tan(24 * D) / (f.w / f.h))) / D, 50, 86) : o.fov || 60 }; }
    const v = f.w < 620 && z.narrow ? { ...z, ...z.narrow } : z, c = new Vector3(), n = new Vector3(0, 0, 1); if (v.at) { const o = this.nodes[v.at], h = o.userData.home; c.set(v.off[0], v.off[1], 0).applyQuaternion(h.q).add(h.p); n.applyQuaternion(h.q); if (n.y > 0.9) n.y = 0.9; if (v.dir) n.fromArray(v.dir); } else { c.fromArray(v.p); n.fromArray(v.dir); } n.normalize();
    const need = Math.max(v.box[0] / (0.93 * f.w), v.box[1] / (0.93 * f.h)) * (H / 2); let fov = 36 * D, d = need / Math.tan(fov / 2); if (d > v.max) { d = v.max; fov = 2 * Math.atan(need / d); } if (d < 0.16) { d = 0.16; fov = 2 * Math.atan(need / d); }
    const p = c.clone().addScaledVector(n, d); return { p, ...this.angles(p, c), fov: clamp(fov / D, 14, 78) };
  }
  go(id, quick) {
    if (SEATS[id]) this.seat = id; this.at = id; this.own = false; const b = this.solve(id), a = { p: this.pos.clone(), yaw: this.yaw, pitch: this.pitch, fov: this.fov }; let dy = b.yaw - a.yaw; while (dy > Math.PI) dy -= 2 * Math.PI; while (dy < -Math.PI) dy += 2 * Math.PI; b.yaw = a.yaw + dy;
    const far = a.p.distanceTo(b.p), cross = (a.p.z - 1.02) * (b.p.z - 1.02) < 0; this.anim = { a, b, t: 0, T: this.calm || quick ? 0.001 : clamp(0.55 + far * 0.45, 0.6, 1.5), via: cross ? new Vector3(0, 1.1, 1.02) : null };
  }
  /* The free area changed (a card opened, the phone turned): reframe unless the visitor has taken over. */
  layout(W, H, free) { const o = this.free, big = Math.abs(o.h - free.h) + Math.abs(o.w - free.w) + Math.abs(o.x - free.x) > 26 || W !== this.W || H !== this.H; if (!big) return; Object.assign(this, { W, H, free }); if (!this.own) this.go(this.at, W !== this.lastW); this.lastW = W; }
  look(dx, dy) { const k = (2 * Math.tan((this.fov * D) / 2)) / this.H; this.anim = null; this.own = true; this.yaw += dx * k * 1.15; this.pitch = clamp(this.pitch + dy * k * 1.15, -1.45, 1.45); }
  zoom(f) { this.anim = null; this.own = true; this.fov = clamp(this.fov * f, 12, 92); }
  /* Turn towards one control and come close enough for a finger. */
  focus(p, size, want = 46) { const d = p.clone().sub(this.pos), dist = d.length(), a = this.angles(this.pos, p), fov = clamp((2 * Math.atan((size * this.H) / (2 * dist * want))) / D, 12, this.fov); let dy = a.yaw - this.yaw; while (dy > Math.PI) dy -= 2 * Math.PI; while (dy < -Math.PI) dy += 2 * Math.PI; this.own = true; this.anim = { a: { p: this.pos.clone(), yaw: this.yaw, pitch: this.pitch, fov: this.fov }, b: { p: this.pos.clone(), yaw: this.yaw + dy, pitch: a.pitch, fov }, t: 0, T: this.calm ? 0.001 : 0.5 }; }
  get moving() { return !!this.anim; }
  update(dt) {
    const m = this.anim; if (m) { m.t = Math.min(1, m.t + dt / m.T); const e = ease(m.t), i = 1 - e; if (m.via) { const u = i * i, v = 2 * i * e, w = e * e; this.pos.set(0, 0, 0).addScaledVector(m.a.p, u).addScaledVector(m.via, v).addScaledVector(m.b.p, w); } else this.pos.lerpVectors(m.a.p, m.b.p, e); this.yaw = lerp(m.a.yaw, m.b.yaw, e); this.pitch = lerp(m.a.pitch, m.b.pitch, e); this.fov = lerp(m.a.fov, m.b.fov, e); if (m.t >= 1) this.anim = null; }
    this.lift = lerp(this.lift, ZONES[this.at]?.lift || 1, this.calm ? 1 : 1 - Math.exp(-dt * 3.5)); // eyes getting used to a dark corner
    const f = this.free, tx = f.x + f.w / 2 - this.W / 2, ty = f.y + f.h / 2 - this.H / 2, k = this.calm ? 1 : 1 - Math.exp(-dt * 6); this.sx += (tx - this.sx) * k; this.sy += (ty - this.sy) * k;
    const c = this.cam; c.position.copy(this.pos); c.rotation.set(this.pitch, this.yaw, 0, 'YXZ'); c.fov = this.fov; c.aspect = this.W / this.H; c.setViewOffset(this.W, this.H, -this.sx, -this.sy, this.W, this.H); c.updateMatrixWorld();
  }
}
