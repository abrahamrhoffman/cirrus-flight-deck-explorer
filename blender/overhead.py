"""Overhead console: a shallow brushed-metal trough along the roof from the windshield header to the rear window, with a black spine
that carries the autoland button and the parachute handle, swivel lights at the front and over the back seats; the padded grab
straps beside it and the smoked visors. The front end and silver edge were measured from two photographs, the back end from a third,
straps and visors from the official views."""
import math
import numpy as np
from geo import *
import cabin
from cabin import orient_to, orient_out
from panel import ring

# silver edge, front to back: distance from the centre line, fore and aft, height
EDGE = np.array([(.0644, -.3020, 1.1491), (.0728, -.3060, 1.1534), (.0785, -.3100, 1.1593), (.0842, -.3146, 1.1669), (.0885, -.3270, 1.1740), (.0927, -.3420, 1.1824), (.0969, -.3680, 1.1918), (.1003, -.3940, 1.1975), (.1031, -.4205, 1.2018), (.1050, -.4420, 1.2047), (.1063, -.4600, 1.2068), (.1082, -.5500, 1.2130), (.1095, -.7000, 1.2185),
                 (.1100, -.9000, 1.2215), (.1100, -1.200, 1.2225), (.1100, -1.500, 1.2210), (.1085, -1.700, 1.2175), (.1050, -1.800, 1.2145), (.0990, -1.870, 1.2115), (.0870, -1.950, 1.2070), (.0750, -2.000, 1.2040), (.0600, -2.0300, 1.2010)])
_Y = EDGE[::-1, 1]; HWD = pchip(_Y, EDGE[::-1, 0]); RIM = pchip(_Y, EDGE[::-1, 2])
MID = pchip([-2.030, -1.980, -1.900, -1.750, -1.500, -1.200, -.900, -.700, -.600, -.530, -.450, -.400, -.375, -.350, -.300, -.2960], [1.1965, 1.1925, 1.1900, 1.1890, 1.1890, 1.1890, 1.1870, 1.1830, 1.1800, 1.1780, 1.1752, 1.1746, 1.1742, 1.1734, 1.1474, 1.1468])      # underside along the centre line
Y0, Y1, YF = -.2960, -2.0300, -.3450; SPINE = .0360
FLAT = pchip([-2.04, -.790, -.740, -.712, -.692, -.674, -.657, -.640, -.614, -.534, -.484, -.430, -.390, -.3625, -.350, -.335, -.315, -.302, -.296], [.0360, .0360, .0364, .0373, .0385, .0405, .0435, .0474, .0530, .0634, .0705, .0770, .0790, .0768, .0750, .0715, .0655, .0610, .0600])      # half width of the level middle
BLACK = pchip([-2.04, -.790, -.740, -.712, -.692, -.674, -.657, -.640, -.614, -.534, -.484, -.432, -.390, -.3625, YF], [.0360, .0360, .0364, .0373, .0385, .0405, .0435, .0474, .0530, .0634, .0712, .0798, .0877, .0935, float(HWD(YF))])        # the black part flares out to the full width at the front
WELL = (-.6795, -.7235); INWELL = lambda c: abs(c[0]) < .0215 and WELL[1] < c[1] < WELL[0]                       # opening behind the autoland button
FY = -1.9900                                                                                                   # the metal flutes run out here


def under(x, y):
    """Height of the underside: level in the middle, rising to the silver edge, with shallow flutes in the metal part."""
    x, y = np.broadcast_arrays(np.abs(np.asarray(x, float)), np.asarray(y, float)); w = HWD(y); fl = np.minimum(FLAT(y), w - .002); b = np.minimum(BLACK(np.minimum(y, YF)), w); u = np.clip((x - fl) / (w - fl), 0, 1); v = np.clip((x - b) / np.maximum(w - b, 1e-4), 0, 1)
    f = np.clip((w - b) / .060, 0, 1) * smoothstep(FY, FY + .030, y) * (y < YF) * smoothstep(1.0, .86, v)
    return MID(y) + (RIM(y) - MID(y)) * u ** 1.35 - f * .0030 * (1 - np.cos(2 * PI * 2.5 * v)) * (1 - .55 * v)


