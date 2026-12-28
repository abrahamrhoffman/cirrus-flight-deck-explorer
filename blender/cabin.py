"""Cabin lining, windows, doors, side panels, floor, and the bits of airframe you can see from inside.
Outlines are (y, q) on the cabin sheet (see shell.py), measured from the maker's own interior views."""
import math
import numpy as np
from geo import *
from shell import *

WS = np.array([(-.160, .0), (-.204, .050), (-.2350, .0906), (-.2570, .1413), (-.2740, .1920), (-.2920, .2445), (-.3080, .2971), (-.3260, .3505), (-.3390, .3840), (-.3520, .4202), (-.3650, .4610), (-.3780, .4926), (-.3860, .5150), (-.3890, .5350), (-.3840, .5530), (-.3720, .5730), (-.3600, .6000), (-.3510, .6330),
               (-.3410, .6670), (-.3290, .7120), (-.3220, .7580), (-.3200, .8040), (-.3195, .8500), (-.3195, .9090)])
DOOR_WIN = np.array([(-.4295, .1265), (-.4310, .1120), (-.4440, .0875), (-.4625, .0735), (-.4850, .0680), (-.57, .068), (-.72, .073), (-.87, .083), (-1.00, .093), (-1.075, .101), (-1.103, .114), (-1.121, .140), (-1.138, .190), (-1.166, .290), (-1.189, .385), (-1.205, .475), (-1.211, .570), (-1.202, .628),
                     (-1.175, .669), (-1.125, .6900), (-1.05, .6945), (-.98, .690), (-.9166, .6835), (-.8321, .6735), (-.7461, .6665), (-.6781, .6600), (-.630, .6550), (-.598, .6430), (-.572, .6220), (-.554, .5920), (-.541, .5520), (-.5345, .5150), (-.5245, .4700), (-.5130, .4300), (-.4960, .3700), (-.4820, .3200), (-.4660, .2600), (-.4530, .2130), (-.4410, .1730), (-.4330, .1430)])
REAR_WIN = np.array([(-1.283, .128), (-1.291, .107), (-1.314, .100), (-1.45, .117), (-1.65, .145), (-1.82, .172), (-1.905, .196), (-1.985, .240), (-2.043, .300), (-2.068, .358), (-2.055, .408), (-1.985, .447), (-1.834, .490), (-1.68, .525), (-1.54, .547),
                     (-1.43, .553), (-1.396, .538), (-1.376, .500), (-1.352, .400), (-1.318, .272), (-1.292, .172)])
SEAL = np.array([(-.3297, .045), (-.3115, .005), (-.2805, -.0525), (-.264, -.1145), (-.262, -.160), (-.274, -.198), (-.304, -.226), (-.350, -.234), (-.50, -.231), (-.82, -.217), (-1.03, -.204), (-1.115, -.190), (-1.160, -.160), (-1.182, -.100), (-1.196, .0), (-1.210, .100), (-1.236, .250), (-1.262, .420), (-1.277, .570), (-1.284, .650),
                 (-1.282, .740), (-1.273, .800), (-1.252, .848), (-1.21, .885), (-1.14, .902), (-1.04, .906), (-.90, .904), (-.76, .897), (-.64, .886), (-.57, .874), (-.535, .855), (-.515, .825), (-.507, .785), (-.505, .740), (-.503, .690), (-.4975, .630), (-.4919, .580), (-.4859, .540), (-.4766, .500), (-.4660, .460), (-.4541, .420), (-.4415, .380), (-.4286, .340),
                 (-.4127, .290), (-.3981, .240), (-.3830, .190), (-.3668, .140), (-.3492, .090)])
# knee pockets: (y, z, distance of the lip from the wall), front top corner first, down the front and aft along the lower lip. The two sides differ.
POCKET = {1: np.array([(.1500, .2600, .005), (.1555, .2520, .008), (.1520, .2400, .011), (.1390, .2140, .014), (.121, .1900, .013), (.098, .1755, .012), (.050, .1730, .015), (-.037, .1880, .026), (-.105, .2010, .041), (-.146, .2085, .053), (-.166, .2050, .076), (-.205, .2005, .098), (-.243, .2115, .081), (-.267, .2170, .057),
                       (-.293, .2300, .038), (-.314, .2500, .024), (-.308, .2690, .015), (-.280, .2735, .010), (-.228, .2660, .007), (-.093, .2600, .005), (.030, .2530, .003), (.110, .2565, .004), (.1370, .2595, .004)]),
          -1: np.array([(.1840, .2850, .002), (.1870, .2780, .005), (.1800, .2660, .009), (.155, .2320, .014), (.138, .2020, .017), (.112, .1820, .020), (.054, .1700, .030), (-.036, .1770, .041), (-.105, .1905, .051), (-.147, .2010, .060), (-.168, .2010, .078), (-.205, .1980, .096), (-.243, .2100, .080), (-.268, .2170, .058),
                        (-.300, .2260, .040), (-.326, .2460, .026), (-.324, .2700, .015), (-.296, .2790, .008), (-.228, .2740, .004), (-.094, .2690, .002), (.055, .2715, .001), (.140, .2790, .001), (.1690, .2835, .001)])}
CUP = (-.205, .196)                                       # drinks holder in the swell of the lower lip: y, z


def ccw(o):
    o = np.asarray(o, float); return o if np.sum(o[:, 0] * np.roll(o[:, 1], -1) - np.roll(o[:, 0], -1) * o[:, 1]) > 0 else o[::-1]


def loop(o, step=.016, n=6): return resample(ccw(spline(o, n, closed=True)), step)
def on(s, o, d=0.0): return side(o[:, 0], o[:, 1], d, s)


def orient_up(m):
    """Flip so faces look into the cabin."""
    p, n = _faces(m); c = np.column_stack([np.zeros(len(p)), p[:, 1], np.full(len(p), .72)]) - p; return m.flip() if (n * c).sum() < 0 else m


def orient_to(m, c):
    p, n = _faces(m); return m.flip() if (n * (np.asarray(c, float) - p)).sum() < 0 else m


