/* Renderer, lights and the two-pass picture: countryside first, then the cockpit over it. */
import { CustomToneMapping, CanvasTexture, CircleGeometry, Color, CylinderGeometry, DirectionalLight, DoubleSide, EquirectangularReflectionMapping, LinearFilter, LinearMipmapLinearFilter, Mesh, MeshBasicMaterial, MeshStandardMaterial, NoToneMapping, PCFShadowMap, PMREMGenerator, PerspectiveCamera, RepeatWrapping, SRGBColorSpace, Scene, ShaderChunk, ShaderMaterial, Texture, Vector2, Vector3, WebGLRenderer } from 'three';
import { LIGHT, bakeLight, build, picture } from './model.js';
import { Outside } from './outside.js';
import { lerp } from './world-data.js';

/* AgX as in Blender, with a little of its "medium high contrast" look put back. */
ShaderChunk.tonemapping_pars_fragment = ShaderChunk.tonemapping_pars_fragment.replace('vec3 CustomToneMapping( vec3 color ) { return color; }', `
vec3 CustomToneMapping( vec3 color ) {
  vec3 c = pow( max( AgXToneMapping( color ), vec3( 0. ) ), vec3( 1. / 2.2 ) );
  c = mix( c, c * c * ( 3. - 2. * c ), .36 ); float l = dot( c, vec3( .2126, .7152, .0722 ) ); c = clamp( mix( vec3( l ), c, 1.10 ), 0., 1. );
  return pow( c, vec3( 2.2 ) );
}`);

const C = (h, k) => new Color(h).multiplyScalar(k);
/* Cabin light by time of day: sky through the windows, reflections, sun patches, wings outside. */
const CABIN = {
  day: { sky: C('#ffeed8', 6.2), env: 1.5, sun: C('#fff0d6', 8), out: C('#ffffff', 1.5), lamps: 0.22, screen: 1.0, legend: 0.92 },
  dusk: { sky: C('#d8bccb', 1.5), env: 0.42, sun: C('#ff9a4c', 5.5), out: C('#b9a6c4', 0.45), lamps: 1.0, screen: 0.92, legend: 0.55 },
  night: { sky: C('#7f98d8', 0.10), env: 0.03, sun: C('#a9bfe8', 0.05), out: C('#8ea4d8', 0.03), lamps: 1.0, screen: 0.80, legend: 0.10 },
};
/* The reflection picture was taken at outdoor exposure. Lift the cabin in it as much as the live light is lifted, and roll off the windows. */
function brighten(img, K = 11, M = 2.4) {
  const c = document.createElement('canvas'); c.width = img.naturalWidth; c.height = img.naturalHeight; const x = c.getContext('2d'); x.drawImage(img, 0, 0); const d = x.getImageData(0, 0, c.width, c.height), t = new Uint8ClampedArray(256);
  for (let i = 0; i < 256; i++) { const v = i / 255, l = 2 * (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4) * K, o = l / (1 + l / M) / M; t[i] = 255 * (o <= 0.0031308 ? o * 12.92 : 1.055 * o ** (1 / 2.4) - 0.055); }
  for (let i = 0; i < d.data.length; i += 4) for (let k = 0; k < 3; k++) d.data[i + k] = t[d.data[i + k]]; x.putImageData(d, 0, 0); return c;
}
const LAMPS = { task: C('#ffd9a6', 5.2), accent: C('#ffcb9c', 9), glow: C('#a9cfe0', 5.0) };

/* Interior schemes. "Spruce" and "Cognac" are this project's own. The others take their names from the options in the
   manufacturer's configurator; the shades are close, not exact. Wood is a tint over the walnut picture. */
