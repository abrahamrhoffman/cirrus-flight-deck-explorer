/* Turns model/flight-deck.glb into a smaller stream for the page: every number is stored as the difference
   from the one before it, split into byte planes, then gzipped. web/src/model.js reads it back. */
import fs from 'node:fs';
import zlib from 'node:zlib';
import { pathToFileURL } from 'node:url';

const KIND = { 5120: Int8Array, 5121: Uint8Array, 5122: Int16Array, 5123: Uint16Array, 5125: Uint32Array, 5126: Float32Array };
const COMPS = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4 };

export function pack(path) {
  const f = fs.readFileSync(path), n = f.readUInt32LE(12), j = JSON.parse(f.subarray(20, 20 + n)), bin = f.subarray(28 + n);
  const read = (i) => { // one plain array per component
    const a = j.accessors[i], v = j.bufferViews[a.bufferView], T = KIND[a.componentType], c = COMPS[a.type], at = bin.byteOffset + v.byteOffset;
    const step = (v.byteStride || T.BYTES_PER_ELEMENT * c) / T.BYTES_PER_ELEMENT, src = new T(bin.buffer.slice(at, at + v.byteLength));
    return Array.from({ length: c }, (_, q) => T.from({ length: a.count }, (_, k) => src[k * step + q]));
  };
  const S = { pos: [], nor: [], uv: [], day: [], lamp: [], idx: [] };
  const d16 = (a, out) => {
    const lo = Buffer.alloc(a.length), hi = Buffer.alloc(a.length); let p = 0;
    for (let i = 0; i < a.length; i++) { let d = ((a[i] - p) << 16) >> 16; p = a[i]; d = ((d << 1) ^ (d >> 31)) & 0xffff; lo[i] = d & 255; hi[i] = d >> 8; }
    out.push(lo, hi);
  };
  const d8 = (a, out) => { const b = Buffer.alloc(a.length); let p = 0; for (let i = 0; i < a.length; i++) { b[i] = (a[i] - p) & 255; p = a[i]; } out.push(b); };
  const meshes = j.meshes.map((m) => ({ n: m.name, p: m.primitives.map((q) => {
    // vertices in order of first use, so a new vertex is always "the next one"
    const A = q.attributes, I = read(q.indices)[0], P = read(A.POSITION), map = new Int32Array(P[0].length).fill(-1), order = [];
    for (let i = 0; i < I.length; i++) { if (map[I[i]] < 0) { map[I[i]] = order.length; order.push(I[i]); } I[i] = map[I[i]]; }
    const pick = (arrs) => arrs.map((a) => a.constructor.from(order, (k) => a[k])), o = { m: q.material, v: order.length, i: I.length };
    pick(P).forEach((c) => d16(c, S.pos)); pick(read(A.NORMAL)).forEach((c) => d8(c, S.nor));
    if (A.TEXCOORD_0 !== undefined) o.uv = pick(read(A.TEXCOORD_0)).map((c) => {
      let lo = Infinity, hi = -Infinity; for (const x of c) { lo = Math.min(lo, x); hi = Math.max(hi, x); }
      const k = (hi - lo) / 65535 || 1e-9; d16(Uint16Array.from(c, (x) => Math.round((x - lo) / k)), S.uv); return [lo, k];
    });
    if (A._DAY !== undefined) { o.lit = 1; pick(read(A._DAY)).forEach((c) => d8(c, S.day)); pick(read(A._LAMP)).forEach((c) => d8(c, S.lamp)); }
    const pl = [0, 1, 2].map(() => Buffer.alloc(I.length)); let top = 0;
    for (let i = 0; i < I.length; i++) { const c = top - I[i]; if (!c) top++; pl[0][i] = c & 255; pl[1][i] = (c >> 8) & 255; pl[2][i] = c >> 16; }
    S.idx.push(...pl); return o;
  }) }));
  const images = j.images.map((im) => { const v = j.bufferViews[im.bufferView]; return { mime: im.mimeType, d: bin.subarray(v.byteOffset, v.byteOffset + v.byteLength) }; });
  const parts = Object.entries(S).map(([k, v]) => [k, Buffer.concat(v)]);
  const head = Buffer.from(JSON.stringify({ nodes: j.nodes, roots: j.scenes[0].nodes, materials: j.materials, textures: j.textures, meshes, streams: parts.map(([k, b]) => [k, b.length]), images: images.map((i) => [i.mime, i.d.length]) }));
  const len = Buffer.alloc(4); len.writeUInt32LE(head.length);
  const raw = Buffer.concat([len, head, ...parts.map((p) => p[1]), ...images.map((i) => i.d)]);
  return { raw, gz: zlib.gzipSync(raw, { level: 9 }), sizes: Object.fromEntries(parts.map(([k, b]) => [k, zlib.gzipSync(b, { level: 9 }).length])) };
}
if (import.meta.url === pathToFileURL(process.argv[1]).href) { const r = pack(process.argv[2] || 'model/flight-deck.glb'); console.log('raw', r.raw.length, 'gz', r.gz.length, r.sizes); }