def _faces(m):
    p = np.array([m.v[list(f)].mean(0) for f in m.f]); return p, np.array([np.cross(m.v[f[2]] - m.v[f[0]], m.v[f[-1]] - m.v[f[1]]) if len(f) >= 4 else np.cross(m.v[f[1]] - m.v[f[0]], m.v[f[2]] - m.v[f[0]]) for f in m.f])


def patch(sc, group, mat, s, outline, depth, r=.006, step=.03, holes=(), skirt=.008, sharp=60, hr=None, lines=()):
    """Padded panel lying on the cabin side: depth(y, q) is how far it stands into the cabin."""
    m = pillow(ccw(outline), lambda a, b, k: side(a, b, depth(a, b) - k, s), r, step, [ccw(h) for h in holes], skirt, hr=hr, lines=lines); sc.add(group, mat, orient_up(m), sharp)


def build(sc):
    lining(sc); windshield(sc); aft_wall(sc); walls(sc)
    for s in (-1, 1): seal(sc, s); door(sc, s); sill(sc, s); kick(sc, s); rear_panel(sc, s)
    floor(sc); exterior(sc)


# ---------------------------------------------------------------- lining and glass
def lining(sc):
    LQ = 2.2; Q = lambda o, s: np.column_stack([o[:, 0], (o[:, 1] / LEN(o[:, 0]) if s < 0 else 1 - o[:, 1] / LEN(o[:, 0])) * LQ])       # one sheet, belt to belt
    wins = [(loop(o), nm, s) for s in (-1, 1) for o, nm in ((DOOR_WIN, 'door'), (REAR_WIN, 'rear'))]
    e = resample(spline(WS, 6), .018, False); e[-1, 1] = LEN(e[-1, 0]) / 2; ed = np.vstack([Q(e, -1), Q(e, 1)[::-1][1:]]); aft = -2.60
    outer = ccw(np.vstack([resample(np.array([(aft, LQ), (aft, 0)]), .03, False), resample(np.array([(aft, 0), ed[0]]), .03, False)[1:], ed[1:], resample(np.array([ed[-1], (aft, LQ)]), .03, False)[1:-1]]))
    rw = rear_light(); holes = [Q(o, s) for o, _, s in wins] + [np.column_stack([rw[:, 0], .5 * LQ + rw[:, 1] / LEN(rw[:, 0]) * LQ])]
    holes += [Q(inset(trim(), .0060), s) for s in (-1, 1)] + [Q(circle(.0172, 30) + [-1.340, .078], s) for s in (-1, 1)]; lines = []                     # door trim, and the vents by the back seats
    mid = SEAL[(SEAL[:, 0] > -.51) & (SEAL[:, 1] > .04) & (SEAL[:, 1] < .79)]; mid = mid[np.argsort(mid[:, 1])]; ym = pchip(mid[:, 1], mid[:, 0]); wf = DOOR_WIN[(DOOR_WIN[:, 0] > -.56) & (DOOR_WIN[:, 1] > .12)]; wf = wf[np.argsort(wf[:, 1])]; yw = pchip(wf[:, 1], wf[:, 0])
    for q0, q1, fn in ((.060, .74, lambda q: ym(q) + .0185), (.060, .76, lambda q: ym(q)), (.145, .74, lambda q: ym(q) - .0185), *[(.150, .56, lambda q, k=k: (ym(q) - .0185) * (1 - k) + yw(q) * k) for k in (.36, .70)], (.080, .50, lambda q: (ym(q) + .0185) * .5 + pchip(WS[1:14, 1], WS[1:14, 0])(q) * .5)):          # clean edges along the step between seal and window
        q = np.linspace(q0, q1, 34); y = fn(q); lines += [Q(np.column_stack([y, q]), s) for s in (-1, 1)]
    sc.add('shell', 'suede', orient_up(surface(outer, [ccw(h) for h in holes], (.045, .04), lambda a, b: S(a, b / LQ), lines)), 180)
    for o, nm, s in wins:
        sc.add('shell', 'suede', orient_to(grid(np.array([on(s, inset(o, e_), d) for e_, d in ((0, 0), (.0025, -.0008), (.0062, -.0040), (.0080, -.0095))]), cu=True), (0, o[:, 0].mean(), .9)), 180)
        glaze(sc, [on(s, inset(o, e_), d) for e_, d in ((.0070, -.0090), (.0085, -.0065), (.026, -.0085), (.0285, -.0125))], lambda a, b: side(a, b, -.0118, s), inset(o, .027))
        if nm == 'door': placard(sc, s)
    f = lambda o, d: S(o[:, 0], .5 + o[:, 1] / LEN(o[:, 0])) - SN(o[:, 0], .5 + o[:, 1] / LEN(o[:, 0])) * d
    sc.add('shell', 'suede', orient_to(grid(np.array([f(inset(rw, e_), d) for e_, d in ((0, 0), (.003, -.001), (.007, -.006), (.008, -.018))]), cu=True), (0, -2.33, .9)), 180)
    glaze(sc, [f(inset(rw, e_), d) for e_, d in ((.0070, -.016), (.0085, -.014), (.030, -.016), (.0325, -.020))], lambda a, b: f(np.column_stack([a, b]), -.019), inset(rw, .031))


def glaze(sc, rows, fn, edge):
    """Black rubber band round a window, then the pane."""
    sc.add('shell', 'rubber', orient_up(grid(np.array(rows), cu=True)), 60); V, T = cdt(edge, [], (.10, .09)); sc.add('glass', 'glass', Mesh(fn(V[:, 0], V[:, 1]), T, V[T].reshape(-1, 2)), 180)


def rear_light():
    """Small lens-shaped window high in the aft roof: (y, metres right of centre)."""
    a = np.linspace(0, 2 * PI, 48, endpoint=False); c, s = np.cos(a), np.sin(a); return ccw(np.column_stack([-2.325 + .118 * np.where(s > 0, 1.0, .92) * s, .285 * np.sign(c) * np.abs(c) ** .92]))


def placard(sc, s):
    p = side(-.775, .112, -.0050, s); q = side(-.775, .132, -.0050, s); f = Frame(p, (0, -s, 0), q - p); f.o = f.o + f.n * .0006
    sc.add('shell', 'redplate', plate(rrect(.104, .0245, .002, 3), .0008, 0).at(f), 40)
    for i, (t, h) in enumerate((('EMERGENCY EXIT', .0030), ('HAMMER IS IN THE CENTER ARMREST. STRIKE A CORNER', .0016), ('OF THE WINDOW, THEN PUSH OUT AFTER IT FRACTURES', .0016))): sc.labels.add(f, 0, (.0072, .0004, -.0052)[i], t, h, lift=.0012)


