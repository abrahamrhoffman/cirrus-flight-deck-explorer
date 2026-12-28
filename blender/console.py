"""Centre console: tunnel, climate and flap panel in its silver frame, levers, fuel selector, breakers, armrest."""
import math
import numpy as np
from geo import *
import cabin
from panel import ring, key, rocker, screw, stitches, knurled

CLIMATE = Frame.tilt((0, -.3019, .4378), 34.1)
_c12, _s12 = math.cos(math.radians(12)), math.sin(math.radians(12)); _n = np.array([-.9957, 0, .0930]); _r = np.array([0, -_c12, -_s12]); _r = _r - _n * _r.dot(_n)
CB = Frame((-.0945, -.2440, .1950), _r, np.cross(_n, _r))     # breaker panel on the left cheek, rows running aft and slightly down
RAIL = np.array([(-.3335, .3850), (-.36, .3942), (-.44, .4224), (-.52, .4502), (-.60, .4775), (-.68, .5122), (-.74, .5323), (-.80, .5385), (-.90, .5447), (-.985, .5525)])      # (y, z) of the silver rails, fitted to four views
RX = pchip([-.3335, -.36, -.44, -.52, -.60, -.68, -.74, -.80, -.90, -1.0], [.0755, .0740, .0690, .0675, .0672, .0758, .0825, .0855, .0895, .0915])

# rows from the top: [(position from the front, name, legend), ...], then the bus each stretch belongs to
BREAKERS = [
    ('A', [(1, 'apservo', 'AP\nSERVOS'), (3, 'apctrl', 'AP CTRL'), (4, 'ice1', 'ICE\nPROTECT 1'), (5, 'intlt', 'INT LIGHTS\nOXYGEN'), (6, 'ecs', 'ECS CTRL'), (7, 'dme', 'DME / ADF'), (8, 'gtc2b', 'GTC 2B\nMFD B'), (9, 'gtc1b', 'GTC 1B\nPFD B'),
           (10, 'datalink', 'DATA LINK\nWEATHER'), (11, 'xpdr', 'XPDR'), (12, 'traffic', 'TRAFFIC')], [(1, 12, 'MAIN 1')]),
    ('B', [(1, 'pitchtrim', 'PITCH\nTRIM'), (2, 'rolltrim', 'ROLL\nTRIM'), (3, 'stallwarn', 'STALL WRN\nSHAKER'), (4, 'ice2', 'ICE\nPROTECT 2'), (5, 'alt2', 'ALT 2'), (6, 'gea', 'GEA'), (8, 'gtc2a', 'GTC 2A'),
           (9, 'gtc1a', 'GTC 1A'), (10, 'pfda', 'PFD A'), (11, 'gia1', 'GPS NAV\nGIA 1'), (12, 'com1', 'COM 1'), (13, 'adahrs1', 'ADAHRS 1'), (14, 'stbya', 'STNDBY\nATT A')], [(1, 8, 'ESSENTIAL 2'), (9, 14, 'ESSENTIAL 1')]),
    ('C', [(1, 'yaw', 'YAW\nSERVO'), (3, 'fuelvalve', 'FUEL\nVALVE'), (4, 'convpwr', 'CONV\nPOWER'), (5, 'evs', 'EVS\nCAMERA'), (7, 'fan2', 'AVIONICS\nFAN 2'), (8, 'fuelqty', 'FUEL / IPS\nQTY'), (9, 'fuelpump', 'FUEL\nPUMP'), (10, 'mfda', 'MFD A'),
           (11, 'gia2', 'GPS NAV\nGIA 2'), (12, 'com2', 'COM 2 /\nAUDIO'), (13, 'adahrs2', 'ADAHRS 2'), (14, 'stbyb', 'STNDBY\nATT B'), (15, 'landlt', 'LANDING\nLIGHTS')], [(1, 5, 'MAIN 3'), (7, 15, 'MAIN 2')]),
    ('D', [(1, 'starter', 'STARTER'), (2, 'pitot', 'PITOT\nHEAT'), (3, 'stallheat', 'STALL\nVANE HEAT'), (4, 'flaps', 'FLAPS'), (5, 'navlt', 'NAV\nLIGHTS'), (6, 'strobe', 'STROBE\nLIGHTS'), (7, 'fan1', 'AVIONICS\nFAN 1'),
           (8, 'conv1', 'CONV\nSYS 1'), (9, 'conv2', 'CONV\nSYS 2'), (10, 'accond', 'A/C COND'), (11, 'alt1', 'ALT 1'), (12, 'accomp', 'A/C\nCOMPRESS'), (13, 'cabfan', 'CABIN\nFAN')], [(1, 7, 'NON-ESSENTIAL'), (8, 9, 'CONSTANT'), (10, 11, 'A/C 1'), (12, 13, 'A/C 2')]),
]


FY, HINGE = -.5640, -.6031                                    # fuel selector centre, and the rear edge of its cover


_rz = pchip(RAIL[:, 0], RAIL[:, 1])
def rz(y): return _rz(np.asarray(y, float))
def dz(y): return .3865 + .2950 * (-.348 - np.asarray(y, float))          # the lever deck lies about 12 mm below the rails


def build(sc):
    body(sc); climate(sc); levers(sc); fuel(sc); cheek(sc); right_side(sc); armrest(sc)


