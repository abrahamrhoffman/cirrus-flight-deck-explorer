/* Everything outside the windows: sky, countryside, runways, clouds. The cabin stays at the origin and the world
   moves around it, which keeps the numbers small and the picture steady. */
import { AdditiveBlending, BackSide, BoxGeometry, BufferAttribute, BufferGeometry, Color, DoubleSide, DynamicDrawUsage, Euler, Group, InstancedBufferAttribute, InstancedMesh, Matrix4, Mesh, PlaneGeometry, Points, Quaternion, Scene, ShaderMaterial, SphereGeometry, Vector3 } from 'three';
import { AIRPORTS, lerp, runwayEnds, terrain } from './world-data.js';
const D = Math.PI / 180, WHEELS = 0.86;            // cabin floor above the ground when parked

/* Colours are linear light. "exp" is the exposure used for the outside picture. */
const c3 = (h, k = 1) => new Color(h).multiplyScalar(k);
export const TIMES = {
  day: { top: c3('#2a68b4', 1), mid: c3('#7db0dd', 1), hor: c3('#dbe6ea', 1), sun: c3('#fff0d2'), sunK: 2.6, amb: c3('#a9c4e2', 0.85), elev: 47, az: 172, exp: 1, glow: 0.5, stars: 0, lights: 0 },
  dusk: { top: c3('#1c2f5e', 0.75), mid: c3('#8a6f8c', 0.75), hor: c3('#ffb06a', 0.95), sun: c3('#ff9c4e'), sunK: 1.5, amb: c3('#6a78a8', 0.42), elev: 7, az: 272, exp: 1, glow: 1.3, stars: 0.12, lights: 0.8 },
  night: { top: c3('#02040a', 1), mid: c3('#060d1c', 1), hor: c3('#122038', 1), sun: c3('#9fb6e0'), sunK: 0.035, amb: c3('#27395e', 0.10), elev: 34, az: 200, exp: 1, glow: 0.02, stars: 1, lights: 1 },
};

const NOISE = `
float h21(vec2 p){ p = fract(p*vec2(.1031,.1130)); p += dot(p, p.yx+33.33); return fract((p.x+p.y)*p.x*7.13); }
float vn(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h21(i),h21(i+vec2(1,0)),f.x), mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x), f.y); }`;
const HAZE = `vec3 sky(vec3 d){ float h=d.y; vec3 c=mix(uHor,uMid,smoothstep(0.,.20,h)); c=mix(c,uTop,smoothstep(.08,.75,h)); return c; }`;