def windshield(sc):
    e = resample(spline(WS, 6), .018, False); e[-1, 1] = LEN(e[-1, 0]) / 2; L = np.column_stack([e[:, 0], e[:, 1] / LEN(e[:, 0])]); E = np.vstack([L, np.column_stack([L[::-1][1:, 0], 1 - L[::-1][1:, 1]])])
    LQ = 2.2; t = np.gradient(np.column_stack([E[:, 0], E[:, 1] * LQ]), axis=0); n = np.column_stack([t[:, 1], -t[:, 0]]); n /= np.linalg.norm(n, axis=1, keepdims=True)
    if n[len(n) // 2, 0] < 0: n = -n                                                                             # points forward, out of the lining
    at = lambda k, d: S(E[:, 0] + n[:, 0] * k, np.clip(E[:, 1] + n[:, 1] * k / LQ, 0, 1)) - SN(E[:, 0], E[:, 1]) * d
    sc.add('shell', 'suede', orient_up(grid(np.array([at(k, d) for k, d in ((0, 0), (.004, -.0008), (.010, -.0050), (.0125, -.0130))]))), 180)
    sc.add('shell', 'rubber', orient_up(grid(np.array([at(k, d) for k, d in ((.0105, -.0125), (.030, -.0150), (.034, -.0190))]))), 60)
    o = np.vstack([E[:, ] * [1, LQ], resample(np.array([(.62, LQ * .97), (.66, LQ * .5), (.62, LQ * .03)]), .03, False)]); V, T = cdt(ccw(o), [], (.09, .09)); P = S(V[:, 0], V[:, 1] / LQ) + SN(V[:, 0], V[:, 1] / LQ) * .018; sc.add('glass', 'glass', Mesh(P, T, V[T].reshape(-1, 2)), 180)


def aft_wall(sc):
    """Suede bulkhead: a rounded frame with a dished centre panel and a small vent slot at the top."""
    y0 = -2.60; t = np.linspace(0, 1, 61); up = S(np.full(61, y0), t)[:, [0, 2]]; z = np.linspace(float(ZB(y0)), .30, 10)[1:]; w = wall_x(np.full(9, y0), z)
    o = ccw(np.vstack([up, np.column_stack([w, z]), np.column_stack([-w, z])[::-1]])); c = np.array([0, .74]); o = c + (resample(o, .03) - c) * 1.012; arch = lambda k: ccw(np.array([(.252 * k * np.sign(math.cos(a)) * abs(math.cos(a)) ** .85, .80 + (.262 if math.sin(a) > 0 else .20) * k * np.sign(math.sin(a)) * abs(math.sin(a)) ** .85) for a in np.linspace(0, 2 * PI, 72, endpoint=False)]))
    dome = lambda a, b: y0 - .10 * np.clip(1 - (a / .45) ** 2 - ((b - .70) / .46) ** 2, 0, 1); put = lambda a, b, k=0: np.column_stack([a, dome(a, b) - k, b]); A = arch(1)
    sc.add('shell', 'suede', orient_up(surface(o, [A], .06, put)), 180); rows = [put(q[:, 0], q[:, 1], k) for q, k in ((A, 0), (inset(A, .004), .001), (inset(A, .011), .006), (inset(A, .016), .016), (inset(A, .024), .028), (inset(A, .036), .034))]
    sc.add('shell', 'suede', orient_to(grid(np.array(rows), cu=True), (0, -2.2, .85)), 180); sc.add('shell', 'suede', orient_up(surface(inset(A, .036), [], .05, lambda a, b: put(a, b, .034))), 180)
    f = Frame.tilt((0, float(dome(np.array([0.]), np.array([1.092]))[0]) + .001, 1.092), -28); sc.add('shell', 'black', plate(rrect(.052, .015, .005), .003, .001).at(f, .0, 0, -.001), 40); sc.add('shell', 'rubber', plate(rrect(.040, .006, .0028), .0004, 0).at(f, 0, 0, .002), 40)


# ---------------------------------------------------------------- side walls
def walls(sc):
    for s in (-1, 1):
        pk = loop(POCKET[s][:, :2] - [0, .66], .010); q = lambda a, b, n: np.column_stack([np.linspace(a[0], b[0], n), np.linspace(a[1], b[1], n)])
        ty = np.concatenate([np.linspace(.52, -.31, 24), np.linspace(-.338, -1.092, 34), np.linspace(-1.12, -1.26, 6)]); top = np.where(ty > -.328, .002, np.where(ty > -1.095, pchip(WING_T[:, 0], WING_T[:, 1])(np.clip(ty, -1.092, -.3345)) - .0060, -.0300)); o = np.vstack([q((.52, -.66), (.52, .002), 18)[:-1], np.column_stack([ty, top])[:-1], q((-1.26, -.0300), (-1.26, -.66), 18)[:-1], q((-1.26, -.66), (.52, -.66), 50)[:-1]])
        sc.add('walls', 'skin', orient_up(surface(ccw(o), [pk], (.05, .05), lambda a, b: side(a, b, 0, s))), 180)
        ys = np.linspace(-.880, -2.62, 70); lo = np.where(ys > -1.20, -.036, np.where(ys > -1.46, -.075, -.030)); lo = np.convolve(np.pad(lo, 3, mode='edge'), np.ones(7) / 7, 'valid'); sc.add('shell', 'suede', orient_up(grid(np.array([side(ys, .002 + (lo - .002) * v, .0012, s) for v in (0, .3, .65, 1)]))), 180)
        ys = np.linspace(-1.2550, -2.62, 40); sc.add('walls', 'lining', orient_up(grid(np.array([side(ys, np.full(40, v), -.0012, s) for v in np.linspace(-.66, -.012, 14)]))), 180)


def seal(sc, s):
    """Fat black rubber seal all round the door."""
    o = loop(SEAL, .008); k = (np.arange(len(o)) % 2 == 0) | ((o[:, 0] > -.37) & (np.abs(o[:, 1]) < .09)); o = o[k]; w = .0186; pr = [(-w, .0004), (-w, .0028), (-w * .84, .0052), (-w * .52, .0061), (-w * .18, .0064), (w * .18, .0064), (w * .52, .0061), (w * .84, .0052), (w, .0028), (w, .0004)]
    sc.add('doors', 'rubber', orient_up(grid(np.array([on(s, inset(o, e), d) for e, d in pr]), cu=True)), 60)


WING_T = np.array([(-.3345, .0145), (-.382, .0190), (-.435, .0235), (-.50, .0275), (-.55, .0300), (-.69, .0360), (-.80, .0430), (-.87, .0440), (-.925, .0330), (-.99, .0110), (-1.055, -.0040), (-1.092, -.0130)])
# door armrest: its inboard edge and the crease where it meets the satin wing, front to back: (y, distance from the centreline, height)
ARM_EDGE = np.array([(-.3300, .5400, .6180), (-.3390, .5400, .6160), (-.3530, .5390, .6120), (-.3720, .5350, .6080), (-.3890, .5300, .6040), (-.4070, .5220, .6020), (-.4220, .5140, .6000), (-.4350, .5060, .5990), (-.4440, .4992, .5980), (-.4600, .4985, .5975), (-.5800, .4985, .5960), (-.7000, .5050, .5990), (-.7750, .5200, .6010), (-.8500, .5350, .6020), (-.9100, .5490, .6030), (-1.000, .5700, .6030), (-1.066, .5860, .6030)])
ARM_BACK = np.array([(-.3300, .5515, .6260), (-.3450, .5530, .6240), (-.4000, .5550, .6160), (-.4500, .5580, .6120), (-.5300, .5615, .6110), (-.7500, .5630, .6120), (-.9000, .5720, .6130), (-1.000, .5860, .6130), (-1.066, .6000, .6130)])
PULL = (-.590, -.721)
_tt = np.array([(-1.103, .114), (-1.075, .101), (-1.00, .093), (-.87, .083), (-.72, .073), (-.57, .068), (-.4850, .0680), (-.4625, .0735), (-.4440, .0875), (-.4310, .1120), (-.4295, .1265)]); TRIM_TOP = pchip(_tt[:, 0], _tt[:, 1])
def trim(): ys = np.linspace(-.3405, -1.100, 44); return resample(ccw(np.vstack([_tt + [0, .0010], [(-.3835, .1265), (-.3640, .072)], np.column_stack([ys, pchip(WING_T[:, 0], WING_T[:, 1])(ys) - .0060])])), .010)          # suede between the door window and the wing: it leaves the cabin side, so the lining has a hole behind it
FLARE = pchip([-1.11, -1.092, -1.00, -.90, -.80, -.70, -.60, -.50, -.43, -.40, -.38, -.365, -.350, -.30], [.004, .010, .030, .041, .045, .0432, .0389, .0345, .0290, .0244, .0177, .0108, .0075, .0075])          # how far the trim under the window has come inboard by the top of the wing


def door(sc, s):
    """Lower half of a door: a satin wing that sweeps inboard, a wide armrest with the pull along its edge, and a panel that slopes back to the sill."""
    ex, ez, bx, bz = (pchip(o[:, 0], o[:, k]) for o in (ARM_EDGE, ARM_BACK) for k in (1, 2)); wt = pchip(WING_T[:, 0], WING_T[:, 1]); cl = lambda y: np.clip(y, -1.066, -.330); wall = lambda y, z: np.abs(side(np.atleast_1d(y), np.atleast_1d(z) - .66, 0, 1)[:, 0]); at = lambda x, y, z: np.stack([s * x, y, z], -1)
    # suede below the window sweeps inboard to meet the wing
    top = lambda y: np.where(y > -.4295, .1265, TRIM_TOP(np.clip(y, -1.103, -.4295))); o = trim()
    def ds(a, b): v = np.clip((b - wt(a)) / np.maximum(top(a) - wt(a), .01), 0, 1); return .0004 + FLARE(a) * (1 - v) ** 1.5
    patch(sc, 'doors', 'suede', s, o, ds, .0004, (.020, .011), skirt=.030, sharp=180, lines=[np.vstack([(q := inset(o, e)), q[:1]]) for e in (.0060, .0110)])
    # satin wing panel under it
    ys = np.linspace(-.3345, -1.092, 42); wb = lambda y: bz(cl(y)) - .6590 - .030 * smoothstep(-1.066, -1.092, y); o = np.vstack([np.column_stack([ys, wt(ys)]), np.column_stack([ys[::-1], wb(ys[::-1])])]); o = round_poly(resample(o, .02), .006, 2)
    def dw(a, b): u = np.clip((wt(a) - b) / np.maximum(wt(a) - wb(a), 1e-3), 0, 1); h = FLARE(a) + .0034; return h + (np.maximum(wall(a, bz(cl(a))) - bx(cl(a)), h) - h) * (.30 * u + .70 * u ** 2) * (1 - .55 * smoothstep(-1.060, -1.092, a))
    o = resample(ccw(o), .008); patch(sc, 'doors', 'band', s, o, dw, .0035, (.026, .010), skirt=.010, lines=[np.vstack([(q := inset(o, e)), q[:1]]) for e in (.0065, .0125)] + [np.column_stack([np.full(k, y), np.linspace(float(wb(y)) + .0165, float(wt(y)) - .0165, k)]) for y in np.arange(-.3520, -.470, -.0085) if (k := int((float(wt(y)) - float(wb(y)) - .033) / .0085) + 1) > 1])
    # armrest: sections from the crease over the top and round the edge; the edge steps back behind the pull and leaves a slot for the fingers
    n0, n1 = PULL[0] + .0035, PULL[1] - .0130; stops = [(n0, 0, .0255), (-.612, .0255, .0365), (-.700, .0365, .0255), (n1, .0255, 0)]; ys = np.r_[np.linspace(-.330, -.462, 28), np.arange(-.480, -1.060, -.020), -1.066]; ys = ys[np.min(np.abs(ys[:, None] - np.array([q[0] for q in stops])), 1) > .004]; st = [(y, None) for y in ys] + [(y + e, w) for y, w0_, w1_ in stops for e, w in ((.0004, w0_), (-.0004, w1_))]; st.sort(key=lambda q: -q[0]); rec = 0.0; S_ = []
    for y, w in st: rec = rec if w is None else w; S_.append((y, rec))
    def sec(y, r):
        x0, z0, x1, z1 = float(bx(y)), float(bz(y)), float(ex(y)) + r, float(ez(y)); w = x0 - x1; k = min(1, w / .030); L = lambda t, h: (x0 - w * t, z0 + (z1 - z0) * t + h * k)
        return np.array([(x0 + .005, z0 - .006), (x0 - .0008, z0 - .0006), (x0 - .0050 * k, z0 + .0022 * k), L(.35, .0036), L(.70, .0030), (x1 + .0060 * k, z1 + .0022 * k), (x1 + .0018 * k, z1 + .0003), (x1, z1 - .0035), (x1 + .0003, z1 - .0100), (x1 + .0020, z1 - .0150), (x1 + .0140, z1 - .0180)])
    G = [np.column_stack([s * (q := sec(y, r))[:, 0], np.full(len(q), y), q[:, 1]]) for y, r in S_]
    def close(q, y, d): c = q.mean(0); return [np.column_stack([c[0] + (q[:, 0] - c[0]) * k, np.full(len(q), y + d * h), c[2] + (q[:, 2] - c[2]) * k]) for k, h in ((.96, .0016), (.82, .0036), (.55, .0050), (.05, .0056))]
    G = close(G[0], -.330, 1)[::-1] + G + close(G[-1], -1.066, -1); sc.add('doors', 'accent', orient_to(grid(np.array(G)), (s * .42, -.70, 1.2)), 60)
    y_ = np.linspace(n0 - .001, n1 + .001, 9); sc.add('doors', 'rubber', orient_up(grid(np.array([at(ex(y_) + k, y_, ez(y_) + h) for k, h in ((.0385, .0015), (.0400, -.0400))]))), 60)
    # panel below: its rim stands just proud of the armrest's edge and it slopes back to the sill; scoop behind the pull, seam to the front piece
    rz = lambda y: ez(cl(y)) - .0145; ys = np.linspace(-.333, -1.07, 44); low = np.array([(-1.150, -.110), (-1.140, -.145), (-1.105, -.166), (-1.03, -.177), (-.82, -.190), (-.50, -.204), (-.352, -.207), (-.312, -.200), (-.292, -.178), (-.289, -.140), (-.298, -.090)])
    o = np.vstack([np.column_stack([ys, rz(ys) - .66]), spline(low, 4)]); o = resample(ccw(o), .012); sc_ = round_poly([(-.584, -.070), (-.600, -.112), (-.632, -.150), (-.712, -.152), (-.7265, -.126), (-.7265, -.070)], [.004, .016, .016, .012, .008, .004], 5)
    def dl(a, b):
        t = rz(a) - .66; v = np.clip((t - b) / (t + .204), 0, 1); D = np.maximum(wall(a, rz(a)) - ex(cl(a)) + .0040 - .0065, 0) * smoothstep(-.286, -.336, a) * smoothstep(-1.152, -1.066, a); P = np.column_stack([a, b]); k = np.where(inside(P, sc_), np.minimum(edge_dist(P, [sc_]) / .012, 1), 0); return .0065 + D * (1 - v) ** 1.05 - .034 * k * k * (3 - 2 * k)
    patch(sc, 'doors', 'skin', s, o, dl, .004, (.018, .012), lines=[np.vstack([sc_, sc_[:1]])] + [np.vstack([(q := inset(ccw(sc_), e)), q[:1]]) for e in (.004, .008, .012)] + [np.column_stack([np.full(9, y), np.linspace(-.185, q, 9)]) for y, q in ((-.300, -.100), (-.308, -.092), (-.316, -.084), (-.324, -.076), (-.332, -.068))])
    arc = spline([(-.4455, -.082), (-.452, -.094), (-.470, -.126), (-.486, -.158), (-.500, -.190)], 6); sc.add('doors', 'rubber', tube(np.array([side(a, b, float(dl(np.array([a]), np.array([b]))[0]) + .0001, s) for a, b in arc]), .0009, 6), 180)
    # door pull: a soft bar over a gloss one, hinged at its aft end
    y1 = PULL[1] + .012; p = np.array([s * (float(ex(-.655)) + .0112), y1, float(ez(-.655)) - .0095]); f = Frame(p, (0, 1, 0), (0, 0, 1)); L = PULL[0] - PULL[1]; up = 1 if f.n[0] * -s > 0 else -1
    if up < 0: f = Frame(p, -f.r, (0, 0, 1))
    x = L / 2 * up - .012 * up; sc.move('hd_door_' + 'lr'[s > 0], f, [('grip', box(L, .0205, .0215, .0070, 4).move(x, 0, 0)), ('gloss', box(L * .95, .0050, .0150, .0020, 3).move(x, -.0112, -.0008)), ('gloss', prism([(-.016, -.010), (.004, -.010), (.004, .006), (-.010, .006)], .0140, .002).move(-up * .002, 0, 0))], sharp=50, kind='pull')


def sill(sc, s):
    """Side wall round the lower half of the door: it stands inboard of the seal and rolls over to it, with a seam at each end of the sill."""
    o = loop(SEAL, .014); f = o[:, 1] < -.050; k = np.argmax(~f); o = np.roll(o, -k, 0); f = np.roll(f, -k); o = o[f]; o = o if o[0, 0] > o[-1, 0] else o[::-1]; t = np.gradient(o, axis=0); n = np.column_stack([t[:, 1], -t[:, 0]]); n /= np.linalg.norm(n, axis=1, keepdims=True); c = np.array([-.70, .0]); n *= np.sign(((o - c) * n).sum(1))[:, None]
    e = np.r_[0, np.cumsum(np.linalg.norm(np.diff(o, axis=0), axis=1))]; w = smoothstep(0, .050, e) * smoothstep(0, .060, e[-1] - e); low = smoothstep(-.3, .9, -n[:, 1]); rows = []
    for r, d in ((.0190, .0010), (.0205, .0060), (.0232, .0120), (.0275, .0172), (.0330, .0202), (.0400, .0212), (.052, .0210), (.070, .0190), (.092, .0140), (.114, .0070), (.132, .0008)):
        q = o + n * (np.minimum(r, .052) + (r - min(r, .052)) * (.55 + .75 * low))[:, None]; q[:, 1] = np.maximum(q[:, 1], -.645); rows.append(side(q[:, 0], q[:, 1], .0008 + d * w, s))
    sc.add('walls', 'skin', orient_up(grid(np.array(rows))), 180)
    for y in (-.495, -.830):
        i = int(np.argmin(np.abs(o[:, 0] - y) + 9 * (o[:, 1] > -.15))); p = np.array([r[i] for r in rows[2:9]]); sc.add('walls', 'rubber', tube(spline(p, 4) + [-s * .0002, 0, 0], .0008, 5), 180)


def kick(sc, s):
    """Knee pocket in the side wall: dark well with a shelf, a flat satin silver lip that swells inboard round the drinks holder, and the fairing below it."""
    q = spline(POCKET[s], 8, closed=True); q = resample(np.asarray(q), .0065); q = q if np.sum(q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]) > 0 else q[::-1]; sg = np.array([np.sign(s), 0, 0]); d = q[:, 2]
    t = np.roll(q, -2, 0) - np.roll(q, 2, 0); n = np.column_stack([t[:, 1], -t[:, 0]]); n /= np.linalg.norm(n, axis=1, keepdims=True)                   # points away from the opening
    def at(e, h, k=None): o = q[:, :2] + n * (np.ones(len(q)) * e)[:, None]; return side(o[:, 0], o[:, 1] - .66, 0, s) - sg * ((d if k is None else k) + h)[:, None]
    H = np.ones(len(q)); sc.add('walls', 'silver', orient_to(grid(np.array([at(e, h * H) for e, h in ((.0002, -.0090), (0, -.0010), (.0009, .0008), (.0118, .0022), (.0132, .0014), (.0142, -.0024), (.0142, -.0060))]), cu=True), (0, -.05, .45)), 40)
    # fairing from the lip back to the wall, long and full below the drinks holder
    low = np.clip(-n[:, 1], 0, 1) ** 1.5; reach = .030 + 1.1 * d * (1 + .5 * low); rows = []
    for k in np.linspace(0, 1, 9): e = .0140 + reach * k; e = np.minimum(e, np.where(n[:, 1] < -.05, (q[:, 1] - .012) / np.maximum(-n[:, 1], .05), 9)); rows.append(at(e, np.zeros(len(q)), (d - .0050) * (1 - smoothstep(.10 + .35 * low, 1, k)) + .0008))
    sc.add('walls', 'skin', orient_to(grid(np.array(rows), cu=True), (0, -.05, .45)), 180)
    # well
    in_ = inset(ccw(q[:, :2]), .004) - [0, .66]; back = side(in_[:, 0], in_[:, 1], -.050, s); sc.add('walls', 'lining', orient_to(grid(np.array([at(.0002, -.0085 * H), back]), cu=True), (0, -.05, .24)), 60)
    V, T = cdt(in_, [], .05); sc.add('walls', 'lining', orient_up(Mesh(side(V[:, 0], V[:, 1], -.050, s), T, V[T].reshape(-1, 2))), 60)
    # shelf with the drinks holder let into it
    c = side(CUP[0], CUP[1] - .66, .0560, s); f = Frame((c[0], CUP[0], CUP[1] - .010), (1, 0, 0), (0, 1, 0)); sc.add('walls', 'black2', revolve([(.0460, -.004), (.0455, -.0005), (.0375, 0), (.0370, -.002)], 40, cap=False).at(f), 60); sc.add('walls', 'lining', revolve([(.0370, 0), (.0350, -.070), (.001, -.070)], 36, cap=False).flip().at(f), 60)