def oframe(y, drop=0.0, x=0.0):
    """Plate on the spine, seen looking up from the seats: right is +X, up the plate is aft."""
    e = .02; sl = float(MID(y + e) - MID(y - e)) / (2 * e); f = Frame((x, y, float(MID(y)) - .0042), (1, 0, 0), (0, -1, -sl)); f.o = f.o + f.n * drop; return f


def build(sc):
    pod(sc); lights(sc); autoland(sc); caps(sc); straps(sc); visors(sc)


def pod(sc):
    ys = np.unique(np.concatenate([[Y0], EDGE[:11, 1], np.linspace(-.3500, -.70, 30), np.linspace(-.70, -1.86, 30), np.linspace(-1.86, Y1, 14), [YF, *WELL]]))[::-1]; hw, rim = HWD(ys), RIM(ys); hw[0], rim[0] = .0600, 1.1478
    bl = np.where(ys > YF, hw, np.minimum(BLACK(ys), hw)); k = ys <= YF + 1e-9; n = len(ys)
    sc.add('spine', 'black2', orient_to(cut(grid(np.array([np.column_stack([bl * u, ys, under(bl * u, ys)]) for u in np.linspace(-1, 1, 27)])), lambda c: abs(c[0]) < .0245 and WELL[1] < c[1] < WELL[0]), (0, -.9, .6)), 60)
    for s in (-1, 1):
        g = np.array([np.column_stack([s * (x := bl[k] + (hw[k] - bl[k]) * u), ys[k], under(x, ys[k])]) for u in np.linspace(0, 1, 31)]); sc.add('spine', 'flute', orient_to(grid(g), (0, -.9, .6)), 60)
        sc.add('spine', 'silver', tube(np.column_stack([s * (hw + .0002), ys, rim + .0006]), .0019, 6), 180)
        # the pan floats below the lining: its lid runs inboard from the edge, then up out of sight
        inb = .066 * smoothstep(-.440, -.560, ys); top = cabin.roof_z(np.maximum(hw - inb + .004, .02), ys) + .004; lid = [np.column_stack([s * (hw - .0004), ys, rim + .0008]), np.column_stack([s * (hw - inb), ys, rim + .0008 + .06 * inb]), np.column_stack([s * (hw - inb + .003 * (1 - inb / .066)), ys, np.maximum(top, rim + .002)])]; g = grid(np.array(lid)); v = g.v[[list(f)[:3] for f in g.f]]; sc.add('spine', 'black2', g if np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0])[:, 2].sum() > 0 else g.flip(), 40)
    # spine: a low black bar with soft shoulders
    pr = [(-SPINE - .0010, .0060), (-SPINE - .0004, -.0012), (-SPINE + .0012, -.0032), (-SPINE + .0040, -.0042), (-.0215, -.0042), (.0215, -.0042), (SPINE - .0040, -.0042), (SPINE - .0012, -.0032), (SPINE + .0004, -.0012), (SPINE + .0010, .0060)]; q0 = -.6240; q = ys[(ys < q0 - .001) & (ys > FY - .010)]; q = np.r_[q0, q0 - .003, q0 - .007, q0 - .012, q[q < q0 - .014], FY - .012]; e = smoothstep(q[0] + .001, q[0] - .013, q) * smoothstep(q[-1], q[-1] + .012, q)
    P = np.array([np.column_stack([np.full(len(q), x), q, MID(q) + (z * e if z < 0 else z)]) for x, z in pr]); sc.add('spine', 'black2', orient_to(cut(grid(P), INWELL), (0, -.9, .4)), 40)
    # front lip and back end, closed up to the roof
    for i, sg in ((0, 1), (-1, -1)):
        u = np.linspace(-1, 1, 25); y = float(ys[i]); X = u * float(hw[i]); lo = np.column_stack([X, np.full(25, y), under(X, np.full(25, y))]); X2 = u * (float(hw[i]) + (.030 if sg > 0 else .012)); hi = np.column_stack([X2, np.full(25, y + sg * .006), cabin.roof_z(np.abs(X2), np.full(25, y + sg * .006)) + .006]); sc.add('spine', 'black2', orient_to(grid(np.array([lo, lo * .5 + hi * .5, hi])), (0, y + sg, .9)), 60)
    u = np.linspace(-1, 1, 21) * float(hw[0]); sc.add('spine', 'black', tube(np.column_stack([u, np.full(21, Y0 + .0005), under(u, np.full(21, Y0))]), .0022, 8), 60)
    # plate for the front lights, facing back and down, and a flatter one over the back seats, both rimmed in silver
    d = np.array([0, -.0500, .0260]); L = float(np.linalg.norm(d)); f = Frame((0, -.3250, 1.1604), (1, 0, 0), d / L); o = round_poly([(-.0608, -L / 2 + .0006), (.0608, -L / 2 + .0006), (.0740, L / 2 - .0006), (-.0740, L / 2 - .0006)], [.016, .016, .012, .012], 7)
    sc.add('spine', 'black', plate(o, .0014, .0006).at(f, 0, 0, .0002), 40); sc.add('spine', 'silver', ring(inset(o, .0004), .0013, .0014).at(f), 180); PLATES['f'] = f.sub(0, 0, .0016)
    y = -1.4200; r = Frame((0, y, float(MID(y)) - .0135), (1, 0, 0), (0, -math.cos(math.radians(12)), math.sin(math.radians(12)))); o = rrect(.1420, .0540, .0230, 9); sc.add('spine', 'black', plate(o, .0200, .0014).at(r, 0, 0, -.0200), 40); sc.add('spine', 'silver', ring(inset(o, .0006), .0013, .0002).at(r), 180); PLATES['r'] = r.sub(0, 0, .0004)
    # loop at the back of the spine
    h = np.array([(-.0115, -1.8700, 0), (-.0112, -1.9000, -.0060), (-.0080, -1.9230, -.0105), (0, -1.9310, -.0120), (.0080, -1.9230, -.0105), (.0112, -1.9000, -.0060), (.0115, -1.8700, 0)]); h[:, 2] += float(MID(-1.90)) - .0050; sc.add('spine', 'gloss', tube(spline(h, 6), .0028, 10), 60)


