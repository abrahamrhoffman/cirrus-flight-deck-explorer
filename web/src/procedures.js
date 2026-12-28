/* Guided procedures. The same items appear as checklists on the displays.
   id = control to highlight, zone = camera view, ok = when the step is done, go = what "Do it for me" does. */
import { clamp } from './world-data.js';
const on = (k) => ({ id: 'sw_' + k, ok: (S) => !!S.sw[k], go: (S) => (S.sw[k] = 1) });
const near = (v, a, b) => v >= a && v <= b;

export const GUIDES = [
  { key: 'power', name: 'Power up', at: 'cold', blurb: 'Batteries on, and what each one feeds.', steps: [
    { t: 'Turn on BAT 2', c: 'BAT 2', r: 'ON', zone: 'switches', ...on('bat2'), why: 'BAT 2 feeds only the essential buses. The primary display and both touch controllers wake up. The right display stays dark.' },
    { t: 'Wait for the primary display', c: 'Primary display', r: 'CHECK', zone: 'pfd', ok: (S) => S.el.boot.pfd >= 1, why: 'It runs from two separate feeds, so losing one does not lose the display.' },
    { t: 'Turn on BAT 1', c: 'BAT 1', r: 'ON', zone: 'switches', ...on('bat1'), why: 'BAT 1 feeds every bus. The multifunction display joins in, and the autopilot has power.' },
    { t: 'Check fuel on the right display', c: 'Fuel quantity', r: 'CHECK', zone: 'mfd', ok: (S, U) => S.el.boot.mfd >= 1 && U.dwell > 2.5, why: 'Each tank holds 46 usable gallons. The bar turns yellow below 14.' },
    { t: 'Open the electrical page', c: 'Electrical page', r: 'VIEW', zone: 'touch', id: 'screen_gtc1', hint: 'On touch controller 1: Aircraft Systems, then Electrical.', ok: (S, U) => U.D.mfd.page === 'elec', go: (S, U) => { U.D.mfd.page = 'elec'; U.D.mfd.full = 1; }, why: 'It draws the power network live: sources at the top, buses below, what they feed at the bottom.' },
  ] },
  { key: 'start', name: 'Start the engine', at: 'cold', blurb: 'From batteries to 1,000 rpm.', pre: (S) => { S.sw.bat1 = S.sw.bat2 = 1; }, steps: [
    { t: 'Set the engine knob to BOTH', c: 'Engine knob', r: 'BOTH', zone: 'engine', id: 'kn_engine', ok: (S) => S.kn.engine === 3, go: (S) => (S.kn.engine = 3), why: 'It selects the magnetos. The starter only works in BOTH.' },
    { t: 'Push the mixture to RICH', c: 'Mixture', r: 'FULL RICH', zone: 'levers', id: 'lv_mixture', ok: (S) => S.lv.mixture > 0.96, go: (S) => (S.lv.mixture = 1), why: 'Fully forward is rich. Fully aft cuts the fuel.' },
    { t: 'Set the fuel pump to BOOST', c: 'Fuel pump', r: 'BOOST', zone: 'climate', id: 'sw_pump', ok: (S) => S.sw.pump === 1, go: (S) => (S.sw.pump = 1), why: 'Boost gives steady pressure for the start. HIGH BOOST/PRIME is for a cold engine.' },
    { t: 'Open the power lever a crack', c: 'Power lever', r: 'OPEN 1/4 INCH', zone: 'levers', id: 'lv_power', ok: (S) => near(S.lv.power, 0.03, 0.2), go: (S) => (S.lv.power = 0.08), why: 'About a quarter of an inch. Too much and the engine races when it catches.' },
    { t: 'Strobes on', c: 'Strobes', r: 'ON', zone: 'switches', ...on('strb'), why: 'A warning to anyone near the propeller.' },
    { t: 'Hold the start button until it fires', c: 'Start button', r: 'PUSH, HOLD', zone: 'engine', id: 'bt_start', ok: (S) => S.eng.on, go: (S) => { S.auto = { start: 3 }; }, why: 'No more than 10 seconds at a time, then let the starter cool for 20.' },
    { t: 'Set 1,000 rpm and check oil pressure', c: 'Oil pressure', r: 'CHECK', zone: 'levers', id: 'lv_power', ok: (S) => S.eng.on && near(S.eng.rpm, 850, 1300) && S.eng.oilP > 30, go: (S) => (S.lv.power = 0.045), why: 'Oil pressure must rise within 30 seconds. If it does not, shut down.' },
    { t: 'Turn on ALT 1', c: 'ALT 1', r: 'ON', zone: 'switches', ...on('alt1'), why: '100 amps at 27.7 volts. It needs BAT 1 on to work.' },
    { t: 'Turn on ALT 2', c: 'ALT 2', r: 'ON', zone: 'switches', ...on('alt2'), why: '70 amps at 28.7 volts. The slightly higher voltage means it carries the essential side.' },
  ] },
  { key: 'runup', name: 'Run-up', at: 'ramp', blurb: 'Magnetos, alternators and takeoff settings.', steps: [
    { t: 'Set the parking brake', c: 'Parking brake', r: 'SET', zone: 'park', id: 'hd_park', ok: (S) => S.brake.park === 1, go: (S) => (S.brake.park = 1), why: 'Toe brakes first, then pull the handle.' },
    { t: 'Fuel pump to BOOST', c: 'Fuel pump', r: 'BOOST', zone: 'climate', id: 'sw_pump', ok: (S) => S.sw.pump === 1, go: (S) => (S.sw.pump = 1), why: 'It stays on boost for takeoff, climb and landing.' },
    { t: 'Flaps to 50 percent', c: 'Flaps', r: '50 %', zone: 'climate', id: 'lv_flaps', ok: (S) => S.lv.flaps === 50, go: (S) => (S.lv.flaps = 50), why: 'Every takeoff uses 50 percent.' },
    { t: 'Power to 1,700 rpm', c: 'Power', r: '1,700 RPM', zone: 'levers', id: 'lv_power', ok: (S) => near(S.eng.rpm, 1620, 1790), go: (S) => (S.lv.power = 0.215), why: 'Both alternators should read above 2 amps here.' },
    { t: 'Engine knob to RIGHT', c: 'Right magneto', r: 'CHECK DROP', zone: 'engine', id: 'kn_engine', ok: (S) => S.kn.engine === 1, go: (S) => (S.kn.engine = 1), why: 'Watch the rpm fall. The limit is 150.' },
    { t: 'Back to BOTH', c: 'Engine knob', r: 'BOTH', zone: 'engine', id: 'kn_engine', ok: (S) => S.kn.engine === 3, go: (S) => (S.kn.engine = 3) },
    { t: 'Engine knob to LEFT', c: 'Left magneto', r: 'CHECK DROP', zone: 'engine', id: 'kn_engine', ok: (S) => S.kn.engine === 2, go: (S) => (S.kn.engine = 2), why: 'No more than 50 rpm different from the other side.' },
    { t: 'Back to BOTH', c: 'Engine knob', r: 'BOTH', zone: 'engine', id: 'kn_engine', ok: (S) => S.kn.engine === 3, go: (S) => (S.kn.engine = 3) },
    { t: 'Power back to 1,000 rpm', c: 'Power', r: '1,000 RPM', zone: 'levers', id: 'lv_power', ok: (S) => S.eng.rpm < 1250, go: (S) => (S.lv.power = 0.05) },
    { t: 'Landing light on', c: 'Landing light', r: 'ON', zone: 'switches', ...on('land') },
    { t: 'Release the brake', c: 'Parking brake', r: 'RELEASE', zone: 'park', id: 'hd_park', ok: (S) => S.brake.park === 0, go: (S) => (S.brake.park = 0) },
  ] },
  { key: 'takeoff', name: 'Take off', at: 'runway', blurb: 'Lined up, flaps 50, ready to go.', steps: [
    { t: 'Press TO/GA on the power lever', c: 'TO/GA', r: 'PRESS', zone: 'levers', id: 'bt_toga', ok: (S) => S.ap.ver === 'TO' || !S.ac.ground, go: (S, U) => U.key('toga'), why: 'The flight director shows a climb attitude to fly after liftoff.' },
    { t: 'Power lever to MAX', c: 'Power', r: 'MAX', zone: 'levers', id: 'lv_power', ok: (S) => S.lv.power > 0.97, go: (S) => (S.lv.power = 1), why: 'Expect 2,500 rpm and about 36 inches.' },
    { t: 'At 78 knots, ease the yoke back', c: 'Rotate', r: '77 TO 80 KIAS', zone: 'fly', id: 'st_l', ok: (S) => !S.ac.ground, go: (S) => { S.auto = { rotate: 1 }; }, why: 'Drag the side yoke towards you, or hold the down arrow key. Aim for the flight director.', thumb: 'Pull the thumb stick down gently and aim for the flight director.' },
    { t: 'Flaps up above 90 knots', c: 'Flaps', r: 'UP ABOVE 90', zone: 'climate', id: 'lv_flaps', ok: (S) => S.flapPos === 0 && !S.ac.ground, go: (S) => (S.lv.flaps = 0), why: 'The flaps refuse to retract below 74 knots.' },
    { t: 'Turn the autopilot on', c: 'Autopilot', r: 'ON ABOVE 400 FT', zone: 'autopilot', id: 'key_ap', ok: (S) => !!S.ap.on, go: (S, U) => { if (S.ac.agl > 380) U.key('ap'); else S.auto = { ap: 1, hold: 1 }; }, why: 'Minimum height after takeoff is 400 feet.' },
    { t: 'Climb at 120 with FLC', c: 'FLC', r: 'PRESS', zone: 'autopilot', id: 'key_flc', ok: (S) => ['FLC', 'ALTS', 'ALT'].includes(S.ap.ver), go: (S, U) => { U.key('flc'); S.ap.iasRef = 120; }, why: 'Holds airspeed with pitch and levels off at the selected altitude.' },
    { t: 'Follow the flight plan with NAV', c: 'NAV', r: 'PRESS', zone: 'autopilot', id: 'key_nav', ok: (S) => S.ap.lat === 'GPS' || S.ap.latArm === 'GPS', go: (S, U) => U.key('nav') },
  ] },
  { key: 'autopilot', name: 'Fly with the autopilot', at: 'cruise', blurb: 'Heading, altitude, speed and level.', steps: [
    { t: 'Turn the HDG knob right about 40 degrees', c: 'Heading bug', r: 'SET', zone: 'autopilot', id: 'kn_hdg', init: (S, M) => (M.h = S.ap.hdgSel), ok: (S, U, M) => Math.abs(((S.ap.hdgSel - M.h + 540) % 360) - 180) > 25, go: (S) => (S.ap.hdgSel = (S.ap.hdgSel + 40) % 360), why: 'The cyan bug moves on the compass. Nothing turns yet.' },
    { t: 'Press HDG', c: 'HDG', r: 'PRESS', zone: 'autopilot', id: 'key_hdg', ok: (S) => S.ap.lat === 'HDG', go: (S, U) => U.key('hdg'), why: 'Now it banks towards the bug.' },
    { t: 'Set ALT SEL to 6,500', c: 'Altitude', r: '6,500 FT', zone: 'autopilot', id: 'kn_alt', ok: (S) => S.ap.altSel === 6500, go: (S) => (S.ap.altSel = 6500), why: 'The selected altitude is a target. A climb mode has to take you there.' },
    { t: 'Press VS', c: 'VS', r: 'PRESS', zone: 'autopilot', id: 'key_vs', ok: (S) => S.ap.ver === 'VS', go: (S, U) => U.key('vs'), why: 'Vertical speed starts from what the airplane is doing now.' },
    { t: 'Roll the wheel up to 500 fpm', c: 'Pitch wheel', r: '+500 FPM', zone: 'autopilot', id: 'wh_pitch', ok: (S) => S.ap.vsRef >= 500 || S.ap.ver === 'ALTS', go: (S) => (S.ap.vsRef = 500), why: 'Each click is 100 feet per minute. In FLC a click is 1 knot.' },
    { t: 'Watch it level at 6,500', c: 'Level-off', r: 'CHECK', zone: 'pfd', ok: (S) => S.ap.ver === 'ALT' && Math.abs(S.ac.ind - S.ap.altSel) < 60, go: (S) => (S.rate = 4), why: 'ALTS turns green as it captures, then ALT holds.' },
    { t: 'Press NAV to rejoin the route', c: 'NAV', r: 'PRESS', zone: 'autopilot', id: 'key_nav', ok: (S) => S.ap.lat === 'GPS' || S.ap.latArm === 'GPS', go: (S, U) => U.key('nav'), pre: (S) => (S.rate = 1), why: 'Far from the line it arms first and turns when it gets close.' },
    { t: 'Press LVL', c: 'LVL', r: 'PRESS', zone: 'autopilot', id: 'key_lvl', ok: (S) => S.ap.lat === 'LVL', go: (S, U) => U.key('lvl'), why: 'The blue button levels wings and nose from almost any attitude.' },
    { t: 'Disconnect on the side yoke', c: 'AP DISC', r: 'PRESS', zone: 'stick', id: 'bt_apdisc_l', ok: (S) => !S.ap.on, go: (S, U) => U.disc(), why: 'The red button also cancels emergency autoland and pauses envelope protection.' },
  ] },
  { key: 'lean', name: 'Lean for cruise', at: 'cruise', blurb: 'Bring fuel flow to the cyan target.', pre: (S) => { S.lv.mixture = 1; S.lv.power = 0.92; }, steps: [
    { t: 'Set power to 30.5 inches or less', c: 'Manifold pressure', r: '30.5 IN MAX', zone: 'levers', id: 'lv_power', ok: (S) => S.lv.power < 0.77 && S.eng.map <= 30.7 && S.eng.pct > 50, go: (S) => (S.lv.power = 0.748), why: 'The cyan target only appears at a power where lean of peak is allowed.' },
    { t: 'Pull the mixture until fuel flow meets the target', c: 'Mixture', r: 'CYAN TARGET', zone: 'levers', id: 'lv_mixture', ok: (S) => S.eng.target > 0 && Math.abs(S.eng.ff - S.eng.target) < 0.7, go: (S) => (S.lv.mixture = 0.6), why: 'Fuel flow drops from about 30 to 18 gallons an hour. Turbine inlet temperature must stay below 1,750.' },
    { t: 'Check cylinder temperature', c: 'CHT', r: 'BELOW 420 F', zone: 'mfd', ok: (S, U) => S.eng.cht < 420 && U.dwell > 3, why: 'Too hot lean of peak? Lean a little more, not less.' },
  ] },
  { key: 'fuel', name: 'Change fuel tanks by hand', at: 'cruise', blurb: 'What the cover does, and how OFF is guarded.', steps: [
    { t: 'Lift the fuel selector cover', c: 'Selector cover', r: 'OPEN', zone: 'fuel', id: 'ln_fuel', ok: (S) => !!S.fuel.lid, go: (S) => (S.fuel.lid = 1), why: 'Closed, the selector changes tank by itself every 5 gallons and can never pick OFF. Open, it is yours.' },
    { t: 'Turn the selector to the other tank', c: 'Fuel selector', r: 'OTHER TANK', zone: 'fuel', id: 'kn_fuel', init: (S, M) => (M.s = S.fuel.sel), ok: (S, U, M) => S.fuel.sel !== M.s && S.fuel.sel !== 'OFF', go: (S) => (S.fuel.sel = S.fuel.sel === 'L' ? 'R' : 'L'), why: 'Keep the tanks within 10 gallons of each other.' },
    { t: 'Close the cover', c: 'Selector cover', r: 'CLOSED, AUTO', zone: 'fuel', id: 'ln_fuel', ok: (S) => !S.fuel.lid, go: (S) => (S.fuel.lid = 0), why: 'Automatic again, starting from the tank you chose.' },
  ] },
  { key: 'backup', name: 'Lose the primary display', at: 'cruise', blurb: 'Pull two breakers, then use the backup button.', steps: [
    { t: 'Pull the PFD A breaker', c: 'PFD A breaker', r: 'PULL', zone: 'breakers', id: 'cb_pfda', ok: (S) => !S.cb.pfda, go: (S) => (S.cb.pfda = 0), why: 'Nothing happens. The display has a second feed.' },
    { t: 'Pull GTC 1B / PFD B', c: 'PFD B breaker', r: 'PULL', zone: 'breakers', id: 'cb_gtc1b', ok: (S) => !S.cb.gtc1b, go: (S) => (S.cb.gtc1b = 0), why: 'Now both feeds are gone and the screen is dark. The autopilot keeps flying.' },
    { t: 'Press DISPLAY BACKUP', c: 'Display backup', r: 'PRESS', zone: 'panel', id: 'bt_backup', ok: (S) => !!S.bk, go: (S) => (S.bk = 1), why: 'Flight instruments and engine data share the right display, and touch controller 1 becomes the standby instrument.' },
    { t: 'Push both breakers back in', c: 'Breakers', r: 'IN', zone: 'breakers', id: 'cb_pfda', id2: 'cb_gtc1b', ok: (S) => S.cb.pfda && S.cb.gtc1b, go: (S) => { S.cb.pfda = S.cb.gtc1b = 1; } },
    { t: 'Press DISPLAY BACKUP again', c: 'Display backup', r: 'OFF', zone: 'panel', id: 'bt_backup', ok: (S) => !S.bk, go: (S) => (S.bk = 0) },
  ] },
  { key: 'alternator', name: 'Alternator 2 fails', at: 'cruise', blurb: 'See the power network reroute itself.', pre: (S, U) => { S.flags.alt2fail = 1; U.D.mfd.page = 'elec'; U.D.mfd.full = 1; }, steps: [
    { t: 'Read the caution and find ALT 2', c: 'ALT 2', r: 'IDENTIFY', zone: 'mfd', ok: (S, U) => U.dwell > 4, why: 'Zero amps from ALT 2. Its buses now draw from ALT 1 through the other side, at a slightly lower voltage.' },
    { t: 'Switch ALT 2 off', c: 'ALT 2', r: 'OFF', zone: 'switches', id: 'sw_alt2', ok: (S) => !S.sw.alt2, go: (S) => (S.sw.alt2 = 0) },
    { t: 'Switch it back on', c: 'ALT 2', r: 'RESET', zone: 'switches', id: 'sw_alt2', ok: (S) => !!S.sw.alt2, go: (S) => (S.sw.alt2 = 1), done: (S) => (S.flags.alt2fail = 0), why: 'One reset attempt. Here it comes back.' },
    { t: 'Confirm it is charging', c: 'ALT 2', r: 'ABOVE 2 AMPS', zone: 'mfd', ok: (S, U) => S.el.a.alt2 > 2 && U.dwell > 2 },
  ] },
  { key: 'land', name: 'Land', at: 'final', blurb: 'On final at 4.6 miles with flaps 50.', steps: [
    { t: 'Flaps to 100 percent', c: 'Flaps', r: '100 %', zone: 'climate', id: 'lv_flaps', ok: (S) => S.lv.flaps === 100, go: (S) => (S.lv.flaps = 100), why: 'Allowed at or below 110 knots.' },
    { t: 'Power for 80 to 85 knots', c: 'Airspeed', r: '80 TO 85', zone: 'levers', id: 'lv_power', ok: (S) => near(S.ac.ias, 77, 88), go: (S) => { S.auto = { spd: 83 }; }, why: 'Speed with the yoke and trim, path with power.' },
    { t: 'Keep the magenta diamond centered', c: 'Glidepath', r: 'TRACK', zone: 'fly', id: 'st_l', ok: (S) => S.ac.agl < 220 && !S.ac.ground || S.ac.ground, go: (S) => { S.auto = { spd: 83, fly: 1 }; }, why: 'Diamond low means you are high: reduce power a little.', thumb: 'Steer with the thumb stick. Diamond low means you are high: reduce power a little.' },
    { t: 'Idle, then ease the nose up', c: 'Flare', r: 'IDLE', zone: 'fly', id: 'st_l', ok: (S) => S.ac.ground, go: (S) => { S.auto = { spd: 82, fly: 1, flare: 1 }; }, why: 'Main wheels first, power off.' },
    { t: 'Brake to a stop', c: 'Brakes', r: 'APPLY', zone: 'pedals', id: 'pd_l1', id2: 'pd_l2', ok: (S) => S.ac.ground && S.ac.V < 2, go: (S) => { S.lv.power = 0; S.auto = { brake: 1 }; }, why: 'Press the top of the pedals, or hold B.' },
  ] },
  { key: 'autoland', name: 'Emergency autoland', at: 'cruise', blurb: 'What a passenger does if the pilot cannot fly.', pre: (S) => { S.sw.pump = 1; }, steps: [
    { t: 'Hold the red overhead button', c: 'Autoland button', r: 'HOLD 1 SECOND', zone: 'overhead', id: 'bt_autoland', ok: (S) => !!S.al, go: (S, U) => U.autoland(), why: 'Anyone in the cabin can do this. It can also start by itself if the pilot stops responding.' },
    { t: 'It levels off and waits ten seconds', c: 'Level mode', r: 'WAIT', zone: 'panel', ok: (S) => S.al && S.al.stage >= 1, go: (S) => (S.rate = 4), why: 'Time to change your mind. The red button on either side yoke cancels.' },
    { t: 'It picks a runway and turns', c: 'Runway chosen', r: 'WATCH', zone: 'panel', ok: (S) => S.al && S.al.stage >= 2, go: (S) => (S.rate = 8), pre: (S) => (S.rate = 4), why: 'Nearest runway at least 4,500 by 75 feet, wind considered. Transponder 7700, radio calls sent.' },
    { t: 'Flaps 50, then 95 knots on final', c: 'Approach', r: 'WATCH', zone: 'fly', ok: (S) => S.al && S.al.stage >= 3, go: (S) => (S.rate = 8), pre: (S) => (S.rate = 4), why: 'Watch the power lever and flaps move on their own.' },
    { t: 'It lands, brakes and stops the engine', c: 'Stopped', r: 'WATCH', zone: 'fly', ok: (S) => S.al && S.al.stage >= 6, go: (S) => (S.rate = 4), pre: (S) => (S.rate = 1), why: 'Mixture goes to cutoff and the propeller stops, so it is safe to get out.' },
  ] },
  { key: 'parachute', name: 'Parachute', at: 'cruise', blurb: 'Cover, handle, and the ride down.', pre: (S, U) => { U.disc(); S.lv.power = 0.25; }, steps: [
    { t: 'Pull the cover off', c: 'Cover', r: 'REMOVE', zone: 'parachute', id: 'cv_caps', ok: (S) => !!S.caps.cover, go: (S) => (S.caps.cover = 1), why: 'It is in the ceiling behind the front seats, over the pilot\'s right shoulder.' },
    { t: 'Pull the red handle down', c: 'Handle', r: 'PULL DOWN HARD', zone: 'parachute', id: 'hd_caps', ok: (S) => !!S.chute, go: (S, U) => U.chute(), why: 'Both hands, straight down, 45 pounds of pull or more. Demonstrated up to 140 knots.' },
    { t: 'Mixture to cutoff', c: 'Mixture', r: 'CUTOFF', zone: 'levers', id: 'lv_mixture', ok: (S) => S.lv.mixture < 0.05, go: (S) => (S.lv.mixture = 0) },
    { t: 'Fuel off: lift the cover, turn to OFF', c: 'Fuel selector', r: 'OFF', zone: 'fuel', id: 'kn_fuel', id2: 'ln_fuel', ok: (S) => S.fuel.sel === 'OFF', go: (S) => { S.fuel.lid = 1; S.fuel.sel = 'OFF'; } },
    { t: 'Ride it down', c: 'Descent', r: 'UNDER 1,700 FPM', zone: 'fly', ok: (S) => S.chute && S.chute.down, go: (S) => (S.rate = 8), why: 'The nose hangs low at first, then levels about 8 seconds after deployment.' },
  ] },
  { key: 'cabin', name: 'Back seat tour', at: 'cruise', blurb: 'Lights, air, charging and folding seats.', steps: [
    { t: 'Turn up a rear reading light', c: 'Reading light', r: 'ON', zone: 'rearlights', id: 'kn_task_rl', id2: 'kn_task_rr', ok: (S) => S.kn.taskRL > 0.3 || S.kn.taskRR > 0.3, go: (S) => (S.kn.taskRL = S.kn.taskRR = 0.9), why: 'Each seat has its own dimmer. Switch the time to night to see it best.' },
    { t: 'Fold the right backrest', c: '40 % backrest', r: 'FOLD', zone: 'rear', id: 'bk_rear_r', ok: (S) => !!S.foldR, go: (S) => (S.foldR = 1), why: 'The bench splits 60/40, so long bags and a passenger fit together.' },
    { t: 'Put it back up', c: '40 % backrest', r: 'UP', zone: 'rear', id: 'bk_rear_r', ok: (S) => !S.foldR, go: (S) => (S.foldR = 0) },
    { t: 'Look at the ports on the console', c: 'USB-C and headset', r: 'VIEW', zone: 'rearports', ok: (S, U) => U.dwell > 3, why: 'Two USB-C ports, two headset jacks and two cup holders behind the armrest. Each side wall has its own set, with an air vent.' },
    { t: 'Aim the air vent', c: 'Air vent', r: 'AIM', zone: 'rearleft', id: 'vt_rl', init: (S, M) => (M.v = S.kn.ventRL), ok: (S, U, M) => S.kn.ventRL !== M.v || Math.abs(U.D.vent?.rl[0] || 0) + Math.abs(U.D.vent?.rl[1] || 0) > 0.12, go: (S) => (S.kn.ventRL ^= 1), why: 'Drag to aim it, tap to open or close it.' },
  ] },
];
export const guide = (k) => GUIDES.find((g) => g.key === k);
