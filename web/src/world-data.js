/* A made-up training area. x = east, y = north, metres; elevations in metres above sea level. */
export const FT = 0.3048, NM = 1852, KT = 0.514444;
export const clamp = (v, a, b) => (v < a ? a : v > b ? b : v);
export const lerp = (a, b, t) => a + (b - a) * t;
export const smooth = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
export const wrap360 = (d) => ((d % 360) + 360) % 360;
export const wrap180 = (d) => wrap360(d + 180) - 180;
const D = Math.PI / 180;

export const AIRPORTS = [
  { id: 'XSPR', name: 'Spruce Field', x: 0, y: 0, elev: 1480, hdg: 30, len: 8200, wid: 100, com: 119.9, atis: 125.3 },
  { id: 'XBRS', name: 'Brass Basin', x: 15, y: -10, elev: 1250, hdg: 80, len: 9000, wid: 150, com: 120.7, atis: 124.0 },
  { id: 'XCOG', name: 'Cognac Flats', x: -12, y: -13, elev: 1340, hdg: 170, len: 4800, wid: 75, com: 122.8, atis: 118.4 },
  { id: 'XWAL', name: 'Walnut Creek', x: -14, y: 10, elev: 2110, hdg: 90, len: 3900, wid: 60, com: 123.0, atis: 118.7 },
  { id: 'XOAT', name: 'Oat Mesa', x: 9, y: 17, elev: 4830, hdg: 140, len: 5130, wid: 100, com: 123.05, atis: 118.5 },
].map((a) => ({ ...a, x: a.x * NM, y: a.y * NM, elevM: a.elev * FT, lenM: a.len * FT, widM: a.wid * FT }));
export const airport = (id) => AIRPORTS.find((a) => a.id === id);

/* Runway ends: threshold position, landing course, name. */
export function runwayEnds(a) {
  return [a.hdg, a.hdg + 180].map((h) => {
    const s = Math.sin(h * D), c = Math.cos(h * D), n = Math.round(wrap360(h) / 10) || 36;
    return { apt: a, crs: wrap360(h), name: String(n).padStart(2, '0'), x: a.x - (s * a.lenM) / 2, y: a.y - (c * a.lenM) / 2 };
  });
}
const fix = (id, x, y) => ({ id, x: x * NM, y: y * NM });
export const FIXES = [fix('HONEY', 4.5, 6.5), fix('TULIP', 10.5, 3), fix('CEDAR', -6, 5), fix('LARCH', -8, -6), fix('AMBER', 6, 12), fix('MAPLE', 3, -9)];

/* Value noise, the same everywhere so the map, the hills outside and height above ground agree. */
const hash = (i, j) => { let h = Math.imul(i, 374761393) ^ Math.imul(j, 668265263) ^ 0x5bd1e995; h = Math.imul(h ^ (h >>> 13), 1274126177); return ((h ^ (h >>> 16)) >>> 0) / 4294967295; };
function noise(x, y) {
  const i = Math.floor(x), j = Math.floor(y), u = x - i, v = y - j, a = u * u * (3 - 2 * u), b = v * v * (3 - 2 * v);
  return lerp(lerp(hash(i, j), hash(i + 1, j), a), lerp(hash(i, j + 1), hash(i + 1, j + 1), a), b);
}
export function terrain(x, y) {
  const u = x / NM, v = y / NM;
  const big = noise(u / 7.5 + 11.3, v / 7.5 + 4.1), mid = 1 - Math.abs(noise(u / 2.9 + 3.7, v / 2.9 + 9.2) * 2 - 1);
  let h = 1250 + 2100 * smooth(0.42, 0.92, big) + 1500 * mid * mid * smooth(0.35, 0.8, big) + 320 * noise(u * 0.9, v * 0.9) + 110 * noise(u * 2.7, v * 2.7);
  const mx = u - 9, my = v - 17; h = Math.max(h, 4830 - 420 * Math.max(0, Math.hypot(mx, my) - 1.7) ** 1.4 * 3);
  h *= FT;
  for (const a of AIRPORTS) {
    const dx = x - a.x, dy = y - a.y, s = Math.sin(a.hdg * D), c = Math.cos(a.hdg * D);
    const along = Math.max(0, Math.abs(dx * s + dy * c) - a.lenM / 2 - 200), across = Math.max(0, Math.abs(dx * c - dy * s) - 260);
    if (along > 16000 || across > 16000) continue;
    h = Math.min(h, a.elevM + along * 0.021 + Math.max(0, along - 9000) ** 2 * 3e-5 + across * 0.16); h = Math.max(h, a.elevM - along * 0.12 - across * 0.12);
  }
  return h;
}