def silver(sc):
    """One satin silver band: up and over the climate panel, then back along both rails and round the armrest end."""
    f = CLIMATE; hw, vt, r = .0767, .0607, .0150; a = np.linspace(0, PI / 2, 8); P, O, U = [], [], []
    for v in np.linspace(-.040, vt - r, 12)[:-1]: P.append(f.pt(hw, v)); O.append(f.r); U.append(f.n)
    for t in a: P.append(f.pt(hw - r + r * math.cos(t), vt - r + r * math.sin(t))); O.append(f.r * math.cos(t) + f.u * math.sin(t)); U.append(f.n)
    for u in np.linspace(hw - r, 0, 9)[1:]: P.append(f.pt(u, vt)); O.append(f.u); U.append(f.n)
    fp, fo, fu = (np.array(q)[::-1] for q in (P, O, U))                                     # top centre down the right side
    y = np.linspace(-.372, -.952, 44); rail = np.column_stack([RX(y), y, rz(y)]); e = np.gradient(rail, axis=0); e /= np.linalg.norm(e, axis=1, keepdims=True); ro = np.repeat([[1.0, 0, 0]], len(y), 0); ru = np.cross(e, ro); ru *= np.sign(ru[:, 2:3])
    k = np.linspace(0, 1, 9)[1:-1, None]; mid = np.array([.0757, -.3369, .3861]); bp = (1 - k) ** 2 * fp[-1] + 2 * k * (1 - k) * mid + k * k * rail[0]; bu = fu[-1] * (1 - k) + ru[0] * k; bu /= np.linalg.norm(bu, axis=1, keepdims=True); bo = np.repeat([[1.0, 0, 0]], len(k), 0)
    R = .030; cx, cy, z = float(RX(-.952)) - R, -.952, float(rz(-.985)); t = np.linspace(0, PI / 2, 9)[1:]; ep = np.column_stack([cx + R * np.cos(t), cy - R * np.sin(t), np.full(8, z)]); eo = np.column_stack([np.cos(t), -np.sin(t), np.zeros(8)]); eu = np.repeat([[0, 0, 1.0]], 8, 0)
    bk = np.linspace(cx, 0, 5)[1:]; bp2 = np.column_stack([bk, np.full(4, cy - R), np.full(4, z)]); half = [np.vstack(q) for q in ((fp, bp, rail, ep, bp2), (fo, bo, ro, eo, np.repeat([[0, -1.0, 0]], 4, 0)), (fu, bu, ru, eu, np.repeat([[0, 0, 1.0]], 4, 0)))]
    m = np.array([-1, 1, 1]); full = [np.vstack([q, (q * m)[::-1][1:-1]]) for q in half]; pr = [(-.0060, -.0150), (-.0060, -.0006), (-.0053, .0002), (-.0016, .0006), (.0004, .0002), (.0014, -.0010), (.0058, -.0150), (.0056, -.0168), (.0034, -.0176)]
    G = grid(np.array([full[0] + full[1] * i + full[2] * j for i, j in pr]), cu=True); sc.add('console', 'silver', orient_faces(G, full, len(pr)), 40)
    # the climate frame is a sleeve over the front end of the rails: a hair larger, with a visible lip
    n = len(fp) + len(bp) + 1; sl = [np.vstack([q[:n], q[n - 1:n]]) for q in half]; sl[0][-1, 1] -= .0006; grow = np.r_[np.full(n, .0008), 0.0]; e = np.gradient(np.array(pr), axis=0); e /= np.linalg.norm(e, axis=1, keepdims=True); nn = np.column_stack([-e[:, 1], e[:, 0]]); fs = [np.vstack([(q * m)[::-1][:-1], q]) for q in sl]; gr = np.r_[grow[::-1][:-1], grow][:, None]
    G = grid(np.array([fs[0] + fs[1] * (a[0] + gr * b[0]) + fs[2] * (a[1] + gr * b[1]) for a, b in zip(pr, nn)])); sc.add('console', 'silver', orient_faces(G, fs, len(pr)), 40)


def orient_faces(G, full, n):
    """Outward is away from the band's own centre line."""
    p = np.array([G.v[list(q)].mean(0) for q in G.f]); nn = np.array([np.cross(G.v[q[2]] - G.v[q[0]], G.v[q[3]] - G.v[q[1]]) for q in G.f]); m = len(full[0]); c = (full[0] - full[2] * .008)[np.arange(len(G.f)) % m]; return G.flip() if (nn * (p - c)).sum() < 0 else G


def body(sc):
    """Black tunnel from the toe board to the armrest, silver rails along its top edges."""
    ys = np.unique(np.round(np.concatenate([np.linspace(.42, -.08, 11), np.linspace(-.10, -.40, 31), np.linspace(-.42, -.985, 31), [-.1870, -.2160, -.2240, -.2300, -.2560, -.3369]]), 5))[::-1]
    top = np.where(ys > -.3369, np.interp(-ys, [.10, .15, .1870, .2160, .2240, .2300, .2560, .3369], [.585, .560, .5250, .4800, .4745, .4735, .4745, .3700]), rz(np.minimum(ys, -.3335)) - .0135)
    for s in (-1, 1):
        rows = []
        for v in np.linspace(0, 1, 9 if s > 0 else 44):
            z = top * (1 - v); x0 = np.where(ys > -.345, .0795, np.minimum(RX(np.minimum(ys, -.345)) + .0036, .0860)); x0 = x0 + (.0795 - x0) * smoothstep(.0, .12, top - z) * (x0 < .0795); x = np.where(z < .36, x0 + .0900 * np.clip(.36 - z, 0, .24) + .02 * np.clip(.12 - z, 0, 1), x0) if s < 0 else x0 + .05 * np.clip(.36 - z, 0, .3); rows.append(np.column_stack([s * x, ys, z]))
        G = cabin.orient_to(grid(np.array(rows)), (s * 2, -.4, .3))
        if s < 0: c = np.array([G.v[list(q)].mean(0) for q in G.f]) - CB.o; keep = ~inside(np.column_stack([c @ CB.r, c @ CB.u]), inset(CB_RIM, -.0060)); G = Mesh(G.v, [q for q, a in zip(G.f, keep) if a], np.asarray(G.uv).reshape(-1, 4, 2)[keep].reshape(-1, 2))
        sc.add('console', 'black2', G, 60)
    silver(sc)
    # deck between the rails
    dk = lambda a, b, k=0.0: np.column_stack([a, b, dz(b) - k]); y = np.linspace(-.3500, SEAM, 28); w = lambda v: RX(v) - .0050; o = cabin.ccw(np.vstack([np.column_stack([w(y), y]), np.column_stack([-w(y), y])[::-1]])); hole = cabin.ccw(rrect(.0760, .0700, .0070, 5) + [0, FY])
    slots = [cabin.ccw(rrect(.0070, SLOT_Y[0] - SLOT_Y[1], .0034, 6) + [u, sum(SLOT_Y) / 2]) for u in SLOT.values()]; sc.add('console', 'black', cabin.orient_up(surface(resample(o, .02), [hole] + slots, .03, dk)), 60)
    for h, d_ in [(hole, .0246)] + [(q, .0160) for q in slots]: c = h.mean(0); sc.add('console', 'rubber', cabin.orient_to(grid(np.array([dk(h[:, 0], h[:, 1]), dk(h[:, 0], h[:, 1], d_)]), cu=True), (*c, float(dz(c[1])))), 60); sc.add('console', 'black2' if d_ > .02 else 'rubber', cabin.orient_up(surface(h, [], .03, lambda a, b: dk(a, b, d_ - .0005))), 60)
    y = np.linspace(-.3478, -.976, 40)
    for s in (-1, 1): sc.add('console', 'black2', cabin.orient_to(grid(np.array([np.column_stack([s * (RX(y) - .0056), y, dz(y) - .016]), np.column_stack([s * (RX(y) - .0056), y, rz(y) - .010])])), (0, -.5, .6)), 60)      # inner faces up to the silver
    y = np.linspace(-.964, -.990, 4); sc.add('console', 'black2', cabin.orient_up(grid(np.array([np.column_stack([u * (RX(yy := np.linspace(-.62, -.982, 20)) - .004), yy, np.minimum(dz(yy), rz(yy)) - .025]) for u in np.linspace(-1, 1, 7)]))), 180)
    # back face of the console
    b = np.array([[(s_ * x_, -.988, z_) for s_, x_ in ((-1, w_), (-1, .045), (1, .045), (1, w_))] for z_, w_ in ((.545, .0885), (.30, .0895), (.15, .0925), (0, .1010))]); sc.add('console', 'black2', refine(cabin.orient_to(grid(b), (0, -2, .3)), .05), 40)