export class Outside {
  constructor() {
    this.scene = new Scene(); this.world = new Group(); this.world.matrixAutoUpdate = false; this.scene.add(this.world);
    this.u = { uTop: { value: new Color() }, uMid: { value: new Color() }, uHor: { value: new Color() }, uSun: { value: new Color() }, uAmb: { value: new Color() }, uDir: { value: new Vector3(0, 1, 0) }, uGlow: { value: 0 }, uStars: { value: 0 }, uLights: { value: 0 }, uEye: { value: new Vector3() }, uTime: { value: 0 }, uHaze: { value: 1 / 42000 }, uPx: { value: 1 } };
    this.sunDir = new Vector3(); this.pose = new Matrix4(); this.q = new Quaternion(); this.e = new Euler(0, 0, 0, 'YXZ'); this.setTime('day', 1);
    this.makeSky(); this.makeGround(); this.makeRunways(); this.makeClouds();
  }
  /* k 0..1 blends from the current look towards the named one */
  setTime(name, k = 1) {
    const a = (this.T ||= { ...TIMES.day, top: TIMES.day.top.clone(), mid: TIMES.day.mid.clone(), hor: TIMES.day.hor.clone(), sun: TIMES.day.sun.clone(), amb: TIMES.day.amb.clone() }), b = TIMES[name], u = this.u;
    for (const f of ['top', 'mid', 'hor', 'sun', 'amb']) a[f].lerp(b[f], k); for (const f of ['sunK', 'elev', 'az', 'exp', 'glow', 'stars', 'lights']) a[f] = lerp(a[f], b[f], k);
    u.uTop.value.copy(a.top); u.uMid.value.copy(a.mid); u.uHor.value.copy(a.hor); u.uSun.value.copy(a.sun).multiplyScalar(a.sunK); u.uAmb.value.copy(a.amb); u.uGlow.value = a.glow; u.uStars.value = a.stars; u.uLights.value = a.lights;
    this.sunDir.set(Math.sin(a.az * D) * Math.cos(a.elev * D), Math.sin(a.elev * D), -Math.cos(a.az * D) * Math.cos(a.elev * D)); u.uDir.value.copy(this.sunDir);
  }
  makeSky() {
    const m = new ShaderMaterial({ uniforms: this.u, side: BackSide, depthWrite: false, depthTest: false, vertexShader: 'varying vec3 vD; void main(){ vD = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.); }',
      fragmentShader: `varying vec3 vD; uniform vec3 uTop,uMid,uHor,uSun,uDir; uniform float uGlow,uStars; ${NOISE} ${HAZE}
      void main(){ vec3 d=normalize(vD); vec3 c=sky(d); float s=max(0.,dot(d,uDir)); c+=uSun*uGlow*(pow(s,6.)*.10+pow(s,60.)*.35+pow(s,900.)*1.6)*smoothstep(-.06,.03,d.y); c+=uSun*smoothstep(.99990,.99996,s)*9.*step(.0,d.y+.02);
        if(uStars>.01 && d.y>0.){ vec3 a=abs(d); vec2 p=(a.x>a.z? d.yz/d.x : d.xy/d.z)*150.; vec2 i=floor(p); float r=h21(i+17.3); vec2 f=fract(p)-.5-(vec2(h21(i+3.1),h21(i+9.7))-.5)*.6; c+=vec3(.85,.92,1.)*uStars*step(.955,r)*smoothstep(.10,.0,length(f))*(.25+(r-.955)*22.)*smoothstep(0.,.25,d.y); }
        gl_FragColor=vec4(c,1.);
#include <tonemapping_fragment>
#include <colorspace_fragment>
      }` });
    m.toneMapped = true; this.sky = new Mesh(new SphereGeometry(100, 40, 24), m); this.sky.frustumCulled = false; this.sky.renderOrder = -10; this.world.add(this.sky);
  }

