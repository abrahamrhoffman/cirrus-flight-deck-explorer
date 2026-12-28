/* The four displays in one place: what they remember, and how each is drawn. */
import { newPfd } from './pfd.js';
export { SIZE } from './ink.js';
export { SOFT, drawPFD } from './pfd.js';
export { PAGES, drawMFD, eis, planLeft } from './mfd.js';
export { RANGES, map, rangeBy } from './map.js';
export { drawGTC, keypad } from './gtc.js';
export const newDisplays = () => ({ range: 10, pfd: newPfd(), mfd: { page: 'chart', full: 0 }, gtc1: { role: 'mfd', page: 'home', pick: '' }, gtc2: { role: 'com', page: 'com', pick: '' }, ck: { list: 0, i: 0, done: {} }, map: { terrain: 1, airports: 1, fixes: 1 }, entry: '', tune: 'com1', timer: { on: 0, t: 0 }, hits: { gtc1: [], gtc2: [] } });
