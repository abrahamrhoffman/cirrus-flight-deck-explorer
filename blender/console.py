"""Centre console: climate, fuel pump, flaps, levers, fuel selector, breakers, armrest."""
import math
import numpy as np
from geo import *
import cabin
from panel import ring, key, rocker, stitches

CSP = Frame.tilt((0, -.222, .392), 48)
TOP = Frame.tilt((0, -.440, .3440), 88.2)
CB = Frame((-.1125, -.3275, .1830), (0, -1, 0), (math.sin(math.radians(8)), 0, math.cos(math.radians(8))))
W = .178

# column: [(row, name, legend), ...] with bus spans, front column first
BREAKERS = [
    ('D', [(1, 'starter', 'STARTER'), (2, 'pitot', 'PITOT\nHEAT'), (3, 'stallheat', 'STALL\nVANE HEAT'), (4, 'flaps', 'FLAPS'), (5, 'navlt', 'NAV\nLIGHTS'), (6, 'strobe', 'STROBE\nLIGHTS'), (7, 'fan1', 'AVIONICS\nFAN 1'),
           (8, 'conv1', 'CONV\nSYS 1'), (9, 'conv2', 'CONV\nSYS 2'), (10, 'accond', 'A/C COND'), (11, 'alt1', 'ALT 1'), (12, 'accomp', 'A/C\nCOMPRESS'), (13, 'cabfan', 'CABIN\nFAN')],
     [(1, 7, 'NON-ESSENTIAL'), (8, 9, 'CONSTANT'), (10, 11, 'A/C 1'), (12, 13, 'A/C 2')]),
    ('C', [(1, 'yaw', 'YAW\nSERVO'), (3, 'fuelvalve', 'FUEL\nVALVE'), (4, 'convpwr', 'CONV\nPOWER'), (5, 'evs', 'EVS\nCAMERA'), (7, 'fan2', 'AVIONICS\nFAN 2'), (8, 'fuelqty', 'FUEL / IPS\nQTY'), (9, 'fuelpump', 'FUEL\nPUMP'), (10, 'mfda', 'MFD A'),
           (11, 'gia2', 'GPS NAV\nGIA 2'), (12, 'com2', 'COM 2 /\nAUDIO'), (13, 'adahrs2', 'ADAHRS 2'), (14, 'stbyb', 'STNDBY\nATT B'), (15, 'landlt', 'LANDING\nLIGHTS')],
     [(1, 5, 'MAIN 3'), (7, 15, 'MAIN 2')]),
    ('B', [(1, 'pitchtrim', 'PITCH\nTRIM'), (2, 'rolltrim', 'ROLL\nTRIM'), (3, 'stallwarn', 'STALL WRN\nSHAKER'), (4, 'ice2', 'ICE\nPROTECT 2'), (5, 'alt2', 'ALT 2'), (6, 'gea', 'GEA'), (8, 'gtc2a', 'GTC 2A'),
           (9, 'gtc1a', 'GTC 1A'), (10, 'pfda', 'PFD A'), (11, 'gia1', 'GPS NAV\nGIA 1'), (12, 'com1', 'COM 1'), (13, 'adahrs1', 'ADAHRS 1'), (14, 'stbya', 'STNDBY\nATT A')],
     [(1, 8, 'ESSENTIAL 2'), (9, 14, 'ESSENTIAL 1')]),
    ('A', [(1, 'apservo', 'AP\nSERVOS'), (3, 'apctrl', 'AP CTRL'), (4, 'ice1', 'ICE\nPROTECT 1'), (5, 'intlt', 'INT LIGHTS\nOXYGEN'), (6, 'ecs', 'ECS CTRL'), (7, 'dme', 'DME / ADF'), (8, 'gtc2b', 'GTC 2B\nMFD B'), (9, 'gtc1b', 'GTC 1B\nPFD B'),
           (10, 'datalink', 'DATA LINK\nWEATHER'), (11, 'xpdr', 'XPDR'), (12, 'traffic', 'TRAFFIC')],
     [(1, 12, 'MAIN 1')]),
]