  /* Three nested grids around the airplane, each finer than the last. */
  makeGround() {
    const N = 144, idx = new Uint32Array(N * N * 6); let k = 0; for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) { const a = j * (N + 1) + i, b = a + 1, c = a + N + 1, d = c + 1; idx.set([a, c, b, b, c, d], k); k += 6; } const index = new BufferAttribute(idx, 1); this.N = N;
    this.levels = [56, 220, 950].map((cell, l) => {
      const g = new BufferGeometry(); g.setIndex(index); for (const [n, s] of [['position', 3], ['normal', 3]]) { const a = new BufferAttribute(new Float32Array((N + 1) * (N + 1) * s), s); a.setUsage(DynamicDrawUsage); g.setAttribute(n, a); }
      const hole = { value: new Vector3(0, 0, 0) }, m = new ShaderMaterial({ uniforms: { ...this.u, uHole: hole }, vertexShader: 'varying vec3 vP, vN; void main(){ vP=position; vN=normal; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }', fragmentShader: GROUND });
      const mesh = new Mesh(g, m); mesh.frustumCulled = false; mesh.renderOrder = -5 + l * 0.1; this.world.add(mesh); return { cell, mesh, hole, cx: NaN, cz: NaN, job: null, h: new Float32Array((N + 3) * (N + 3)) };
    });
  }
  /* Fill a level with heights, a few rows per frame unless told to finish now. */
  refit(L, x, z, now) {
    const { cell } = L, N = this.N, sx = Math.round(x / cell / 8) * 8 * cell, sz = Math.round(z / cell / 8) * 8 * cell; if (!L.job && (Number.isNaN(L.cx) || Math.abs(sx - L.cx) >= 16 * cell || Math.abs(sz - L.cz) >= 16 * cell)) L.job = { sx, sz, r: 0 };
    const J = L.job; if (!J) return; const M = N + 3, half = (N / 2) * cell, H = L.h, rows = now ? M : 5; for (let q = 0; q < rows && J.r < M; q++, J.r++) { const wz = J.sz - half + (J.r - 1) * cell; for (let i = 0; i < M; i++) H[J.r * M + i] = terrain(J.sx - half + (i - 1) * cell, -wz); }
    if (J.r < M) return; const P = L.mesh.geometry.attributes.position, Q = L.mesh.geometry.attributes.normal, p = P.array, n = Q.array; let k = 0;
    for (let j = 0; j <= N; j++) for (let i = 0; i <= N; i++) { const o = (j + 1) * M + i + 1, dx = (H[o - 1] - H[o + 1]) / (2 * cell), dz = (H[o - M] - H[o + M]) / (2 * cell), l = 1 / Math.hypot(dx, 1, dz); p[k] = J.sx - half + i * cell; p[k + 1] = H[o]; p[k + 2] = J.sz - half + j * cell; n[k] = dx * l; n[k + 1] = l; n[k + 2] = dz * l; k += 3; }
    P.needsUpdate = Q.needsUpdate = true; L.cx = J.sx; L.cz = J.sz; L.job = null; this.holes();
  }
  holes() { this.levels.forEach((L, i) => { const f = this.levels[i - 1]; if (f && !Number.isNaN(f.cx)) L.hole.value.set(f.cx, f.cz, (this.N / 2 - 5) * f.cell - L.cell * 0.6); }); }

  makeRunways() {
    const v = [], col = [], quad = (A, l0, l1, a0, a1, y, c) => { const s = Math.sin(A.hdg * D), k = Math.cos(A.hdg * D), P = (l, a) => [A.x + s * l + k * a, A.elevM + y, -(A.y + k * l - s * a)], q = [P(l0, a0), P(l0, a1), P(l1, a1), P(l1, a0)]; for (const i of [0, 1, 2, 0, 2, 3]) { v.push(...q[i]); col.push(...c); } };
    const asphalt = [0.075, 0.078, 0.082], apron = [0.17, 0.17, 0.165], paint = [0.80, 0.80, 0.76], grass = [0.115, 0.165, 0.065];
    const FONT = { 0: ['111', '101', '101', '101', '111'], 1: ['010', '110', '010', '010', '111'], 2: ['111', '001', '111', '100', '111'], 3: ['111', '001', '111', '001', '111'], 4: ['101', '101', '111', '001', '001'], 5: ['111', '100', '111', '001', '111'], 6: ['111', '100', '111', '101', '111'], 7: ['111', '001', '001', '010', '010'], 8: ['111', '101', '111', '101', '111'], 9: ['111', '101', '111', '001', '111'] };
    const lights = [], lcol = [], lamp = (A, l, a, c, y = 0.5) => { const s = Math.sin(A.hdg * D), k = Math.cos(A.hdg * D); lights.push(A.x + s * l + k * a, A.elevM + y, -(A.y + k * l - s * a)); lcol.push(...c); }; const boxes = [];
    for (const A of AIRPORTS) {
      const L = A.lenM / 2, W = A.widM / 2; quad(A, -L - 90, L + 90, -W - 45, W + 45, 0.06, grass); quad(A, -L, L, -W, W, 0.16, asphalt); const y = 0.24, big = A.wid >= 100;
      quad(A, -L + 3, L - 3, -W + 0.6, -W + 1.5, y, paint); quad(A, -L + 3, L - 3, W - 1.5, W - 0.6, y, paint); for (let l = -L + 105; l < L - 130; l += 61) quad(A, l, l + 36, -0.45, 0.45, y, paint);
      runwayEnds(A).forEach((r, e) => { const S = e ? -1 : 1, q = (l0, l1, a0, a1, c = paint) => quad(A, S * (-L + l0), S * (-L + l1), S * a0, S * a1, y, c); const n = big ? 6 : 4, w = (W - 2.4) / n; for (let i = 0; i < n; i++) for (const m of [-1, 1]) q(6, 51, m * (1.2 + i * w), m * (1.2 + i * w + w * 0.55)); if (A.len > 4500) for (const m of [-1, 1]) q(305, 350, m * W * 0.36, m * W * 0.62);
        [...r.name].forEach((ch, i) => FONT[ch].forEach((row, j) => [...row].forEach((b, x) => { if (b === '1') { const a = (i ? 1.4 : -7.4) + x * 2, l = 62 + (4 - j) * 3.6; q(l, l + 3.6, a, a + 2); } })));
        for (let i = -4; i <= 4; i++) lamp(A, S * (-L - 2), (i / 4) * W, [0.2, 1, 0.45]); for (let i = 0; i < 4; i++) lamp(A, S * (-L + 330), S * (-W - 14 - i * 7), [1, 0.9, 0.8], 0.6 + i * 0.001); if (big) for (let l = 60; l <= 720; l += 60) for (const a of [-3, 0, 3]) lamp(A, S * (-L - l), a, [1, 0.92, 0.8]); });
      for (let l = -L; l <= L; l += 61) for (const m of [-1, 1]) lamp(A, l, m * (W + 2), L - Math.abs(l) < 600 ? [1, 0.75, 0.3] : [1, 0.93, 0.8]);
      const t = 165; quad(A, -L * 0.985, L * 0.985, t - 6, t + 6, 0.14, asphalt); for (const l of [-L * 0.96, -L * 0.45, 0, L * 0.45, L * 0.96]) quad(A, l - 6, l + 6, W, t, 0.13, asphalt); quad(A, -L * 0.98, -L * 0.98 + 260, t + 6, t + 95, 0.15, apron); quad(A, -L * 0.985, L * 0.985, t - 0.12, t + 0.12, 0.2, [0.62, 0.45, 0.06]);
      const s = Math.sin(A.hdg * D), k = Math.cos(A.hdg * D); for (let i = 0; i < 5; i++) { const l = -L * 0.98 + 30 + i * 48, a = t + 122; boxes.push([A.x + s * l + k * a, A.elevM, -(A.y + k * l - s * a), A.hdg, 34, 7 + (i % 3) * 1.6, 26, i]); }
    }
    const g = new BufferGeometry(); g.setAttribute('position', new BufferAttribute(new Float32Array(v), 3)); g.setAttribute('aCol', new BufferAttribute(new Float32Array(col), 3));
    const lit = `gl_FragColor=vec4(c,1.);
#include <tonemapping_fragment>
#include <colorspace_fragment>`;
    const m = new ShaderMaterial({ uniforms: this.u, side: DoubleSide, polygonOffset: true, polygonOffsetFactor: -6, polygonOffsetUnits: -60, vertexShader: 'attribute vec3 aCol; varying vec3 vC, vP; void main(){ vC=aCol; vP=position; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }', fragmentShader: `varying vec3 vC,vP; uniform vec3 uTop,uMid,uHor,uSun,uAmb,uDir,uEye; uniform float uHaze; ${NOISE} ${HAZE} void main(){ vec3 r=vP-uEye; float d=length(r); vec3 c=vC*(.86+.28*vn(vP.xz*.35)*smoothstep(900.,60.,d)+.0)*(uAmb+uSun*max(0.,uDir.y)); c=mix(c,sky(vec3(r.x,abs(r.y)*.2,r.z)/d),1.-exp(-d*uHaze*.8)); ${lit} }` });
    const rw = new Mesh(g, m); rw.frustumCulled = false; rw.renderOrder = -3; this.world.add(rw);
    const box = new BoxGeometry(1, 1, 1); box.translate(0, 0.5, 0); const inst = new InstancedMesh(box, new ShaderMaterial({ uniforms: this.u, vertexShader: 'varying vec3 vN,vP; varying float vI; void main(){ vec4 w=instanceMatrix*vec4(position,1.); vP=w.xyz; vN=normalize(mat3(instanceMatrix)*normal); vI=float(gl_InstanceID); gl_Position=projectionMatrix*modelViewMatrix*w; }', fragmentShader: `varying vec3 vN,vP; varying float vI; uniform vec3 uTop,uMid,uHor,uSun,uAmb,uDir,uEye; uniform float uHaze; ${HAZE} void main(){ vec3 b=mod(vI,3.)<1.?vec3(.52,.50,.45):mod(vI,3.)<2.?vec3(.16,.24,.21):vec3(.40,.27,.19); vec3 c=b*(uAmb*(.6+.4*vN.y)+uSun*max(0.,dot(normalize(vN),uDir))); vec3 r=vP-uEye; float d=length(r); c=mix(c,sky(vec3(r.x,abs(r.y)*.2,r.z)/d),1.-exp(-d*uHaze)); ${lit} }` }), boxes.length);
    const M = new Matrix4(), Q = new Quaternion(); boxes.forEach(([x, y, z, h, a, b, c], i) => { Q.setFromAxisAngle(new Vector3(0, 1, 0), -h * D); M.compose(new Vector3(x, y, z), Q, new Vector3(c, b, a)); inst.setMatrixAt(i, M); }); inst.frustumCulled = false; this.world.add(inst);
    const lg = new BufferGeometry(); lg.setAttribute('position', new BufferAttribute(new Float32Array(lights), 3)); lg.setAttribute('aCol', new BufferAttribute(new Float32Array(lcol), 3));
    const pts = new Points(lg, new ShaderMaterial({ uniforms: this.u, transparent: true, depthWrite: false, blending: AdditiveBlending, vertexShader: 'attribute vec3 aCol; varying vec3 vC; uniform vec3 uEye; uniform float uLights,uPx; void main(){ vC=aCol; float d=distance(position,uEye); vC*=uLights*2.4*clamp(1.8-d/20000.,0.,1.); gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); gl_PointSize=uPx*clamp(2.6+1500./d,2.6,11.); }', fragmentShader: 'varying vec3 vC; void main(){ float r=length(gl_PointCoord-.5)*2.; gl_FragColor=vec4(vC*smoothstep(1.,.15,r),1.); }' })); pts.frustumCulled = false; pts.renderOrder = 2; this.lamps = pts; this.world.add(pts);
  }
  makeClouds() {
    let s = 9; const rnd = () => ((s = (s * 16807) % 2147483647) / 2147483647), P = [], I = []; for (let i = 0; i < 74; i++) { const x = (rnd() - 0.5) * 92000, y = 2650 + rnd() * 500, z = (rnd() - 0.5) * 92000, n = 5 + Math.floor(rnd() * 6), w = 500 + rnd() * 900; for (let k = 0; k < n; k++) { const a = (k / n - 0.5) * 2; P.push(x + a * w * 1.5 + (rnd() - 0.5) * 300, y + (1 - a * a) * w * 0.34 * rnd() + w * 0.12, z + (rnd() - 0.5) * w * 1.1); I.push(w * (0.75 + rnd() * 0.55) * (1 - Math.abs(a) * 0.35), rnd()); } }
    const g = new PlaneGeometry(1, 1), n = P.length / 3; g.setAttribute('aPos', new InstancedBufferAttribute(new Float32Array(P), 3)); g.setAttribute('aI', new InstancedBufferAttribute(new Float32Array(I), 2));
    const m = new ShaderMaterial({ uniforms: this.u, transparent: true, depthWrite: false, side: DoubleSide, vertexShader: 'attribute vec3 aPos; attribute vec2 aI; varying vec2 vU; varying float vR,vD; varying vec3 vDir; uniform vec3 uEye; void main(){ vU=position.xy; vR=aI.y; vec3 f=aPos-uEye; float d=length(f); vD=d; vDir=f/d; vec3 r=normalize(cross(vec3(0,1,0),f)), u=normalize(cross(f,r)); u.y=abs(u.y); gl_Position=projectionMatrix*modelViewMatrix*vec4(aPos+(r*position.x*2.2+u*position.y*1.15)*aI.x,1.); }',
      fragmentShader: `varying vec2 vU; varying float vR,vD; varying vec3 vDir; uniform vec3 uTop,uMid,uHor,uSun,uAmb,uDir; uniform float uHaze; ${NOISE} ${HAZE} void main(){ float r=length(vU*vec2(1.,1.15))*2.; float n=vn(vU*4.+vR*40.)*.6+vn(vU*9.+vR*70.)*.4; float a=smoothstep(1.,.25,r+(n-.5)*.75)*.85; a*=smoothstep(700.,2600.,vD); if(a<.01) discard; float up=clamp(vU.y+.5+(n-.5)*.4,0.,1.); vec3 c=mix(uAmb*1.05,uAmb*1.05+uSun*.62,smoothstep(.15,.85,up)); c+=uSun*pow(max(0.,dot(vDir,uDir)),8.)*.35*(1.-a); c=mix(c,sky(vec3(vDir.x,abs(vDir.y),vDir.z)),1.-exp(-vD*uHaze*.85)); gl_FragColor=vec4(c,a);
#include <tonemapping_fragment>
#include <colorspace_fragment>
      }` });
    const mesh = new InstancedMesh(g, m, n); const M = new Matrix4(); for (let i = 0; i < n; i++) mesh.setMatrixAt(i, M); mesh.frustumCulled = false; mesh.renderOrder = 1; this.clouds = mesh; this.cp = P; this.world.add(mesh);
  }
  /* Place the world for the airplane's position and attitude. Returns the sun direction in cabin axes. */
  place(A, now) {
    const e = this.u.uEye.value.set(A.x, A.z + WHEELS + 1, -A.y); this.e.set(A.pitch, -A.hdg * D, -A.bank * D); this.q.setFromEuler(this.e);
    this.pose.compose(new Vector3(A.x, A.z + WHEELS, -A.y), this.q, new Vector3(1, 1, 1)); this.world.matrix.copy(this.pose).invert(); this.world.matrixWorldNeedsUpdate = true; this.sky.position.copy(e);
    this.levels.forEach((L) => this.refit(L, A.x, -A.y, now)); return this.sunDir.clone().applyQuaternion(this.q.clone().invert());
  }
  /* Far clouds first, so nearer ones cover them. */
  sortClouds() { const e = this.u.uEye.value, P = this.cp, n = P.length / 3, a = this.clouds.geometry.attributes, o = (this.co ||= { p: a.aPos.array.slice(), i: a.aI.array.slice(), k: Array.from({ length: n }, (_, i) => i) }); o.k.sort((x, y) => (o.p[y * 3] - e.x) ** 2 + (o.p[y * 3 + 2] - e.z) ** 2 - (o.p[x * 3] - e.x) ** 2 - (o.p[x * 3 + 2] - e.z) ** 2); o.k.forEach((s, i) => { a.aPos.array.set(o.p.subarray(s * 3, s * 3 + 3), i * 3); a.aI.array.set(o.i.subarray(s * 2, s * 2 + 2), i * 2); }); a.aPos.needsUpdate = a.aI.needsUpdate = true; }
}

