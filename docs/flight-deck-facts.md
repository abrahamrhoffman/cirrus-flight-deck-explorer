# What the simulation is built on

Numbers and control logic below come from published documents. The model's shapes, colours, screen
graphics and wording are original. Anything marked **assumed** is this project's own choice.

Sources

- **PIM**: SR22T G7 Pilot's Information Manual, P/N 44768-001 (chapters 2, 3, 4, 9, 10, 11, 12, 15, 16, 17)
- **POH**: SR22T G7 Pilot's Operating Handbook, P/N 44767-001 (sections 2 and 4)
- **BRO**: manufacturer's 2026 product and flight deck brochures (what is fitted, interior layout)
- **CFG**: manufacturer's online configurator (exterior, and the names of the interior options: Premium Tan and Grey cabins; Obsidian, Lunar and Graphite seats. Its 3D cabin view
  would not load here, so the interior follows the PIM figures and brochure pictures instead)
- **AOPA**: "Transformative technology", AOPA Pilot, June 2025 (emergency autoland flight)
- **MGA**: "Understanding the G7+", Mike Goulian Aviation, October 2025

## Where things are (PIM fig. 3-1 to 3-4, 11-2, 12-1; BRO)

| Area | Contents |
| --- | --- |
| Panel | Primary display in front of the pilot, multifunction display to its right. Between them: DISPLAY BACKUP button and baro knob |
| Left of primary display | Engine knob OFF / RIGHT / LEFT / BOTH with the start button in its centre; fresh-air vent below |
| Bolster, left to right | BAT 2, BAT 1, ALT 1, ALT 2; STRB, LAND, ICE; PROBE HEAT; OXY; ice protection (on/off, norm/high, MAX, BKUP, W/S); INST LIGHTS knob; CHECKLIST wheel |
| Below the displays | Two touch controllers side by side, then the autopilot mode panel, then USB ports |
| Console switch panel | Climate controls; fuel pump BOOST / off / HIGH BOOST-PRIME; flaps UP / 50 / 100 |
| Console top | Power lever, mixture, fuel selector under a cover, headset jacks |
| Console left side | Circuit breakers, alternate static source, ELT remote, keyed starter disable |
| Console right side | Lever friction knob |
| Overhead | Parachute (CAPS) handle, emergency autoland button, task lights with dimmers |
| Cabin | Two front seats with 4-point restraints; rear bench split 60/40 with 3-point belts; USB-C and headset points |

## Limits (POH section 2)

| Item | Value |
| --- | --- |
| Vne / Vno | 205 / 176 KIAS to 17,500 ft, falling linearly to 175 / 150 at FL250 |
| Vo | 140 KIAS at 3,600 lb |
| Vfe | 150 KIAS at 50 %, 110 KIAS at 100 % |
| White / green / yellow arcs | 64-110 / 74-176 / 176-205 KIAS |
| Max demonstrated parachute deployment | 140 KIAS |
| Engine | Continental TSIO-550-K, 315 bhp at 2,500 RPM |
| RPM | green 500-2,550, red above 2,550 |
| Manifold pressure | green 15-36.5, yellow 36.5-37.5, red 37.5-40 inHg |
| CHT | green 240-420, yellow 420-460, red above 460 F |
| TIT | green 1,000-1,750, red above 1,750 F |
| Oil temperature | green 100-240, red above 240 F; 100 F minimum for takeoff |
| Oil pressure | red 0-10, yellow 10-30, green 30-60, yellow 60-100, red above 100 psi |
| Fuel | 92 gal usable, 46 a side; 10 gal maximum imbalance; low-fuel yellow below 14 a side |
| Essential bus | red below 24.5 V, green 24.5-32 V |
| Weight / ceiling | 3,600 lb / FL250; no flaps above 17,500 ft |
| Autopilot speeds | minimum 85 / 80 / 75 KIAS and maximum 185 / 150 / 110 KIAS for flaps UP / 50 / 100 |

## Behaviour

- **Electrical** (PIM 11): 28 V. ALT 1 100 A at 27.7 V needs BAT 1 on. ALT 2 70 A at 28.7 V needs either battery on.
  BAT 1 feeds every bus. BAT 2 feeds Essential Bus 1 and back-feeds Essential Bus 2 only. ALT 2 cannot feed the A/C buses.
