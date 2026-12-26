// The packed model must come back triangle for triangle.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { pack } from '../web/pack.mjs';
import { decode } from '../web/src/model.js';
import { CONTROLS, ZONES } from '../web/src/cockpit.js';
import { GUIDES } from '../web/src/procedures.js';

const file = new URL('../model/flight-deck.glb', import.meta.url), f = fs.readFileSync(file), n = f.readUInt32LE(12), j = JSON.parse(f.subarray(20, 20 + n)), bin = f.subarray(28 + n);
const T = { 5120: Int8Array, 5121: Uint8Array, 5122: Int16Array, 5123: Uint16Array, 5125: Uint32Array, 5126: Float32Array };
const read = (i) => { const a = j.accessors[i], v = j.bufferViews[a.bufferView], K = T[a.componentType], at = bin.byteOffset + v.byteOffset; return { d: new K(bin.buffer.slice(at, at + v.byteLength)), s: v.byteStride ? v.byteStride / K.BYTES_PER_ELEMENT : { SCALAR: 1, VEC2: 2, VEC3: 3 }[a.type] }; };

test('pack and unpack', () => {
  const head = decode(new Uint8Array(pack(file.pathname).raw)); let tris = 0, off = 0;
  head.meshes.forEach((m, mi) => m.p.forEach((q, pi) => {
    const src = j.meshes[mi].primitives[pi], I = read(src.indices).d, g = q.g, J = g.index.array; assert.equal(J.length, I.length); tris += I.length / 3;
    for (const [name, key] of [['POSITION', 'position'], ['NORMAL', 'normal'], ['_DAY', 'aDay'], ['_LAMP', 'aLamp']]) { if (src.attributes[name] === undefined) continue; const a = read(src.attributes[name]), b = g.attributes[key].array; for (let i = 0; i < I.length; i++) for (let c = 0; c < 3; c++) if (a.d[I[i] * a.s + c] !== b[J[i] * 4 + c]) off++; }
    if (src.attributes.TEXCOORD_0 !== undefined) { const a = read(src.attributes.TEXCOORD_0), b = g.attributes.uv.array; for (let i = 0; i < I.length; i++) for (let c = 0; c < 2; c++) if (Math.abs(a.d[I[i] * a.s + c] - b[J[i] * 2 + c]) > 1e-3 * Math.max(1, Math.abs(a.d[I[i] * a.s + c]))) off++; }
  })); assert.equal(off, 0, 'values that changed'); assert.ok(tris > 300000, `${tris} triangles`);
});
test('every control has a part, a close-up and words', () => {
  const names = new Set(j.nodes.map((x) => x.name)); for (const [id, c] of Object.entries(CONTROLS)) { assert.ok(names.has(id), id + ' is not in the model'); assert.ok(ZONES[c.zone], id + ' has no close-up'); assert.ok(c.t && c.d?.length > 8, id + ' needs a name and a description'); }
  for (const z of Object.values(ZONES)) if (z.at) assert.ok(names.has(z.at), z.at); for (const g of GUIDES) for (const s of g.steps) { assert.ok(!s.zone || ZONES[s.zone], `${g.key}: ${s.zone}`); for (const id of [s.id, s.id2]) assert.ok(!id || CONTROLS[id], `${g.key}: ${id}`); }
});
