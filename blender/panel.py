"""Instrument panel: hood, walnut cheeks, one-piece display blade, bolster switches, touch controllers,
autopilot panel, side sticks and what sits under them. Positions follow the manual; the styling is original."""
import math
import numpy as np
from geo import *
import cabin

BX = -.0825                                                  # display blade centre: biased to the pilot


def crest(x): return .80 + .155 * np.exp(-((np.asarray(x, float) - BX) / .58) ** 4)
def wrap(x): return .05 * smoothstep(.40, .62, np.abs(x)) ** 1.3
def face_y(x, z): return -.008 + (np.asarray(z, float) - .805) * math.tan(math.radians(6)) - wrap(x)
def bow(x): return -.045 * (np.abs(x) / .6) ** 3


def face_frame(x, z):
    e = 1e-3; dx = float(face_y(x + e, z) - face_y(x - e, z)) / (2 * e); dz = math.tan(math.radians(6))
    return Frame((x, float(face_y(x, z)), z), (1, dx, 0), (0, dz, 1))


def bolster_frame(x, v=0.0):
    dx = float(bow(x + 1e-3) - bow(x - 1e-3)) / 2e-3; a = math.radians(37.2)
    f = Frame((x, -.0668 + float(bow(x)), .624), (1, dx, 0), (0, math.sin(a), math.cos(a))); f.o = f.pt(0, v, 0); return f


def edge_x(sgn, y=-.06):
    """Where the hood line meets the cabin wall on each side."""
    x = .58
    for _ in range(40): x = .5 * x + .5 * float(cabin.shell_x(y, float(crest(sgn * x))))
    return x + .004


XL, XR = edge_x(-1), edge_x(1)
BLADE = Frame.tilt((BX, -.012, .805), 6)
SHELF = Frame.tilt((0, -.098, .622), 42)
AFCS = Frame.tilt((0, -.158, .527), 48)
STICK_O = {-1: (-.50, -.100, .606), 1: (.50, -.100, .606)}


def stitches(path, up, length=.0042, gap=.0026, r=.0006):
    p = resample(path, length + gap, closed=False); out = []
    for a, b in zip(p[:-1], p[1:]):
        d = b - a; q = a + d * length / (length + gap)
        out.append(tube(np.array([a, (a + q) / 2 + np.array(up) * r * .5, q]), r, 5))
    return join(out)


def quad(w, h):
    return Mesh([(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)], [(0, 1, 2, 3)], [(0, 0), (1, 0), (1, 1), (0, 1)])


def ring(outline, r=.0011, w=0.0):
    return tube(np.column_stack([outline, np.full(len(outline), w)]), r, 6, closed=True)


def key(sc, name, fr, w, h, mat='key', d=.0042, r=.0018):
    sc.move(name, fr, [(mat, plate(rrect(w, h, r, 4), d, .0011, 2, dish=.0003))], kind='key')


def rocker(sc, name, fr, w=.0102, h=.0215, mark='w', kind='rocker'):
    d = .0052; m = prism([(-h / 2, -.003), (h / 2, -.003), (h / 2, d), (0, d * .60), (-h / 2, d)], w, .0008, 2)
    # prism is (x, y, z) already: hinge along x, face along +z
    dash = {'w': 'ivory', 'g': 'black2'}[mark]
    n = box(w * .46, .0011, .0004, .0001, 1).rot('X', math.degrees(math.atan2(d * .4, h / 2))).move(0, h * .33, d * .60 + d * .4 * .66 + .0001)
    sc.move(name, fr, [('key', m), (dash, n)], kind=kind)


def build(sc):
    hood(sc); face(sc); blade(sc); bolster(sc); shelf(sc); afcs(sc); under(sc); sticks(sc); compass(sc)