REAR_TOP = np.array([(-1.245, -.050), (-1.32, -.040), (-1.375, -.012), (-1.43, .010), (-1.60, .014), (-1.85, .008), (-2.10, -.004), (-2.30, -.012)])


def rear_panel(sc, s):
    rt = pchip(REAR_TOP[:, 0], REAR_TOP[:, 1]); ys = np.linspace(-1.245, -2.14, 44); o = np.vstack([np.column_stack([ys, rt(ys)]), [(-2.14, -.40), (-1.50, -.40), (-1.245, -.40)]]); o = resample(ccw(o), .02)
    rec = round_poly([(-1.390, -.055), (-1.880, -.066), (-1.893, -.088), (-1.80, -.120), (-1.400, -.146), (-1.372, -.120)], [.018, .012, .010, .03, .02, .02], 5)
    slot = rrect(.275, .034, .0165, 8) + [-1.575, -.205]; slot[:, 1] += (slot[:, 0] + 1.575) * -.03
    def d(a, b): P = np.column_stack([a, b]); k = np.where(inside(P, rec), np.minimum(edge_dist(P, [rec]) / .014, 1), 0); return .011 + .020 * smoothstep(-1.24, -1.36, a) * smoothstep(.02, -.10, b) - .020 * k * k * (3 - 2 * k)
    rl = [np.vstack([(q := inset(ccw(rec), e)), q[:1]]) for e in (0, .007, .014)]
    patch(sc, 'walls', 'skin', s, o, d, .007, (.05, .035), [slot], skirt=.012, hr=.003, lines=rl)
    # leather rest: broad at the front, running out to a point
    a = np.linspace(0, 1, 24); top = np.column_stack([-1.385 - .475 * a, -.064 - .012 * a]); bot = np.column_stack([-1.385 - .475 * a, -.064 - .012 * a - (.062 * (1 - a) ** .8 + .012)]); q = resample(round_poly(np.vstack([top, bot[::-1]])[::3], .008, 3), .010)
    patch(sc, 'walls', 'leather', s, q, lambda y, b: d(y, b) * 0 + .013 + .034 * (1 - np.clip((-1.385 - y) / .475, 0, 1)) ** .7 + .004, .009, (.03, .012), skirt=.010, hr=.004)
    # slot with a silver rim
    k = lambda e, h: side(inset(slot, e)[:, 0], inset(slot, e)[:, 1], d(slot[:, 0], slot[:, 1]) + h, s); sc.add('walls', 'silver', orient_up(grid(np.array([k(-.0085, -.001), k(-.0080, .0030), (k(-.004, .0050)), k(0, .0030), k(.0008, -.006)]), cu=True)), 60)
    sc.add('walls', 'rubber', orient_to(grid(np.array([k(.0004, -.003), k(.0004, -.036)]), cu=True), side(-1.575, -.205, 0, s)), 60); sc.add('walls', 'rubber', orient_up(Mesh(np.vstack([k(.0004, -.034)]), [tuple(range(len(slot)))], slot)))
    # eyeball vent on the ledge, and the port plate below it
    v = side_frame(s, -1.340, .078, .001); eyeball(sc, v, .0215, 'walls', 'vt_r' + 'lr'[s > 0], (s * .20, -1.52, 1.02))
    f = side_frame(s, -1.318, -.092, .024); pl = round_poly([(-.030, .024), (.026, .024), (.034, .004), (.022, -.026), (-.026, -.026)], .007, 5)
    sc.add('walls', 'silver', plate(ccw(pl * [-s, 1]) if s > 0 else ccw(pl), .0045, .0018).at(f), 40); sc.add('walls', 'black', plate(inset(ccw(pl * [-s, 1]) if s > 0 else ccw(pl), .0038), .0052, .0004).at(f), 40)
    port(sc, f.sub(-.012, .006, .0052), 'usb'); port(sc, f.sub(.013, .006, .0052), 'jack'); sc.labels.icon(f, .013, -.0125, 'phones', .0070, 'g', lift=.0055)