PLATES = {}


def lights(sc):
    """Satin silver swivel spots, two at each end: a short bowl in a dish; the ring round the lens turns by its tab and dims the light."""
    for end, names, dx, dv, tip in (('f', ('l', 'r'), .0300, -.0035, 7), ('r', ('rl', 'rr'), .0360, 0, 0)):
        p = PLATES[end]
        for sx, nm in zip((-1, 1), names):
            k = p.sub(sx * dx, dv, 0); sc.add('spine', 'silver', revolve([(.0242, 0), (.0242, .0014), (.0231, .0028), (.0208, .0027), (.0184, .0010), (.0160, .0001), (.0120, .0001)], 52, cap=False).at(k), 50); h = k.sub(0, 0, .0006, pitch=-math.radians(tip))
            bowl = revolve([(.0070, -.0040), (.0118, .0004), (.0148, .0040), (.0164, .0088), (.0171, .0142)], 48, cap=False); a = math.radians(28); tab = box(.0150, .0072, .0232, .0034, 3).move(0, .0196, .0092).rot('Z', math.degrees(-a) * sx)
            lens = revolve([(.0150, .0184), (.0112, .0189), (.0108, .0193), (.0074, .0195), (.0070, .0199), (.0036, .0200), (.0033, .0203), (.0004, .0203)], 40, cap=True); cup = revolve([(.0156, .0205), (.0151, .0186)], 48, cap=False)
            sc.move('lt_task_' + nm, h, [('silver', bowl), ('black', cup), ('lamp', lens)], sharp=50, kind='lamp')
            sc.move('kn_task_' + nm, h, [('silver', revolve([(.0171, .0140), (.0179, .0146), (.0180, .0196), (.0174, .0208), (.0162, .0211), (.0155, .0204)], 96, (48, .022, 1, 2), cap=False)), ('silver', tab), ('black', box(.0012, .0007, .0040, .0002, 1).move(0, -.0180, .0172))], sharp=50, kind='rotary')
    # cabin light switch between the front lights: a small three-way rocker
    f = PLATES['f'].sub(0, .0125, 0); o = rrect(.0300, .0112, .0054, 9); sc.add('spine', 'gloss', ring(o, .0010, .0004).at(f), 180); sc.add('spine', 'rubber', plate(inset(o, .0006), .0003, 0).at(f), 40)
    q = lambda i, z: np.column_stack([(b := inset(rrect(.0268, .0084, .0040, 9), i)), z - 7.0 * b[:, 0] ** 2]); R = np.array([q(0, -.0030), q(0, .0016), q(.0006, .0023), q(.0016, .0026)]); sc.move('sw_cabin', f, [('gloss', grid(R, cu=True) + ngon(R[-1])), ('ivory', box(.0030, .0006, .0004, .0001, 1).move(0, 0, .0027))], sharp=50, kind='rocker')