- **Breakers** (PIM fig. 11-2): 50 breakers across nine buses; pulling one removes that item.
- **Displays** (PIM 17): primary display runs from Essential Bus 1 or Main Bus 1, multifunction from Main Bus 2 or Main Bus 1,
  touch controller 1 from Essential Bus 1 or Main Bus 1, touch controller 2 from Essential Bus 2 or Main Bus 1.
  DISPLAY BACKUP puts flight instruments and engine data on both displays and turns touch controller 1 into the standby instrument.
- **Start** (PIM 3, 9; POH 4): BAT 1 on, starter enabled, engine knob BOTH, fuel on, mixture rich, pump BOOST, power about 1/4 in open.
  Oil pressure within 30 s. Crank no longer than 10 s, then cool 20 s.
- **Governor** (PIM 9): one power lever, propeller governed to 2,500 RPM.
- **Fuel** (PIM 10): with the cover closed the selector changes tank every 5 gal and never selects OFF. Opening the cover gives
  manual LEFT / RIGHT / OFF. HIGH BOOST only runs with MAP at or above 24 inHg, pressure altitude at or above 10,000 ft, or RPM below 500.
- **Flap protection** (PIM 8): no movement to UP below 74 KIAS, to 50 % outside 70-150 KIAS, or to 100 % above 110 KIAS.
- **Stall warning** (PIM 13): about 5 kt above the stall, with a stick shaker. Inhibited below 50 KTAS or 30 kt groundspeed.
- **Envelope protection** (PIM 15): above 200 ft AGL with the autopilot off. Bank engages at 45 and releases at 30 degrees;
  pitch at +17.5 and -15.5 degrees; airspeed at 200 KIAS. Holding the disconnect button interrupts it.
  If it works for 20 % of the last 120 s the autopilot engages in level mode.
- **Pitch wheel steps** (PIM 15): 0.5 degree, 100 fpm, 1 kt or 10 ft, by mode.
- **Ice protection** (PIM 16): NORM 30 s on, 90 s off; HIGH 2x flow; MAX 4x for 2 min then reverts; W/S about 3 s; BKUP pump 2 at 2x.
  Two 4.25 gal tanks.
- **Speeds** (POH 4): rotate 77-80, flaps up at 90, Vx 88, Vy 103, climb 120, approach 90-95 / 85-90 / 80-85, short field 79 KIAS.
- **Emergency autoland** (AOPA, MGA): level mode, about 10 s to reconsider, nearest suitable airport with a runway of at least 4,500 by 75 ft, 145 KIAS and about 800 fpm down,
  joins final near 5 nm, flaps 50 %, 95 KIAS, idle near 60 ft, brakes to a stop, mixture to cutoff. The autopilot disconnect button cancels it.
  It also starts by itself, for example after a minute in automatic level mode.

- **Parachute** (SR22 POH sections 3 and 7): cover off, both hands, straight down, 45 lb of pull or more. Nose low at first, about level
  8 s after deployment, less than 1,700 fpm down. Then mixture to cutoff and fuel off.
- **Automatic probe heat** (AIN): the G7+ adds automated pitot heat. The switching temperature used here is assumed.

## Assumed

- Cabin dimensions other than the published 49 in width and 50 in height
- Engine temperatures, fuel flow curves and handling, which are tuned to feel right between the published numbers
- Automatic probe heat switches on below 5 C outside air temperature
- What each breaker takes with it, where the manual only names the bus
- Oxygen use, ice protection fluid flow in gallons, and battery capacity
- The countryside, airports, frequencies and waypoints, which are fictional

## Where to read the originals

- PIM: https://takeflightsandiego.com/assets/documents/SR22T%20G7%20PIM%2098AT.pdf
- POH: https://palomaraviation.com/pdf/sr22t-g7-poh.pdf
- Configurator: https://configurator.cirrusaircraft.com/configurator/sr22t
- AOPA: https://www.aopa.org/news-and-media/all-news/2025/june/pilot/cirrus-autoland
- AIN: https://www.ainonline.com ("Cirrus Unveils First Autoland-equipped Piston Aircraft", 2025)
- SR22 POH: https://www.manualslib.com/manual/1355894/Cirrus-Sr22.html (pages 74 and 286)
- MGA: https://mikegoulianaviation.com/wp-content/uploads/2025/10/Understanding-the-G7.pdf
