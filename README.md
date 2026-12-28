# SR22T G7+ Flight Deck Explorer

A working SR22T G7+ flight deck in the browser, front and back seats. The cabin is measured from the manufacturer's configurator and from photographs of real airplanes. Every switch, knob, lever, breaker and touch screen is live and feeds one simulation of the electrical system, engine, fuel, ice protection, autopilot and flight.

![The flight deck from the left seat](renders/pilot.jpg)

**Open it:** download [`index.html`](index.html) and open it in a browser, or turn on GitHub Pages for this repository (Settings, Pages, deploy from `main`, root folder). It is one file with everything inside, so it also works offline.

## What you can do

- Sit in any of the four seats, look across from either door, and go close to 29 groups of controls
- Work 162 controls: power switches, 50 circuit breakers, levers, autopilot, side yokes, pedals, vents, lights, folding rear seats
- Use the primary and multifunction displays and two touch controllers, laid out like the real ones
- Follow 13 guided procedures, from cold start to landing. Any step can be done for you
- See Safe Return autoland pick a runway, land, stop and shut the engine down
- Pull the parachute, fail an alternator, lose a display, fly by hand
- Change to dusk or night, dim every light, and choose among the interiors offered for the airplane: grey or tan cabin, five leathers, black Alcantara or matching leather accents

| | |
| --- | --- |
| ![Across the cabin from the left door](renders/door.jpg) | ![Back seats](renders/bench.jpg) |
| ![Displays at dusk](renders/panel.jpg) | ![Tan cabin with Champagne leather](renders/tan.jpg) |
| ![Touch controllers and autopilot](renders/controllers.jpg) | ![Power lever, mixture and climate panel](renders/levers.jpg) |

More pictures are in [`renders/`](renders).

## What it is based on

Shapes and positions were measured from the manufacturer's interior views and from photographs of G7+ airplanes, then modeled from scratch. Labels, limits and behavior follow the published SR22T G7 Pilot's Information Manual and Operating Handbook, with G7+ additions such as emergency autoland. Screen layouts follow the real displays and are redrawn. Makers' logos are left off. [`docs/flight-deck-facts.md`](docs/flight-deck-facts.md) lists the measurements and every number with its source, and what was assumed. [`docs/rebuild-plan.md`](docs/rebuild-plan.md) shows how the cabin was rebuilt to match.

The countryside, airports, charts, waypoints and frequencies are made up. Engine and handling numbers between the published limits are tuned by feel.

**Not for flight training, planning or navigation.**

## Keyboard

| Key | Does |
| --- | --- |
| Arrow keys | Side yoke (down is nose up) |
| `W` `S` | Power lever |
| `Q` `E`, `B` | Rudder, brakes |
| `F` `V` | Flaps down, up |
| `Z` | Disconnect the autopilot |
| `1` to `4` | Left, right, back left, back right seat |
| Space, `Esc` | Pause, go back |

Links can open a place directly: `index.html#breakers`, `#guide-start`, `#backleft&night`, `#final&dusk`, `#across&tan&champagne&all-leather`.

## Folders

| Path | Contents |
| --- | --- |
| `blender/` | Python scripts that model the cabin, bake its light and render the stills. No imported meshes |
| `model/` | `flight-deck.blend` to open in Blender 5, the exported cockpit (GLB) and its reflection map |
| `renders/` | Cycles stills |
| `web/src/` | Simulation, displays, controls, camera, scenery and page code |
| `tests/` | Simulation and procedure tests, plus browser tests |
| `docs/` | Measurements, sourced facts and limits, rebuild plan |

## Build and test

```sh
npm install
npm test             # simulation and all 13 procedures
npm run build        # writes index.html
npm run test:page    # drives the page in Chrome (set CHROME_BIN if it is not found)
```

To rebuild the model and the pictures you need Python 3.13 with `bpy numpy scipy opencv-python-headless pillow`:

```sh
python blender/export.py 96 --probe                    # model/flight-deck.glb with baked light, about 25 minutes on two cores
npm run build
node web/tools/dump.mjs data                           # displays, scenery and switch positions for the pictures
python blender/stills.py data renders/full all 1 96    # Cycles renders, about 6 minutes each
python blender/finish.py renders/full                  # renders/*.jpg, plus smaller copies for the page
npm run build
python blender/stills.py data model/flight-deck.blend  # the lit scene with every camera, to open in Blender
```

## License

See [LICENSE](LICENSE) and [THIRD_PARTY.md](THIRD_PARTY.md). Cirrus, SR22T, Perspective Touch+ and Safe Return are trademarks of Cirrus Design Corporation. Garmin is a trademark of Garmin Ltd. Alcantara is a trademark of Alcantara S.p.A.
