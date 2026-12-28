/* Renderer, lights and the two-pass picture: countryside first, then the cockpit over it. */
import { CustomToneMapping, CanvasTexture, CircleGeometry, Color, DirectionalLight, DoubleSide, EquirectangularReflectionMapping, LinearFilter, LinearMipmapLinearFilter, Mesh, MeshBasicMaterial, MeshStandardMaterial, NoToneMapping, PCFShadowMap, PMREMGenerator, PerspectiveCamera, SRGBColorSpace, Scene, ShaderChunk, ShaderMaterial, Texture, Vector2, Vector3, WebGLRenderer } from 'three';
import { LIGHT, bakeLight, build, picture } from './model.js';
import { Outside } from './outside.js';
import { lerp } from './world-data.js';

/* AgX as in Blender, with a little of its "medium high contrast" look put back. */
ShaderChunk.tonemapping_pars_fragment = ShaderChunk.tonemapping_pars_fragment.replace('vec3 CustomToneMapping( vec3 color ) { return color; }', `
vec3 CustomToneMapping( vec3 color ) {
  vec3 c = pow( max( AgXToneMapping( color ), vec3( 0. ) ), vec3( 1. / 2.2 ) );
  c = mix( c, c * c * ( 3. - 2. * c ), .46 ); float l = dot( c, vec3( .2126, .7152, .0722 ) ); c = clamp( mix( vec3( l ), c, 1.10 ), 0., 1. );
  return pow( c, vec3( 2.2 ) );
}`);

const C = (h, k) => new Color(h).multiplyScalar(k);
/* Cabin light by time of day: sky through the windows, reflections, sun patches, wings outside. */
const CABIN = {
  day: { sky: C('#fffaf4', 4.2), fill: C('#fffdf9', 0.19), env: 1.15, sun: C('#fff6ea', 3.3), out: C('#ffffff', 1.5), lamps: 0.10, screen: 1.0, legend: 0.92 },
  dusk: { sky: C('#d8bccb', 1.5), fill: C('#ffd9b8', 0.012), env: 0.42, sun: C('#ff9a4c', 5.5), out: C('#b9a6c4', 0.45), lamps: 1.0, screen: 0.92, legend: 0.55 },
  night: { sky: C('#7f98d8', 0.10), fill: C('#a8b8e0', 0.0), env: 0.03, sun: C('#a9bfe8', 0.05), out: C('#8ea4d8', 0.03), lamps: 1.0, screen: 0.80, legend: 0.10 },
};
/* The reflection picture was taken at outdoor exposure. Lift the cabin in it as much as the live light is lifted, and roll off the windows. */
function brighten(img, K = 11, M = 2.4) {
  const c = document.createElement('canvas'); c.width = img.naturalWidth; c.height = img.naturalHeight; const x = c.getContext('2d'); x.drawImage(img, 0, 0); const d = x.getImageData(0, 0, c.width, c.height), t = new Uint8ClampedArray(256);
  for (let i = 0; i < 256; i++) { const v = i / 255, l = 2 * (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4) * K, o = l / (1 + l / M) / M; t[i] = 255 * (o <= 0.0031308 ? o * 12.92 : 1.055 * o ** (1 / 2.4) - 0.055); }
  for (let i = 0; i < d.data.length; i += 4) { const r = t[d.data[i]], g = t[d.data[i + 1]], b = t[d.data[i + 2]], l = 0.3 * r + 0.59 * g + 0.11 * b; d.data[i] = l + (r - l) * 0.14; d.data[i + 1] = l + (g - l) * 0.14; d.data[i + 2] = l + (b - l) * 0.14; } // satin metal should look silver, not sky blue
  x.putImageData(d, 0, 0); return c;
}
const LAMPS = { task: C('#ffe8cc', 5.2), accent: C('#fff0e0', 6.5), glow: C('#bcd3df', 1.5) };

/* The interiors offered for this airplane: two cabins, three leathers for each, and matching leather or black Alcantara
   on the armrests, yokes and seat bands. The shades are measured from pictures, so they are close rather than exact. */