def eyeball(sc, f, r, group, name, at=None):
    """Satin silver swivel vent: two rolled rings, and a ball with a short nozzle that turns in them, aimed at the point `at`."""
    k = r / .0318; sc.add(group, 'silver', revolve([(r, -.0020), (r, .0030 * k), (r * .985, .0052 * k), (r * .955, .0062 * k), (r * .925, .0054 * k), (r * .900, .0036 * k), (r * .870, .0030 * k), (r * .845, .0042 * k), (r * .820, .0046 * k), (r * .795, .0036 * k), (r * .765, .0004 * k), (r * .735, -.0040 * k), (r * .720, -.0080 * k)], 64, cap=False).at(f), 60)
    b = r * .70; c = f.sub(0, 0, -.0100 * k); sc.add(group, 'black', revolve([(r * .75, -.0085 * k), (.001, -.0085 * k)], 36, cap=False).at(f), 40); a = np.linspace(math.radians(89), math.radians(43), 9)
    ball = revolve([(b * math.sin(t), b * math.cos(t)) for t in a] + [(r * .470, r * .56), (r * .470, r * .70), (r * .458, r * .722), (r * .434, r * .724), (r * .420, r * .70), (r * .408, r * .36), (r * .400, r * .08)], 52, cap=False)
    flap = join([revolve([(r * .355, r * .015), (r * .350, r * .030), (r * .10, r * .040), (r * .085, r * .075), (r * .06, r * .090), (.0002, r * .094)], 40)]).rot('X', 34).move(0, 0, r * .30); n = f.n
    if at is not None: n = np.asarray(at, float) - c.o; n /= np.linalg.norm(n); n = n * .80 + f.n * .20; n /= np.linalg.norm(n)
    u = f.u - n * f.u.dot(n); u /= np.linalg.norm(u); g = Frame(c.o, np.cross(u, n), u); sc.move(name, g, [('silver', ball), ('silver', flap), ('rubber', revolve([(r * .404, r * .10), (.001, r * .10)], 32, cap=False))], sharp=50, kind='vent')


