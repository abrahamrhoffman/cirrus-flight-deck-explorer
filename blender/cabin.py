"""Cabin shell, windows, doors, floor, and the bits of airframe you can see from inside."""
import math
import numpy as np
from geo import *

ZR = pchip([-2.9, -2.6, -2.1, -1.6, -1.1, -.7, -.35, -.1, .15, .4, .62, .9, 1.4, 2.05], [.86, .965, 1.115, 1.215, 1.262, 1.272, 1.255, 1.212, 1.135, 1.015, .885, .80, .72, .60])
HW = pchip([-2.9, -2.6, -2.1, -1.6, -1.1, -.5, 0, .3, .62, .9, 1.4, 2.05], [.36, .44, .545, .605, .622, .622, .605, .575, .515, .46, .36, .20])
ZB = pchip([-2.9, .6, 1.2, 2.05], [.60, .60, .56, .47])
LQ = 2.2          # nominal belt-to-belt arc, turns t (0..1) into metres
NX, NZ = 2.55, 2.25


def _section(y, n=241):
    th = np.linspace(PI, 0, n); c, s = np.cos(th), np.sin(th)
    x = HW(y) * np.sign(c) * np.abs(c) ** (2 / NX); z = ZB(y) + (ZR(y) - ZB(y)) * np.abs(s) ** (2 / NZ)
    d = np.concatenate([[0], np.cumsum(np.hypot(np.diff(x), np.diff(z)))]); t = np.linspace(0, 1, 121) * d[-1]
    return np.interp(t, d, x), np.interp(t, d, z)


from scipy.interpolate import RectBivariateSpline
_Y = np.linspace(-2.9, 2.05, 200); _T = np.linspace(0, 1, 121)
_XZ = np.array([_section(y) for y in _Y])
_SX = RectBivariateSpline(_Y, _T, _XZ[:, 0], s=0); _SZ = RectBivariateSpline(_Y, _T, _XZ[:, 1], s=0)


def S(y, t):
    y = np.asarray(y, float); t = np.clip(np.asarray(t, float), 0, 1)
    return np.stack([_SX.ev(y, t), y, _SZ.ev(y, t)], -1)


def SN(y, t):
    """Outward unit normal of the shell."""
    e = 1e-3; a = S(np.asarray(y) + e, t) - S(np.asarray(y) - e, t); t = np.clip(np.asarray(t, float), e, 1 - e)
    b = S(y, t + e) - S(y, t - e); n = np.cross(b, a); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return n


def roof_z(x, y):
    x = np.abs(np.asarray(x, float)); w = HW(y); q = np.clip(1 - (x / w) ** NX, 0, 1)
    return ZB(y) + (ZR(y) - ZB(y)) * q ** (1 / NZ)


def shell_x(y, z):
    """Inner half-width of the cabin at height z."""
    z = np.asarray(z, float); q = np.clip((z - ZB(y)) / (ZR(y) - ZB(y)), 0, 1); return np.where(z > ZB(y), HW(y) * (1 - q ** NZ) ** (1 / NX), wall_x(y, np.minimum(z, .6)))


# openings, as (y, t) outlines on the left; the right side mirrors t
_e = spline([(.17, 0), (.135, .04), (.06, .085), (-.02, .13), (-.15, .235), (-.225, .345), (-.25, .43), (-.255, .5)], 8)
WS_EDGE = np.vstack([_e, np.column_stack([_e[::-1][1:, 0], 1 - _e[::-1][1:, 1]])])
DOOR_WIN = round_poly([(-.135, .036), (-.150, .132), (-.265, .262), (-.60, .272), (-.905, .268), (-.985, .036)], [.07, .3, .11, .5, .10, .06], 10)
REAR_WIN = round_poly([(-1.085, .036), (-1.065, .262), (-1.50, .247), (-1.93, .135), (-2.0, .036)], [.06, .10, .30, .16, .07], 10)