def hood(sc):
    xs = np.linspace(-XL, XR, 85); c = crest(xs); w = wrap(xs)
    Yb = .175 + .455 * np.sqrt(np.clip(1 - (xs / .60) ** 2, 0, 1))
    zf = np.minimum(cabin.roof_z(np.minimum(np.abs(xs), cabin.HW(Yb) * .985), Yb) - .003, c - .020)
    rows = []
    for y, z in ((-.004, -.0225), (-.030, -.0205), (-.043, -.0180), (-.051, -.0125), (-.0535, -.0065), (-.0515, -.0012), (-.044, .0020), (-.031, .0034)):
        rows.append(np.column_stack([xs, y - w, c + z]))
    for t in np.linspace(.06, 1, 13):
        e = 1 - (1 - t) ** 1.25; y = (-.031 - w) * (1 - t) + Yb * t; z = (c + .0034) * (1 - e) + zf * e + .012 * math.sin(PI * t); rows.append(np.column_stack([xs, y, z]))
    m = grid(np.array(rows)); sc.add('hood', 'spruce', cabin.orient_up(m).flip(), 180)
    k = slice(3, -3); y = -.031 + .0105; q = np.column_stack([xs, y - w, c + .0040])[k]
    sc.add('hood', 'oat', stitches(q, (0, 0, 1)), 180)
    # defrost slot
    q = np.column_stack([xs, Yb - .055, zf + .0125])[22:-22]
    sc.add('hood', 'rubber', ribbon(q, (0, 1, 0), .012, .003), 180)


VENTS = {-1: (-.512, .7365), 1: (.507, .7365)}


def face(sc):
    q = np.linspace(XR, -XL, 90); top = np.column_stack([q, crest(q) - .0205])
    side = lambda s, zs: np.column_stack([s * (cabin.shell_x(-.05, zs) + .003), zs])
    outer = np.vstack([side(-1, np.linspace(top[-1, 1], .64, 14))[1:], side(1, np.linspace(.64, top[0, 1], 14))[:-1], top]); outer = resample(outer, .014)
    holes = [circle(.0425, 40) + np.array(VENTS[s]) for s in (-1, 1)]
    m = surface(outer, holes, .022, lambda a, b: np.column_stack([a, face_y(a, b), b]))
    sc.add('panel', 'walnut', cabin.orient_up(m), 180)
    L = sc.labels
    for s, nm in ((-1, 'vt_l'), (1, 'vt_r')):
        f = face_frame(*VENTS[s])
        sc.add('panel', 'brass', revolve([(.0430, -.004), (.0482, .0005), (.0486, .0028), (.0470, .0062), (.0440, .0070), (.0415, .0050), (.0405, .0)], 64).at(f), 180)
        sc.add('panel', 'black', revolve([(.0408, .002), (.0385, -.014), (.030, -.034), (.012, -.042), (.001, -.042)], 40).at(f), 180)
        vanes = []
        for i in range(11):
            a = i * 2 * PI / 11; P = []
            for r in np.linspace(.0095, .0385, 6):
                b = a + (r - .0095) * 16; tw = .0052
                P.append([(r * math.cos(b - tw / r * .6), r * math.sin(b - tw / r * .6), -.0015), (r * math.cos(b + tw / r * .6), r * math.sin(b + tw / r * .6), -.0095)])
            P = np.array(P); g = grid(P); vanes += [g, g.copy().flip()]
        hub = revolve([(.0105, -.0014), (.0105, -.001), (.0092, .0018), (.0060, .0030), (.001, .0033)], 28); vanes.append(revolve([(.0103, -.012), (.0103, -.0012)], 28))
        sc.move(nm, f, [('black2', join(vanes)), ('brass', hub)], sharp=60, kind='vent')
    # engine knob and start button
    f = face_frame(-.509, .8465)
    sc.add('panel', 'black', plate(circle(.0405, 64), .0034, .0012).at(f), 40); sc.add('panel', 'brass', ring(circle(.0409, 64), .0012, .0010).at(f), 180)
    for a, t in ((180, 'OFF'), (150, 'RIGHT'), (120, 'LEFT'), (90, 'BOTH')):
        q = math.radians(a); L.rect(f, .0243 * math.cos(q), .0243 * math.sin(q), .0040, .0008, spin=q, lift=.0037)
        L.add(f, .0316 * math.cos(q) - (.0010 if a == 180 else 0), .0316 * math.sin(q) + (.0008 if a in (120, 90) else 0), t, .00205, lift=.0037)
    L.add(f, 0, -.0275, 'ENGINE', .0026, lift=.0037); L.add(f, 0, -.0325, 'PUSH TO START', .0017, 'g', lift=.0037)
    kf = f.sub(0, 0, .0034)
    rg = revolve([(.0186, 0), (.0194, .0012), (.0194, .0100), (.0184, .0118), (.0142, .0118), (.0130, .0104), (.0128, .0040)], 72, (24, .035, 1, 2))
    ptr = box(.0036, .0105, .0030, .0010, 2).move(0, .0165, .0122)
    sc.move('kn_engine', kf, [('black2', rg), ('ivory', ptr)], kind='rotary')
    sc.move('bt_start', kf.sub(0, 0, .0030), [('steel', revolve([(.0122, 0), (.0122, .0068), (.0112, .0080), (.0098, .0082)], 40)), ('black', revolve([(.0098, .0076), (.0060, .0070), (.001, .0068)], 40))], kind='key')
    L.add(kf, 0, .0002, 'START', .0021, 'a', lift=.0112)


