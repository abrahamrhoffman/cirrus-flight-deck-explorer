/* Every control in the cabin: what it is called, what it does, how it moves and how it is worked.
   kind: toggle | choice | dial | push | stick | pedal | hat | vent | screen
   pose(S, D) gives [rotX, rotY, rotZ, moveX, moveY, moveZ] in the part's own axes (x right, y up the panel, z out). */
import { clamp, lerp } from './world-data.js';
import { BREAKERS, MAGS, disconnect, pitchWheel, note } from './sim.js';
import { GUIDES } from './procedures.js';
import { PAGES, RANGES, keypad, rangeBy } from './avionics.js';

const TURN = 2.36, pct = (v) => Math.round(v * 100) + '%', dimmer = (v) => [0, 0, lerp(TURN, -TURN, v)];
const rocker = (v) => [v ? -0.19 : 0.19], press = (S, id) => (S.held === id ? [0, 0, 0, 0, 0, -0.0016] : [0, 0, 0, 0, 0, 0]);
const sw = (t, zone, k, d, opts = ['Off', 'On']) => ({ t, zone, kind: 'toggle', d, opts, get: (S) => S.sw[k], set: (S, v) => (S.sw[k] = v), pose: (S) => rocker(S.sw[k]) });
const dim = (t, zone, k, d) => ({ t, zone, kind: 'dial', d, min: 0, max: 1, step: 0.1, fmt: pct, get: (S) => S.kn[k], set: (S, v) => (S.kn[k] = v), pose: (S) => dimmer(S.kn[k]) });
const push = (t, zone, d, f, o) => ({ t, zone, kind: 'push', d, press: f, ...o });
const COM = (S, D, big, n) => { const C = S.com, k = { com1: 'stb1', com2: 'stb2', nav1: 'nstb1' }[D.tune] || 'stb1', nav = k === 'nstb1'; C[k] = nav ? clamp(Math.round((C[k] + (big ? n : n * 0.05)) * 100) / 100, 108, 117.95) : clamp(Math.round((C[k] + (big ? n : n * 0.025)) * 1000) / 1000, 118, 136.975); };
export const swapCom = (S, D) => { const C = S.com, [a, b] = { com1: ['act1', 'stb1'], com2: ['act2', 'stb2'], nav1: ['nav1', 'nstb1'] }[D.tune] || ['act1', 'stb1']; [C[a], C[b]] = [C[b], C[a]]; };
const page = (D, n) => { const i = PAGES.findIndex((p) => p[0] === D.mfd.page); D.mfd.page = PAGES[(i + n + PAGES.length) % PAGES.length][0]; D.mfd.full = D.mfd.page === 'elec' ? 1 : 0; }, deg = Math.PI / 180;
const com = (D, n) => D['gtc' + n].page === 'com';
const GO = (p, role) => (n) => (S, U) => { const g = U.D['gtc' + n]; g.page = p; g.role = role; };