def build(sc):
    body(sc); switches(sc); levers(sc); fuel(sc); side_left(sc); side_right(sc); armrest(sc)


def body(sc):
    sc.add('console', 'spruce', refine(prism([(-.07, .0), (-.07, .345), (-.1560, .4330), (-.1662, .4350), (-.2707, .3412), (-.296, .3370), (-.640, .3265), (-.640, .0)], W + .010, .006, 3)), 40)
    for s in (-1, 1):
        p = np.array([(s * (W / 2 + .0062), y, z) for y, z in ((-.1640, .4330), (-.2707, .3375), (-.297, .3325), (-.636, .3222))])
        sc.add('console', 'brass', tube(resample(p, .01, False), .0013, 6), 180)
    sc.add('console', 'black', plate(rrect(W - .008, .320, .010), .0045, .0014).at(TOP, 0, -.0110, -.0030), 40)


def switches(sc):
    L = sc.labels; f = CSP; o = rrect(W - .008, .132, .013, 8)
    sc.add('console', 'black', plate(o, .0075, .0018, 3).at(f, 0, 0, -.0060), 40); sc.add('console', 'brass', ring(inset(o, -.0002), .0009, -.0006).at(f), 180)
    p = f.sub(0, 0, .0015); e = p.sub(0, .0335, 0)
    sc.add('console', 'gloss', plate(rrect(.158, .044, .0219, 12), .0016, .0007).at(e), 40); e = e.sub(0, 0, .0016)
    for s, nm, cn, ic in ((-1, 'kn_fan', 'bt_recirc', 'recirc'), (1, 'kn_temp', 'bt_ac', 'snow')):
        k = e.sub(s * .0560, 0, 0)
        sc.move(nm, k, [('black2', revolve([(.0165, 0), (.0172, .0010), (.0168, .0110), (.0158, .0124), (.0118, .0124), (.0112, .0110), (.0110, .0030)], 72, (24, .05, 1, 2))), ('ivory', box(.0012, .0042, .0007, .0002, 1).move(0, .0141, .0125))], kind='rotary')
        sc.move(cn, k.sub(0, 0, .0030), [('key', revolve([(.0106, 0), (.0106, .0072), (.0096, .0082), (.001, .0080)], 32))], kind='key'); L.icon(k, 0, 0, ic, .0085, 'w', lift=.0114)
        for i in range(9):
            a = math.radians(225 - i * 33.75); c = 'w'
            if s > 0: c = 'c' if i < 3 else 'r' if i > 5 else 'w'
            L.rect(k, .0195 * math.cos(a), .0195 * math.sin(a), .0022, .0007 + (.0005 * i / 8 if s < 0 else .0002), c, spin=a, lift=.0002)
    for i, ic in enumerate(('face', 'bilevel', 'feetws', 'ws')):
        k = e.sub((i - 1.5) * .0168, -.0010, 0); key(sc, f'key_vent_{i + 1}', k, .0152, .0130, 'key', .0032, .0020); L.icon(k, 0, 0, ic, .0088, 'w', lift=.0033)
    L.add(e, 0, .0128, 'AIRFLOW', .0015, 'g')
    # fuel pump: up BOOST, centre off, down HIGH BOOST / PRIME
    k = p.sub(-.0400, -.0270, 0); sc.add('console', 'rubber', plate(rrect(.0182, .0370, .003), .0004, 0).at(k)); rocker(sc, 'sw_pump', k.sub(0, 0, .0010), .0160, .0345, 'w', 'rocker3')
    L.add(p, -.0535, -.0160, 'BOOST', .0021, align='r'); L.add(p, -.0535, -.0265, 'FUEL\nPUMP', .0021, 'g', align='r'); L.add(p, -.0535, -.0400, 'HIGH\nBOOST /\nPRIME', .0018, align='r')
    # flap lever: tail pivots, tip points at the detent
    k = p.sub(.0205, -.0175, 0); sc.add('console', 'black2', plate(circle(.0135, 36), .0012, .0005).at(k), 40)
    n = 24; a = np.linspace(PI / 2, 3 * PI / 2, n); body_ = [(.0100 * math.cos(t), .0100 * math.sin(t)) for t in a]
    tip = np.array([(.0275 + .0042 * math.cos(t), .0042 * math.sin(t)) for t in np.linspace(-PI / 2, PI / 2, 12)])
    o = np.vstack([np.array(body_), [(.010, -.0082)], tip, [(.010, .0082)]])
    o = resample(spline(o, 3, closed=True), .0022)
    sc.move('lv_flaps', k.sub(0, 0, .0012), [('black2', plate(o, .0135, .0032, 4)), ('ivory', box(.0085, .0013, .0005, .0002, 1).move(.0225, 0, .0136))], kind='lever')
    L.add(p, .0290, .0060, 'FLAPS', .0025)
    for ang, t in ((0, 'UP'), (-34, '50'), (-68, '100')):
        q = math.radians(ang); L.rect(k, .0350 * math.cos(q), .0350 * math.sin(q), .0045, .0009, spin=q); L.add(k, .0435 * math.cos(q), .0435 * math.sin(q), t, .0024)