def blade(sc):
    L = sc.labels; f = BLADE; o = rrect(.689, .227, .022, 12)
    sc.add('blade', 'gloss', plate(o, .017, .0022, 3).at(f, 0, 0, -.007), 40); sc.add('blade', 'brass', ring(inset(o, -.0004), .0013, .0058).at(f), 180)
    for nm, u in (('pfd', -.1825), ('mfd', .1825)):
        sc.move('screen_' + nm, f.sub(u, .007, .0104), [('screen_' + nm, quad(.302, .1888))], sharp=None, kind='screen')
    s = f.sub(0, .012, .010); o = rrect(.037, .158, .009, 6)
    sc.add('blade', 'black', plate(o, .0014, .0006, 2).at(s), 40); sc.add('blade', 'brass', ring(o, .0006, .0004).at(s), 180)
    L.add(s, 0, .0650, 'DISPLAY\nBACKUP', .0021, lift=.0017)
    b = s.sub(0, .043, .0014); sc.add('blade', 'black2', revolve([(.0112, 0), (.0112, .0024), (.0104, .0034), (.0094, .0034), (.0090, .0010)], 36).at(b), 40)
    sc.move('bt_backup', b.sub(0, 0, .0006), [('redlens', revolve([(.0085, 0), (.0085, .0026), (.0076, .0036), (.001, .0040)], 32))], kind='key')
    L.add(s, 0, .0055, 'BARO', .0023, lift=.0017); L.add(s, 0, .0010, 'PUSH STD', .0016, 'g', lift=.0017)
    b = s.sub(0, -.0215, .0014); sc.move('kn_baro', b, [('black2', knob(.0118, .0135, 22)), ('ivory', box(.0014, .0055, .0006, .0002, 1).move(0, .0075, .0136))], kind='rotary')
    b = s.sub(0, -.057, .0014); sc.add('blade', 'rubber', plate(rrect(.022, .0045, .002), .0003, 0).at(b))
    L.add(b, 0, -.0068, 'DATA', .0015, 'g')
    for i in range(8):
        u = -.1825 + (i - 3.5) * .0362; k = f.sub(u, -.1008, .010); key(sc, f'key_pfd_{i + 1}', k, .0275, .0078, 'key', .0030, .0030)
        L.icon(k, 0, 0, 'tri', .0042, 'g', lift=.0031)


