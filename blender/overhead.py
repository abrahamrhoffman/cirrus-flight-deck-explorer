"""Ceiling spine: task lights, emergency autoland button, parachute handle, reading lights, ambient strips."""
import math
import numpy as np
from geo import *
import cabin
from panel import ring, key, stitches


def oframe(y, drop):
    """Plate on the spine, seen looking up: right is +X, up the plate is aft."""
    e = .02; sl = float(cabin.ZR(y + e) - cabin.ZR(y - e)) / (2 * e); return Frame((0, y, float(cabin.ZR(y)) - drop), (1, 0, 0), (0, -1, -sl))


def spine(y):
    hw = np.interp(y, [-2.25, -1.9, -1.2, -.9, -.45, -.30, -.268], [.030, .050, .062, .076, .083, .078, .060]); d = np.interp(y, [-2.25, -2.0, -1.2, -.9, -.45, -.31, -.268], [.004, .022, .030, .040, .044, .040, .018]); return hw, d


def build(sc):
    L = sc.labels; ys = np.linspace(-.268, -2.25, 90); P = []
    for y in ys:
        hw, d = spine(y); z = float(cabin.ZR(y)); r = []
        for a, b in ((1.30, .06), (1.12, .30), (1.02, .72), (.94, .93), (.80, 1.0), (.4, 1.01), (0, 1.01)): r.append((a * hw, y, z - d * b - .0))
        r = r + [(-a, b, c) for a, b, c in r[::-1][1:]]; P.append(r)
    sc.add('spine', 'spruce', cabin.orient_up(grid(np.array(P))), 180)
    for s in (-1, 1): sc.add('spine', 'brass', tube(np.array([(s * spine(y)[0] * 1.02, y, float(cabin.ZR(y)) - spine(y)[1] * .72) for y in ys[2:-4]]), .0012, 6), 180)
    # ambient strips either side, aft of the front seats
    for s in (-1, 1): sc.add('spine', 'strip', tube(np.array([(s * (spine(y)[0] * 1.32 + .004), y, float(cabin.ZR(y)) - .0045) for y in np.linspace(-.95, -2.10, 40)]), .0036, 7), 180)
    tasks(sc, L, -.395, 'l', 'r', True); tasks(sc, L, -1.485, 'rl', 'rr', False); autoland(sc, L); caps(sc, L)
    # cabin speaker / microphone grille
    f = oframe(-.318, .0412); sc.add('spine', 'black', plate(rrect(.080, .020, .008), .0016, .0006).at(f), 40)
    for i in range(9): sc.add('spine', 'rubber', plate(circle(.0016, 10), .0002, 0).at(f, (i - 4) * .0075, 0, .0016))


def tasks(sc, L, y, a, b, crew):
    f = oframe(y, .0452 if crew else .0302 - .0005); w = .142 if crew else .108
    sc.add('spine', 'black', plate(rrect(w, .058, .012), .0024, .0010).at(f), 40); sc.add('spine', 'brass', ring(rrect(w + .0004, .0584, .0122), .0008, .0008).at(f), 180); f = f.sub(0, 0, .0024)
    for s, nm in ((-1, a), (1, b)):
        k = f.sub(s * (w / 2 - .024), -.004 if crew else -.0070, 0)
        sc.add('spine', 'steel', revolve([(.0185, 0), (.0185, .0020), (.0170, .0034), (.0150, .0034), (.0145, .0010)], 40, cap=False).at(k), 50)
        ball = revolve([(.0140, .0010), (.0132, .0055), (.0112, .0082), (.0100, .0086)], 36, cap=False); lens = revolve([(.0100, .0084), (.0060, .0090), (.001, .0092)], 28)
        sc.move('lt_task_' + nm, k, [('black2', ball), ('lamp', lens)], sharp=60, kind='lamp')
        d = f.sub(s * (w / 2 - .054), -.002, 0) if crew else f.sub(s * .030, .0212, 0); sc.move('kn_task_' + nm, d, [('black2', knob(.0068, .0085, 14)), ('ivory', box(.0010, .0036, .0006, .0002, 1).move(0, .0042, .0086))], kind='rotary')
        L.add(d, 0 if crew else -s * .0135, .0125 if crew else 0, 'DIM', .0017, 'g')
    if crew: L.add(f, 0, .0230, 'TASK LIGHTS', .0019, 'g')