def climate(sc):
    L = sc.labels; f = CLIMATE; W, H = .1650, .1330; o = rrect(W, H, [.0170, .0170, .0120, .0120], 9)
    pl = rrect(W - .0238, .1085, [.0085, .0085, .001, .001], 7) + [0, .0022]; sc.add('console', 'panel', plate(pl, .0060, .0010).at(f, 0, 0, -.0090), 40); sc.add('console', 'black2', refine(plate(rrect(W - .016, .1200, .012, 6) + [0, .0010], .0200, .001, back=True), .05).at(f, 0, 0, -.0300), 40); p = f.sub(0, 0, -.0030); up = lambda y, z: float((np.array([0, y, z]) - f.o) @ f.u)
    star = [(r * math.cos(t), r * math.sin(t)) for t, r in ((i * PI / 6, .0016 if i % 2 else .0011) for i in range(12))]
    for u, v in ((-.0650, .0460), (.0680, .0460), (.0680, -.0418), (-.0650, -.0418)): sc.add('console', 'paddle', revolve([(.0036, 0), (.0036, .0003), (.0032, .0005), (.0018, .0005), (.0014, .0002)], 24, cap=False).at(p, u, v, 0), 40); sc.add('console', 'rubber', ngon(np.column_stack([star, np.full(12, .0004)])).at(p, u, v, 0))
    vk = .0264; FX, TX = -.0452, .0482
    # raised plinth with round ends under both knobs, a second step above the keys
    es = resample(rrect(TX - FX + .0390, .0390, .0194, 12), .004) + [(TX + FX) / 2, vk]; tr = cabin.ccw(rrect(.0612, .0150, .0014, 4) + [.0024, .0212]); H = .0038; rings = [np.column_stack([inset(es, .0018 * (1 - math.cos(a))), np.full(len(es), H - .0018 + .0018 * math.sin(a))]) for a in np.linspace(0, PI / 2, 5)]
    sc.add('console', 'black', grid(np.array([np.column_stack([es, np.zeros(len(es))])] + rings), cu=True).at(p) + surface(rings[-1][:, :2], [tr], None, lambda a, b: p.pts(np.column_stack([a, b, np.full(len(a), H)]))) + grid(np.array([np.column_stack([tr, np.full(len(tr), z)]) for z in (H, .0006)]), cu=True).at(p), 40); sc.add('console', 'rubber', ngon(np.column_stack([tr, np.full(len(tr), .0008)])).at(p)); e = p.sub(0, 0, H)
    st = cabin.ccw(round_poly([(-.0290, .0436), (-.0290, .0404), (-.0235, .0338), (.0265, .0338), (.0330, .0404), (.0330, .0436)], [.0010, .0050, .0060, .0060, .0050, .0010], 6)); sc.add('console', 'black', plate(st, .0012, .0009).at(e, 0, 0, -.0002), 40)
    nub = plate([(-.0037, .0116), (.0037, .0116), (.0028, .0156), (.0015, .0166), (-.0015, .0166), (-.0028, .0156)], .0094, .0014).move(0, 0, .0012)
    for s, nm, cn, ic, u in ((-1, 'kn_fan', 'bt_recirc', 'recirc', FX), (1, 'kn_temp', 'bt_ac', 'snow', TX)):
        k = e.sub(u + .0006, vk, 0)
        sc.move(nm, k, [('black2', revolve([(.0142, 0), (.0145, .0008), (.0135, .0088)], 120, (40, .035, 1, 2), cap=False)), ('black', join([revolve([(.0133, .0084), (.0134, .0098), (.0129, .0110), (.0116, .0114)], 72, cap=False), nub])), ('satin', revolve([(.0116, .0114), (.0098, .0105)], 72, cap=False)), ('black', revolve([(.0098, .0105), (.0096, .0060)], 48, cap=False))], kind='rotary')
        sc.move(cn, k.sub(0, 0, .0010), [('black', revolve([(.0094, 0), (.0094, .0086), (.0087, .0098), (.0004, .0099)], 44))], kind='key'); L.icon(k, 0, -.0012, ic, .0092, 'w', lift=.0112); L.rect(k, 0, .0060, .0034, .0012, 'd', lift=.0112); sc.move('led_' + cn[3:], k, [('led', plate(rrect(.0034, .0012, .0005, 3), .0003, 0).move(0, .0060, .0112))], kind='lamp'); sc.lid(cn, 2)
        for i in range(26):                                   # fan: one arc that widens. Temperature: blue thins out while red takes over.
            t = i / 25; q = math.radians(203 - 111 * t if s < 0 else 134 - 152 * t); c_, s_ = math.cos(q), math.sin(q); seg = .00140 if s < 0 else .00195
            if s < 0: w = .0007 + .0025 * t; L.rect(k, (.0178 - w / 2) * c_, (.0178 - w / 2) * s_, w, seg, 'w', spin=q, lift=.0004)
            else:
                b = .0036 * max(0.0, 1 - t * 1.08) ** .8; r = .0036 - b
                if b > .0002: L.rect(k, (.0148 + b / 2) * c_, (.0148 + b / 2) * s_, b, seg * .93, 'B', spin=q, lift=.0004)
                if r > .0002: L.rect(k, (.0184 - r / 2) * c_, (.0184 - r / 2) * s_, r, seg * 1.08, 'r', spin=q, lift=.0004)
        if s < 0: L.icon(k, .0050, .0172, 'fan', .0042, 'w'); sc.add('console', 'ivory', revolve([(.0014, 0), (.0014, .0002), (.0009, .0002)], 20, cap=False).at(k, .0170 * math.cos(math.radians(212)), .0170 * math.sin(math.radians(212)), .0002), 60)
    for i, ic in enumerate(('face', 'bilevel', 'feetws', 'ws')): k = e.sub(-.0203 + i * .01515, .0212, -.0021); key(sc, f'key_vent_{i + 1}', k, .0146, .0140, 'key', .0026, .0014); L.icon(k, 0, 0, ic, .0108, 'w', lift=.0027); sc.lid(f'key_vent_{i + 1}', 1); L.rect(e, -.0203 + i * .01515, .0308, .0040, .0013, 'd', lift=.0003); sc.move(f'led_vent_{i + 1}', e, [('led', plate(rrect(.0040, .0013, .0005, 3), .0003, 0).move(-.0203 + i * .01515, .0308, .0003))], kind='lamp')
    # fuel pump rocker in a flush frame: up BOOST, centre off, down HIGH BOOST / PRIME
    k = p.sub(-.0318, -.0262, 0); sc.add('console', 'rubber', plate(rrect(.0226, .0420, .0016, 3), .0001, 0).at(k)); sc.add('console', 'black', bezel(rrect(.0216, .0410, .0012, 3), rrect(.0143, .0322, .0008, 2), .0008, .0004, .0002).at(k), 40); sc.add('console', 'rubber', plate(rrect(.0144, .0323, .0008, 2), .0003, 0).at(k)); rocker(sc, 'sw_pump', k.sub(0, 0, .0004), .0130, .0296, None, 'rocker3', 'key')
    L.add(p, -.0452, -.0124, 'BOOST', .0030, align='r'); L.add(p, -.0452, -.0254, 'FUEL\nPUMP', .0030, align='r'); L.add(p, -.0452, -.0392, 'HIGH\nBOOST/\nPRIME', .0028, align='r')
    # flap selector, pointing at UP
    k = p.sub(.0309, -.0136, 0); body_, line_ = paddle(); sc.move('lv_flaps', k, [('black2', body_), ('ivory', line_)], sharp=60, kind='lever'); L.add(p, .0349, -.0018, 'FLAPS', .0034)
    def ln_(a, b, w=.0008): a, b = np.array(a), np.array(b); d = b - a; m = (a + b) / 2; L.rect(p, m[0], m[1], float(np.hypot(*d)) + w * .9, w, 'w', spin=math.atan2(d[1], d[0]), lift=.0003)
    ln_((.0516, -.0133), (.0540, -.0133)); ln_((.0472, -.0268), (.0496, -.0294)); ln_((.0496, -.0294), (.0514, -.0295)); ln_((.0342, -.0386), (.0344, -.0418)); ln_((.0344, -.0418), (.0386, -.0424))
    L.add(p, .0554, -.0131, 'UP', .0030, align='l'); L.add(p, .0528, -.0296, '50%', .0030, align='l'); L.add(p, .0404, -.0424, '100%', .0030, align='l')
    # the plate bends flat at its foot and meets the lever deck in a crease
    q = np.array([p.pt(0, -.0505, 0), p.pt(0, -.0560, .0001), (0, -.3352, .3866), (0, -.3410, .3858), (0, -.3476, .3870)]); q = np.vstack([spline(q, 5), [(0, -.3484, .3866), (0, -.3487, .3852)]]); sc.add('console', 'panel', cabin.orient_to(grid(np.array([q + [x, 0, 0] for x in np.linspace(-.0700, .0700, 5)])), (0, -.6, .7)), 60)
    sc.add('console', 'rubber', box(.1380, .0014, .0030, .0002, 1).move(0, -.3494, .3842), 40)


