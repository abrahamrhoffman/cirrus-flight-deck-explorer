/* Reads the packed cockpit and builds three.js objects. Light from the sky, the lamps and the displays was
   computed in Blender and sits in the vertices, so it costs nothing to draw and can still be dimmed. */
import { BufferAttribute, BufferGeometry, Color, Group, Matrix4, Mesh, MeshStandardMaterial, RepeatWrapping, SRGBColorSpace, Texture, LinearMipmapLinearFilter, Vector4 } from 'three';

/* Shared uniforms: strength and colour of each baked light group, and how strongly surroundings reflect. */
export const LIGHT = { uDay: { value: new Color(1, 1, 1) }, uTask: { value: new Color(0, 0, 0) }, uWho: { value: new Vector4(0, 0, 0, 0) }, uAccent: { value: new Color(0, 0, 0) }, uGlow: { value: new Color(0, 0, 0) }, uEnv: { value: 1 }, uOut: { value: new Color(1, 1, 1) }, uFill: { value: new Color(0, 0, 0) } };

export async function gunzip(bytes) {
  if (typeof DecompressionStream === 'undefined') throw new Error('This browser is too old to unpack the model. Update it and try again.');
  return new Uint8Array(await new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer());
}

export function decode(raw) {
  const len = new DataView(raw.buffer, raw.byteOffset).getUint32(0, true), head = JSON.parse(new TextDecoder().decode(raw.subarray(4, 4 + len))); let at = 4 + len; const S = {};
  for (const [k, n] of head.streams) { S[k] = { b: raw.subarray(at, at + n), p: 0 }; at += n; }
  head.imgs = head.images.map(([mime, n]) => { const d = raw.subarray(at, at + n); at += n; return new Blob([d], { type: mime }); });
  // four values per vertex keep GPUs happy: the last one is padding
  const u16 = (s, n, out, c, st, map) => { const b = s.b, lo = s.p, hi = lo + n; let p = 0; for (let i = 0; i < n; i++) { const z = b[lo + i] | (b[hi + i] << 8); p += (z >> 1) ^ -(z & 1); out[i * st + c] = map ? map(p & 0xffff) : p; } s.p += 2 * n; };
  const u8 = (s, n, out, c, st) => { const b = s.b, o = s.p; let p = 0; for (let i = 0; i < n; i++) { p = (p + b[o + i]) & 255; out[i * st + c] = p; } s.p += n; };
  for (const m of head.meshes) for (const q of m.p) {
    const g = (q.g = new BufferGeometry()), pos = new Int16Array(q.v * 4), nor = new Int8Array(q.v * 4); for (let c = 0; c < 3; c++) u16(S.pos, q.v, pos, c, 4); const nu = new Uint8Array(nor.buffer); for (let c = 0; c < 3; c++) u8(S.nor, q.v, nu, c, 4);
    g.setAttribute('position', new BufferAttribute(pos, 4, true)); g.setAttribute('normal', new BufferAttribute(nor, 4, true));
    if (q.uv) { const uv = new Float32Array(q.v * 2); q.uv.forEach(([lo, k], c) => u16(S.uv, q.v, uv, c, 2, (x) => lo + x * k)); g.setAttribute('uv', new BufferAttribute(uv, 2)); }
    if (q.lit) { const d = new Uint8Array(q.v * 4), l = new Uint8Array(q.v * 4); for (let c = 0; c < 3; c++) u8(S.day, q.v, d, c, 4); for (let c = 0; c < 3; c++) u8(S.lamp, q.v, l, c, 4); g.setAttribute('aDay', new BufferAttribute(d, 4, true)); g.setAttribute('aLamp', new BufferAttribute(l, 4, true)); }
    const ix = q.v < 65536 ? new Uint16Array(q.i) : new Uint32Array(q.i), b = S.idx.b, o = S.idx.p, n = q.i; let top = 0; for (let i = 0; i < n; i++) { const c = b[o + i] | (b[o + n + i] << 8) | (b[o + 2 * n + i] << 16); ix[i] = top - c; if (!c) top++; } S.idx.p += 3 * n; g.setIndex(new BufferAttribute(ix, 1));
  }
  return head;
}
/* Adds the baked light in place of the environment's diffuse part. */
export function bakeLight(m, outside) {
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, LIGHT); if (outside) s.uniforms.uDay = LIGHT.uOut;
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 aDay; attribute vec4 aLamp; varying vec3 vDay; varying vec3 vLamp; varying vec3 vAt; uniform vec4 uWho;').replace('#include <begin_vertex>', `#include <begin_vertex>
      vDay = aDay.rgb * aDay.rgb * 2.0; vDay = mix( vec3( dot( vDay, vec3( .30, .59, .11 ) ) ), vDay, .14 ); /* the eye adapts to blue skylight */ vLamp = aLamp.rgb * aLamp.rgb; vec3 wp = ( modelMatrix * vec4( position, 1. ) ).xyz; vAt = wp; float sx = smoothstep( -.10, .10, wp.x ), sz = smoothstep( .84, 1.16, wp.z );
      vLamp.r *= mix( mix( uWho.x, uWho.y, sx ), mix( uWho.z, uWho.w, sx ), sz );   // four task lights share one baked channel`);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vDay; varying vec3 vLamp; varying vec3 vAt; uniform vec3 uFill; uniform vec3 uDay; uniform vec3 uTask; uniform vec3 uAccent; uniform vec3 uGlow; uniform float uEnv;')
      .replace('#include <lights_fragment_maps>', `vec3 baked = ( vDay + .062 ) * uDay + vLamp.r * uTask + vLamp.g * uAccent + vLamp.b * uGlow; ${outside ? '' : `
      // soft fill from behind the seats, as bright headliner and rear windows give: lifts faces turned towards the cabin, less in corners
      vec3 wn = inverseTransformDirection( geometryNormal, viewMatrix ); float near = clamp( .46 + 4. * dot( vDay, vec3( .333 ) ), 0., 1. ), turn = .5 + .5 * dot( wn, vec3( 0., .447, .894 ) ); baked += uFill * turn * turn * near;`} irradiance += baked * PI;
      float metal = metalnessFactor; // metals live off reflections; leather and plastic only get a sheen
      vec3 around = getIBLRadiance( geometryViewDir, geometryNormal, material.roughness ); around *= mix( 1., .42 + 1.9 * dot( around, vec3( .333 ) ), metal );
      radiance += around * uEnv * mix( clamp( dot( vDay, vec3( 3. ) ) + .06, 0., 1. ) * .55, .24 + 1.0 * clamp( dot( vDay, vec3( 3. ) ), 0., 1. ), metal ) + baked * mix( .12 + .40 * material.roughness, .8, metal );${outside ? '' : `
      vec3 toLamp = normalize( vec3( 0., 1.30, .80 ) - vAt ), glint = reflect( normalize( vAt - cameraPosition ), wn ); radiance += uFill * near * 7. * pow( max( dot( glint, toLamp ), 0. ), mix( 90., 3., material.roughness ) );`}`);
  };
  m.customProgramCacheKey = () => (outside ? 'baked-out' : 'baked');
  return m;
}