def levers(sc):
    L = sc.labels; f = TOP.sub(0, 0, .0015); piv = -.070
    for nm, u, hw in (('power', -.0170, .0050), ('mixture', .0330, .0040)):
        o = rrect(hw * 2, .088, hw * .98, 8); o[:, 0] += u; o[:, 1] += .062
        P = np.column_stack([o, np.full(len(o), .0003)]); sc.add('console', 'rubber', ngon(P).at(f)); sc.add('console', 'steel', ring(o, .0008, .0004).at(f), 180)
        # soft lip strips over the slot
        for s in (-1, 1): sc.add('console', 'black2', box(hw * .85, .080, .0008, .0003, 1).move(u + s * hw * .48, .062, .0008).at(f), 40)
    L.add(f, -.0170, .1165, 'MAX', .0024); L.add(f, -.0170, .0090, 'IDLE', .0024); L.add(f, .0330, .1165, 'RICH', .0024, 'r'); L.add(f, .0330, .0090, 'CUTOFF', .0022, 'r')
    for i, c in enumerate('POWER'): L.add(f, -.0285, .0890 - i * .0125, c, .0024)
    for i, c in enumerate('MIXTURE'): L.add(f, .0445, .0980 - i * .0118, c, .0022, 'r')
    for v in np.linspace(.028, .096, 9): L.rect(f, -.0085, v, .0035, .0006, 'g')
    o = f.sub(-.0170, .062, piv)
    arm_ = join([box(.0062, .0165, .155, .0024, 2, base=True)]); hz = .158
    grip = spline([(-.0330, 0, 0), (-.0270, .0, .0012), (0, .0015, .0022), (.0270, 0, .0012), (.0330, 0, 0)], 7); gr = np.interp(np.linspace(0, 1, len(grip)), [0, .12, .5, .88, 1], [.0118, .0142, .0156, .0142, .0118])
    g = tube(grip, gr, 24, squash=.80, up=(0, 0, 1)).move(0, 0, hz)
    st = stitches(np.column_stack([np.linspace(-.026, .026, 12), np.full(12, -.0118), np.full(12, hz - .0045)]), (0, -.7, -.5), .0036, .0022, .0005)
    caps = [revolve([(.0126, -.002), (.0130, .0010), (.0118, .0030), (.0085, .0040), (.001, .0042)], 28).scale(1, .84, 1).rot('Y', s * 90).rot('X', 90 if False else 0).move(s * .0325, 0, hz) for s in (-1, 1)]
    sc.move('lv_power', o, [('steel', arm_), ('cognac', g), ('oat', st), ('brass', join(caps))], sharp=60, kind='lever')
    tf = Frame(o.pt(-.0372, 0, hz), (0, -1, 0) , o.n); sc.move('bt_toga', tf, [('black', revolve([(.0052, -.001), (.0052, .0018), (.0044, .0026), (.001, .0028)], 24))], parent='lv_power', kind='key')
    L.add(f, -.0560, .0620, 'TO/GA ON\nHANDLE END', .0014, 'g', spin=PI / 2)
    o = f.sub(.0330, .062, piv)
    star = []
    for r, z in ((.0070, -.010), (.0128, -.0075), (.0142, 0), (.0128, .0075), (.0070, .0100), (.001, .0104)): star.append((r, z))
    kb = revolve(star, 72, (8, .16, 1, 3)).rot('Y', 90).move(0, 0, .1330)
    sc.move('lv_mixture', o, [('steel', join([box(.0052, .0120, .126, .0020, 2, base=True)])), ('red', kb)], sharp=55, kind='lever')