export const CABINS = {
  spruce: { t: 'Spruce', spruce: '#1f302b', suede: '#b3a386', carpet: '#26302b', brass: '#b48a4c', wood: [1, 1, 1] },
  tan: { t: 'Tan', spruce: '#57483a', suede: '#c6b593', carpet: '#4a3f33', brass: '#b48a4c', wood: [1.4, 1.26, 1.1] },
  grey: { t: 'Grey', spruce: '#3c4046', suede: '#b3b6ba', carpet: '#34373c', brass: '#a9aeb3', wood: [0.30, 0.58, 1.35] },
};
export const SEATING = {
  cognac: { t: 'Cognac', cognac: '#6b371b', oat: '#c4ae8b' }, obsidian: { t: 'Obsidian', cognac: '#1c1d1f', oat: '#8f9294' },
  lunar: { t: 'Lunar', cognac: '#b9b7b1', oat: '#6d6f72' }, graphite: { t: 'Graphite', cognac: '#4b4e53', oat: '#a9abad' },
};

export class Stage {
  constructor(canvas, { mobile = false } = {}) {
    const r = (this.r = new WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance', stencil: false })); r.autoClear = false; r.toneMapping = CustomToneMapping; r.outputColorSpace = SRGBColorSpace; r.shadowMap.enabled = true; r.shadowMap.type = PCFShadowMap; r.shadowMap.autoUpdate = false;
    this.mobile = mobile; this.scene = new Scene(); this.outside = new Outside(); this.cam = new PerspectiveCamera(60, 1, 0.012, 40); this.far = new PerspectiveCamera(60, 1, 4, 140000); this.now = 'day'; this.mix = { ...CABIN.day, sky: CABIN.day.sky.clone(), sun: CABIN.day.sun.clone(), out: CABIN.day.out.clone() };
    const s = (this.sun = new DirectionalLight('#fff', 1)); s.castShadow = true; s.shadow.mapSize.set(mobile ? 1024 : 2048, mobile ? 1024 : 2048); const k = s.shadow.camera; k.left = -1.75; k.right = 1.75; k.top = 1.75; k.bottom = -1.75; k.near = 0.5; k.far = 9; s.shadow.bias = -0.0006; s.shadow.normalBias = 0.004; s.shadow.radius = 2.2; s.target.position.set(0, 0.7, 0.9); this.scene.add(s, s.target); this.lastSun = new Vector3(9, 9, 9);
  }
  async load(raw, probe) {
    const m = (this.model = await build(raw, { aniso: this.mobile ? 4 : 8 })); this.scene.add(m.root); this.nodes = m.nodes;
    const t = new Texture(brighten(await picture(probe))); t.mapping = EquirectangularReflectionMapping; t.colorSpace = SRGBColorSpace; t.needsUpdate = true; const pm = new PMREMGenerator(this.r); this.scene.environment = pm.fromEquirectangular(t).texture; pm.dispose(); t.dispose();
    // who throws shadows, who catches them
    m.root.traverse((o) => { if (!o.isMesh) return; const n = o.name, k = o.userData.mat; o.receiveShadow = !/glass|legend|screen/.test(k) && !/^(st_ext|ex_)/.test(n); if (/^st_(shell|hood|panel|blade|doors|seat|bench|armrest|console|overhead|floor|trim|ext|bolster|rear|head)/.test(n) && !/glass|legend/.test(k) && !/ext_paint_60|steelwing/.test(n)) { o.castShadow = true; } if (/^(st_l|st_r|bk_|ex_prop)/.test(n)) o.castShadow = n !== 'ex_prop'; o.matrixAutoUpdate = false; o.updateMatrix(); });
    for (const x of Object.values(m.mats)) { x.shadowSide = DoubleSide; if (x.name === 'glass') { Object.assign(x, { transparent: true, opacity: 0.05, depthWrite: false, roughness: 0.05, metalness: 0 }); x.color.set('#cfe0dc'); x.envMapIntensity = 0.5; } if (x.name === 'suede') x.shadowSide = DoubleSide; }
    this.legendMat = {}; for (const me of m.legends) { me.material = this.legendMat[me.name] = new MeshBasicMaterial({ map: me.material.map, transparent: true, depthWrite: false, toneMapped: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 }); me.renderOrder = 3; }
    // lamps and lit buttons need their own copy of a shared material
    this.glowing = {}; for (const [id, mat] of [['lt_task_l', 'lamp'], ['lt_task_r', 'lamp'], ['lt_task_rl', 'lamp'], ['lt_task_rr', 'lamp'], ['bt_backup', 'redlens'], ['bt_autoland', 'redlens'], ['key_lvl', 'blue']]) m.nodes[id]?.traverse((o) => { if (o.isMesh && o.userData.mat === mat) { o.material = o.material.clone(); bakeLight(o.material); if (mat === 'blue') o.material.emissive.multiplyScalar(0.3); this.glowing[id] = o.material; } });
    this.strips = Object.values(m.mats).filter((x) => x.name === 'strip');
    this.makeProp(); this.makeCompass(); return m;
  }
  /* The standby compass card floats: it keeps pointing north while the airplane turns around it. */
  makeCompass() {
    const W = 1440, H = 68, c = document.createElement('canvas'); c.width = W; c.height = H; const x = c.getContext('2d'); x.fillStyle = '#e9dfc8'; x.fillRect(0, 0, W, H); x.fillStyle = '#171310'; x.textAlign = 'center'; x.font = '700 31px B612, sans-serif';
    const text = (t, at) => { x.save(); x.translate(at, 56); x.scale(-1, 1); x.fillText(t, 0, 0); x.restore(); }; for (let d = 0; d < 360; d += 5) x.fillRect(d * 4 - (d % 30 ? 1 : 1.5), 0, d % 30 ? 2 : 3, d % 10 ? 9 : 19); ['N', '3', '6', 'E', '12', '15', 'S', '21', '24', 'W', '30', '33'].forEach((t, i) => { text(t, i * 120); if (!i) text(t, W); });
    const t = (this.card = new CanvasTexture(c)); t.colorSpace = SRGBColorSpace; t.wrapS = RepeatWrapping; t.anisotropy = 4; const g = new CylinderGeometry(0.0169, 0.0169, 0.0168, 40, 1, true, -1.35, 2.7), u = g.attributes.uv; for (let i = 0; i < u.count; i++) u.setX(i, -(u.getX(i) * 2.7 - 1.35) / (2 * Math.PI));
    const k = (this.cardMat = new MeshBasicMaterial({ map: t, toneMapped: false })), me = new Mesh(g, k); me.position.copy(this.model.nodes.st_compass_ivory_60.position); this.scene.add(me);
  }
  /* A canvas becomes a screen: the picture is added after tone mapping so colours stay exact; the glass still reflects. */
  screen(name, canvas) {
    const t = new CanvasTexture(canvas); t.colorSpace = SRGBColorSpace; t.minFilter = LinearMipmapLinearFilter; t.magFilter = LinearFilter; t.anisotropy = this.mobile ? 4 : 8; t.generateMipmaps = true; const u = { uScr: { value: t }, uOn: { value: 1 } }, m = new MeshStandardMaterial({ color: '#020303', roughness: 0.16, metalness: 0 });
    m.onBeforeCompile = (s) => { Object.assign(s.uniforms, u, { uEnv: LIGHT.uEnv }); s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec2 vS;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvS = uv;'); s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec2 vS; uniform sampler2D uScr; uniform float uOn; uniform float uEnv;').replace('#include <lights_fragment_maps>', 'radiance += getIBLRadiance( geometryViewDir, geometryNormal, .22 ) * uEnv * .55;').replace('#include <dithering_fragment>', '#include <dithering_fragment>\ngl_FragColor.rgb = gl_FragColor.rgb * .75 + sRGBTransferOETF( vec4( texture2D( uScr, vec2( vS.x, 1. - vS.y ) ).rgb, 1. ) ).rgb * uOn;'); };
    m.customProgramCacheKey = () => 'screen'; const me = this.model.screens[name]; me.material = m; me.receiveShadow = false; return { t, u, mesh: me };
  }
  makeProp() { // spinning blur in front of the nose
    const g = new CircleGeometry(0.99, 48), m = new ShaderMaterial({ transparent: true, depthWrite: false, side: DoubleSide, uniforms: { uA: { value: 0 }, uS: { value: 0 }, uC: { value: new Color(1, 1, 1) } }, vertexShader: 'varying vec2 vU; void main(){ vU=position.xy/.99; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }', fragmentShader: 'varying vec2 vU; uniform float uA,uS; uniform vec3 uC; void main(){ float r=length(vU), a=atan(vU.y,vU.x); float s=.55+.45*cos((a-uS)*3.); gl_FragColor=vec4(uC*mix(.05,.75,smoothstep(.93,.96,r)*(1.-smoothstep(.985,1.,r))), uA*(.035+.045*s)*smoothstep(.10,.2,r)*(1.+.7*smoothstep(.93,.96,r)*(1.-smoothstep(.985,1.,r)))*(1.-smoothstep(.95,1.,r)) ); }' });
    const d = (this.disc = new Mesh(g, m)); d.position.set(0, 0.5, -2.115); d.renderOrder = -1; this.scene.add(d);
  }
  trim(cabin, seats) { const c = { ...CABINS[cabin], ...SEATING[seats] }; for (const x of Object.values(this.model.mats)) { if (x.name === 'walnut') x.color.setRGB(...c.wood); else if (c[x.name] && x.name !== 'wood') x.color.set(c[x.name]); } }
  setTime(name, k = 1) { this.now = name; this.outside.setTime(name, k); const a = this.mix, b = CABIN[name]; for (const f of ['sky', 'sun', 'out']) a[f].lerp(b[f], k); for (const f of ['env', 'lamps', 'screen', 'legend']) a[f] = lerp(a[f], b[f], k); }
  size(w, h, dpr) { this.outside.u.uPx.value = Math.max(1, dpr * 0.9); this.r.setPixelRatio(dpr); this.r.setSize(w, h, false); for (const c of [this.cam, this.far]) c.aspect = w / h; }
  /* task: [front left, front right, rear left, rear right]; accent, glow, legend: 0..1 */
  light(L) {
    const m = this.mix, k = m.lamps; LIGHT.uDay.value.copy(m.sky); LIGHT.uOut.value.copy(m.out); LIGHT.uEnv.value = m.env; LIGHT.uTask.value.copy(LAMPS.task).multiplyScalar(k); LIGHT.uWho.value.set(...L.task); LIGHT.uAccent.value.copy(LAMPS.accent).multiplyScalar(k * L.accent); LIGHT.uGlow.value.copy(LAMPS.glow).multiplyScalar(k * L.glow);
    const g = Math.max(m.legend, L.legend * lerp(1, 0.72, this.outside.T.stars)); for (const x of Object.values(this.legendMat)) x.color.setScalar(g); this.cardMat.color.setRGB(1, 0.96, 0.88).multiplyScalar(Math.max(m.legend * 0.52, L.legend * 0.30));
  }
  /* One side of a cube of scenery in cabin axes, plain linear light, for Blender's world texture. */
  face(i, n) {
    const r = this.r, c = new PerspectiveCamera(90, 1, 4, 140000), d = [[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]][i], pr = r.getPixelRatio(), z = r.getSize(new Vector2()); c.up.set(0, i === 2 || i === 3 ? 0 : 1, i === 2 ? 1 : i === 3 ? -1 : 0); c.lookAt(...d); c.updateMatrixWorld();
    r.setPixelRatio(1); r.setSize(n, n, false); r.toneMapping = NoToneMapping; r.clear(); r.render(this.outside.scene, c); const u = r.domElement.toDataURL('image/jpeg', 0.95); r.toneMapping = CustomToneMapping; r.setPixelRatio(pr); r.setSize(z.x, z.y, false); return u;
  }
  render(cam, A) {
    this.card.offset.x = A.hdg / 360;
    const d = this.outside.place(A), r = this.r, s = this.sun; s.color.copy(this.mix.sun); s.intensity = 1; s.position.copy(s.target.position).addScaledVector(d, 4.5); if (d.distanceTo(this.lastSun) > 0.012 || this.dirty) { this.lastSun.copy(d); r.shadowMap.needsUpdate = true; this.dirty = false; }
    const f = this.far; f.fov = cam.fov; f.position.copy(cam.position); f.quaternion.copy(cam.quaternion); f.aspect = cam.aspect; if (cam.view) f.view = { ...cam.view }; else f.view = null; f.updateProjectionMatrix();
    r.clear(); r.toneMappingExposure = this.outside.T.exp; r.render(this.outside.scene, f); r.clearDepth(); r.toneMappingExposure = 1; r.render(this.scene, cam);
  }
}