def autoland(sc):
    """The plate sits in a raised border on the spine; the red button is deep inside a wide dished ring."""
    L = sc.labels; f = oframe(-.6920); W, H = .0640, .1000; o = rrect(W, H, .0065, 7)
    sc.add('spine', 'black2', bezel(rrect(W + .0085, H + .0110, .0095, 7), inset(o, -.0004), .0022, .0010, -.0010).at(f, 0, 0, -.0004), 40); hole = circle(.0196, 52) + [0, .0095]; sc.add('spine', 'black', bezel(o, ccw_(hole), .0006, .0004, -.0002).at(f), 40); f = f.sub(0, 0, .0006); b = f.sub(0, .0095, 0)
    sc.add('spine', 'black2', revolve([(.0252, 0), (.0252, .0016), (.0243, .0026), (.0230, .0024), (.0200, .0004), (.0197, -.0020), (.0190, -.0098)], 64, cap=False).at(b), 40); sc.add('spine', 'black', plate(circle(.0192, 48), .0002, 0).at(b, 0, 0, -.0098), 40)
    sc.move('bt_autoland', b, [('redlens', revolve([(.0138, -.0096), (.0138, -.0052), (.0132, -.0034), (.0112, -.0018), (.0070, -.0006), (.0004, -.0002)], 52, cap=True))], sharp=60, kind='key')
    L.add(f, 0, .0418, 'SAFE RETURN\nAUTOLAND', .0032); L.icon(f, -.0135, -.0220, 'plane', .0130, 'w'); L.icon(f, .0135, -.0220, 'no', .0120, 'r'); L.add(f, 0, -.0390, 'EMERGENCY USE ONLY\nPRESS TO ACTIVATE', .0032)


def ccw_(o): return cabin.ccw(o)


def caps(sc):
    """Parachute handle: red tee in a shallow well behind a black pull-off cover."""
    L = sc.labels; f = oframe(-.8680); W, H = .0700, .2060; sc.add('spine', 'black', plate(rrect(W, H, .0080, 6), .0026, .0008).at(f, 0, 0, -.0008), 40); f = f.sub(0, 0, .0018); sc.add('spine', 'rubber', plate(rrect(W - .010, H - .040, .007, 5), .0004, 0).at(f, 0, .0040, 0))
    h = f.sub(0, .0060, -.0060); bar = tube(np.array([(-.0265, 0, .0080), (-.0200, 0, .0084), (0, 0, .0086), (.0200, 0, .0084), (.0265, 0, .0080)]), [.0044, .0054, .0056, .0054, .0044], 16)
    sc.move('hd_caps', h, [('red', bar), ('red', tube(np.array([(0, 0, -.010), (0, 0, .008)]), .0050, 14)), ('steel', revolve([(.0100, -.002), (.0100, .0066), (.0082, .0076), (.0060, .0076)], 28, cap=False))], sharp=60, kind='pull')
    q = lambda k, z: np.column_stack([rrect(W - .0040 - 2 * k, H - .0240 - 2 * k, .0080, 7) + [0, -(H - .0240) / 2], np.full(32, z)]); R = np.array([q(0, 0), q(.0004, .0044), q(.0016, .0074), q(.0042, .0094), q(.0080, .0100)]); lid = grid(R, cu=True) + ngon(R[-1]); lid = lid + grid(R[:4] - [0, 0, .001], cu=True, flip=True)
    cv = f.sub(0, H / 2 - .0100, .0002); sc.move('cv_caps', cv, [('black2', lid), ('red', box(.0300, .0080, .0036, .0016).move(0, -(H - .0240) + .0080, .0078))], sharp=50, kind='lid'); m = cv.sub(0, -(H - .0240) / 2, .0101)
    for v, t, z in ((.0540, 'AIRFRAME\nPARACHUTE', .0046), (.0280, 'ACTIVATION HANDLE', .0030), (.0100, '1  PULL COVER OFF', .0026), (.0020, '2  PULL HANDLE DOWN', .0026), (-.0060, 'WITH BOTH HANDS', .0026), (-.0260, 'MAXIMUM DEMONSTRATED', .0021), (-.0325, 'DEPLOYMENT SPEED 140 KIAS', .0021)): L.add(m, 0, v, t, z, 'r' if z == .0046 else 'w', lift=.0003)
    sc.lid('cv_caps', 7)