def paddle(n=64, m=16):
    """Flap selector knob, tail at -x and pointer at +x: a round back that draws out into a fin, with a pale line along its crest."""
    def rim(t):                                               # plan outline about the spindle
        c, s_ = np.cos(t), np.sin(t); x = np.where(c < 0, .0126 * c, .0192 * np.sign(c) * np.abs(c) ** .62); w = np.interp(x, [-.0126, -.004, 0, .005, .010, .015, .0192], [.0126, .0126, .0124, .0110, .0084, .0062, .0052]); return x, w * s_
    crest = lambda x: np.interp(x, [-.0126, -.0112, -.0092, -.0060, 0, .0100, .0150, .0178, .0192], [.0050, .0098, .0130, .0148, .0154, .0148, .0136, .0118, .0085]); half = lambda x: .0016 + .0040 * smoothstep(.0020, -.0110, x)
    def z(x, y): b = np.clip((np.abs(y) - half(x)) / .0082, 0, 1); return .0034 + (crest(x) - .0034) * (1 - b * b * (3 - 2 * b)) ** 1.15
    t = np.arange(n) * 2 * PI / n; x, y = rim(t); rows = [np.column_stack([x, y, np.zeros(n)]), np.column_stack([x, y, np.minimum(.0026, z(x, y))])]
    for r in 1 - np.linspace(0, 1, m) ** 1.25 * .98: rows.append(np.column_stack([x * r, y * r * (.985 if r > .99 else 1), z(x * r, y * r)]))
    G = grid(np.array(rows), cu=True) + ngon(rows[-1]); xs = np.linspace(-.0098, .0170, 22); w = .00065; q = np.array([[(a, -w, float(z(a, w)) + .0002), (a, w, float(z(a, w)) + .0002)] for a in xs]); return cabin.orient_out(G, (0, 0, .004)), cabin.orient_to(grid(q), (0, 0, 1.0))


def deck(u, y, lift=0.0):
    """Frame on the lever deck: right is +x, up the plate is forward."""
    f = Frame((u, y, float(dz(y))), (1, 0, 0), (0, 1, -.2950)); f.o = f.o + f.n * lift; return f