def side_frame(s, y, q, d):
    """Plate on the side wall, facing inboard."""
    p = side(y, q, d, s); u = side(y, q + .004, d, s) - p; return Frame(p, (0, -s, 0), u)


def port(sc, fr, kind):
    if kind == 'usb':
        o = rrect(.0092, .0034, .0017, 5); sc.add('small', 'steel', bezel(rrect(.0125, .0064, .0032, 6), o, .0012, .0003).at(fr), 40); sc.add('small', 'rubber', ngon(np.column_stack([o, np.full(len(o), .0002)])).at(fr))
    else: sc.add('small', 'steel', revolve([(.0075, 0), (.0075, .0025), (.0066, .0032), (.0046, .0032), (.0044, .0004), (.001, .0003)], 24).at(fr), 40)


# ---------------------------------------------------------------- floor and airframe
def floor(sc):
    ys = np.linspace(.52, -2.05, 65); sc.add('floor', 'carpet', orient_up(grid(np.array([np.column_stack([f * (wall_x(ys, 0) + .002), ys, np.zeros(65)]) for f in np.linspace(-1, 1, 25)]))))
    ys = np.linspace(-2.03, -2.72, 18); sc.add('floor', 'carpet', orient_up(grid(np.array([np.column_stack([f * (wall_x(ys, .30) + .002), ys, np.full(18, .30)]) for f in np.linspace(-1, 1, 21)]))))            # baggage deck behind the bench
    sc.add('floor', 'carpet', orient_up(grid(np.array([[(-.57, -2.03, .0), (.57, -2.03, .0)], [(-.57, -2.03, .30), (.57, -2.03, .30)]]))).flip())
    x = np.linspace(-.58, .58, 29); sc.add('floor', 'lining', orient_up(grid(np.array([np.column_stack([x, np.full(29, y), np.full(29, z)]) for y, z in spline([(.40, .0), (.49, .10), (.51, .28), (.47, .46), (.30, .575)], 4)]))), 180)
    # seat rails, gold-anodised with a row of lock holes
    for s in (-1, 1):
        for dx in (-.150, .150):
            X = s * .290 + dx; sc.add('floor', 'gold', box(.024, .86, .012, .002).move(X, -.80, .007), 40); sc.add('floor', 'rubber', join([plate(circle(.0045, 12), .0004, 0).move(X, y, .0130) for y in np.arange(-1.19, -.40, .0254)]))