const C = {
  /* ---- switch row */
  sw_bat2: sw('BAT 2', 'switches', 'bat2', 'Small battery. Feeds only the essential buses: primary display, touch controllers, one radio.'),
  sw_bat1: sw('BAT 1', 'switches', 'bat1', 'Main battery. Feeds every bus and turns the starter.'),
  sw_alt1: sw('ALT 1', 'switches', 'alt1', '100 amps at 27.7 volts. Needs BAT 1 on and the engine turning.'),
  sw_alt2: sw('ALT 2', 'switches', 'alt2', '70 amps at 28.7 volts. Carries the essential side.'),
  sw_strb: sw('Strobes', 'switches', 'strb', 'Anti-collision strobes. The position lights stay on whenever there is power.'),
  sw_land: sw('Landing light', 'switches', 'land', 'On for takeoff and landing.'),
  sw_ice: sw('Ice light', 'switches', 'ice', 'Lights the left wing so you can look for ice at night.'),
  sw_oxy: sw('Oxygen', 'ice', 'oxy', 'Opens the oxygen bottle. Pressure shows at the bottom of the engine strip.'),
  sw_ipon: sw('Ice protection', 'ice', 'ipon', 'Weeps glycol through the wing, tail and propeller edges.'),
  sw_ipmode: sw('Ice protection flow', 'ice', 'ipmode', 'Normal runs 30 seconds in every 120. High runs all the time at twice the average flow.', ['Normal', 'High']),
  sw_ipmax: push('Ice protection, maximum', 'ice', 'Two minutes at four times the flow, then back to where it was.', null, { hold: (S, v) => (S.sw.ipmax = v), pose: (S) => rocker(S.sw.ipmax), read: (S) => (S.ip.maxT > 0 ? `${Math.round(S.ip.maxT)} s left` : 'Ready') }),
  sw_ipbk: sw('Ice protection, backup pump', 'ice', 'ipbk', 'The second pump on its own circuit. Use it if the main pump fails.'),
  sw_ipws: push('Windshield spray', 'ice', 'About three seconds of fluid on the windshield.', null, { hold: (S, v) => (S.sw.ipws = v), pose: (S) => rocker(S.sw.ipws), read: (S) => (S.ip.wsT > 0 ? 'Spraying' : 'Ready') }),
  kn_inst: dim('Instrument lights', 'ice', 'inst', 'Dims the legends on the panel and console.'),
  wh_check: { t: 'Checklist wheel', zone: 'ice', kind: 'dial', d: 'Roll to move through the checklist. Push to tick the line.', step: 1, spin: 1, get: (S, D) => D.ck.i, set: (S, v, D) => { const g = GUIDES[D.ck.list]; if (D.pfd.win !== 'check') D.mfd.page = 'check'; D.ck.i = clamp(v, 0, g.steps.length - 1); }, fmt: (v) => 'line ' + (v + 1), push: ['Tick', (S, U) => { const D = U.D, g = GUIDES[D.ck.list], k = g.key + D.ck.i; if (D.pfd.win !== 'check') D.mfd.page = 'check'; D.ck.done[k] = !D.ck.done[k]; if (D.ck.done[k] && D.ck.i < g.steps.length - 1) D.ck.i++; }], pose: (S, D) => [D.ck.i * 0.5] },

  /* ---- panel */
  kn_engine: { t: 'Engine knob', zone: 'engine', kind: 'choice', d: 'Chooses the magnetos. The starter works only at BOTH.', opts: MAGS.map((m, i) => [i, m]), get: (S) => S.kn.engine, set: (S, v) => (S.kn.engine = v), pose: (S) => [0, 0, [88, 60, 32, 4][S.kn.engine] * deg] },
  bt_start: push('Start button', 'engine', 'Hold to crank. Ten seconds at most, then the starter needs 20 to cool.', null, { hold: (S, v) => { S.btn.start = v; if (v && S.eng.why) note(S, S.eng.why + '.'); }, why: (S) => (S.eng.on ? 'The engine is already running.' : S.eng.why ? S.eng.why + '.' : ''), read: (S) => (S.eng.starting ? 'Cranking' : S.eng.on ? 'Engine running' : 'Hold to crank'), pose: (S) => [0, 0, 0, 0, 0, S.btn.start ? -0.0025 : 0] }),
  bt_backup: { t: 'Display backup', zone: 'panel', kind: 'toggle', d: 'The red button between the displays. Puts flight instruments and engine data on both, and a standby instrument on touch controller 1.', opts: ['Off', 'On'], get: (S) => S.bk, set: (S, v) => (S.bk = v), pose: (S) => [0, 0, 0, 0, 0, S.bk ? -0.0018 : 0] },
  kn_baro: { t: 'Altimeter setting', zone: 'panel', kind: 'dial', d: 'Turn to the local pressure. Push for standard, 29.92.', min: 28, max: 31, step: 0.01, fine: 1, fmt: (v) => v.toFixed(2) + ' in', get: (S) => S.baro, set: (S, v) => { S.baro = Math.round(v * 100) / 100; S.std = 0; }, push: ['Standard', (S) => (S.std ^= 1)], pose: (S) => [0, 0, -(S.baro - 29.92) * 12] },
  ...Object.fromEntries([['l', 'Fresh air, left', 'engine', 'ventL'], ['r', 'Fresh air, right', 'copilot', 'ventR'], ['rl', 'Fresh air, back left', 'rearleft', 'ventRL'], ['rr', 'Fresh air, back right', 'rearright', 'ventRR']].map(([k, t, zone, v]) => ['vt_' + k, { t, zone, kind: 'vent', d: 'Drag to aim it. Tap to open or close.', k: v }])),
  screen_pfd: { t: 'Primary display', zone: 'pfd', kind: 'screen', d: 'Attitude, speed, altitude, heading and warnings.' }, screen_mfd: { t: 'Multifunction display', zone: 'mfd', kind: 'screen', d: 'Engine strip, moving map, and a page of your choice beside it.' },
  screen_gtc1: { t: 'Touch controller 1', zone: 'touch', kind: 'screen', d: 'Works the displays. Tap it like a phone.' }, screen_gtc2: { t: 'Touch controller 2', zone: 'radio', kind: 'screen', d: 'Radios and transponder. Tap it like a phone.' },

  /* ---- autopilot */
  kn_hdg: { t: 'Heading bug', zone: 'autopilot', kind: 'dial', d: 'Moves the cyan bug. HDG mode flies to it. Push to match the present heading.', step: 1, big: 10, wrap: 360, fmt: (v) => String(Math.round(v) || 360).padStart(3, '0') + '\u00b0', get: (S) => S.ap.hdgSel, set: (S, v) => (S.ap.hdgSel = (Math.round(v) + 720) % 360), push: ['Sync', (S) => (S.ap.hdgSel = Math.round(S.ac.hdg) % 360)], pose: (S) => [0, 0, -S.ap.hdgSel * 0.12] },
  kn_alt: { t: 'Selected altitude', zone: 'autopilot', kind: 'dial', d: 'The altitude a climb or descent levels off at. Push to match the present altitude.', min: 0, max: 25000, step: 100, big: 1000, fmt: (v) => v.toLocaleString('en-US') + ' ft', get: (S) => S.ap.altSel, set: (S, v) => (S.ap.altSel = Math.round(v / 100) * 100), push: ['Sync', (S) => (S.ap.altSel = Math.round(S.ac.ind / 100) * 100)], pose: (S) => [0, 0, -S.ap.altSel * 0.0033] },
  wh_pitch: { t: 'Pitch wheel', zone: 'autopilot', kind: 'dial', d: 'Changes what the vertical mode is holding: half a degree, 100 fpm, 1 knot or 10 feet a click.', step: 1, spin: 1, get: () => 0, set: (S, v) => pitchWheel(S, Math.sign(v)), fmt: (v, S) => ({ PIT: S.ap.pitRef.toFixed(1) + '\u00b0', VS: S.ap.vsRef + ' fpm', FLC: S.ap.iasRef + ' kt', ALT: Math.round(S.ap.altRef).toLocaleString('en-US') + ' ft' })[S.ap.ver] || 'no mode', labels: ['Nose down', 'Nose up'], pose: (S) => [-(S.ap.vsRef / 100 + S.ap.pitRef * 2 - S.ap.iasRef + S.ap.altRef / 10) * 0.26] },
  ...Object.fromEntries([['apr', 'APR', 'Flies the approach: lateral guidance now, glidepath when it reaches it.', (S) => S.ap.verArm === 'GP' || S.ap.ver === 'GP'], ['hdg', 'HDG', 'Turns to the heading bug and holds it.', (S) => S.ap.lat === 'HDG'], ['nav', 'NAV', 'Follows the flight plan.', (S) => S.ap.lat === 'GPS' || S.ap.latArm === 'GPS'], ['ap', 'AP', 'Autopilot on or off. Use it above 400 feet after takeoff.', (S) => S.ap.on], ['fd', 'FD', 'Shows the steering bars without the autopilot.', (S) => S.ap.fd], ['lvl', 'LVL', 'Levels wings and nose from almost any attitude, and turns the autopilot on.', (S) => S.ap.lat === 'LVL'], ['flc', 'FLC', 'Climbs or descends at a fixed airspeed.', (S) => S.ap.ver === 'FLC'], ['vnv', 'VNV', 'Follows the descent in the flight plan. Starts from altitude hold.', (S) => S.ap.ver === 'VNV'], ['vs', 'VS', 'Climbs or descends at a fixed rate.', (S) => S.ap.ver === 'VS'], ['alt', 'ALT', 'Holds the present altitude.', (S) => S.ap.ver === 'ALT']]
    .map(([k, t, d, on]) => ['key_' + k, push(t, 'autopilot', d, (S, U) => U.key(k), { lit: on, read: (S) => (on(S) ? 'Active' : 'Off') })])),

  /* ---- console switch panel */
  kn_fan: { ...dim('Fan speed', 'climate', 'fan', 'Cabin air fan.'), step: 1 / 3, fmt: (v) => ['Off', 'Low', 'Medium', 'High'][Math.round(v * 3)] },
  bt_recirc: { t: 'Recirculate', zone: 'climate', kind: 'toggle', d: 'Cools the air already in the cabin instead of fresh air.', opts: ['Fresh', 'Recirculate'], get: (S) => S.kn.recirc, set: (S, v) => (S.kn.recirc = v), pose: (S) => [0, 0, 0, 0, 0, S.kn.recirc ? -0.0016 : 0] },
  kn_temp: { ...dim('Temperature', 'climate', 'temp', 'Mixes cold and heated air.'), fmt: (v) => Math.round(60 + v * 30) + ' \u00b0F' },
  bt_ac: { t: 'Air conditioning', zone: 'climate', kind: 'toggle', d: 'Runs from the ALT 1 side only, so it is the first thing to go if ALT 1 fails.', opts: ['Off', 'On'], get: (S) => S.kn.ac, set: (S, v) => (S.kn.ac = v), pose: (S) => [0, 0, 0, 0, 0, S.kn.ac ? -0.0016 : 0] },
  ...Object.fromEntries(['Air to the face', 'Air to face and feet', 'Air to feet and windshield', 'Air to the windshield'].map((t, i) => ['key_vent_' + (i + 1), push(t, 'climate', 'Where the cabin air comes out.', (S) => (S.kn.vent = i + 1), { lit: (S) => S.kn.vent === i + 1, read: (S) => (S.kn.vent === i + 1 ? 'Selected' : 'Off') })])),
  sw_pump: { t: 'Fuel pump', zone: 'climate', kind: 'choice', d: 'BOOST for start, takeoff, climb and landing. HIGH BOOST/PRIME only works at high power, high altitude or before start.', opts: [[1, 'Boost'], [0, 'Off'], [-1, 'High']], get: (S) => S.sw.pump, set: (S, v) => (S.sw.pump = v), pose: (S) => [S.sw.pump * -0.2] },
  lv_flaps: { t: 'Flaps', zone: 'climate', kind: 'choice', d: 'UP, 50 or 100 percent. The system refuses a setting that does not suit the airspeed.', opts: [[0, 'Up'], [50, '50%'], [100, '100%']], get: (S) => S.lv.flaps, set: (S, v) => (S.lv.flaps = v), read: (S) => (S.flapInhibit ? 'Held: wrong airspeed' : Math.abs(S.flapPos - S.lv.flaps) > 1 ? 'Moving' : ''), pose: (S) => [0, 0, { 0: 0, 50: -42, 100: -84 }[S.lv.flaps] * deg] },

  /* ---- levers */
  lv_power: { t: 'Power lever', zone: 'levers', kind: 'dial', d: 'One lever for throttle and propeller. The governor holds 2,500 rpm once there is power for it.', min: 0, max: 1, step: 0.05, fine: 0.2, lever: 1, fmt: (v, S) => `${pct(v)}, ${Math.round(S.eng.rpm / 10) * 10} rpm`, get: (S) => S.lv.power, set: (S, v) => { S.lv.power = v; if (S.al) note(S, 'Autoland is moving the power lever. Press AP DISC to take over.'); }, pose: (S) => [lerp(0.6, -0.6, S.lv.power)] },
  lv_mixture: { t: 'Mixture', zone: 'levers', kind: 'dial', d: 'Forward is rich. Pull back to lean. All the way back stops the engine.', min: 0, max: 1, step: 0.02, big: 0.1, lever: 1, fmt: (v, S) => `${v > 0.96 ? 'Rich' : v < 0.03 ? 'Cutoff' : pct(v)}, ${S.eng.ff.toFixed(1)} gph`, get: (S) => S.lv.mixture, set: (S, v) => (S.lv.mixture = v), pose: (S) => [lerp(0.6, -0.6, S.lv.mixture)] },
  bt_toga: push('TO/GA button', 'levers', 'Shows a climb attitude to fly on takeoff, or for a go-around.', (S, U) => U.key('toga')),
  kn_friction: { ...dim('Lever friction', 'friction', 'friction', 'How stiff the power lever feels.') },
  kn_fuel: { t: 'Fuel selector', zone: 'fuel', kind: 'choice', d: 'Under the cover. LEFT, RIGHT or OFF by hand.', opts: [['L', 'Left'], ['R', 'Right'], ['OFF', 'Off']], get: (S) => S.fuel.sel, set: (S, v) => { if (!S.fuel.lid) { S.fuel.lid = 1; note(S, 'Cover lifted. Fuel is now yours to select.'); } S.fuel.sel = v; }, pose: (S) => [0, 0, { L: Math.PI / 4, R: -Math.PI / 4, OFF: (-Math.PI * 3) / 4 }[S.fuel.sel], 0, 0, S.fuel.sel === 'OFF' ? 0.002 : 0] },
  ln_fuel: { t: 'Fuel selector cover', zone: 'fuel', kind: 'toggle', d: 'Closed, the airplane changes tank every 5 gallons. Open, you do.', opts: ['Closed, automatic', 'Open, manual'], get: (S) => S.fuel.lid, set: (S, v) => (S.fuel.lid = v), pose: (S) => [S.fuel.lid ? 1.68 : 0] },

  /* ---- console sides */
  kn_altstatic: { t: 'Alternate static source', zone: 'breakers', kind: 'toggle', d: 'Takes air pressure from inside the cabin if the outside ports are blocked. Speed and altitude read slightly high.', opts: ['Off', 'On'], get: (S) => S.kn.altstatic, set: (S, v) => (S.kn.altstatic = v), pose: (S) => [0, 0, 0, 0, 0, S.kn.altstatic ? 0.008 : 0] },
  sw_elt: sw('ELT remote', 'lock', 'elt', 'Emergency locator transmitter. ARM means it fires by itself in a crash.', ['Arm', 'On']),
  kn_starter: { t: 'Starter key', zone: 'lock', kind: 'toggle', d: 'At START DISABLE the engine cannot be cranked. For a parked airplane.', opts: ['Disabled', 'Enabled'], get: (S) => S.sw.starter, set: (S, v) => (S.sw.starter = v), pose: (S) => [0, 0, S.sw.starter ? 0 : 1.57] },
  hd_park: { t: 'Parking brake', zone: 'park', kind: 'toggle', d: 'Toe brakes first, then pull. It holds the pressure in the lines.', opts: ['Released', 'Set'], get: (S) => S.brake.park, set: (S, v) => (S.brake.park = v), pose: (S) => [0, 0, 0, 0, 0, S.brake.park ? 0.024 : 0] },

  /* ---- hands and feet */
  st_l: { t: 'Side yoke', zone: 'stick', kind: 'stick', d: 'Drag to fly: down pulls it out for nose up, sideways turns it for bank. It springs back.' }, st_r: { t: 'Side yoke, right seat', zone: 'copilot', kind: 'stick', d: 'Moves with the other one. Either seat can fly.' },
  ...Object.fromEntries(['l', 'r'].flatMap((s) => { const z = s === 'l' ? 'stick' : 'copilot'; return [
    ['ht_trim_' + s, { t: 'Trim switch', zone: z, kind: 'hat', d: 'Forward for faster, back for slower. It sets the speed the airplane settles at.', step: 2, get: (S) => S.trim, set: (S, v) => (S.trim = clamp(v, 70, 185)), fmt: (v) => Math.round(v) + ' kt', labels: ['Nose up', 'Nose down'], pose: (S) => [(S.held === 'ht_trim_' + s ? S.hat || 0 : 0) * 0.3] }],
    ['bt_apdisc_' + s, push('AP DISC button', z, 'Turns the autopilot off, cancels autoland and, held down, pauses envelope protection.', (S) => disconnect(S), { hold: (S, v) => (S.btn.apdisc = v), read: (S) => (S.ap.on ? 'Autopilot is on' : 'Autopilot is off') })],
    ['bt_ptt_' + s, push('Push to talk', z, 'Hold to transmit on the active radio.', null, { hold: (S, v) => (S.btn.ptt = v), read: (S) => (S.btn.ptt ? 'Transmitting on ' + S.com.act1.toFixed(3) : S.com.act1.toFixed(3)) })]]; })),
  ...Object.fromEntries([['l1', 'Left pedal', -1, 'pedals'], ['l2', 'Right pedal', 1, 'pedals'], ['r1', 'Left pedal, right seat', -1, 'pedalsr'], ['r2', 'Right pedal, right seat', 1, 'pedalsr']].map(([k, t, s, z]) => ['pd_' + k, { t, zone: z, kind: 'pedal', side: s, d: 'Press the lower part for rudder, the top for the brake on that side.', pose: (S) => { const b = s < 0 ? S.brake.L : S.brake.R; return [-0.10 + b * -0.32, 0, 0, 0, 0, S.rud * s * -0.035]; } }])),

  /* ---- overhead */
  bt_autoland: push('Safe Return autoland', 'overhead', 'Hold for one second. It levels off, picks a runway, lands, stops and shuts the engine down.', (S, U) => U.autoland(), { long: 1, read: (S) => (S.al ? S.al.say : 'Ready'), pose: (S) => [0, 0, 0, 0, 0, S.al || S.held === 'bt_autoland' ? -0.0035 : 0] }),
  ...Object.fromEntries([['l', 'taskL', 'Task light, left', 'spots'], ['r', 'taskR', 'Task light, right', 'spots'], ['rl', 'taskRL', 'Reading light, rear left', 'rearlights'], ['rr', 'taskRR', 'Reading light, rear right', 'rearlights']].flatMap(([k, v, t, z]) => [['kn_task_' + k, { ...dim(t + ' dimmer', z, v, 'Turn the ring by its tab.'), pose: (S) => [0, 0, (k.endsWith('l') ? 1 : -1) * S.kn[v] * 1.6] }], ['lt_task_' + k, { t, zone: z, kind: 'toggle', d: 'Tap for on or off, or turn the ring round the lens to dim it.', opts: ['Off', 'On'], get: (S) => (S.kn[v] > 0.02 ? 1 : 0), set: (S, x) => (S.kn[v] = x ? 0.9 : 0) }]])),
  sw_cabin: { t: 'Cabin light switch', zone: 'spots', kind: 'choice', d: 'ON lights the accents, footwells and pockets. AUTO lights them while a door is open. OFF turns off the task lights too.', opts: [[1, 'On'], [0, 'Auto'], [-1, 'Off']], get: (S) => S.sw.cabin, set: (S, v) => (S.sw.cabin = v), pose: (S) => [0, S.sw.cabin * 0.13, 0] },
  cv_caps: { t: 'Parachute cover', zone: 'parachute', kind: 'toggle', d: 'Comes off first, to reach the red handle.', opts: ['On', 'Removed'], get: (S) => S.caps.cover, set: (S, v) => (S.caps.cover = v), pose: (S) => [S.caps.cover ? -1.9 : 0] },
  hd_caps: push('Parachute handle', 'parachute', 'Brings the whole airplane down under a parachute. It takes 45 pounds of pull or more.', (S, U) => { if (!S.caps.cover) { S.caps.cover = 1; note(S, 'Cover off. Pull again for the parachute.'); return; } U.chute(); }, { long: 0.6, read: (S) => (S.chute ? 'Deployed' : S.caps.cover ? 'Hold to pull' : 'Under the cover'), pose: (S) => [0, 0, 0, 0, 0, S.chute ? 0.075 : 0] }),

  /* ---- cabin */
  hd_door_l: { t: 'Left door latch', zone: 'door', kind: 'toggle', d: 'Both latch pins must be home before takeoff.', opts: ['Latched', 'Open'], get: (S) => S.doorL || 0, set: (S, v) => (S.ac.ground && S.ac.V < 1 ? (S.doorL = v) : note(S, 'The door stays latched while the airplane moves.')), pose: (S) => [0, S.doorL ? 0.5 : 0, 0] },
  hd_door_r: { t: 'Right door latch', zone: 'doorr', kind: 'toggle', d: 'Both latch pins must be home before takeoff.', opts: ['Latched', 'Open'], get: (S) => S.doorR || 0, set: (S, v) => (S.ac.ground && S.ac.V < 1 ? (S.doorR = v) : note(S, 'The door stays latched while the airplane moves.')), pose: (S) => [0, S.doorR ? -0.5 : 0, 0] },
  bk_rear_l: { t: 'Rear backrest, 60 percent side', zone: 'rear', kind: 'toggle', d: 'Folds flat for long bags.', opts: ['Up', 'Folded'], get: (S) => S.foldL, set: (S, v) => (S.foldL = v), pose: (S) => [S.foldL ? 1.36 : 0], slow: 1 },
  bk_rear_r: { t: 'Rear backrest, 40 percent side', zone: 'rear', kind: 'toggle', d: 'Folds flat for long bags.', opts: ['Up', 'Folded'], get: (S) => S.foldR, set: (S, v) => (S.foldR = v), pose: (S) => [S.foldR ? 1.36 : 0], slow: 1 },
};
/* Display softkeys, touch controller knobs and keys. */
for (let i = 0; i < 12; i++) C['key_pfd_' + (i + 1)] = push('Softkey ' + (i + 1), 'pfd', 'Does what the display shows above it.', (S, U) => U.soft(i), { wide: 1, read: (S, D, U) => U?.softName(i) || 'No label, does nothing now' });
for (const n of [1, 2]) {
  const z = n === 1 ? 'touch' : 'radio', name = 'Touch controller ' + n, big = (outer) => ({ t: `${name}, ${outer ? 'outer' : 'inner'} knob`, zone: z, kind: 'dial', step: 1, spin: 1, d: n === 1 ? 'Changes the page beside the map. On the radio page it tunes.' : `Tunes the standby frequency: ${outer ? 'whole' : 'fractions of a'} megahertz. Push to swap.`, get: (S, D) => (n === 1 && !com(D, 1) ? PAGES.findIndex((p) => p[0] === D.mfd.page) : 0), set: (S, v, D, dv) => (n === 1 && !com(D, 1) ? page(D, dv) : COM(S, D, outer, dv)), fmt: (v, S, D) => (n === 1 && !com(D, 1) ? PAGES.find((p) => p[0] === D.mfd.page)[1] : ({ com1: S.com.stb1, com2: S.com.stb2, nav1: S.com.nstb1 }[D.tune] || S.com.stb1).toFixed(3)), push: n === 1 ? ['Home page', (S, U) => { if (com(U.D, 1)) swapCom(S, U.D); else { U.D.gtc1.page = 'home'; U.D.gtc1.role = 'mfd'; U.D.mfd.page = 'chart'; U.D.mfd.full = 0; } }] : ['Swap', (S, U) => swapCom(S, U.D)], pose: (S, D) => [0, 0, -(D['turn' + n + outer] || 0) * 0.35] });
  C[`kn_gtc${n}_outer`] = big(true); C[`kn_gtc${n}_inner`] = big(false);
  C[`kn_gtc${n}_small`] = { t: name + ', lower knob', zone: z, kind: 'dial', d: 'Map range.', step: 1, min: 0, max: RANGES.length - 1, get: (S, D) => RANGES.indexOf(D.range), set: (S, v, D, dv) => rangeBy(D, dv), fmt: (v, S, D) => D.range + ' nm', pose: (S, D) => [0, 0, -RANGES.indexOf(D.range) * 0.5] };
  [['PFD', 'pfd', 'pfd'], ['MFD', 'home', 'mfd'], ['NAV/COM', 'com', 'com']].forEach(([t, p, r], i) => (C[`key_gtc${n}_${i + 1}`] = push(`${name}, ${t} key`, z, 'Same as the button beside it on the screen.', GO(p, r)(n))));
}
/* Breakers: 50 of them, each cutting one thing off. */
const CB = { starter: 'STARTER', pitot: 'PITOT HEAT', stallheat: 'STALL VANE HEAT', flaps: 'FLAPS', navlt: 'NAV LIGHTS', strobe: 'STROBE LIGHTS', fan1: 'AVIONICS FAN 1', conv1: 'CONV SYS 1', conv2: 'CONV SYS 2', accond: 'A/C COND', alt1: 'ALT 1', accomp: 'A/C COMPRESS', cabfan: 'CABIN FAN', yaw: 'YAW SERVO', fuelvalve: 'FUEL VALVE', convpwr: 'CONV POWER', evs: 'EVS CAMERA', fan2: 'AVIONICS FAN 2', fuelqty: 'FUEL / IPS QTY', fuelpump: 'FUEL PUMP', mfda: 'MFD A', gia2: 'GPS NAV GIA 2', com2: 'COM 2 / AUDIO', adahrs2: 'ADAHRS 2', stbyb: 'STANDBY ATT B', landlt: 'LANDING LIGHTS', pitchtrim: 'PITCH TRIM', rolltrim: 'ROLL TRIM', stallwarn: 'STALL WARN SHAKER', ice2: 'ICE PROTECT 2', alt2: 'ALT 2', gea: 'GEA', gtc2a: 'GTC 2A', gtc1a: 'GTC 1A', pfda: 'PFD A', gia1: 'GPS NAV GIA 1', com1: 'COM 1', adahrs1: 'ADAHRS 1', stbya: 'STANDBY ATT A', apservo: 'AP SERVOS', apctrl: 'AP CTRL', ice1: 'ICE PROTECT 1', intlt: 'INT LIGHTS OXYGEN', ecs: 'ECS CTRL', dme: 'DME / ADF', gtc2b: 'GTC 2B / MFD B', gtc1b: 'GTC 1B / PFD B', datalink: 'DATA LINK WEATHER', xpdr: 'XPDR', traffic: 'TRAFFIC' };
const BUS = { ness: 'the non-essential bus', cpb: 'the battery directly', ac1: 'A/C bus 1', ac2: 'A/C bus 2', mb1: 'main bus 1', mb2: 'main bus 2', mb3: 'main bus 3', eb1: 'essential bus 1', eb2: 'essential bus 2' };
const PULL = { starter: 'The engine will not crank.', pitot: 'No probe heat.', flaps: 'The flaps stop where they are.', alt1: 'ALT 1 goes offline.', alt2: 'ALT 2 goes offline.', fuelvalve: 'No automatic tank changes.', fuelpump: 'No boost pump.', gea: 'All engine readings turn to an X.', adahrs1: 'Pull both and attitude, speed and altitude are lost.', adahrs2: 'Pull both and attitude, speed and altitude are lost.', gia1: 'Pull both and the airplane loses GPS.', gia2: 'Pull both and the airplane loses GPS.', pfda: 'First of two feeds to the primary display.', gtc1b: 'Second feed to the primary display and touch controller 1.', mfda: 'First of two feeds to the multifunction display.', gtc2b: 'Second feed to the multifunction display and touch controller 2.', gtc1a: 'First feed to touch controller 1.', gtc2a: 'First feed to touch controller 2.', apctrl: 'The autopilot lets go.', apservo: 'The autopilot lets go.', stallwarn: 'No stall warning or stick shaker.', intlt: 'Panel legends go dark.', yaw: 'No yaw damper.', ice1: 'No main ice pump.', ice2: 'No backup ice pump.', landlt: 'Landing light out.', strobe: 'Strobes out.', stbya: 'First feed to the standby instrument.', stbyb: 'Second feed to the standby instrument.' };
for (const k of Object.keys(BREAKERS)) C['cb_' + k] = { t: CB[k], zone: 'breakers', kind: 'toggle', breaker: 1, d: `On ${BUS[BREAKERS[k]]}. ${PULL[k] || 'Cuts the power to this item.'}`, opts: ['Pulled', 'In'], get: (S) => S.cb[k], set: (S, v) => (S.cb[k] = v), pose: (S) => [0, 0, 0, 0, 0, S.cb[k] ? 0 : 0.0052] };
export const CONTROLS = C;