export const CABINS = {
  grey: { t: 'Grey', suede: '#b7b0a7', skin: '#444547', carpet: '#2a2a2b', with: ['obsidian', 'lunar', 'graphite'] },
  tan: { t: 'Tan', suede: '#c4ae8c', skin: '#8c683f', carpet: '#231d16', with: ['champagne', 'mocha', 'obsidian'] },
};
export const LEATHERS = {
  obsidian: { t: 'Obsidian', hide: '#2b2b2c', thread: '#1c1c1d' }, lunar: { t: 'Lunar', hide: '#c6beb4', thread: '#a59d93' }, graphite: { t: 'Graphite', hide: '#62615f', thread: '#50504e' },
  champagne: { t: 'Champagne', hide: '#dcc69e', thread: '#bda67e' }, mocha: { t: 'Mocha', hide: '#a67d4a', thread: '#87643a' },
};
export const ACCENTS = { alcantara: { t: 'Black Alcantara' }, leather: { t: 'All leather' } };
const ALCANTARA = '#232324', OBSIDIAN = '#29292a';

export class Stage {
  constructor(canvas, { mobile = false } = {}) {
    const r = (this.r = new WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance', stencil: false })); r.autoClear = false; r.toneMapping = CustomToneMapping; r.outputColorSpace = SRGBColorSpace; r.shadowMap.enabled = true; r.shadowMap.type = PCFShadowMap; r.shadowMap.autoUpdate = false;
    this.mobile = mobile; this.scene = new Scene(); this.outside = new Outside(); this.cam = new PerspectiveCamera(60, 1, 0.012, 40); this.far = new PerspectiveCamera(60, 1, 4, 140000); this.now = 'day'; this.mix = { ...CABIN.day, sky: CABIN.day.sky.clone(), sun: CABIN.day.sun.clone(), out: CABIN.day.out.clone(), fill: CABIN.day.fill.clone() };
    const s = (this.sun = new DirectionalLight('#fff', 1)); s.castShadow = true; s.shadow.mapSize.set(mobile ? 1024 : 2048, mobile ? 1024 : 2048); const k = s.shadow.camera; k.left = -1.75; k.right = 1.75; k.top = 1.75; k.bottom = -1.75; k.near = 0.5; k.far = 9; s.shadow.bias = -0.0006; s.shadow.normalBias = 0.004; s.shadow.radius = 2.2; s.target.position.set(0, 0.7, 0.9); this.scene.add(s, s.target); this.lastSun = new Vector3(9, 9, 9);
  }
  async load(raw, probe) {
    const m = (this.model = await build(raw, { aniso: this.mobile ? 4 : 8 })); this.scene.add(m.root); this.nodes = m.nodes;
    const t = new Texture(brighten(await picture(probe))); t.mapping = EquirectangularReflectionMapping; t.colorSpace = SRGBColorSpace; t.needsUpdate = true; const pm = new PMREMGenerator(this.r); this.scene.environment = pm.fromEquirectangular(t).texture; pm.dispose(); t.dispose();
    // who throws shadows, who catches them
    m.root.traverse((o) => { if (!o.isMesh) return; const n = o.name, k = o.userData.mat; o.receiveShadow = !/glass|smoke|legend|screen/.test(k) && !/^(st_ext|ex_)/.test(n); if (/^st_(shell|walls|doors|hood|dash|panel|display|touch|afcs|under|console|armrest|seats|spine|strap|visor|floor|ext)/.test(n) && !/glass|smoke|legend/.test(k) && !/ext_paint_60|steelwing/.test(n)) o.castShadow = true; if (/^(st_l|st_r|bk_|ex_prop)/.test(n)) o.castShadow = n !== 'ex_prop'; o.matrixAutoUpdate = false; o.updateMatrix(); });
    for (const x of Object.values(m.mats)) { x.shadowSide = DoubleSide; const dark = x.name === 'smoke'; if (dark || x.name === 'glass') { Object.assign(x, { transparent: true, opacity: dark ? 0.72 : 0.05, depthWrite: false, roughness: 0.05, metalness: 0 }); x.color.set(dark ? '#0b0e0e' : '#cfe0dc'); x.envMapIntensity = 0.5; } }
    this.nap = {}; for (const x of Object.values(m.mats)) if ((x.name === 'accent' || x.name === 'leather') && x.normalMap) this.nap[x.name] ||= { map: x.normalMap, k: x.normalScale.x, rough: x.roughness };
    this.legendMat = {}; for (const me of m.legends) { me.material = this.legendMat[me.name] = new MeshBasicMaterial({ map: me.material.map, transparent: true, depthWrite: false, toneMapped: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 }); me.renderOrder = 3; }
    // lamps and lit buttons need their own copy of a shared material
    this.glowing = {}; for (const [id, mat] of [['lt_task_l', 'lamp'], ['lt_task_r', 'lamp'], ['lt_task_rl', 'lamp'], ['lt_task_rr', 'lamp'], ['bt_backup', 'redlens'], ['bt_autoland', 'redlens'], ['key_lvl', 'blue']]) m.nodes[id]?.traverse((o) => { if (o.isMesh && o.userData.mat === mat) { o.material = o.material.clone(); bakeLight(o.material); if (mat === 'blue') o.material.emissive.multiplyScalar(0.3); this.glowing[id] = o.material; } });
    this.makeProp(); return m;
  }
  /* A canvas becomes a screen: the picture is added after tone mapping so colours stay exact; the glass still reflects. */
  screen(name, canvas) {
    const t = new CanvasTexture(canvas); t.colorSpace = SRGBColorSpace; t.minFilter = LinearMipmapLinearFilter; t.magFilter = LinearFilter; t.anisotropy = this.mobile ? 4 : 8; t.generateMipmaps = true; const u = { uScr: { value: t }, uOn: { value: 1 } }, m = new MeshStandardMaterial({ color: '#020303', roughness: 0.16, metalness: 0 });
    m.onBeforeCompile = (s) => { Object.assign(s.uniforms, u, { uEnv: LIGHT.uEnv }); s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec2 vS;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvS = uv;'); s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec2 vS; uniform sampler2D uScr; uniform float uOn; uniform float uEnv;').replace('#include <lights_fragment_end>', '#include <lights_fragment_end>\nreflectedLight.directSpecular *= .05; // coated glass: sun on it veils the picture a little').replace('#include <lights_fragment_maps>', 'radiance += getIBLRadiance( geometryViewDir, geometryNormal, .22 ) * uEnv * .55;').replace('#include <dithering_fragment>', '#include <dithering_fragment>\ngl_FragColor.rgb = gl_FragColor.rgb * .75 + sRGBTransferOETF( vec4( texture2D( uScr, vec2( vS.x, 1. - vS.y ) ).rgb, 1. ) ).rgb * uOn;'); };
    m.customProgramCacheKey = () => 'screen'; const me = this.model.screens[name]; me.material = m; me.receiveShadow = false; return { t, u, mesh: me };
  }
  makeProp() { // spinning blur in front of the nose
    const g = new CircleGeometry(0.99, 48), m = new ShaderMaterial({ transparent: true, depthWrite: false, side: DoubleSide, uniforms: { uA: { value: 0 }, uS: { value: 0 }, uC: { value: new Color(1, 1, 1) } }, vertexShader: 'varying vec2 vU; void main(){ vU=position.xy/.99; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }', fragmentShader: 'varying vec2 vU; uniform float uA,uS; uniform vec3 uC; void main(){ float r=length(vU), a=atan(vU.y,vU.x); float s=.55+.45*cos((a-uS)*3.); gl_FragColor=vec4(uC*mix(.05,.75,smoothstep(.93,.96,r)*(1.-smoothstep(.985,1.,r))), uA*(.016+.030*s)*smoothstep(.10,.3,r)*(1.-smoothstep(.80,1.,r)) ); }' });
    const d = (this.disc = new Mesh(g, m)); d.position.set(0, 0.4, -2.115); d.renderOrder = -1; this.scene.add(d);
  }
  /* One interior: colours, and the nap of suede or the grain of leather on the accents. */
  trim(cabin, seats, accent) {
    const c = CABINS[cabin], l = LEATHERS[seats], soft = accent === 'alcantara', n = this.nap[soft ? 'accent' : 'leather'], col = { suede: c.suede, skin: c.skin, carpet: c.carpet, leather: l.hide, perf: l.hide, stitch: l.thread, accent: soft ? ALCANTARA : l.hide, grip: soft ? ALCANTARA : OBSIDIAN };
    for (const x of Object.values(this.model.mats)) { if (col[x.name]) x.color.set(col[x.name]); if (x.name === 'accent' || x.name === 'grip') { x.normalMap = n.map; x.normalScale.setScalar(n.k); x.roughness = n.rough; } }
  }
  setTime(name, k = 1) { this.now = name; this.outside.setTime(name, k); const a = this.mix, b = CABIN[name]; for (const f of ['sky', 'sun', 'out', 'fill']) a[f].lerp(b[f], k); for (const f of ['env', 'lamps', 'screen', 'legend']) a[f] = lerp(a[f], b[f], k); }
  size(w, h, dpr) { this.outside.u.uPx.value = Math.max(1, dpr * 0.9); this.r.setPixelRatio(dpr); this.r.setSize(w, h, false); for (const c of [this.cam, this.far]) c.aspect = w / h; }
  /* task: [front left, front right, rear left, rear right]; accent, glow, legend: 0..1 */
  light(L) {
    const m = this.mix, k = m.lamps; LIGHT.uDay.value.copy(m.sky); LIGHT.uOut.value.copy(m.out); LIGHT.uFill.value.copy(m.fill); LIGHT.uEnv.value = m.env; LIGHT.uTask.value.copy(LAMPS.task).multiplyScalar(k); LIGHT.uWho.value.set(...L.task); LIGHT.uAccent.value.copy(LAMPS.accent).multiplyScalar(k * L.accent); LIGHT.uGlow.value.copy(LAMPS.glow).multiplyScalar(k * L.glow);
    const g = Math.max(m.legend, L.legend * lerp(1, 0.72, this.outside.T.stars)); for (const x of Object.values(this.legendMat)) x.color.setScalar(g);
  }
  /* One side of a cube of scenery in cabin axes, plain linear light, for Blender's world texture. */
  face(i, n) {
    const r = this.r, c = new PerspectiveCamera(90, 1, 4, 140000), d = [[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]][i], pr = r.getPixelRatio(), z = r.getSize(new Vector2()); c.up.set(0, i === 2 || i === 3 ? 0 : 1, i === 2 ? 1 : i === 3 ? -1 : 0); c.lookAt(...d); c.updateMatrixWorld();
    r.setPixelRatio(1); r.setSize(n, n, false); r.toneMapping = NoToneMapping; r.clear(); r.render(this.outside.scene, c); const u = r.domElement.toDataURL('image/jpeg', 0.95); r.toneMapping = CustomToneMapping; r.setPixelRatio(pr); r.setSize(z.x, z.y, false); return u;
  }
  render(cam, A) {
    const d = this.outside.place(A), r = this.r, s = this.sun; s.color.copy(this.mix.sun); s.intensity = 1; s.position.copy(s.target.position).addScaledVector(d, 4.5); if (d.distanceTo(this.lastSun) > 0.012 || this.dirty) { this.lastSun.copy(d); r.shadowMap.needsUpdate = true; this.dirty = false; }
    const f = this.far; f.fov = cam.fov; f.position.copy(cam.position); f.quaternion.copy(cam.quaternion); f.aspect = cam.aspect; if (cam.view) f.view = { ...cam.view }; else f.view = null; f.updateProjectionMatrix();
    r.clear(); r.toneMappingExposure = this.outside.T.exp; r.render(this.outside.scene, f); r.clearDepth(); r.toneMappingExposure = this.lift || 1; r.render(this.scene, cam);
  }
}