SLOT, SLOT_Y = {'power': .0222, 'mixture': .0405}, (-.4140, -.5030)
PIVOT = .0660                                                 # lever hinges below the deck
GRIP = np.array([(.0278, .0002), (.0262, -.0102), (.0180, -.0180), (-.0150, -.0148), (-.0270, -.0040), (-.0275, .0026), (-.0120, .0145), (.0030, .0130)])      # side view of the power grip: forward, up


def levers(sc):
    """Pale tee power lever with a dark block grip, short red mixture knob on a black arm to its right."""
    L = sc.labels; U = SLOT; y0, y1 = SLOT_Y; ym = (y0 + y1) / 2; f = deck(0, ym, .0004); ln = (y0 - y1) / float(f.u[1])
    for v, t, u in ((.0512, 'MAX', U['power'] - .0008), (-.0508, 'IDLE', U['power'] + .0010), (.0550, 'RICH', U['mixture'] - .0016), (-.0556, 'CUTOFF', U['mixture'] + .0020)): L.add(f, u, v, t, .0031)
    for v in np.linspace(.0318, -.0286, 5): L.rect(f, .0122, v, .0030, .0017, 'w')
    for v in np.linspace(.0407, -.0393, 7): L.rect(f, .0318, v, .0030, .0017, 'w')
    ux = .0528; L.add(f, ux, 0, 'MIXTURE', .0029, spin=PI / 2)
    for s in (-1, 1): L.rect(f, ux, s * .0315, .0006, .0330, 'w'); L.rect(f, ux + .0016 * s * 0 - .0018, s * .0478, .0042, .0006, 'w')
    # power: stem, block grip, end caps with two screws in the right one. Half way along the slot the lever leans 7 degrees forward.
    a = math.radians(7.5); up = np.array([0, math.sin(a), math.cos(a)]); fw = np.array([0, math.cos(a), -math.sin(a)]); hinge = lambda u: Frame(np.array([u, ym, float(dz(ym))]) - up * PIVOT, (1, 0, 0), fw); o = hinge(U['power']); hz, hy, cx = .1520, .0105, -.0020
    stem = join([box(.0088, .0140, hz - .0100, .0022, 3, base=True)]); stem.v[:, 1] *= 1 + .46 * np.clip((stem.v[:, 2] - .072) / .070, 0, 1); pr = resample(cabin.ccw(round_poly(GRIP, [.0046, .0050, .0058, .0060, .0048, .0048, .0070, .0070], 6)), .0032)
    def block(x0, x1, k=0.0, e=.0016): R = np.array([np.column_stack([np.full(len(pr), x), inset(pr, i)[:, 0], inset(pr, i)[:, 1]]) for x, i in ((x0, e + k), (x0 + e * .3, e * .3 + k), (x0 + e, k), (x1 - e, k), (x1 - e * .3, e * .3 + k), (x1, e + k))]); return cabin.orient_out(closed_ends(R), ((x0 + x1) / 2, 0, 0)).move(cx, hy, hz)
    g = block(-.0204, .0204, .0005, .0006); caps = join([block(-.0270, -.0200), block(.0200, .0270)]); sr = Frame((cx + .0269, hy, hz), (0, 1, 0), (0, 0, 1)); gs = join([screw(.0023).at(sr, u, v, 0) for u, v in ((-.0190, .0030), (.0205, -.0035))])
    sc.move('lv_power', o, [('lever', stem), ('accent', g), ('lever', caps), ('gold', gs)], sharp=40, kind='lever')
    tf = Frame(o.pt(cx - .0269, hy + .0150, hz - .0030), (0, -1, 0), o.n); tf = Frame(tf.o, tf.r, tf.u); sc.move('bt_toga', tf, [('rubber', plate(circle(.0050, 28), .0003, 0)), ('lever', revolve([(.0044, -.001), (.0044, .0010), (.0038, .0016), (.0004, .0016)], 24))], parent='lv_power', kind='key'); sc.lid('lv_power', 1)
    # mixture
    o = hinge(U['mixture']); hk = .1015; prof = [(.0004, -.0119), (.0052, -.0118), (.0122, -.0100), (.0143, -.0070), (.0143, .0070), (.0122, .0100), (.0052, .0118), (.0004, .0119)]; kb = revolve(prof, 64, (8, .16, 1, 4)).rot('Y', 90).move(.0010, 0, hk)
    arm = refine(join([box(.0040, .0100, .0480, .0012, 2, base=True).move(0, 0, .0250), prism([(-.0022, .0710), (.0022, .0710), (.0160, .0860), (.0160, hk + .0060), (.0120, hk + .0060), (.0120, .0880)], .0100, .0008).rot('Z', -90)]), .03)
    sc.move('lv_mixture', o, [('black', arm), ('red', kb), ('gold', screw(.0030).at(Frame((.0160, 0, hk), (0, 1, 0), (0, 0, 1))))], sharp=50, kind='lever')