def q2(o): return np.column_stack([o[:, 0], o[:, 1] * LQ])
def fromq(a, b): return S(a, b / LQ)
def ccw(o):
    a = np.sum(o[:, 0] * np.roll(o[:, 1], -1) - np.roll(o[:, 0], -1) * o[:, 1]); return o if a > 0 else o[::-1]


def off(o, d):
    """Shell point for a (y, q) outline, pushed out along the normal by d."""
    return S(o[:, 0], o[:, 1] / LQ) + SN(o[:, 0], o[:, 1] / LQ) * d


def build(sc):
    wins = []
    for base, nm in ((DOOR_WIN, 'door'), (REAR_WIN, 'rear')):
        o = resample(ccw(q2(base)), .016); wins.append((o, nm, 'l'))
        m = base.copy(); m[:, 1] = 1 - m[:, 1]; wins.append((resample(ccw(q2(m)), .016), nm, 'r'))
    edge = resample(q2(WS_EDGE), .018, closed=False)
    outer = np.vstack([[(-2.72, 0)], edge, [(-2.72, LQ)]])
    outer = ccw(np.vstack([resample(np.vstack([[(-2.72, LQ)], [(-2.72, 0)]]), .03, False), resample(np.array([(-2.72, 0), edge[0]]), .03, False)[1:],
                           edge[1:], resample(np.array([edge[-1], (-2.72, LQ)]), .03, False)[1:-1]]))
    sh = surface(outer, [w[0] for w in wins], (.045, .04), fromq)
    c = sh.v[[f[0] for f in sh.f[:50]]]
    # interior face must look at the cabin centre
    p = sh.v[list(sh.f[0])]; n = np.cross(p[1] - p[0], p[2] - p[0])
    if n.dot(np.array([0, p[0][1], .7]) - p[0]) < 0: sh.flip()
    sc.add('shell', 'suede', sh, 180)

    # window reveals, seals and padded surrounds
    for o, nm, side in wins:
        rows = np.array([off(o, d) for d in (0, .012, .03)])
        m = grid(rows, cu=True); sc.add('shell', 'rubber', orient_in(m, o), 60)
        band = [(-.030, .000), (-.028, -.005), (-.020, -.009), (-.008, -.009), (-.001, -.005), (0, .002)]
        R = np.array([off(inset(o, e), d) for e, d in band])
        sc.add('trim', 'spruce', orient_up(grid(R, cu=True)), 60)
        sc.add('trim', 'brass', tube(off(inset(o, -.0318), -.0030), .0021, 6, closed=True), 180)
        V, T = cdt(o, [], (.10, .09)); P = S(V[:, 0], V[:, 1] / LQ) + SN(V[:, 0], V[:, 1] / LQ) * .028
        sc.add('glass', 'glass', Mesh(P, T, V[T].reshape(-1, 2)), 180)
    # windshield
    base = resample(np.vstack([[edge[-1]], [(.62, LQ * .97)], [(.66, LQ * .5)], [(.62, LQ * .03)], [edge[0]]]), .03, False)
    o = ccw(np.vstack([edge, base[1:-1]])); V, T = cdt(o, [], (.09, .09))
    P = S(V[:, 0], V[:, 1] / LQ) + SN(V[:, 0], V[:, 1] / LQ) * .02
    sc.add('glass', 'glass', Mesh(P, T, V[T].reshape(-1, 2)), 180)
    t = edge; nrm = np.gradient(t, axis=0); nrm = np.column_stack([nrm[:, 1], -nrm[:, 0]]); nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
    if nrm[len(nrm) // 2, 0] > 0: nrm = -nrm                      # points aft, into the shell
    rows = [(.0, .022), (.0, .006), (.002, -.004), (.010, -.009), (.026, -.010), (.036, -.006), (.040, .0)]
    R = np.array([off(t + nrm * e, d) for e, d in rows])
    sc.add('trim', 'spruce', orient_up(grid(R)), 60)
    sc.add('trim', 'brass', tube(off(t + nrm * .0418, -.0032), .0021, 6), 180)

    aft_bulkhead(sc); doors(sc); floor(sc); exterior(sc)


def orient_up(m):
    """Flip so faces look into the cabin."""
    p = np.array([m.v[list(f)].mean(0) for f in m.f]); n = np.array([np.cross(m.v[f[2]] - m.v[f[0]], m.v[f[-1]] - m.v[f[1]]) if len(f) == 4 else np.cross(m.v[f[1]] - m.v[f[0]], m.v[f[2]] - m.v[f[0]]) for f in m.f])
    c = np.column_stack([np.zeros(len(p)), p[:, 1], np.full(len(p), .72)]) - p
    return m.flip() if (n * c).sum() < 0 else m


def orient_in(m, o):
    """Reveal faces look at the middle of their own window."""
    p = np.array([m.v[list(f)].mean(0) for f in m.f]); n = np.array([np.cross(m.v[f[2]] - m.v[f[0]], m.v[f[3]] - m.v[f[1]]) for f in m.f])
    return m.flip() if (n * (p.mean(0) - p)).sum() < 0 else m


def aft_bulkhead(sc):
    y = -2.712; up = S(np.full(61, y), np.linspace(0, 1, 61))[:, [0, 2]]; z = np.linspace(.60, .27, 12)[1:]; w = wall_x(np.full(11, y), z)
    o = np.vstack([up, np.column_stack([w, z]), np.column_stack([-w, z])[::-1]]); o = ccw(o) * np.array([1.012, 1.0]); o[:, 1] = np.where(o[:, 1] > .6, .6 + (o[:, 1] - .6) * 1.03, o[:, 1])
    m = surface(resample(o, .03), [], .06, lambda a, b: np.column_stack([a, y - .10 * np.clip(1 - (a / .42) ** 2 - ((b - .62) / .40) ** 2, 0, 1), b])); sc.add('shell', 'suede', orient_up(m), 180)


# ---------------------------------------------------------------- lower walls and doors
def wall_x(y, z):
    """Lower wall half-width: tucks in towards the floor."""
    k = np.clip(np.asarray(z, float) / .60, 0, 1); return HW(y) * (.80 + .20 * np.sin(k * PI / 2) ** .8)


def arm(y):
    a = smoothstep(.02, -.18, y) * (1 - smoothstep(-.94, -1.04, y)); b = smoothstep(-1.12, -1.24, y) * (1 - smoothstep(-1.86, -2.02, y))
    return np.clip(.16 + .84 * np.maximum(a, b), 0, 1)


def doors(sc):
    ys = np.linspace(.52, -2.72, 121)
    prof = [('spruce', [(.606, -.002), (.602, .008), (.594, .014), (.583, .015), (.575, .012)]),
            ('walnut', [(.5775, .0118), (.5745, .0095), (.550, .0085), (.531, .0095)]),
            ('cognac', [(.531, .0095), (.521, .020), (.512, .048), (.503, .062), (.490, .069), (.474, .066), (.458, .052), (.440, .030), (.420, .016)]),
            ('spruce', [(.420, .016), (.39, .0145), (.36, .0135), (.33, .013), (.29, .0125), (.25, .012), (.21, .012), (.17, .012), (.13, .012)]),
            ('carpet', [(.133, .0112), (.129, .0130), (.09, .0125), (.05, .012), (.02, .012), (-.004, .012)])]
    for s in (-1, 1):
        for mat, pr in prof:
            P = np.zeros((len(pr), len(ys), 3))
            for i, (z, d) in enumerate(pr):
                k = arm(ys) if mat == 'cognac' else 1.0
                base = .0095 + .0065 * smoothstep(.531, .42, z)
                P[i] = np.column_stack([s * (wall_x(ys, z) - ((base + (d - base) * k) if mat == 'cognac' else d)), ys, np.full(len(ys), z)])
            sc.add('doors', mat, orient_up(grid(P)), 50)
        for z, d in ((.5755, .0125), (.5305, .0125)):
            sc.add('trim', 'brass', tube(np.column_stack([s * (wall_x(ys, z) - d), ys, np.full(len(ys), z)]), .0014, 6), 180)
        # door shut lines
        for y0 in (.02, -1.03):
            z = np.linspace(.13, .60, 14); sc.add('doors', 'rubber', tube(np.column_stack([s * (wall_x(np.full(14, y0), z) - .0125), np.full(14, y0), z]), .0016, 5), 180)
        # pull bar and latch
        pull = spline([(s * (wall_x(-.27, .56) - .010), -.255, .553), (s * (wall_x(-.27, .56) - .036), -.275, .553), (s * (wall_x(-.38, .56) - .038), -.38, .553), (s * (wall_x(-.48, .56) - .036), -.485, .553), (s * (wall_x(-.5, .56) - .010), -.505, .553)], 8)
        sc.add('doors', 'brass', tube(pull, .0052, 10), 180)
        # storage pocket ahead of the door
        y = np.linspace(.36, .02, 24); z = np.array([.11, .13, .30, .345, .35, .345]); d = np.array([.012, .040, .046, .044, .036, .014])
        P = np.array([np.column_stack([s * (wall_x(y, zz) - dd * np.clip(np.minimum((.37 - y) / .05, (y - .01) / .05), .3, 1)), y, np.full(24, zz + .02 * np.sin((y - .02) / .34 * PI))]) for zz, dd in zip(z, d)])
        sc.add('doors', 'cognac', orient_up(grid(P)), 60)
        # rear passenger plate: cup holder ring and ports
        fr = side_frame(s, -1.62, .468, .067)
        sc.add('doors', 'black', plate(rrect(.115, .030, .012), .003, .001).at(fr), 40)
        for u in (-.036, 0.0): port(sc, fr.sub(u, 0, .003), 'usb')
        port(sc, fr.sub(.036, 0, .003), 'jack')
    # moving latch levers
    for s, nm in ((-1, 'hd_door_l'), (1, 'hd_door_r')):
        fr = side_frame(s, -.185, .553, .011)
        sc.add('doors', 'black', plate(rrect(.078, .030, .013), .002, .001).at(fr), 40)
        L = fr.sub(.022 * (-s), 0, .002)
        sc.move(nm, L, [('brass', join([box(.056, .012, .007, .003, 3).move(-s * -.020, 0, .010), revolve([(.007, 0), (.007, .009), (.005, .011)], 20)]))])


def side_frame(s, y, z, d):
    """Plate on the side wall, facing inboard. Right-hand side of the viewer: aft on the right wall, forward on the left."""
    x = s * (float(wall_x(y, z)) - d); return Frame((x, y, z), (0, -s, 0), (0, 0, 1))


def port(sc, fr, kind):
    if kind == 'usb':
        o = rrect(.0092, .0034, .0017, 5); sc.add('small', 'steel', bezel(rrect(.0125, .0064, .0032, 6), o, .0012, .0003).at(fr), 40)
        sc.add('small', 'rubber', ngon(np.column_stack([o, np.full(len(o), .0002)])).at(fr))
    else:
        sc.add('small', 'steel', revolve([(.0075, 0), (.0075, .0025), (.0066, .0032), (.0046, .0032), (.0044, .0004), (.001, .0003)], 24).at(fr), 40)


# ---------------------------------------------------------------- floor and airframe
def floor(sc):
    ys = np.linspace(.52, -2.05, 65)
    sc.add('floor', 'carpet', orient_up(grid(np.array([np.column_stack([f * (wall_x(ys, 0) - .008), ys, np.full(65, .0)]) for f in np.linspace(-1, 1, 25)]))))
    # baggage deck behind the bench
    ys = np.linspace(-2.03, -2.74, 18)
    sc.add('floor', 'carpet', orient_up(grid(np.array([np.column_stack([f * (wall_x(ys, .30) - .008), ys, np.full(18, .30)]) for f in np.linspace(-1, 1, 21)]))))
    sc.add('floor', 'carpet', orient_up(grid(np.array([[(-.55, -2.03, .0), (.55, -2.03, .0)], [(-.55, -2.03, .30), (.55, -2.03, .30)]]))).flip())
    # firewall and toe board
    x = np.linspace(-.60, .60, 29)
    sc.add('floor', 'carpet', orient_up(grid(np.array([np.column_stack([x, np.full(29, y), np.full(29, z)]) for y, z in spline([(.36, .0), (.47, .10), (.50, .28), (.46, .46), (.30, .575)], 4)]))), 180)
    # seat rails
    for s in (-1, 1):
        for dx in (-.155, .155): sc.add('floor', 'steel', box(.020, .74, .012, .003).move(s * .305 + dx, -.72, .007))


def exterior(sc):
    ys = np.linspace(.60, 2.05, 40); t = np.linspace(0.0, 1, 61); Y, T = np.meshgrid(ys, t, indexing='ij')
    P = S(Y, T); P[..., 2] -= .012; m = grid(P); m = orient_out(m)
    sc.add('ext', 'paint', m, 180)
    k = [i for i, x in enumerate(t) if .32 <= x <= .68]
    Q = S(Y[:, k], T[:, k]) + SN(Y[:, k], T[:, k]) * .0015; Q[..., 2] -= .012; sc.add('ext', 'paint2', orient_out(grid(Q)), 180)
    # spinner
    sp = revolve([(.17, 0), (.165, .06), (.145, .14), (.105, .22), (.05, .285), (0.001, .305)], 40)
    fr = Frame((0, 2.06, .50), (1, 0, 0), (0, 0, -1)); fr.n = np.array([0, 1.0, 0]); sc.add('ext', 'paint2', orient_out(sp.at(fr)), 180)
    # propeller: three blades and hub on one node, axis = local Z (nose)
    pf = Frame((0, 2.10, .50), (-1, 0, 0), (0, 0, 1)); blades = []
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
        body = wing(.50, 5.70, 0, .74, 21); g = orient_out(closed_ends(body), (s * 3, -.9, .1)); sc.add('ext', 'paint', g, 60)
        # leading edge strip
        af = airfoil(0, .74); k = [i for i in range(len(af)) if af[i, 0] < .045]
        L = body[:, k]; L = L + (L - np.array([0, -.9, .1])) * 0; sc.add('ext', 'steelwing', orient_out(grid(L + np.array([0, .0015, 0.0015])), (s * 3, -.9, .1)), 180)
        for nm, x0, x1 in (('flap', .62, 3.05), ('ail', 3.10, 5.10)):
            P = wing(x0, x1, .745, 1.0, 7); hinge = P[:, :].reshape(-1, 3); hy = P[..., 1].max(1); hz = P[..., 2].mean(1)
            o = np.array([s * (x0 + x1) / 2, (hy[0] + hy[-1]) / 2, (hz[0] + hz[-1]) / 2 - .02]); d = np.array([P[-1, 0, 0] - P[0, 0, 0], hy[-1] - hy[0], hz[-1] - hz[0]])
            fr = Frame(o, d * s, (0, 0, 1))
            g = orient_out(closed_ends(P), tuple(P.reshape(-1, 3).mean(0))); g.v = np.column_stack([(g.v - fr.o) @ fr.r, (g.v - fr.o) @ fr.u, (g.v - fr.o) @ fr.n])
            sc.move(f'ex_{nm}_{"l" if s < 0 else "r"}', fr, [('paint' if nm == 'flap' else 'paint', g)], 60)
        k0 = wing(5.10, 5.70, .745, 1.0, 3); sc.add('ext', 'paint', orient_out(closed_ends(k0), tuple(k0.reshape(-1, 3).mean(0))), 60)
        k0 = wing(.50, .60, .745, 1.0, 2); sc.add('ext', 'paint', orient_out(closed_ends(k0), tuple(k0.reshape(-1, 3).mean(0))), 60)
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
