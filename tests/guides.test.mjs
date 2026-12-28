// Every guided procedure must be completable with "Do it for me", step by step.
import test from 'node:test';
import assert from 'node:assert/strict';
import * as F from '../web/src/sim.js';
import { GUIDES } from '../web/src/procedures.js';
import { assist, makeU } from '../web/src/assist.js';
const D0 = () => ({ mfd: { page: 'chart', full: 0 }, pfd: { win: 'check' }, vent: { rl: [0, 0] } });
for (const g of GUIDES) test(`guide: ${g.name}`, () => {
  const S = F.create(), U = makeU(S, D0()); F.loadPlan(S); F.preset(S, g.at); for (let i = 0; i < 60; i++) F.step(S, 1 / 30); g.pre?.(S, U); const M = {};
  g.steps.forEach((s, i) => {
    s.pre?.(S, U, M); s.init?.(S, M); U.dwell = 0; const already = s.ok(S, U, M); if (!already) s.go?.(S, U, M); let ok = already; for (let k = 0; k < 30 * 420 && !ok; k++) { U.dwell += 1 / 30; assist(S, 1 / 30, U); F.step(S, 1 / 30); ok = s.ok(S, U, M); }
    assert.ok(ok, `step ${i + 1} "${s.t}" did not finish. ias ${S.ac.ias.toFixed(0)} agl ${S.ac.agl.toFixed(0)} rpm ${S.eng.rpm.toFixed(0)} ${S.ap.lat}/${S.ap.ver} note: ${S.lastNote?.m}`); s.done?.(S, U);
  });
  if (g.key === 'land') assert.ok(F.onRunway(S), 'stopped on the runway');
});
test('no step is already done when its guide starts', () => { for (const g of GUIDES) { const S = F.create(), U = makeU(S, D0()); F.loadPlan(S); F.preset(S, g.at); for (let i = 0; i < 30; i++) F.step(S, 1 / 30); g.pre?.(S, U); const s = g.steps[0], M = {}; s.init?.(S, M); if (g.key === 'runup') continue; assert.ok(!s.ok(S, U, M), `${g.key}: "${s.t}" is already done`); } });