def bolster(sc):
    L = sc.labels; xs = np.linspace(-.603, .603, 61)
    pr = round_poly([(.020, .6485), (-.047, .650), (-.0865, .598), (-.078, .574), (.020, .570)], [.002, .016, .011, .012, .002], 7)
    P = np.array([np.column_stack([np.full(len(pr), x), pr[:, 0] + float(bow(x)), pr[:, 1]]) for x in xs])
    sc.add('bolster', 'spruce', cabin.orient_out(grid(P, cu=True), (0, .0, .61)), 60)
    q = np.array([[x, float(bow(x)) - .0405, .6508] for x in xs[2:-2]]); sc.add('bolster', 'oat', stitches(q, (0, 0, 1)), 180)
    f = bolster_frame(-.3525); o = rrect(.264, .047, .007)
    sc.add('switch', 'black', plate(o, .0072, .0012).at(f, 0, 0, -.0024), 40); sc.add('switch', 'brass', ring(inset(o, -.0002), .0009, .0038).at(f), 180)   # stands proud: the bolster curves up to 3.4 mm past its ends
    p = f.sub(0, 0, .0048); u = -.1210; pitch = .01255; pos = {}
    groups = [('ELECTRICAL', [('bat2', 'BAT 2'), ('bat1', 'BAT 1'), ('alt1', 'ALT 1'), ('alt2', 'ALT 2')], 'ON'),
              ('LIGHTS', [('strb', 'STRB'), ('land', 'LAND'), ('ice', 'ICE')], 'ON'), (None, [('probe', 'PROBE\nHEAT')], 'ON'), (None, [('oxy', 'OXY')], 'ON'),
              ('ICE PROTECT', [('ipon', 'OFF'), ('ipmode', 'NORM'), ('ipmax', 'MAX'), ('ipbk', 'BKUP'), ('ipws', 'W/S')], None)]
    for g, sw, top in groups:
        u0 = u
        for nm, t in sw:
            pos[nm] = u; mom = nm in ('ipmax', 'ipws')
            sc.add('switch', 'rubber', plate(rrect(.0112, .0226, .0015), .0004, 0).at(p, u, .0020, 0))
            rocker(sc, 'sw_' + nm, p.sub(u, .0020, .0008), mark='g' if mom else 'w', kind='momentary' if mom else 'rocker')
            L.add(p, u, -.0118 - (.0010 if '\n' in t else 0), t, .00165); u += pitch
        u1 = u - pitch; c = (u0 + u1) / 2
        if top:
            L.add(p, c, .0168, top, .0016)
            if len(sw) > 1:
                w = (u1 - u0) / 2 - .003
                for s in (-1, 1): L.rect(p, c + s * (w / 2 + .0032), .0168, w, .00028)
        if g:
            L.add(p, c, -.0176, g, .0015, 'g'); w = (u1 - u0) / 2 + .004 - len(g) * .00072
            for s in (-1, 1): L.rect(p, c + s * (len(g) * .00072 + w / 2 + .0006), -.0176, w - .001, .00028, 'g')
        u += .0046
    for nm, t in (('ipon', 'ON'), ('ipmode', 'HIGH'), ('ipmax', 'PUSH'), ('ipbk', 'ON'), ('ipws', 'PUSH')): L.add(p, pos[nm], .0168, t, .0016, 'g' if t == 'PUSH' else 'w')
    k = p.sub(.0870, .0030, 0); sc.move('kn_inst', k, [('black2', knob(.0088, .0115, 18)), ('ivory', box(.0011, .0050, .0006, .0002, 1).move(0, .0055, .0116))], kind='rotary')
    L.add(p, .0870, -.0135, 'INST\nLIGHTS', .00165)
    k = p.sub(.1130, .0025, 0); sc.add('switch', 'rubber', plate(rrect(.0110, .0250, .0050), .0004, 0).at(k))
    wheel(sc, 'wh_check', k, .0115, .0076); L.add(p, .1130, -.0150, 'CHECKLIST', .0015); L.add(p, .1130, .0172, 'PUSH', .0014, 'g')
    f = bolster_frame(.340); sc.add('switch', 'walnut', plate(rrect(.216, .030, .008), .0052, .0010).at(f, 0, 0, -.0016), 40)
    sc.add('switch', 'brass', ring(rrect(.2168, .0308, .0084), .0008, .0026).at(f), 180)


def wheel(sc, name, k, r, w, mat='black2'):
    n = 24; prof = [(.001, -w / 2), (r * .90, -w / 2), (r, -w / 2 + .0008), (r, w / 2 - .0008), (r * .90, w / 2), (.001, w / 2)]
    m = revolve(prof, n * 4, (n, .10, 2, 3)).rot('Y', 90); ax = k.sub(0, 0, -r * .60)
    sc.move(name, ax, [(mat, m)], sharp=50, kind='wheel')