/* An <img> behaves the same everywhere: no surprise flips, premultiplied alpha or colour conversion. */
export async function picture(blob) { const i = new Image(), u = URL.createObjectURL(blob); i.src = u; await i.decode(); URL.revokeObjectURL(u); return i; }
async function textures(head, aniso) {
  return Promise.all(head.textures.map(async (t) => { const x = new Texture(await picture(head.imgs[t.source])); x.flipY = false; x.wrapS = x.wrapT = RepeatWrapping; x.minFilter = LinearMipmapLinearFilter; x.anisotropy = aniso; x.needsUpdate = true; return x; }));
}

/* Returns { root, nodes: name -> Object3D, screens, legends }. */
export async function build(raw, { aniso = 4 } = {}) {
  const head = decode(raw), tex = await textures(head, aniso), used = new Map(), screens = {}, legends = [];
  const texture = (ref, srgb) => { const k = ref.index + (srgb ? 's' : 'l') + JSON.stringify(ref.extensions || 0); if (!used.has(k)) { const t = tex[ref.index].clone(), x = ref.extensions?.KHR_texture_transform; if (srgb) t.colorSpace = SRGBColorSpace; if (x) t.repeat.set(...x.scale); t.needsUpdate = true; used.set(k, t); } return used.get(k); };
  const mats = {}, material = (i, lit, ext) => {
    const key = i + (lit ? 'L' : '') + (ext ? 'X' : ''); if (mats[key]) return mats[key]; const d = head.materials[i], p = d.pbrMetallicRoughness || {}, m = new MeshStandardMaterial({ name: d.name, roughness: p.roughnessFactor ?? 1, metalness: p.metallicFactor ?? 1 });
    if (p.baseColorFactor) m.color.setRGB(...p.baseColorFactor.slice(0, 3)); if (p.baseColorTexture) m.map = texture(p.baseColorTexture, true); if (d.normalTexture) { m.normalMap = texture(d.normalTexture); m.normalScale.setScalar(d.normalTexture.scale ?? 1); } if (d.emissiveFactor) m.emissive.setRGB(...d.emissiveFactor);
    if (lit) bakeLight(m, ext); return (mats[key] = m);
  };
  const nodes = {}, make = (i) => {
    const n = head.nodes[i], mesh = n.mesh !== undefined ? head.meshes[n.mesh] : null, o = new Group(); o.name = n.name;
    if (n.matrix) { new Matrix4().fromArray(n.matrix).decompose(o.position, o.quaternion, o.scale); o.userData.home = { p: o.position.clone(), q: o.quaternion.clone() }; o.userData.kind = n.extras?.kind; nodes[n.name] = o; }
    if (n.translation) o.position.fromArray(n.translation); if (n.scale) o.scale.fromArray(n.scale);
    if (mesh) { const ext = /^(st_ext|ex_)/.test(mesh.n); for (const q of mesh.p) { const mt = head.materials[q.m], me = new Mesh(q.g, material(q.m, q.lit, ext)); me.name = mesh.n; me.userData.mat = mt.name; q.g.boundingSphere = null; q.g.computeBoundingSphere(); q.g.computeBoundingBox(); if (mt.name === 'legend') legends.push(me); if (mt.name.startsWith('screen_')) screens[mt.name.slice(7)] = me; o.add(me); } if (!n.matrix && !n.name.endsWith('_mesh')) nodes[n.name] = o; }
    for (const c of n.children || []) o.add(make(c)); return o;
  };
  const root = new Group(); head.roots.forEach((r) => root.add(make(r))); root.updateMatrixWorld(true);
  return { root, nodes, screens, legends, mats };
}