const GROUND = `varying vec3 vP, vN; uniform vec3 uTop,uMid,uHor,uSun,uAmb,uDir,uEye,uHole; uniform float uHaze,uLights; ${NOISE} ${HAZE}
void main(){
  if(uHole.z>0. && abs(vP.x-uHole.x)<uHole.z && abs(vP.z-uHole.y)<uHole.z) discard;
  vec3 r=vP-uEye; float d=length(r); vec2 p=vP.xz; float n1=vn(p/2600.), n2=vn(p/640.+7.), n3=vn(p/90.+3.), n4=vn(p/19.), near=smoothstep(5200.,500.,d), slope=1.-vN.y;
  // patchwork of fields, turned a little from district to district
  vec2 di=floor(p/7400.); float t=(h21(di+5.)-.5)*1.1, cs=cos(t), sn=sin(t); vec2 q=mat2(cs,-sn,sn,cs)*p/vec2(520.,330.); float row=floor(q.y); q.x+=h21(vec2(row,di.x))*3.; vec2 ci=floor(q), cf=fract(q); float k=h21(ci+di*13.), px=length(fwidth(q));
  vec3 a=vec3(.128,.165,.055), b=vec3(.235,.205,.088), e=vec3(.075,.110,.040), g=vec3(.165,.115,.066), h=vec3(.30,.265,.14);
  vec3 f=k<.30?a:k<.50?b:k<.72?e:k<.86?g:h; f*=.86+.3*h21(ci+3.); f*=1.+.16*sin((k<.5?q.x*520.:q.y*330.)*.62)*smoothstep(1500.,250.,d); vec3 mean=vec3(.150,.155,.066); float edge=min(min(cf.x,1.-cf.x)*520.,min(cf.y,1.-cf.y)*330.); f=mix(f,vec3(.045,.066,.026),smoothstep(9.,3.,edge)*(1.-smoothstep(.02,.09,px))*.85); f=mix(f,mean,smoothstep(.25,1.3,px));
  float wood=smoothstep(.50,.60,n1*.55+n2*.45+slope*1.6); vec3 tree=mix(vec3(.030,.052,.022),vec3(.068,.092,.036),n3*.7+n4*.3*near); f=mix(f,tree,wood);
  float hi=smoothstep(760.,1240.,vP.y+n2*160.); vec3 moor=mix(vec3(.150,.135,.070),vec3(.105,.098,.058),n3); f=mix(f,moor,hi*(1.-wood*.6)); f=mix(f,mix(vec3(.150,.135,.108),vec3(.105,.095,.078),n3),smoothstep(.10,.26,slope+hi*.05)); f*=.88+.24*mix(.5,n4,near);
  // a few lanes and, after dark, farm lights
  float lane=abs(fract(p.x/3700.+.12*sin(p.y/2100.))-.5)*3700., lan2=abs(fract(p.y/4300.+.10*sin(p.x/1800.))-.5)*4300.; f=mix(f,vec3(.30,.285,.25),smoothstep(6.5,3.5,min(lane,lan2))*(1.-smoothstep(3000.,9000.,d))*(1.-hi)*.8);
  vec3 N=normalize(vN+vec3(n3-.5,0.,n4-.5)*.16*near); vec3 c=f*(uAmb*(.65+.35*N.y)+uSun*max(0.,dot(N,uDir)));
  if(uLights>.02){ vec2 l=p/310.; vec2 li=floor(l); vec2 lf=fract(l)-.5-(vec2(h21(li),h21(li+4.))-.5)*.7; float town=smoothstep(.62,.80,vn(p/4100.+2.)); float on=step(.955-.42*town,h21(li+8.)); float w=max(6./310.,d*.0017/310.); c+=mix(vec3(1.,.70,.36),vec3(1.,.90,.74),h21(li+2.))*on*smoothstep(w,0.,length(lf))*uLights*(1.-hi*.8)*2.2*smoothstep(38000.,9000.,d); }
  c=mix(c,sky(vec3(r.x,abs(r.y)*.12,r.z)/d),1.-exp(-pow(d*uHaze,1.25))); gl_FragColor=vec4(c,1.);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;
