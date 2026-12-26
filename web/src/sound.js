/* Small synthesised cockpit sounds. Silent until the visitor turns them on. */
export class Sound {
  constructor() { this.on = false; }
  set(v) { this.on = v; if (v && !this.c) this.build(); if (this.c) { this.c.resume?.(); this.out.gain.setTargetAtTime(v ? 0.5 : 0, this.c.currentTime, 0.08); } }
  wake() { if (this.on && this.c?.state === 'suspended') this.c.resume(); }
  build() {
    const A = window.AudioContext || window.webkitAudioContext; if (!A) return; document.addEventListener('visibilitychange', () => { if (document.hidden) this.c.suspend?.(); else if (this.on) this.c.resume?.(); }); const c = (this.c = new A()); this.out = c.createGain(); this.out.gain.value = 0; this.out.connect(c.destination); const n = c.createBuffer(1, c.sampleRate * 2, c.sampleRate), d = n.getChannelData(0); let b = 0; for (let i = 0; i < d.length; i++) { b = b * 0.97 + (Math.random() * 2 - 1) * 0.03; d[i] = b * 9; } this.noise = n;
    const re = new Float32Array(16), im = new Float32Array(16); [0, 1, 0.75, 0.55, 0.5, 0.32, 0.3, 0.2, 0.17, 0.12, 0.1, 0.08, 0.06, 0.05, 0.04, 0.03].forEach((v, i) => (im[i] = v)); const o = (this.eng = c.createOscillator()); o.setPeriodicWave(c.createPeriodicWave(re, im)); const s = (this.sub = c.createOscillator()); s.type = 'sine'; const g = (this.eg = c.createGain()), lp = (this.lp = c.createBiquadFilter()); g.gain.value = 0; lp.type = 'lowpass'; lp.frequency.value = 300; o.connect(lp); s.connect(lp); lp.connect(g); g.connect(this.out); o.start(); s.start();
    const w = c.createBufferSource(); w.buffer = n; w.loop = true; const wf = (this.wf = c.createBiquadFilter()); wf.type = 'bandpass'; wf.frequency.value = 500; wf.Q.value = 0.4; const wg = (this.wg = c.createGain()); wg.gain.value = 0; w.connect(wf); wf.connect(wg); wg.connect(this.out); w.start();
    const h = (this.horn = c.createOscillator()); h.type = 'square'; h.frequency.value = 460; const hg = (this.hg = c.createGain()); hg.gain.value = 0; h.connect(hg); hg.connect(this.out); h.start();
  }
  beep(f, t = 0.09, v = 0.12, at = 0, type = 'sine') { if (!this.on || !this.c) return; const c = this.c, o = c.createOscillator(), g = c.createGain(), n = c.currentTime + at; o.type = type; o.frequency.value = f; g.gain.setValueAtTime(0, n); g.gain.linearRampToValueAtTime(v, n + 0.006); g.gain.exponentialRampToValueAtTime(0.0008, n + t); o.connect(g); g.connect(this.out); o.start(n); o.stop(n + t + 0.02); }
  click() { this.beep(1900, 0.022, 0.10, 0, 'square'); this.beep(240, 0.05, 0.22); }
  tick() { this.beep(2600, 0.012, 0.05, 0, 'square'); }
  chime() { this.beep(784, 0.35, 0.12); this.beep(1175, 0.5, 0.10, 0.12); }
  tickEngine(S, dt, z) {
    if (!this.on || !this.c) return; const t = this.c.currentTime, e = S.eng, r = e.rpm, k = S.paused ? 0 : 1, set = (p, v, q = 0.06) => p.setTargetAtTime(v, t, q); set(this.eng.frequency, Math.max(6, r / 20), 0.05); set(this.sub.frequency, Math.max(4, r / 40), 0.05); set(this.eg.gain, k * (r > 60 ? (e.on ? 0.10 + 0.0022 * e.pct : 0.06) : 0) * (z > 1.1 ? 0.8 : 1)); set(this.lp.frequency, 170 + r * 0.16 + e.pct * 3); set(this.wg.gain, k * Math.min(0.35, (S.ac.ias / 210) ** 2 * 0.38)); set(this.wf.frequency, 260 + S.ac.ias * 3.2); set(this.hg.gain, k && S.stallWarn && S.t % 0.16 < 0.11 ? 0.06 : 0, 0.01);
    const w = S.cas.filter((c) => c[1] === 'w').length, y = S.cas.filter((c) => c[1] === 'c').length; if (w > (this.w || 0)) for (let i = 0; i < 3; i++) this.beep(880, 0.16, 0.12, i * 0.2); else if (y > (this.y || 0)) this.beep(660, 0.3, 0.10); this.w = w; this.y = y; if (S.ap.disc > 2.9) { this.beep(1318, 0.12, 0.12); this.beep(988, 0.14, 0.12, 0.14); }
  }
}