def fuel(sc):
    """Fuel selector in a well under a low hinged cover, with a red warning bar along the front edge."""
    L = sc.labels; f = deck(0, FY, -.0236)
    d = f.sub(0, 0, .0004); sc.add('console', 'black2', plate(circle(.0330, 56), .0016, .0008).at(d), 40); L.add(f, -.0355, .0270, 'LEFT', .0028, lift=.0009); L.add(f, .0350, .0270, 'RIGHT', .0028, lift=.0009)
    for s in (-1, 1): L.add(f, s * .0365, -.0270, 'OFF', .0030, 'r', lift=.0009)
    c = np.array([(.0085 * math.cos(t), .0085 * math.sin(t)) for t in np.linspace(PI, 2 * PI, 16)]); pt = resample(np.vstack([c, [(.0085, .012), (.0030, .0290), (0, .0310), (-.0030, .0290), (-.0085, .012)]]), .0026)
    sc.move('kn_fuel', d.sub(0, 0, .0016), [('red', plate(pt, .0090, .0026, 3)), ('black2', knob(.0092, .0145, 14)), ('ivory', box(.0018, .0120, .0006, .0002, 1).move(0, .0215, .0091))], kind='rotary')
    k = deck(-.0002, HINGE, .0004); W, D = .0846, .0822; n = 9; shape = lambda w, b0, b1, r: rrect(w, b1 - b0, [r, r, .0030, .0030], n) + [0, (b0 + b1) / 2]; out = shape(W, 0, D, .0085); d0, d1 = shape(W - .0074, .0030, D - .0076, .0090), shape(W - .0170, .0050, D - .0180, .0080)
    floor_ = lambda b: .0009 - .0060 * np.clip(b / (D - .0180), 0, 1); z_ = lambda q, z: np.column_stack([q, np.broadcast_to(z, len(q))])
    lid = grid(np.array([z_(out, -.0020), z_(out, .0004), z_(inset(out, .0005), .0009), z_(d0, .0009), z_(inset(d0, .0007), .0009 - .0004 * np.clip(d0[:, 1] / D, 0, 1)), z_(inset(d1, -.0008), floor_(d1[:, 1]) + .0004 * np.clip(d1[:, 1] / D, 0, 1)), z_(d1, floor_(d1[:, 1]))]), cu=True) + surface(d1, [], .012, lambda a, b: np.column_stack([a, b, floor_(b)]))
    under_ = grid(np.array([z_(out, -.0020), z_(inset(out, .0040), -.0072)]), cu=True).flip() + ngon(z_(inset(out, .0040), -.0072), flip=True); bo = rrect(W + .0004, .0078, .0034, 6); bar = plate(bo, .0026, .0020, 4).move(0, D - .0035, .0004); sc.move('ln_fuel', k, [('black', cabin.orient_to(lid, (0, D / 2, .2))), ('rubber', under_), ('redplate', bar)], sharp=30, kind='lid')
    L.add(k, -.0004, D - .0035, 'FUEL SELECTOR', .0030, lift=.0033); b0, b1 = D - .0083, D - .0180; z0, z1 = .0005, float(floor_(D)); g = Frame(k.pt(.0002, (b0 + b1) / 2, (z0 + z1) / 2), k.r, k.u * (b0 - b1) + k.n * (z0 - z1)); L.add(g, 0, .0004, 'LIFT COVER\nFOR FUEL SELECTOR', .0033, lift=.0006); sc.lid('ln_fuel', 2)


CB_PITCH = .01435
_ul = lambda v: -.1180 + .036 * (v - .105)
CB_RIM = np.array([(_ul(-.1440), -.1440), (.1190, -.1440), (.1190, .0925), (.0800, .1365), (_ul(.1365), .1365)])
def cb_row(r): return .1050 - .0610 * r, -.1040 - .0022 * r       # lower edge of the lettered strip, and the first breaker's place along it