def autoland(sc, L):
    f = oframe(-.515, .0452); sc.add('spine', 'black', plate(rrect(.128, .098, .012), .0028, .0010).at(f), 40); sc.add('spine', 'brass', ring(rrect(.1284, .0984, .0122), .0009, .0010).at(f), 180); f = f.sub(0, 0, .0028)
    L.add(f, 0, .0385, 'EMERGENCY AUTOLAND', .0036, 'w'); L.add(f, 0, .0315, 'PRESS IF THE PILOT CANNOT FLY', .0021, 'a'); L.add(f, 0, -.0350, 'HOLD 1 SECOND', .0020, 'g'); L.add(f, 0, -.0405, 'CANCEL: AP DISC ON SIDE STICK', .0017, 'g')
    sc.add('spine', 'steel', revolve([(.0245, 0), (.0245, .0040), (.0230, .0062), (.0205, .0062), (.0195, .0030), (.0190, .0008)], 56, cap=False).at(f, 0, .0010, 0), 40)
    sc.move('bt_autoland', f.sub(0, .0010, .0004), [('redlens', revolve([(.0178, 0), (.0178, .0048), (.0168, .0064), (.0110, .0074), (.001, .0078)], 48))], kind='key')


def caps(sc, L):
    f = oframe(-.745, .0405); sc.add('spine', 'black', plate(rrect(.118, .235, .016), .0022, .0008).at(f), 40); f = f.sub(0, 0, .0022)
    w = .0030
    for i, s in enumerate(np.linspace(-.0465, .0465, 13)):                                   # hazard band across the front
        L.rect(f, s, -.1080, .0036, .0090, 'r', spin=-.6)
    sc.add('spine', 'rubber', plate(rrect(.086, .150, .012), .0003, 0).at(f, 0, .0120, 0))
    h = f.sub(0, .0120, .0010); bar = tube(np.array([(-.034, 0, .0090), (-.026, 0, .0094), (0, 0, .0096), (.026, 0, .0094), (.034, 0, .0090)]), [.0058, .0070, .0073, .0070, .0058], 16)
    sc.move('hd_caps', h, [('red', bar), ('red', tube(np.array([(0, 0, -.012), (0, 0, .008)]), .0058, 14)), ('steel', revolve([(.0105, -.006), (.0105, .0), (.0085, .0014), (.0062, .0014)], 28, cap=False))], sharp=60, kind='pull')
    q = lambda k, z: np.column_stack([rrect(.098 - 2 * k, .164 - 2 * k, .014, 8) + [0, -.082], np.full(36, z)])
    R = np.array([q(0, 0), q(.0008, .0060), q(.0030, .0140), q(.0062, .0182), q(.0105, .0198)]); lid = grid(R, cu=True) + ngon(R[-1]); lid = lid + grid(R[:4] - [0, 0, .001], cu=True, flip=True)
    cv = f.sub(0, .0940, .0002); sc.move('cv_caps', cv, [('spruce', lid), ('red', box(.036, .009, .0040, .0018).move(0, -.1555, .0165))], sharp=50, kind='lid')
    lf = cv.sub(0, -.082, .0199); sc.caps_labels = [(lf, 0, .0420, 'PARACHUTE', .0060, 'w'), (lf, 0, .0300, '1  PULL COVER OFF', .0026, 'w'), (lf, 0, .0228, '2  PULL HANDLE DOWN', .0026, 'w'), (lf, 0, .0156, 'WITH BOTH HANDS', .0026, 'w')]