# grab strap: distance from the centre line, fore and aft, how far it hangs below the lining
STRAP = np.array([(.3310, -.4400, .0060), (.3080, -.4470, .0150), (.2700, -.4565, .0235), (.2340, -.4645, .0285), (.2010, -.4735, .0300), (.1780, -.4815, .0285), (.1610, -.4895, .0240), (.1500, -.4970, .0170), (.1420, -.5040, .0095)])


def straps(sc):
    """Padded grab strap from the top of each windshield post up to the roof beside the console, a dark cap at either end."""
    c = spline(STRAP, 5); P = np.column_stack([c[:, 0], c[:, 1], cabin.roof_z(c[:, 0], c[:, 1]) - c[:, 2]]); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); e = .012; zx = (cabin.roof_z(P[:, 0] + e, P[:, 1]) - cabin.roof_z(P[:, 0] - e, P[:, 1])) / (2 * e); zy = (cabin.roof_z(P[:, 0], P[:, 1] + e) - cabin.roof_z(P[:, 0], P[:, 1] - e)) / (2 * e)
    N = np.column_stack([zx, zy, -np.ones(len(P))]); N -= T * np.einsum('ij,ij->i', N, T)[:, None]; N /= np.linalg.norm(N, axis=1, keepdims=True); B = np.cross(T, N); s_ = np.linspace(0, 1, len(P)); fat = .80 + .20 * np.sin(PI * np.clip(s_ * 1.15 - .02, 0, 1)) ** .6 + .018 * np.sin(s_ * 95) * (np.exp(-((s_ - .16) / .09) ** 2) + .7 * np.exp(-((s_ - .84) / .08) ** 2))
    a = np.linspace(0, 2 * PI, 24, endpoint=False); ca, sa = np.cos(a), np.sin(a); se = lambda v, p: np.sign(v) * np.abs(v) ** p
    for s in (-1, 1):
        m = np.array([s, 1, 1.]); Q = np.array([P + B * (.0150 * fat * se(cx, .72))[:, None] + N * (.0088 * fat * se(sx, .80))[:, None] for cx, sx in zip(ca, sa)]) * m; R = Q.transpose(1, 0, 2); g = grid(R, cu=True); f0 = g.f[len(g.f) // 2]; nf = np.cross(g.v[f0[1]] - g.v[f0[0]], g.v[f0[2]] - g.v[f0[0]]); cf = g.v[list(f0)].mean(0); k_ = int(np.argmin(((P * m - cf) ** 2).sum(1))); g = g if nf @ (cf - P[k_] * m) > 0 else g.flip(); sc.add('strap', 'suede', g, 180)
        for i, w, d, h in ((0, .0365, .0150, .0225), (-1, .0450, .0540, .0150)):
            t = T[i] * m; n_ = N[i] * m
            if i == 0: f = Frame(P[i] * m - t * .0010 + n_ * .0005, np.cross(t, n_), t)
            else: f = Frame((s * .1320, -.5140, float(cabin.roof_z(.1320, -.5140)) - .0050), (1, 0, -s * float(cabin.roof_z(.122, -.514) - cabin.roof_z(.142, -.514)) / .02), (0, -1, float(cabin.roof_z(.132, -.534) - cabin.roof_z(.132, -.494)) / .04))
            sc.add('strap', 'black', box(w, d, h, .0050, 3).at(f), 40)
            if i: [sc.add('strap', 'silver', box(.0016, d - .010, .0050, .0007, 2).at(f, sg * (w / 2 + .0002), 0, .0010), 40) for sg in (-1, 1)]


# visor blade in plan, folded forward under the glass: distance from the centre line, fore and aft
BLADE = np.array([(.3490, -.4230), (.3440, -.3820), (.3330, -.3400), (.3170, -.3030), (.2960, -.2650), (.2710, -.2270), (.2420, -.1920), (.2080, -.1650), (.1720, -.1510), (.1360, -.1540), (.1030, -.1740), (.0740, -.2030), (.0480, -.2380), (.0270, -.2710), (.0200, -.2880), (.0300, -.2980), (.0700, -.3030), (.1300, -.3230), (.2000, -.3530), (.2700, -.3850), (.3200, -.4090)])


def visors(sc):
    """Each blade hangs from a black rail on a double joint at the top of the windshield post, folded up under the glass."""
    A, E = np.array([.3140, -.4080, 1.1345]), np.array([.0905, -.3110, 1.1430]); d = (E - A) / np.linalg.norm(E - A); ang = math.degrees(math.atan2(d[1], -d[0])); rise = math.degrees(math.asin(d[2]))
    # plane of the blade through the rail, falling forward with the glass
    c = np.array([(.337, -.360, 1.1080), (.318, -.311, 1.1010), (.290, -.267, 1.0965), (.241, -.193, 1.1000), (.197, -.170, 1.1040), (.0700, -.200, 1.1270), (.0276, -.281, 1.1350), (.349, -.423, 1.1250), (.0907, -.311, 1.1390), (.200, -.355, 1.1300)]); k = np.linalg.lstsq(np.column_stack([np.ones(len(c)), c[:, 0], c[:, 1], c[:, 0] ** 2, c[:, 0] * c[:, 1]]), c[:, 2], rcond=None)[0]; Z = lambda x, y: k[0] + k[1] * x + k[2] * y + k[3] * x * x + k[4] * x * y
    o = resample(cabin.ccw(spline(BLADE, 7, closed=True)), .012); rz = float(cabin.roof_z(.3320, -.4143))
    for s in (-1, 1):
        m = np.array([s, 1, 1.]); at = lambda t, dy=0, dz=0: (A + d * t + [0, dy, dz]) * m; g = .012; nz = np.array([float(cabin.roof_z(.332 + g, -.4143) - cabin.roof_z(.332 - g, -.4143)) / (2 * g) * s, float(cabin.roof_z(.332, -.4143 + g) - cabin.roof_z(.332, -.4143 - g)) / (2 * g), -1.0]); nz /= np.linalg.norm(nz)
        # mount on the lining, short stem, two-part joint
        fr = Frame(np.array([s * .3320, -.4143, rz]) - nz * .0010, np.cross((0, 1, 0), nz), (0, 1, 0)); sc.add('visor', 'black', revolve([(.0185, 0), (.0185, .0030), (.0172, .0050), (.0120, .0060), (.0060, .0064)], 36, cap=False).scale(1, .82, 1).at(fr), 40)
        sc.add('visor', 'black', tube(np.array([np.array([s * .3325, -.4143, rz - .003]), np.array([s * .3390, -.4140, 1.1360])]), .0058, 16), 60)
        rb = lambda w, dp, h, r: box(w, dp, h, r, 3).rot('Y', s * rise).rot('Z', -s * ang); sc.add('visor', 'black', rb(.0215, .0270, .0235, .0060).move(*((np.array([.3400, -.4175, 1.1295])) * m)), 40); sc.add('visor', 'black', rb(.0385, .0245, .0225, .0055).move(*((np.array([.3125, -.4065, 1.1305])) * m)), 40)
        # rail, its sleeve, thin rod and clip
        L = float(np.linalg.norm(E - A)); sc.add('visor', 'black', box(L, .0105, .0125, .0026, 2).rot('Y', s * rise).rot('Z', -s * ang).move(*at(L / 2)), 40); sc.add('visor', 'black', box(.0105, .0120, .0145, .0030, 2).rot('Z', -s * ang).move(*at(L + .001)), 40); sc.add('visor', 'steel', tube(np.array([at(L), at(L + .0300, 0, -.0008)]), .0019, 10), 60)
        sc.add('visor', 'steel', box(.0095, .0080, .0125, .0020, 2).rot('Z', -s * ang).move(*at(.0800, 0, .0125)), 40)
        q = lambda z: np.column_stack([o[:, 0], o[:, 1], Z(o[:, 0], o[:, 1]) + z]) * m; mm = Mesh(np.vstack([q(.0012), q(-.0012)]), [tuple(range(len(o))), tuple(range(len(o), 2 * len(o)))[::-1]])
        if s < 0: mm = mm.flip()
        sc.add('visor', 'smoke', mm, 40); e = grid(np.array([q(.0012), q(-.0012)]), cu=True); sc.add('visor', 'smoke', orient_out(e, (s * .20, -.29, 1.115)), 40)
