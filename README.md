# Flight Deck Explorer

A working SR22T G7-series flight deck in the browser, front and back seats. Every switch, knob, lever, breaker and touch screen is live and feeds one simulation of the electrical system, engine, fuel, ice protection, autopilot and flight.

**Open it:** download [`index.html`](index.html) and open it in a browser, or turn on GitHub Pages for this repository (Settings, Pages, deploy from `main`, root folder). It is one file with everything inside, so it also works offline.

## What you can do

- Sit in any of the four seats, look around, and go close to 25 groups of controls
- Work 156 controls: power switches, 50 circuit breakers, levers, autopilot, side sticks, pedals, lights, folding rear seats
- Use the primary and multifunction displays and two touch controllers, including a live drawing of the power network
- Follow 13 guided procedures, from cold start to landing. Any step can be done for you
- See emergency autoland pick a runway, land, stop and shut the engine down
- Pull the parachute, fail an alternator, lose a display, fly by hand
- Change to dusk or night and dim every light

## What it is based on

Control positions, labels, limits and behaviour follow the published SR22T G7 Pilot's Information Manual and Operating Handbook, with G7+ additions such as emergency autoland. Shapes, colours and screen graphics are original work, not copies of the manufacturers' designs. [`docs/flight-deck-facts.md`](docs/flight-deck-facts.md) lists every number with its source, and what was assumed.

The countryside, airports, waypoints and frequencies are made up. Engine and handling numbers between the published limits are tuned by feel.

**Not for flight training, planning or navigation.**

## Keyboard

| Key | Does |
| --- | --- |
| Arrow keys | Side stick (down is nose up) |
| `W` `S` | Power lever |
| `Q` `E`, `B` | Rudder, brakes |
| `F` `V` | Flaps down, up |
| `Z` | Disconnect the autopilot |
| `1` to `4` | Left, right, back left, back right seat |
| Space, `Esc` | Pause, go back |

Links can open a place directly: `index.html#breakers`, `#guide-start`, `#backleft&night`, `#final&dusk`.

## Folders

| Path | Contents |
| --- | --- |
| `blender/` | Python scripts that model the cabin, bake its light and render the stills. No imported meshes |
| `model/` | The exported cockpit (GLB) and its reflection map |
| `renders/` | Cycles stills |
| `web/src/` | Simulation, displays, controls, camera, scenery and page code |
| `tests/` | Simulation and procedure tests, plus browser tests |
| `docs/` | Sourced facts and limits |

## Build and test

```sh
npm install
npm test             # simulation and all 13 procedures
npm run build        # writes index.html
npm run test:page    # drives the page in Chrome (set CHROME_BIN if it is not found)
```

To rebuild the model you need Python 3.13 with `bpy numpy scipy opencv-python-headless pillow`:

```sh
python blender/export.py 96 --probe                 # model/flight-deck.glb, about 15 minutes on two cores
node web/tools/dump.mjs data                        # displays and scenery for the stills
python blender/stills.py data renders/full all 1 96
```

## Licence

See [LICENSE](LICENSE) and [THIRD_PARTY.md](THIRD_PARTY.md). Cirrus, SR22T and Perspective Touch+ are trademarks of Cirrus Design Corporation.