def fuel(sc):
    L = sc.labels; f = TOP.sub(0, -.1080, .0015)
    sc.add('console', 'gloss', plate(rrect(.108, .102, .012, 8), .0010, .0004).at(f), 40); sc.add('console', 'brass', ring(rrect(.1084, .1024, .0122, 8), .0009, .0006).at(f), 180)
    d = f.sub(0, -.0040, .0010); sc.add('console', 'black2', plate(circle(.0335, 56), .0022, .0010).at(d), 40)
    L.add(f, -.0385, .0330, 'LEFT', .0032, 'w', lift=.0012); L.add(f, .0370, .0330, 'RIGHT', .0032, 'w', lift=.0012)
    for s in (-1, 1): L.add(f, s * .0400, -.0385, 'OFF', .0032, 'r', lift=.0012)
    L.add(f, 0, .0420, 'LIFT KNOB FOR OFF', .0019, 'r', lift=.0012)
    o = np.array([(.0085 * math.cos(t), .0085 * math.sin(t)) for t in np.linspace(PI, 2 * PI, 16)]); pt = np.vstack([o, [(.0085, .012), (.0030, .0300), (0, .0320), (-.0030, .0300), (-.0085, .012)]])
    pt = resample(pt, .0026)
    sc.move('kn_fuel', d.sub(0, 0, .0022), [('red', plate(pt, .0105, .0028, 3)), ('black2', knob(.0092, .0185, 14)), ('ivory', box(.0018, .0120, .0006, .0002, 1).move(0, .0215, .0106))], kind='rotary')
    h = f.sub(0, -.0520, .0016); lid = plate(rrect(.108, .102, .012, 8), .0075, .0024, 3).move(0, .0520, .0205); wn = plate(rrect(.094, .088, .008, 8), .0008, .0003).move(0, .0520, .0279)
    skirt = grid(np.array([np.column_stack([q := rrect(.1076, .1016, .0118, 8) + [0, .0520], np.full(len(q), z)]) for z in (.0002, .0210)]), cu=True)
    skirt = skirt + skirt.copy().flip()
    tab = box(.030, .006, .0045, .0018).move(0, .1040, .0245)
    sc.move('ln_fuel', h, [('black', lid), ('walnut', wn), ('brass', tab), ('black', skirt)], kind='lid')
    lf = h.sub(0, .0520, .0288); sc.lid_labels = [(lf, 0, .0060, 'FUEL SELECTOR', .0034, 'w'), (lf, 0, -.0060, 'LIFT FOR MANUAL', .0024, 'a')]