/* Camera stops. at = part whose face to look at, box = metres to fit, off = shift along the face, dir = own direction. */
export const ZONES = {
  across: { t: 'From the left door', eye: [-0.50, 0.985, 0.93], look: [0.14, 0.61, 0.26], fov: 74, side: 'front' },
  acrossr: { t: 'From the right door', eye: [0.50, 0.985, 0.93], look: [-0.14, 0.61, 0.26], fov: 74, side: 'front' },
  panel: { t: 'Both displays', at: 'screen_pfd', off: [0.190, -0.008], box: [0.705, 0.245], max: 0.86, side: 'front' },
  pfd: { t: 'Primary display', at: 'screen_pfd', off: [0, -0.011], dir: [0, 0.45, 0.92], box: [0.316, 0.218], max: 0.80, side: 'front' },
  mfd: { t: 'Multifunction display', at: 'screen_mfd', off: [0, 0], box: [0.312, 0.20], max: 0.80, side: 'front' },
  touch: { t: 'Touch controllers', at: 'screen_gtc1', off: [0.099, 0], box: [0.392, 0.13], narrow: { off: [0.014, 0], box: [0.158, 0.092] }, max: 0.62, side: 'front' },
  radio: { t: 'Radios', at: 'screen_gtc2', off: [0.014, 0], box: [0.158, 0.092], max: 0.55, side: 'front' },
  autopilot: { t: 'Autopilot', at: 'key_lvl', off: [-0.003, -0.005], box: [0.160, 0.062], max: 0.5, side: 'front' },
  switches: { t: 'Power and lights', p: [-0.3185, 0.668, 0.088], dir: [0.04, 0.74, 0.67], box: [0.272, 0.058], narrow: { p: [-0.401, 0.668, 0.088], box: [0.112, 0.058] }, max: 0.5, side: 'front' },
  ice: { t: 'Ice, oxygen, checklist', p: [-0.275, 0.668, 0.088], dir: [0.04, 0.74, 0.67], box: [0.168, 0.058], max: 0.5, side: 'front' },
  engine: { t: 'Engine knob and vent', p: [-0.466, 0.742, 0.03], dir: [0.30, 0.28, 0.90], box: [0.105, 0.150], max: 0.5, side: 'front' },
  levers: { t: 'Power and mixture', p: [0.030, 0.464, 0.452], dir: [-0.42, 0.72, 0.85], box: [0.130, 0.172], max: 0.5, side: 'front', lift: 1.15 },
  climate: { t: 'Climate, fuel pump, flaps', p: [0, 0.438, 0.301], dir: [-0.02, 0.84, 0.54], box: [0.162, 0.118], max: 0.5, side: 'front', lift: 1.25 },
  fuel: { t: 'Fuel selector', p: [0, 0.452, 0.566], dir: [0, 1, 0.05], box: [0.112, 0.112], max: 0.5, side: 'front', lift: 1.3 },
  breakers: { t: 'Circuit breakers', p: [-0.097, 0.210, 0.258], dir: [-1, 0.30, 0.10], box: [0.330, 0.275], max: 0.42, side: 'front', lift: 3.2 },
  lock: { t: 'Starter lock and ELT', p: [-0.106, 0.262, 0.027], dir: [-1, 0.16, 0.52], box: [0.075, 0.085], max: 0.34, side: 'front', lift: 3.2 },
  park: { t: 'Parking brake', p: [-0.298, 0.504, 0.110], dir: [0.08, 0.34, 1], box: [0.13, 0.09], max: 0.32, side: 'front', lift: 2.8 },
  pedals: { t: 'Rudder pedals and brakes', p: [-0.299, 0.212, -0.205], dir: [0, 0.42, 1], box: [0.35, 0.25], max: 0.60, side: 'front', lift: 2.8 },
  stick: { t: 'Side yoke', p: [-0.430, 0.664, 0.296], dir: [0.50, 0.42, 0.75], box: [0.155, 0.185], max: 0.46, side: 'front' },
  fly: { t: 'Eyes outside', eye: [-0.29, 1.100, 0.74], look: [-0.27, 0.955, 0], fov: 56, side: 'front' },
  spots: { t: 'Task lights', p: [0, 1.150, 0.326], dir: [0, -0.62, 0.78], box: [0.165, 0.085], max: 0.42, side: 'front', lift: 1.25 },
  overhead: { t: 'Autoland button', p: [0, 1.178, 0.692], dir: [0, -1, 0.30], box: [0.110, 0.140], max: 0.44, side: 'front', lift: 1.35 },
  parachute: { t: 'Parachute', p: [0, 1.180, 0.868], dir: [0, -1, 0.34], box: [0.125, 0.215], max: 0.44, side: 'front', lift: 1.35 },
  door: { t: 'Left door', p: [-0.585, 0.560, 0.690], dir: [1, 0.55, -0.22], box: [0.46, 0.26], max: 0.50, side: 'front', lift: 1.15 },
  friction: { t: 'Lever friction', p: [0.084, 0.278, 0.375], dir: [1, 0.42, -0.28], box: [0.09, 0.09], max: 0.32, side: 'front', lift: 2.6 },
  copilot: { t: 'Right seat yoke and vent', p: [0.455, 0.690, 0.160], dir: [-0.42, 0.45, 0.85], box: [0.22, 0.25], max: 0.60, side: 'front' },
  pedalsr: { t: 'Right seat pedals', p: [0.299, 0.212, -0.205], dir: [0, 0.42, 1], box: [0.35, 0.25], max: 0.60, side: 'front', lift: 2.8 },
  doorr: { t: 'Right door', p: [0.585, 0.560, 0.690], dir: [-1, 0.55, -0.22], box: [0.46, 0.26], max: 0.50, side: 'front', lift: 1.15 },
  rear: { t: 'Back seats', eye: [0.0, 1.06, 0.98], look: [0, 0.60, 1.98], fov: 66, side: 'rear' },
  rearlights: { t: 'Reading lights', p: [0, 1.166, 1.426], dir: [0, -0.80, 0.60], box: [0.165, 0.075], max: 0.38, side: 'rear', lift: 1.3 },
  rearports: { t: 'Ports and cup holders', p: [0, 0.355, 1.005], dir: [0.10, 0.50, 1], box: [0.17, 0.27], max: 0.60, side: 'rear', lift: 1.7 },
  rearleft: { t: 'Left side, back seat', p: [-0.555, 0.640, 1.440], dir: [1, 0.30, 0.04], box: [0.42, 0.32], max: 0.60, side: 'rear', lift: 1.3 },
  rearright: { t: 'Right side, back seat', p: [0.555, 0.640, 1.440], dir: [-1, 0.30, 0.04], box: [0.42, 0.32], max: 0.60, side: 'rear', lift: 1.3 },
};
export const SEATS = {
  left: { t: 'Left seat', eye: [-0.29, 1.085, 0.80], look: [-0.10, 0.80, -0.18], tall: [-0.13, 0.79, -0.18], back: [-0.29, 1.09, 0.88] },
  right: { t: 'Right seat', eye: [0.29, 1.085, 0.80], look: [0.05, 0.80, -0.18], tall: [0.06, 0.79, -0.18], back: [0.29, 1.09, 0.88] },
  backleft: { t: 'Back left', eye: [-0.29, 1.06, 1.66], look: [0.04, 0.86, 0], tall: [-0.02, 0.86, 0] },
  backright: { t: 'Back right', eye: [0.29, 1.06, 1.66], look: [-0.04, 0.86, 0], tall: [0.02, 0.86, 0] },
};
export { PAGES, keypad };