def cheek(sc):
    """Left side of the stack: breakers, a small lit readout, placard, and the start-disable and ELT panel in the footwell."""
    L = sc.labels; f = CB; ul = _ul; cutu = lambda v: min(.1186, .0800 + (.1365 - v) * .900); o = CB_RIM; at = lambda q, z: f.pts(np.column_stack([q, np.full(len(q), z)]))
    q = resample(o, .012); out = resample(inset(o, -.0165), .016); sc.add('breakers', 'black2', cabin.orient_to(surface(out, [q], .02, lambda a, b: at(np.column_stack([a, b]), .0006)), f.pt(0, 0, .5)), 40); sc.add('breakers', 'black', cabin.orient_to(grid(np.array([at(q, .0008), at(q, -.0112)]), cu=True), f.pt(*q.mean(0), -.0050)), 60); sc.add('breakers', 'rubber', cabin.orient_to(surface(q, [], .03, lambda a, b: at(np.column_stack([a, b]), -.0110)), f.pt(0, 0, .5)), 60)
    # four rows, each a lettered strip leaning out over its breakers. Grey and black cells take turns; a grey cell has a large light cap under it, a black one a slim dark button.
    for r, (nm, items, buses) in enumerate(BREAKERS):
        vb, u0 = cb_row(r); sec = [(vb, .0026), (vb + .0280, -.0070), (vb + .0280, -.0112), (vb - .0010, -.0112)]; us = np.linspace(0, 1, 18); G = np.array([[f.pt(ul(v) + ((cutu(v) if r == 0 else .1186) - ul(v)) * t, v, n) for v, n in sec] for t in us])
        sc.add('breakers', 'black', cabin.orient_out(closed_ends(G), f.pt(0, vb + .012, -.0080)), 30); lf = Frame(f.pt(0, vb + .0140, -.0021), f.r, f.u * .0280 - f.n * .0096); have = {i: (n, t) for i, n, t in items}
        L.rect(lf, u0 - .0083, -.0112, .0052, .0062, 'w', lift=.0003); L.add(lf, u0 - .0083, -.0112, nm, .0040, 'k', lift=.0006)
        for i in range(1, 15 if r == 0 else 17):
            u = u0 + (i - 1) * CB_PITCH; cutc = r == 0 and i == 14
            if i % 2 == 0: L.rect(lf, u - (.0012 if cutc else 0), -.0032 if cutc else 0, .0120 if cutc else .0142, .0226 if cutc else .0290, 'D', lift=.0002)
            if i in have: L.add(lf, u, -.0112, have[i][1], .0028, spin=PI / 2, align='l', lift=.0005); L.add(lf, u - .0048, -.0127, str(i), .0016, lift=.0005)
        for i, n, t in items:
            k = f.sub(u0 + (i - 1) * CB_PITCH, vb - .0148, -.0110); sc.add('breakers', 'plastic', revolve([(.0042, 0), (.0042, .0022), (.0036, .0026), (.0024, .0026)], 6, cap=False).at(k), 40)
            big = i % 2 == 0; sc.move('cb_' + n, k, [('plastic', revolve([(.0030, 0), (.0030, .0070), (.0056, .0084), (.0060, .0094), (.0060, .0146), (.0052, .0158), (.0004, .0160)], 22))] if big else [('black2', revolve([(.0027, 0), (.0027, .0128), (.0031, .0134), (.0031, .0158), (.0024, .0166), (.0004, .0166)], 14)), ('plastic', revolve([(.00285, .0040), (.00285, .0062)], 14, cap=False))], sharp=50, kind='breaker')
    side = lambda y, z, x=-.0812: Frame((x, y, z), (0, -1, 0), (0, 0, 1))
    # small lit readout in a scooped oval
    c = side(-.2262, .4035).sub(0, 0, 0, math.radians(17)); ov = [rrect(.0384 - e, .0560 - e, .0188 - e / 2, 9) for e in (0, .0016, .0050, .0110)]; sc.add('breakers', 'black2', grid(np.array([np.column_stack([q, np.full(len(q), z)]) for q, z in zip(ov, (.0004, .0010, -.0012, -.0060))]), cu=True).at(c), 180); sc.add('breakers', 'rubber', plate(ov[3], .0002, 0).at(c, 0, 0, -.0062))
    b = c.sub(.0012, -.0030, -.0060).sub(0, 0, 0, 0, math.radians(0)); sc.add('breakers', 'gloss', box(.0230, .0330, .0090, .0016, 2, base=True).at(b), 40); sc.add('breakers', 'cyan', box(.0068, .0280, .0006, .0002, 1).at(b, -.0066, -.0004, .0092), 40); sc.add('breakers', 'ivory', box(.0050, .0022, .0004, .0001, 1).at(c, .0010, .0195, -.0006), 40)
    g = side(-.1050, .4380).sub(0, 0, 0, math.radians(-9)); sc.add('breakers', 'black', plate(rrect(.1180, .0560, .0010, 2), .0006, 0).at(g), 40)
    lines = ('THIS AIRPLANE MUST BE OPERATED WITHIN THE LIMITS IN THE PILOT', 'OPERATING HANDBOOK. THE MARKINGS AND PLACARDS ON BOARD ARE FOR', 'THE NORMAL CATEGORY. NO AEROBATIC MANEUVERS, INCLUDING SPINS,', 'ARE APPROVED.', 'KINDS OF OPERATION: DAY AND NIGHT, VFR AND IFR, AND FLIGHT INTO', 'ICING WHEN THE EQUIPMENT IS SERVICEABLE.', '', 'OPERATING MANEUVERING SPEED 140 KIAS', 'MAXIMUM PARACHUTE DEPLOYMENT SPEED 140 KIAS', 'OXYGEN REQUIRED ABOVE 12,500 FT', '', 'NOT FOR FLIGHT USE. THIS PANEL IS A MODEL.')
    for i, t in enumerate(lines):
        if t: L.add(g, -.0560, .0232 - i * .0041, t, .0020, align='l', lift=.0008)
    # pill panel: keyed start disable above the ELT switch
    pu = np.array([0, .0870, .1430]); pn = np.array([-.42, -.80, .49]); pu = pu / np.linalg.norm(pu); pn = pn - pu * pn.dot(pu); pn /= np.linalg.norm(pn); g = Frame((-.1080, -.0200, .2720), np.cross(pu, pn), pu)
    sc.add('breakers', 'black2', refine(plate(rrect(.0420, .1700, .0130, 7), .0200, .0040, 3), .03).at(g, 0, 0, -.0200), 40); L.add(g, 0, .0316, 'START\nDISABLE', .0038); L.rect(g, 0, .0232, .0010, .0036, 'w')
    k = g.sub(0, .0110, 0); sc.add('breakers', 'steel', revolve([(.0092, 0), (.0092, .0016), (.0080, .0026), (.0052, .0026)], 28, cap=False).at(k), 40)
    sc.move('kn_starter', k, [('steel', join([revolve([(.0050, 0), (.0050, .0030), (.0004, .0031)], 20), box(.0024, .0070, .0110, .0008).move(0, 0, .0080), box(.0024, .0200, .0100, .0040).move(0, 0, .0165)]))], kind='rotary')
    L.add(g, -.0010, -.0092, 'ELT', .0044); sc.add('breakers', 'redlens', revolve([(.0018, 0), (.0016, .0008), (.0002, .0011)], 14).at(g, .0110, -.0095, 0), 60); k = g.sub(.0040, -.0330, 0); sc.add('breakers', 'rubber', plate(rrect(.0118, .0190, .002), .0004, 0).at(k)); rocker(sc, 'sw_elt', k.sub(0, 0, .0006), .0100, .0175)
    L.add(g, -.0045, -.0265, 'ON', .0026, align='r'); L.add(g, -.0045, -.0330, 'ARM', .0026, align='r'); L.add(g, -.0045, -.0395, 'TEST', .0026, align='r')
    # alternate static source just below the climate frame
    k = side(-.3870, .2910, -.0865); sc.move('kn_altstatic', k, [('steel', tube(np.array([(0, 0, -.004), (0, 0, .010)]), .0030, 10)), ('black2', knob(.0075, .0085, 12).move(0, 0, .009))], kind='pull'); L.add(k, 0, -.0130, 'ALT STATIC', .0022)


def right_side(sc):
    g = Frame((.0865, -.3750, .2850), (0, 1, 0), (0, 0, 1)); sc.labels.add(g, 0, -.0260, 'FRICTION', .0026); sc.move('kn_friction', g, [('black2', knob(.0170, .0130, 20)), ('ivory', box(.0014, .0070, .0006, .0002, 1).move(0, .0105, .0131))], kind='rotary')


SEAM = -.6262                                                 # the deck ends here, the bin begins
PAD_W = pchip([-.59, -.68, -.80, -.90, -.99], [.0400, .0620, .0662, .0520, .0300])                       # half width, top and underside along the lid
PAD_T = pchip([-.598, -.66, -.74, -.82, -.90, -.99], [.5279, .5578, .5814, .5981, .6065, .5776])
PAD_B = pchip([-.598, -.68, -.80, -.99], [.4960, .5110, .5400, .5300])
SHELL_W = pchip([-.640, -.66, -.70, -.73, -.76, -.80, -.88, -.94, -.986], [.0330, .0470, .0610, .0690, .0735, .0755, .0730, .0610, .0360])       # lower shell: half width at the rails and its underside
SHELL_B = pchip([-.640, -.66, -.70, -.73, -.80, -.90, -.986], [.5050, .5055, .5070, .5130, .5225, .5290, .5390])
ARC1 = [(-.626, .5262), (-.6528, .5355), (-.6791, .5448), (-.7185, .5550), (-.7511, .5622), (-.7838, .5660), (-.8232, .5655), (-.8501, .5570), (-.8708, .5460), (-.8887, .5320)]
ARC2 = [(-.628, .5240), (-.6597, .5316), (-.6927, .5410), (-.7321, .5505), (-.7649, .5560), (-.7980, .5560), (-.8251, .5490), (-.8461, .5350)]