def side_left(sc):
    L = sc.labels; f = CB; w, h = .252, .212
    # wedge that carries the breaker plate: console side at the back, tilted face in front
    c = [f.pt(a * (w / 2 + .006), b * (h / 2 + .006), -.0050) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; back = [np.array([-.0935, p[1], p[2]]) for p in c]
    sc.add('breakers', 'spruce', refine(Mesh(np.array(c + back), [(0, 1, 2, 3), (4, 5, 1, 0), (5, 6, 2, 1), (6, 7, 3, 2), (7, 4, 0, 3)]).boxuv(), .03), 30)
    sc.add('breakers', 'black', plate(rrect(w, h, .006), .008, .0012).at(f, 0, 0, -.0065), 40); p = f.sub(0, 0, .0015); cw = .0610; rh = .01185; top = h / 2 - .0185
    for c, (nm, items, buses) in enumerate(BREAKERS):
        u = -w / 2 + .0125 + c * cw; L.add(p, u, top + .0105, nm, .0026, 'a')
        for r, n, t in items:
            v = top - (r - 1) * rh; k = p.sub(u, v, 0)
            sc.add('breakers', 'steel', revolve([(.0044, 0), (.0044, .0010), (.0036, .0014)], 14, cap=False).at(k), 40)
            sc.move('cb_' + n, k, [('black2', revolve([(.0033, 0), (.0033, .0045), (.0029, .0052), (.0021, .0052), (.0020, .0046), (.001, .0046)], 12))], sharp=50, kind='breaker')
            L.add(p, u + .0072, v, t, .00165 if '\n' in t else .0019, align='l')
        for a, b, t in buses:
            v0, v1 = top - (a - 1) * rh + .0050, top - (b - 1) * rh - .0050; x = u + .0445
            L.rect(p, x, (v0 + v1) / 2, .0004, v0 - v1, 'g')
            if v0 - v1 > len(t) * .0014: L.add(p, x + .0026, (v0 + v1) / 2, t, .0015, 'g', spin=-PI / 2)
            else: L.add(p, x + .0026, (v0 + v1) / 2, t.split()[0], .0011, 'g', spin=-PI / 2)
    # alternate static, ELT remote, keyed starter disable: small plate above and ahead of the breakers
    g = Frame((-W / 2 - .0058, -.250, .3150), (0, -1, 0), (0, 0, 1)); sc.add('breakers', 'black', plate(rrect(.150, .034, .006), .0020, .0008).at(g, -.006, 0, 0), 40); g = g.sub(-.006, 0, .0020)
    k = g.sub(-.052, .0025, 0); sc.move('kn_altstatic', k, [('steel', tube(np.array([(0, 0, -.004), (0, 0, .010)]), .0030, 10)), ('black2', knob(.0075, .0085, 12).move(0, 0, .009))], kind='pull'); L.add(g, -.052, -.0115, 'ALT STATIC', .0017)
    k = g.sub(-.004, .0025, 0); sc.add('breakers', 'rubber', plate(rrect(.0118, .0190, .002), .0004, 0).at(k)); rocker(sc, 'sw_elt', k.sub(0, 0, .0006), .0100, .0175); L.add(g, -.004, -.0115, 'ELT', .0017); L.add(g, .0065, .0085, 'ON', .0013, 'r', align='l'); L.add(g, .0065, -.0035, 'ARM', .0013, align='l')
    k = g.sub(.046, .0025, 0); sc.add('breakers', 'steel', revolve([(.0088, 0), (.0088, .0016), (.0078, .0024), (.0050, .0024)], 28, cap=False).at(k), 40)
    sc.move('kn_starter', k, [('steel', join([revolve([(.0050, 0), (.0050, .0030), (.001, .0031)], 20), box(.0024, .0070, .0110, .0008).move(0, 0, .0080), box(.0024, .0200, .0100, .0040).move(0, 0, .0165)]))], kind='rotary'); L.add(g, .046, -.0115, 'STARTER', .0017); L.add(g, .032, .0085, 'DISABLE', .0012, 'r', align='r')


def side_right(sc):
    g = Frame((W / 2 + .0055, -.385, .2650), (0, 1, 0), (0, 0, 1)); sc.labels.add(g, 0, -.0290, 'FRICTION', .0022)
    sc.move('kn_friction', g, [('black2', knob(.0190, .0130, 20)), ('ivory', box(.0014, .0070, .0006, .0002, 1).move(0, .0120, .0131))], kind='rotary')


def armrest(sc):
    L = sc.labels
    sc.add('armrest', 'spruce', refine(prism([(-.612, .0), (-.612, .3850), (-.645, .4130), (-1.035, .4130), (-1.060, .3800), (-1.060, .0)], .158, .008, 3)), 40)
    ys = np.linspace(-.632, -1.050, 26); xs = np.linspace(-1, 1, 21); P = []
    for y in ys:
        k = np.clip(np.minimum((ys[0] - y) / .035, (y - ys[-1]) / .035), 0, 1); e = math.sqrt(max(0, 1 - (1 - k) ** 2)); hw = .070 + .009 * e
        P.append([(x * hw, y, .4120 + .034 * e * (1 - abs(x) ** 5) ** .5) for x in xs])
    sc.add('armrest', 'cognac', cabin.orient_up(grid(np.array(P))), 180)
    m = P[len(P) // 2]
    for s in (-.55, .55):
        q = np.array([[s * .079, y, np.interp(s, xs, [a[2] for a in P[i]]) + .0004] for i, y in enumerate(ys)])[2:-2]; sc.add('armrest', 'oat', stitches(q, (0, 0, 1)), 180)
    for s in (-1, 1): sc.add('armrest', 'brass', tube(np.array([(s * .0800, y, .4100) for y in np.linspace(-.650, -1.040, 12)]), .0012, 6), 180)
    # front face: headset jacks
    f = Frame.tilt((0, -.6305, .3560 + .0445), 40); f = Frame.tilt((0, -.6288, .3995), 40.0)
    f = Frame.tilt((0, -.6135, .3580), 0); sc.add('armrest', 'black', plate(rrect(.132, .040, .008), .0022, .0008).at(f), 40); f = f.sub(0, 0, .0022)
    for u, t in ((-.042, 'PILOT'), (0, 'PAX'), (.042, 'COPILOT')): cabin.port(sc, f.sub(u, .0045, 0), 'jack'); L.add(f, u, -.0120, t, .0020)
    # back face: rear ports, cup holders and air
    b = Frame((0, -1.0600, .2450), (1, 0, 0), (0, 0, 1)); sc.add('armrest', 'black', plate(rrect(.130, .195, .012), .0030, .0010).at(b), 40); b = b.sub(0, 0, .0030)
    for i in range(6): sc.add('armrest', 'black2', box(.104, .0030, .0060, .0010).rot('X', -28).move(0, .078 - i * .0095, .0012).at(b), 40)
    sc.add('armrest', 'brass', ring(rrect(.112, .062, .006), .0009, .0004).at(b, 0, .054, 0), 180)
    for s in (-1, 1): cabin.port(sc, b.sub(s * .034, -.0020, 0), 'usb'); cabin.port(sc, b.sub(s * .034, -.0240, 0), 'jack')
    L.add(b, 0, -.0020, 'USB-C', .0019, 'g'); L.icon(b, 0, -.0240, 'phones', .0075, 'g')
    for s in (-1, 1):
        c = Frame((s * .0335, -1.0980, .1680), (1, 0, 0), (0, 1, 0)); 
        sc.add('armrest', 'black', revolve([(.0345, -.030), (.0355, .0), (.0345, .0045), (.0318, .0045), (.0305, .001), (.0295, -.028), (.001, -.028)], 40, cap=False).at(c), 50); sc.add('armrest', 'brass', ring(circle(.0335, 48), .0009, .0050).at(c), 180)
    sc.add('armrest', 'black', box(.138, .050, .020, .006).move(0, -1.083, .1560), 40)
