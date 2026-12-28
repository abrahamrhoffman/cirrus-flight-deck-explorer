# Rebuild plan: match the real G7+ cabin

The first version had the right controls in roughly the right places, dressed in this project's own styling.
This plan replaces that with the real cabin, as the manufacturer's configurator shows it and as it looks in
photographs of G7+ airplanes.

## Reference

- Manufacturer's configurator, SR22T: three cabin renders on its summary page, all cabin, seat and accent
  options, and the "Cabin Aesthetics" material list for each
- Manufacturer's SR Series page: close-ups of the climate panel, engine knob, flap knob, side yoke,
  autopilot panel, USB-C ports, checklist wheel, door, back seats and overhead autoland button
- Photographs of G7+ airplanes: AOPA Pilot (June 2025) and two flying-club airplanes, N114RJ and N51RE
- SR22T G7 Pilot's Information Manual and Operating Handbook, for names, limits and logic

The pictures are used for measuring and comparing only. None of them is stored in this repository.

## Measuring

Matching points were picked in four of those pictures and solved together (bundle adjustment), with the known
size of the 14.1 inch displays for scale. Error is 1 to 6 pixels on pictures 3,100 pixels wide, about 2 to 5 mm at
the panel. The cabin came out 1.25 m wide without being told, against a published 49 in (1.245 m).

| Measured from the display plane | First version | Real |
| --- | --- | --- |
| Distance between display centres | 365 mm | 380 mm |
| Touch controller module | 183 mm below, 98 mm aft | 117 mm below, 152 mm aft |
| Autopilot panel | 278 mm below | 200 mm below |
| Climate panel | 413 mm below, 222 mm aft | 340 mm below, 299 mm aft |
| Side yoke disconnect button | 500 mm out, 170 mm aft | 373 mm out, 303 mm aft |

## What is different

| Area | First version | Real G7+ |
| --- | --- | --- |
| Materials | Spruce green, walnut, brass, cream piping | Black panel, charcoal or tan lower cabin, pale Alcantara above, satin silver trim. No wood |
| Glareshield | One smooth dome | Flat-topped hood over the displays, dropping in an S-curve to low shoulders, set to the pilot's side |
| Displays | One shared glass blade, 8 softkeys | Two separate bezels, 12 softkeys each, screwed strip between them with DISPLAY BACKUP and BARO |
| Switch row | Set into a wide bolster | Slim black bar under the primary display, grey paddles, dimmer knob and checklist wheel at its right end |
| Touch controllers | Two loose panels | One satin silver frame, higher and further aft, overlapping the displays |
| Below them | Closed housing | Autopilot panel, then an open shelf with two USB-C ports |
| Console | Walnut and green box | Silver-framed climate panel, silver rails running back around the armrest, black sides |
| Power lever | Leather roll | T-handle on a silver stem, red mixture knob beside it |
| Side yokes | Curved sticks | Angled black handles on a square satin tube that slides out of an opening in the dash, hat switch on top, red button at the inboard end |
| Breakers | Four columns | Four long rows on the console's left side; separate starter-disable and ELT panel ahead of them |
| Dash ends | Plain corners | Satin band and padded roll sweep round to the door posts; each yoke comes out of a rounded opening with white index marks |
| Doors | Walnut and leather | Satin wing under the window, wide armrest in the accent material with the pull along its edge, black door seal, silver-rimmed side pockets |
| Front seats | Fluted channels, slim headrests | Bolstered buckets, diamond-quilted band around a perforated centre, block headrests, silver harness buckle |
| Back seats | Plain bench | One-piece cushion, 60/40 split backs with a step beside the tall right-hand part, centre belt through the backrest, leather armrests and silver-rimmed slots at the sides |
| Overhead | Green spine | Brushed metal console that flares to black at the front, light plate with two silver spots and the cabin light switch, autoland button in its dished ring, parachute handle, grab straps, sun visors on their rails |
| Interiors offered | Invented default, five named options | Tan with Champagne, Mocha or Obsidian; Grey with Obsidian, Lunar or Graphite; all leather or Alcantara accents |
| Screens | Own layout | Laid out as in the airplane: engine strip on the multifunction display, map and system panes, icon home page on the touch controllers |

## Steps

1. **Measure.** Solve the cameras, record the real positions, and build a tool that lays the model over the reference views.
2. **Shell.** Door, rear and windshield openings, pillars, door seals, headliner, aft wall and rear oval window.
3. **Panel.** Hood, bezels, centre strip, engine plate and vents, switch bar, dash rolls.
4. **Centre stack and console.** Touch module, autopilot panel, shelf, climate panel, rails, levers, fuel selector, armrest, breakers.
5. **Hands and doors.** Side yokes, trim scales, door panels, pulls, side pockets, pedals.
6. **Seats.** Front buckets, quilting and perforation, harnesses, 60/40 bench, belts, rear side panels.
7. **Overhead.** Console, light plate, autoland plate, parachute handle, grab straps, visors.
8. **Materials and options.** The six real cabin and seat pairings, two accents, and matching stitching.
9. **Screens.** Primary display, multifunction display and touch controller pages rearranged to the real layout.
10. **Page.** New positions, close-ups and guide text for every control; interior picker with the real options.
11. **Compare.** Lay the model over all four reference views and correct it until edges line up.
12. **Light and pictures.** Bake the light again and render new stills, front and back.
13. **Test.** Every control, screen button and guide, on a phone, a phone held sideways and a desktop.
14. **Publish.** Push to the repository and update the page.

## Done when

- Panel, controls and console sit within about 1 cm of the measured positions
- Side by side with the reference views, shapes, materials and layout read as the same cabin
- Every control still works, and all tests pass

## Left out on purpose

- Manufacturer and avionics maker logos: the places where they sit are blank
- The reference pictures, the configurator's 3D model and the real screens' artwork: the geometry, textures and
  icons here are made from scratch