def shelf(sc):
    f = SHELF; o = rrect(.426, .131, .025, 10)
    sc.add('shelf', 'spruce', plate(o, .042, .0085, 5).at(f, 0, 0, -.0405), 60)
    sc.add('shelf', 'oat', stitches(np.vstack([np.column_stack([inset(o, .0065), np.full(len(o), .0019)]), [[*inset(o, .0065)[0], .0019]]]), (0, 0, 1), .0036, .0024, .0005).at(f), 180)
    for i, s in ((1, -1), (2, 1)):
        p = f.sub(s * .1005, 0, .0010); q = rrect(.194, .110, .011, 8)
        sc.add('shelf', 'gloss', plate(q, .0036, .0014, 3).at(p), 40); sc.add('shelf', 'brass', ring(inset(q, -.0002), .0009, .0011).at(p), 180)
        sc.move(f'screen_gtc{i}', p.sub(-.0300, 0, .0039), [(f'screen_gtc{i}', quad(.1190, .0833))], sharp=None, kind='screen')
        c = p.sub(.0655, 0, .0036)
        sc.add('shelf', 'black', plate(rrect(.0360, .0960, .008), .0008, .0004).at(c), 40); c = c.sub(0, 0, .0008)
        sc.move(f'kn_gtc{i}_outer', c.sub(0, .0305, 0), [('black2', knob(.0148, .0085, 26))], kind='rotary')
        sc.move(f'kn_gtc{i}_inner', c.sub(0, .0305, .0085), [('key', knob(.0098, .0110, 18)), ('ivory', box(.0011, .0042, .0006, .0002, 1).move(0, .0064, .0111))], kind='rotary')
        for j, v in enumerate((.0065, -.0055, -.0175)):
            key(sc, f'key_gtc{i}_{j + 1}', c.sub(0, v, 0), .0225, .0082, 'key', .0032, .0026); sc.labels.rect(c, 0, v, .0085, .0007, 'g', lift=.0033)
        sc.move(f'kn_gtc{i}_small', c.sub(0, -.0360, 0), [('black2', knob(.0086, .0120, 16)), ('ivory', box(.0010, .0040, .0006, .0002, 1).move(0, .0055, .0121))], kind='rotary')


def afcs(sc):
    L = sc.labels; f = AFCS; o = rrect(.192, .0615, .0095, 8)
    sc.add('afcs', 'black', plate(o, .010, .0020, 3).at(f, 0, 0, -.0095), 40); sc.add('afcs', 'brass', ring(inset(o, -.0002), .0010, -.0020).at(f), 180)
    p = f.sub(0, 0, .0005)
    sc.move('kn_hdg', p.sub(-.0755, .0070, 0), [('black2', knob(.0112, .0150, 22)), ('ivory', box(.0013, .0050, .0006, .0002, 1).move(0, .0072, .0151))], kind='rotary')
    L.add(p, -.0755, .0245, 'HDG', .0025); L.add(p, -.0755, -.0100, 'PUSH SYNC', .0014, 'g')
    sc.move('kn_alt', p.sub(.0760, .0070, 0), [('black2', knob(.0112, .0150, 14, depth=.2)), ('ivory', box(.0013, .0050, .0006, .0002, 1).move(0, .0072, .0151))], kind='rotary')
    L.add(p, .0760, .0245, 'ALT SEL', .0025); L.add(p, .0545, -.0060, 'PUSH SYNC', .0013, 'g') if False else L.add(p, .0760, -.0085, 'PUSH SYNC', .0014, 'g')
    ks = {'apr': (-.0475, .0125), 'hdg': (-.0715, -.0200), 'nav': (-.0475, -.0200), 'ap': (-.0225, .0125), 'fd': (-.0225, -.0050), 'lvl': (-.0015, .0125),
          'flc': (.0470, .0150), 'vnv': (.0470, -.0010), 'vs': (.0470, -.0190), 'alt': (.0715, -.0190)}
    for k, (u, v) in ks.items():
        key(sc, 'key_' + k, p.sub(u, v, 0), .0172, .0112, 'blue' if k == 'lvl' else 'key'); L.add(p, u, v, k.upper(), .0027, 'w', lift=.0043)
    for u in (-.0350, .0105): L.rect(p, u, -.001, .0004, .046, 'g')
    k = p.sub(.0245, -.0020, 0); sc.add('afcs', 'rubber', plate(rrect(.0118, .0350, .0055), .0004, 0).at(k)); wheel(sc, 'wh_pitch', k, .0165, .0082)
    L.add(p, .0245, .0212, 'DN', .0019); L.add(p, .0245, -.0252, 'UP', .0019)
    # housing, ports and the open cubby below
    sc.add('afcs', 'spruce', refine(prism([(-.02, .600), (-.09, .600), (-.1265, .5490), (-.1800, .4990), (-.1760, .4850), (-.02, .4865)], .196, .005, 3), .03), 40)
    u = Frame.tilt((0, -.1795, .4920), -16)
    for s in (-1, 1): cabin.port(sc, u.sub(s * .040, 0, .0018), 'usb')
    L.add(u, 0, 0, 'USB-C', .0018, 'g', lift=.0020)
    for s in (-1, 1): sc.add('afcs', 'spruce', prism([(-.02, .490), (-.174, .490), (-.170, .442), (-.02, .335)], .007, .0025, 2).move(s * .0895), 40)
    sc.add('afcs', 'black2', box(.176, .006, .16, .001).move(0, -.070, .415), 40)