def exterior(sc):
    ys = np.linspace(.648, 2.05, 39); t = np.linspace(0.0, 1, 61); Y, T = np.meshgrid(ys, t, indexing='ij')
    P = S(Y, T); P[..., 2] -= .012; m = grid(P); m = orient_out(m)
    sc.add('ext', 'paint', m, 180)
    k = [i for i, x in enumerate(t) if .32 <= x <= .68]
    Q = S(Y[:, k], T[:, k]) + SN(Y[:, k], T[:, k]) * .0015; Q[..., 2] -= .012; sc.add('ext', 'paint2', orient_out(grid(Q)), 180)
    # spinner, out of sight below the top of the cowling
    sp = revolve([(.17, 0), (.165, .06), (.145, .14), (.105, .22), (.05, .285), (0.001, .305)], 40)
    fr = Frame((0, 2.06, .40), (1, 0, 0), (0, 0, -1)); fr.n = np.array([0, 1.0, 0]); sc.add('ext', 'paint2', orient_out(sp.at(fr)), 180)
    # propeller: three blades and hub on one node, axis = local Z (nose)
    pf = Frame((0, 2.10, .40), (-1, 0, 0), (0, 0, 1)); blades = []
    for i in range(3):
        rows = []
        for r in np.linspace(.10, .99, 15):
            k = (r - .10) / .89; ch = (.075 + .085 * math.sin(min(1, k * 1.35) * PI * .62)) * (1 - .55 * smoothstep(.82, 1, k)); tw = math.radians(62 - 44 * k ** .7); th = .16 - .10 * k; af = airfoil(0, 1, 9)
            u = (af[:, 0] - .38) * ch; w = af[:, 1] * ch * th / .145; rows.append(np.column_stack([u * math.cos(tw) - w * math.sin(tw), np.full(len(af), r), u * math.sin(tw) + w * math.cos(tw)]))
        blades.append(closed_ends(np.array(rows)).rot('Z', 120 * i))
    for b in blades: orient_out(b, tuple(b.v.mean(0)))
    tips = []
    for i in range(3): tips.append(box(.10, .055, .022, .004).move(0, .955, 0).rot('Z', 120 * i))
    sc.move('ex_prop', pf, [('black', join(blades))], 60)
    # wings, with separate flaps and ailerons
    for s in (-1, 1):
        def wing(x0, x1, a, b, n=9):
            xs = np.linspace(x0, x1, n); rows = []
            for x in xs:
                k = (x - .55) / (5.85 - .55); ch = 1.30 - .52 * k; le = -.33 - .10 * k; z = -.03 + .30 * k; af = airfoil(a, b)
                rows.append(np.column_stack([np.full(len(af), s * x), le - af[:, 0] * ch, z + af[:, 1] * ch]))
            P = np.array(rows); return P
        body = wing(.635, 5.70, 0, .74, 21); g = orient_out(closed_ends(body), (s * 3, -.9, .1)); sc.add('ext', 'paint', g, 60)
        # leading edge strip
        af = airfoil(0, .74); k = [i for i in range(len(af)) if af[i, 0] < .045]
        L = body[:, k]; L = L + (L - np.array([0, -.9, .1])) * 0; sc.add('ext', 'steelwing', orient_out(grid(L + np.array([0, .0015, 0.0015])), (s * 3, -.9, .1)), 180)
        for nm, x0, x1 in (('flap', .64, 3.05), ('ail', 3.10, 5.10)):
            P = wing(x0, x1, .745, 1.0, 7); hinge = P[:, :].reshape(-1, 3); hy = P[..., 1].max(1); hz = P[..., 2].mean(1)
            o = np.array([s * (x0 + x1) / 2, (hy[0] + hy[-1]) / 2, (hz[0] + hz[-1]) / 2 - .02]); d = np.array([P[-1, 0, 0] - P[0, 0, 0], hy[-1] - hy[0], hz[-1] - hz[0]])
            fr = Frame(o, d * s, (0, 0, 1))
            g = orient_out(closed_ends(P), tuple(P.reshape(-1, 3).mean(0))); g.v = np.column_stack([(g.v - fr.o) @ fr.r, (g.v - fr.o) @ fr.u, (g.v - fr.o) @ fr.n])
            sc.move(f'ex_{nm}_{"l" if s < 0 else "r"}', fr, [('paint' if nm == 'flap' else 'paint', g)], 60)
        k0 = wing(5.10, 5.70, .745, 1.0, 3); sc.add('ext', 'paint', orient_out(closed_ends(k0), tuple(k0.reshape(-1, 3).mean(0))), 60)
        # upturned tip
        tip = []
        for i, a in enumerate(np.linspace(0, 1, 9)):
            x = 5.70 + .20 * math.sin(a * PI / 2); z = -.03 + .30 * (5.70 - .55) / 5.30 + .16 * (1 - math.cos(a * PI / 2)); ch = .79 * (1 - .35 * a); le = -.427 - .22 * a
            af = airfoil(0, 1); tip.append(np.column_stack([np.full(len(af), s * x) - s * 0 , le - af[:, 0] * ch, z + af[:, 1] * ch * (1 - .5 * a)]))
        sc.add('ext', 'paint2', orient_out(closed_ends(np.array(tip)), (s * 5.7, -.8, .35)), 180)


def airfoil(a, b, n=18):
    """Closed section between chord fractions a and b."""
    x = a + (b - a) * (1 - np.cos(np.linspace(0, PI, n))) / 2 if a == 0 else np.linspace(a, b, max(4, n // 3))
    t = 5 * .145 * (.2969 * np.sqrt(x) - .1260 * x - .3516 * x ** 2 + .2843 * x ** 3 - .1036 * x ** 4); cam = .02 * 4 * x * (1 - x)
    up, lo = np.column_stack([x, cam + t]), np.column_stack([x, cam - t])
    return np.vstack([up[::-1], lo[1:] if a == 0 else lo])


def orient_out(m, c=None):
    p = np.array([m.v[list(f)].mean(0) for f in m.f]); n = np.array([np.cross(m.v[f[2]] - m.v[f[0]], m.v[f[-1]] - m.v[f[1]]) if len(f) >= 4 else np.cross(m.v[f[1]] - m.v[f[0]], m.v[f[2]] - m.v[f[0]]) for f in m.f])
    q = p - (np.column_stack([np.zeros(len(p)), p[:, 1], np.full(len(p), .4)]) if c is None else np.array(c)); return m.flip() if (n * q).sum() < 0 else m
