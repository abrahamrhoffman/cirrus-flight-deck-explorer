/* Saves what the stills need from the built page: scenery as six square views, the displays at double size,
   where every moving part stands, and the sun's direction. node web/tools/dump.mjs OUT_DIR [set,set] */
import fs from 'node:fs';
import path from 'node:path';
import { open } from '../../tests/browser/lib.mjs';

const SETS = {
  day: { preset: 'cruise', secs: 3, time: 'day' },
  dusk: { preset: 'cruise', secs: 25, time: 'dusk', setup: (S, D) => { D.mfd.page = 'elec'; D.mfd.full = 1; D.gtc1.page = 'sys'; S.kn.accent = 0.8; } },
  night: { preset: 'final', secs: 22, time: 'night', setup: (S, D) => { Object.assign(S.ap, { on: 1, fd: 1, lat: 'GPS', ver: 'GP' }); D.mfd.page = 'engine'; D.range = 5; D.map.terrain = 0; S.kn.accent = 0.9; S.kn.taskL = S.kn.taskR = 0.3; }, each: (S) => { S.lv.power += Math.max(-0.01, Math.min(0.01, (92 - S.ac.ias) * 0.002)); } },
};
const [out = 'data', want] = process.argv.slice(2), p = await open({ w: 1200, h: 800, phone: false });
for (const [name, s] of Object.entries(SETS)) {
  if (want && !want.split(',').includes(name)) continue; const dir = path.join(out, name); fs.mkdirSync(dir, { recursive: true }); fs.rmSync(path.join(dir, 'sky.jpg'), { force: true });
  const meta = await p.evaluate(({ preset, secs, time, setup, each }) => {
    const k = __deck, { S, D, F } = k, run = (src) => src && new Function('S', 'D', `(${src})(S, D)`); shutCards(); F.loadPlan(S); F.preset(S, preset); S.flags = {}; Object.assign(D.mfd, { page: 'chart', full: 0 }); D.pfd.win = 'check'; D.pfd.menu = ''; D.gtc1.page = 'home'; D.gtc2.page = 'com'; D.map.terrain = 1; D.range = 10; S.kn.taskR = 0; const g = k.GUIDES.findIndex((q) => q.key === { cruise: 'lean', final: 'land' }[preset]); D.ck.list = g; D.ck.i = 1; D.ck.done = { [k.GUIDES[g].key + 0]: 1 }; run(setup)?.(S, D); const e = run(each); for (let i = 0; i < secs * 20; i++) { e?.(S, D); fwd(0.05); } k.setMode(time); for (let i = 0; i < 60; i++) { e?.(S, D); fwd(0.05); }
    const poses = Object.fromEntries(Object.entries(k.parts).map(([id, P]) => [id, P.now.slice()])), f = S.flapPos / 100; poses.ex_flap_l = poses.ex_flap_r = [f * 0.62, 0, 0, 0, -f * 0.09, -f * 0.03]; return { poses, sun: k.stage.outside.place(S.ac, true).toArray(), kn: { ...S.kn }, up: { ...S.el.up }, rpm: S.eng.rpm, hdg: S.ac.hdg, time };
  }, { ...s, setup: s.setup?.toString(), each: s.each?.toString() });
  fs.writeFileSync(path.join(dir, 'meta.json'), JSON.stringify(meta)); const save = (file, url) => fs.writeFileSync(path.join(dir, file), Buffer.from(url.split(',')[1], 'base64'));
  for (const d of ['pfd', 'mfd', 'gtc1', 'gtc2']) save(d + '.png', await p.evaluate((d) => __deckDraw(d, 2), d)); for (let f = 0; f < 6; f++) save(`face${f}.jpg`, await p.evaluate((f) => __deckFace(f, 1800), f)); console.log(name, 'saved');
}
await p.close2();