def under(sc):
    x = np.linspace(-.60, .60, 13)
    sc.add('under', 'black2', cabin.orient_up(grid(np.array([np.column_stack([x, y + bow(x), np.full(13, z)]) for y, z in ((.004, .572), (.10, .560), (.30, .545), (.42, .48), (.47, .40))]))).flip(), 180)
    f = Frame((-.285, -.035, .5520), (1, 0, 0), (0, 0, 1)); L = sc.labels
    sc.add('under', 'black', revolve([(.0095, -.03), (.0095, .002), (.0080, .004), (.0062, .004)], 24).at(f), 40)
    h = tube(np.array([(-.034, 0, .034), (-.024, 0, .0345), (0, 0, .035), (.024, 0, .0345), (.034, 0, .034)]), [.0052, .0068, .0070, .0068, .0052], 14, squash=1.0)
    sc.move('hd_park', f, [('steel', tube(np.array([(0, 0, -.06), (0, 0, .032)]), .0042, 12)), ('black2', h)], sharp=60, kind='pull')
    lf = Frame((-.285, -.088, .5700), (1, 0, 0), (0, .5, 1)); L.add(lf, 0, .0062, 'PARKING BRAKE', .0021, lift=.0022)
    # fire extinguisher in the right footwell
    e = Frame((.245, .035, .505), (0, -1, 0), (0, 0, 1))
    sc.add('under', 'red', revolve([(.012, .125), (.024, .118), (.0345, .100), (.0350, .0), (.0350, -.100), (.0320, -.112), (.001, -.114)][::-1], 32).at(e), 60)
    sc.add('under', 'steel', revolve([(.011, .120), (.011, .150), (.013, .152), (.013, .168), (.001, .169)], 20).at(e), 40)
    sc.add('under', 'black', box(.018, .012, .060, .004).move(0, .022, .150).at(e), 40)
    for w in (-.05, .05): sc.add('under', 'steel', revolve([(.0362, w - .007), (.0362, w + .007)], 32).at(e), 60)
    # rudder pedals
    for s, a in ((-1, 'l'), (1, 'r')):
        for i, dx in ((1, -.082), (2, .082)):
            o = Frame((s * .305 + dx, .335, .300), (1, 0, 0), (0, 0, 1)); g = Frame.tilt((0, 0, 0), 0)
            pl = plate(rrect(.082, .118, .014), .012, .004, 3); ribs = [box(.066, .004, .003, .001, 1).move(0, v, .0125) for v in (-.036, -.018, 0, .018, .036)]
            m = join([pl] + ribs).rot('X', -18).move(0, -.175, .014); armv = join([box(.016, .20, .012, .004).move(0, -.10, .0), box(.10, .016, .016, .004).move(0, 0, 0)])
            sc.move(f'pd_{a}{i}', o, [('black', m), ('steel', armv)], kind='pedal')