def armrest(sc):
    """Long pillow of a lid over the bin: egg shaped from the side and from above, with the finger recess seams along its flanks."""
    L = sc.labels; Y0, Y1 = -.5978, -.9897; na = 72; ang = np.linspace(-PI / 2, 3 * PI / 2, na, endpoint=False); ea, eb = .60, .86; ca, sa = np.cos(ang), np.sin(ang)
    t = np.r_[np.linspace(0, 1, 13) ** 2 * .16, np.linspace(.16, .80, 26)[1:], .80 + .20 * (1 - (1 - np.linspace(0, 1, 14)[1:]) ** 2)]; close = lambda l, d: math.sqrt(max(0, 1 - (1 - min(1, max(0, d) / l)) ** 2))
    def size(y): kw, kh, kr = close(.1097, Y0 - y), close(.0300, Y0 - y), close(.0998, y - Y1); hw = float(PAD_W(y)) * (.42 + .58 * kw) * (.80 + .20 * kr); a, b = float(PAD_T(y)), float(PAD_B(y)); return hw, (a + b) / 2, (a - b) / 2 * max(.01, min(kh, kr))
    arcs = [spline(a, 6) for a in (ARC1, ARC2)]; line = lambda a, y: float(np.interp(-y, -a[:, 0], a[:, 1]))
    def scoop(y, z):                                          # finger recess: the lid steps in under the upper seam and runs out again at the lower one
        z1, z2 = line(arcs[0], y), line(arcs[1], y) - .10 * max(0, -.8461 - y); r = (z1 - z) / max(z1 - z2, .002); return .0046 * smoothstep(-.640, -.700, y) * smoothstep(-.852, -.780, y) * smoothstep(-.16, .30, r) * np.clip(1.06 - r, 0, 1) ** .9
    def flank(y, q):                                          # lower half of a section: q runs 0 at the side to 1 under the middle. Towards the back the lid widens down to the rails.
        hw, c, h = size(y); wb, zb = max(float(SHELL_W(y)), hw), min(float(SHELL_B(y)), c - .004); k = float(smoothstep(-.650, -.735, y)); r = q * PI / 2; s_ = np.clip(q / .78, 0, 1); v = np.clip((q - .78) / .22, 0, 1)
        x0, z0 = hw * np.cos(r) ** ea, c - h * np.sin(r) ** eb; x1 = np.where(v > 0, wb * np.sqrt(np.clip(1 - v * v, 0, 1)), hw + (wb - hw) * smoothstep(0, 1, s_)); z1 = c - (c - zb) * s_ - .0015 * np.sin(v * PI / 2); return x0 + (x1 - x0) * k, z0 + (z1 - z0) * k
    P = []
    for y in Y0 + (Y1 - Y0) * t:
        hw, c, h = size(y); x, z = hw * np.sign(ca) * np.abs(ca) ** ea, c + h * np.sign(sa) * np.abs(sa) ** eb; lo = sa < -1e-9; q = np.arcsin(np.clip(-sa[lo], 0, 1)) / (PI / 2); fx, fz = flank(y, q); x[lo] = np.where(ca[lo] < 0, -fx, fx); z[lo] = fz
        x = np.sign(x) * np.maximum(np.abs(x) - scoop(y, z), 0) if y > -.89 else x; P.append(np.column_stack([x, np.full(na, y), z]))
    P = np.array(P); sc.add('armrest', 'accent', cabin.orient_out(closed_ends(P), (0, -.80, .55)), 180)
    for a in arcs:
        x = []
        for y, z in a:
            q = np.linspace(0, .78, 60); fx, fz = flank(y, q); hw, c, h = size(y); x.append(float(np.interp(-z, -fz, fx)) if z < c else hw * math.sqrt(max(.02, 1 - min(1, (z - c) / h) ** (2 / eb))) ** ea)
        for s in (-1, 1): sc.add('armrest', 'rubber', tube(np.column_stack([s * (np.array(x) - .0006), a]), .0009, 6), 180)
    # bin under the lid: its top carries the slope of the lever deck on, with a dark gap to either rail
    y = np.concatenate([[SEAM - .0014], np.linspace(-.64, -.955, 24)]); zt = np.minimum(dz(y), rz(y) - .0100); w = np.minimum(RX(y) - .0128, .0700); zb = np.minimum(dz(y), rz(y)) - .0260
    sc.add('armrest', 'black', cabin.orient_out(grid(np.array([np.column_stack([s * w * a, y, z]) for s, a, z in ((-1, 1, zb), (-1, 1, zt - .0012), (-1, .985, zt), (0, 1, zt), (1, .985, zt), (1, 1, zt - .0012), (1, 1, zb))])), (0, -.8, .50)), 40); sc.add('armrest', 'rubber', cabin.orient_to(grid(np.array([[(-w[0], y[0], zb[0]), (w[0], y[0], zb[0])], [(-w[0], y[0], zt[0] - .0012), (w[0], y[0], zt[0] - .0012)]])), (0, 0, .5)), 40)
    # rear face: ports, headset jacks and drinks holders for the back seats
    b = Frame((0, -.9890, .4300), (1, 0, 0), (0, 0, 1)); sc.add('armrest', 'silver', plate(rrect(.1120, .0820, .0140, 6), .0040, .0016).at(b), 40); sc.add('armrest', 'black', plate(rrect(.1000, .0700, .0090, 6), .0046, .0004).at(b), 40); b = b.sub(0, 0, .0046)
    for s in (-1, 1): cabin.port(sc, b.sub(s * .0300, .0160, 0), 'usb'); cabin.port(sc, b.sub(s * .0300, -.0120, 0), 'jack')
    L.add(b, 0, .0160, 'USB-C', .0021, 'g'); L.icon(b, 0, -.0120, 'phones', .0085, 'g')
    for s in (-1, 1):
        c = Frame((s * .0360, -1.0290, .2500), (1, 0, 0), (0, 1, 0)); sc.add('armrest', 'black', revolve([(.0345, -.030), (.0355, .0), (.0345, .0045), (.0318, .0045), (.0305, .001), (.0295, -.028), (.001, -.028)], 40, cap=False).at(c), 50); sc.add('armrest', 'silver', ring(circle(.0335, 48), .0010, .0050).at(c), 180)
    sc.add('armrest', 'black', box(.146, .050, .020, .006).move(0, -1.013, .2380), 40)