def sticks(sc):
    L = sc.labels
    for s, a in ((-1, 'l'), (1, 'r')):
        k = -s; o = STICK_O[s]; f = Frame(o, (1, 0, 0), (0, 0, 1))
        sc.add('bolster', 'brass', revolve([(.0245, -.030), (.0255, .004), (.0245, .0075), (.0200, .0085), (.0180, .0070), (.0175, -.010)], 40).at(Frame((o[0], o[1] - .003, o[2]), (1, 0, 0), (0, .25, 1))), 60)
        pts = np.array([(0, 0, -.075), (0, 0, .045), (0, .003, .080), (k * .010, .020, .108), (k * .027, .055, .124), (k * .041, .095, .127), (k * .050, .132, .119), (k * .055, .156, .110)])
        sh = spline(pts[:5], 8); sp = spline(pts, 9); n = len(sp); q = np.linspace(0, len(pts) - 1, n)
        rad = np.interp(q, np.arange(8), [.0112, .0112, .0130, .0150, .0166, .0173, .0173, .0162]); i0 = int(2.3 * 9)
        grip = tube(sp[i0:], rad[i0:], 20, squash=.88, up=(k * 1.0, 0, .25))
        parts = [('black', tube(sh[:26], .0112, 20)), ('cognac', grip), ('brass', tube(sp[i0 - 1:i0 + 2], rad[i0] + .0012, 24, squash=.92, up=(k * 1.0, 0, .25)))]
        # stitched seam down the inside of the grip
        t = np.array([.0, .0, 1.0]); inner = sp[i0 + 3:-2] + t * (rad[i0 + 3:-2, None] * 1.0); parts.append(('oat', stitches(inner, (0, 0, 1), .0034, .0022, .0005)))
        d = pts[-1] - pts[-2]; d /= np.linalg.norm(d); r0 = np.array([0, 0, 1.0]); r1 = np.cross(r0, d); r1 /= np.linalg.norm(r1); C = Frame(pts[-1], r1, np.cross(d, r1))
        C.n = d; C.u = np.cross(d, C.r)
        parts.append(('black2', revolve([(.0162, -.010), (.0184, -.004), (.0192, .004), (.0188, .012), (.0166, .0180), (.0118, .0214), (.001, .0228)], 36).scale(1, .90, 1).at(C)))
        parts.append(('brass', revolve([(.0166, -.0105), (.0176, -.0095), (.0180, -.0070), (.0180, -.0055)], 36).scale(1, .90, 1).at(C)))
        sc.move('st_' + a, f, parts, sharp=60, kind='stick')
        W = lambda fr: Frame(f.pts(fr.o), f.r * fr.r[0] + f.u * fr.r[1] + f.n * fr.r[2], f.r * fr.u[0] + f.u * fr.u[1] + f.n * fr.u[2])
        top = W(Frame(C.pt(0, 0, .0215), C.r, C.u))
        sc.move('ht_trim_' + a, top, [('steel', revolve([(.0068, -.002), (.0068, .0012), (.0058, .0030), (.0036, .0070), (.0022, .0080), (.001, .0082)], 24, (12, .10, 2, 3)))], parent='st_' + a, kind='hat')
        # aft face of the cap looks at the pilot: disconnect button
        aft = np.array([0, .15, 1.0]); aft /= np.linalg.norm(aft); rr = np.cross(np.array([0, 1.0, 0]), aft); rr /= np.linalg.norm(rr)
        b = Frame(C.pt(0, 0, .004) + aft * .0166, rr, np.cross(aft, rr)); sc.move('bt_apdisc_' + a, W(b), [('red', revolve([(.0060, -.002), (.0060, .0032), (.0050, .0042), (.001, .0046)], 28))], parent='st_' + a, kind='key')
        fwd = -aft; b = Frame(sp[-12] + fwd * .0135, -rr, np.cross(fwd, -rr)); sc.move('bt_ptt_' + a, W(b), [('black', box(.013, .024, .010, .004, 3))], parent='st_' + a, kind='key')


def compass(sc):
    y = -.262; z = float(cabin.ZR(y)) - .052; f = Frame((0, y, z), (1, 0, 0), (0, 0, 1))
    sc.add('compass', 'black', join([box(.060, .046, .040, .010, 4), box(.020, .048, .020, .004).move(0, .038, .004)]).at(f), 40)
    sc.add('compass', 'ivory', revolve([(.0165, -.0085), (.0165, .0085)], 40).rot('X', 90).at(f, 0, .001, .0105), 60)
    for i in range(24):
        a = i * PI / 12; q = Frame(f.pt(.01655 * math.sin(a), .001, .0105 + .01655 * math.cos(a)), f.r * math.cos(a) - f.n * math.sin(a), f.u)
        if math.cos(a) > .1: sc.labels.rect(q, 0, .0045, .0005, .0040, 'k', lift=.0002)
        if math.cos(a) > .1 and i % 2 == 0: sc.labels.add(q, 0, -.0022, ['N', '3', '6', 'E', '12', '15', 'S', '21', '24', 'W', '30', '33'][(12 - i // 2) % 12], .0036, 'k', lift=.0002)
    sc.add('compass', 'black2', bezel(rrect(.048, .030, .006), rrect(.040, .022, .005), .0025, .0008, -.004).at(f, 0, .001, .0225), 40)
