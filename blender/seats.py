"""Seats: bolstered front pair with separate headrests, and the 60/40 rear bench. Each seat is leather round a quilted U-shaped
band round a perforated centre. Panels are height fields over their own outline, with stitched creases pressed in."""
import math
import numpy as np
from geo import *
import cabin
from cabin import ccw, orient_out, orient_to

FX = .2950                                                   # front seat centre, either side
HINGE_F = (-.9250, .4200, 11.5)                              # y, z, lean of the front backs
HINGE_R = (-1.7350, .3600, 14.8)
SPLIT = .1000                                                # rear bench splits here: 60 % on the aircraft's left


# ---------------------------------------------------------------- panels with pressed seams
def line_dist(P, line):
    a = np.asarray(line, float)[:-1]; d = np.asarray(line, float)[1:] - a; L = np.maximum((d ** 2).sum(1), 1e-18); out = np.full(len(P), 9e9)
    for i in range(0, len(P), 3000):
        q = P[i:i + 3000, None] - a[None]; t = np.clip((q * d[None]).sum(2) / L, 0, 1); out[i:i + 3000] = np.sqrt(((q - t[..., None] * d[None]) ** 2).sum(2)).min(1)
    return out


def press(P, seams):
    g = np.zeros(len(P))
    for ln, dep, w in seams: d = line_dist(P, ln) / w; g = np.maximum(g, dep * (.62 * np.exp(-d ** 2) + .38 * np.exp(-(d / 3.2) ** 2)))
    return g


def beside(line, k):
    """The same line moved sideways by k."""
    p = np.asarray(line, float); t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-12; return p + np.column_stack([-t[:, 1], t[:, 0]]) * k


class Pad:
    """One upholstered face. H(a, b) is the height of the foam over the frame."""

    def __init__(self, F, H, o=None, rho=None):
        """o is the silhouette the foam rolls over to, with radius rho (a number or a function of position)."""
        self.F, self.base, self.o = F, H, None if o is None else resample(ccw(o), .013); self.rho = rho if callable(rho) else (lambda a, b: np.full(np.shape(a), rho or 0.0))

    def H(self, a, b):
        a, b = np.asarray(a, float), np.asarray(b, float); h = self.base(a, b)
        if self.o is None: return h
        r = self.rho(a, b); d = np.minimum(edge_dist(np.column_stack([a, b]), [self.o]), r); return h - (r - np.sqrt(np.maximum(r * r - (r - d) ** 2, 0)))

    def rim(self, k=.30):
        """Where the flat panel hands over to the side wall."""
        return inset(self.o, k * self.rho(self.o[:, 0], self.o[:, 1]))

    def wall(self, seam, rows, look, dents=()):
        """Carries the roll on round the edge, down a stitched seam at depth seam, then through rows of (outward, depth)."""
        o = self.o; r = self.rho(o[:, 0], o[:, 1]); top = self.base(o[:, 0], o[:, 1]); P = []
        for k in (.30, .20, .11, .04, 0): q = inset(o, k * r); P.append(np.column_stack([q, self.H(q[:, 0], q[:, 1]) if k == .30 else self.base(q[:, 0], q[:, 1]) * (k > 0) + top * (k == 0) - r * (1 - np.sqrt(max(0, 1 - (1 - k) ** 2)))]))
        sm = seam if np.ndim(seam) else np.full(len(o), seam)
        for e, z in [(0, r + (sm - r) * .50), (.0004, sm - .0085), (.0017, sm - .0048), (.0008, sm - .0020), (-.0030, sm), (.0008, sm + .0020), (.0017, sm + .0048), (.0004, sm + .0085)] + [(e, z(sm) if callable(z) else z) for e, z in rows]:
            q = inset(o, -e)
            for b0 in dents: q = q + (inset(q, .0030) - q) * np.exp(-((o[:, 1] - b0) / .0040) ** 2)[:, None]
            P.append(np.column_stack([q, top - z]))
        self.seam = np.column_stack([o, top - sm]); return orient_out(grid(np.array([self.F.pts(p) for p in P]), cu=True), look)

    def pt(self, a, b, lift=0.0): return self.F.pts(np.column_stack([a, b, self.H(np.asarray(a, float), np.asarray(b, float)) + lift]))

    def panel(self, mat, o, holes=(), seams=(), r=.0040, step=.018, skirt=.0040, look=None, hr=None):
        o = ccw(o) if r == 0 else resample(ccw(o), min(step, .014)); holes = [resample(ccw(h), min(step, .014)) for h in holes]; ln = []
        for q, dep, w in seams:
            q = resample(q, min(step, .011), False); ln += clip(q, o, holes, .0040)
            for k in (-1.7 * w, 1.7 * w): ln += clip(beside(q, k), o, holes, .0040)
        rim = None if self.o is None or not len(seams) else self.rim(); fade = lambda P: 1 if rim is None else smoothstep(.0004, .0110, edge_dist(P, [rim]))          # seams die out where the side wall takes over, so the two always meet
        fn = lambda a, b, k: self.F.pts(np.column_stack([a, b, self.H(a, b) - k - press(P := np.column_stack([a, b]), seams) * fade(P)])); m = pillow(o, fn, r, step, holes, skirt, 2, hr=hr, lines=ln); return mat, orient_to(m, look if look is not None else self.F.pt(0, .2, 3))

    def thread(self, line, off=(-.0032, .0032), lift=.0006, L=.0036, gap=.0018, w=.0009):
        """Rows of single stitches either side of a seam, as flat quads."""
        V, F_, k = [], [], 0; p = resample(np.asarray(line, float), L + gap, False); t = np.diff(p, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); n = np.column_stack([-t[:, 1], t[:, 0]])
        for o in off:
            a = p[:-1] + n * o; b = a + t * L; q = np.concatenate([a - n * w / 2, b - n * w / 2, b + n * w / 2, a + n * w / 2]); P = self.pt(q[:, 0], q[:, 1], lift); m = len(a); V.append(P); F_ += [(k + i, k + m + i, k + 2 * m + i, k + 3 * m + i) for i in range(m)]; k += 4 * m
        m = Mesh(np.vstack(V), F_); return 'stitch', orient_to(m, self.F.pt(0, .2, 3))


def clip(line, o, holes, m):
    """Pieces of a polyline that stay inside the outline and clear of its edge."""
    P = np.asarray(line, float); ok = inside(P, o) & (edge_dist(P, [o]) > m)
    for h in holes: ok &= ~inside(P, h) & (edge_dist(P, [h]) > m)
    out, cur = [], []
    for p, k in zip(P, ok):
        if k: cur.append(p)
        else: out.append(cur) if len(cur) > 1 else None; cur = []
    if len(cur) > 1: out.append(cur)
    return [np.array(c) for c in out]


def diamonds(o, holes, c, du=.050, dv=.037, dep=.0040, w=.0024):
    """Two families of crossing stitch lines inside an outline."""
    o = np.asarray(o); lo, hi = o.min(0) - .05, o.max(0) + .05; out = []; th = math.atan2(dv, du); step = du * math.sin(th)
    for s in (1, -1):
        d = np.array([math.cos(th), s * math.sin(th)]); n = np.array([-d[1], d[0]])
        for k in range(-24, 25):
            q = np.array(c) + n * k * step; L = np.array([q - d * .5, q + d * .5]); q = resample(L, .006, False); q = q[(q > lo).all(1) & (q < hi).all(1)]
            if len(q) > 2: out += [(p, dep, w) for p in clip(q, o, holes, .003) if len(p) > 2]
    return out


def ushape(hw, top, r, bottom, open_down=True):
    """Arch outline: straight sides, rounded corners at the far end, square at the near end."""
    return round_poly([(-hw, bottom), (-hw, top), (hw, top), (hw, bottom)], [.001, r, r, .001], 9)


def quilt(pad, band, core, zone, c, leaves, pleats, extra=(), step=.0125):
    """The accent band with its diamonds and leaf seams, and the perforated centre with its pleats."""
    dz = lambda ln: [(p, d, w) for q, d, w in ln for p in split_zone(q, zone, d, w)]; dm = dz(diamonds(band, [core], c)); lv = [(resample(spline(np.array(l), 6), .010, False), .0036, .0026) for l in leaves]
    return [pad.panel('accent', band, [core], dm + lv + list(extra), .0035, step), pad.panel('perf', core, (), [(np.array(p), .0062, .0036) for p in pleats], .0045, .016)]


def split_zone(q, zone, d, w):
    P = np.asarray(q); ok = zone(P[:, 0], P[:, 1]); out, cur = [], []
    for p, k in zip(P, ok):
        if k: cur.append(p)
        else: out.append(cur) if len(cur) > 2 else None; cur = []
    if len(cur) > 2: out.append(cur)
    return [np.array(c) for c in out]


# ---------------------------------------------------------------- front seats
_zc = pchip([0, .08, .20, .275, .310, .355, .41, .470, .510], [.392, .392, .402, .413, .432, .4560, .4600, .4500, .4380]); _zb = pchip([0, .10, .22, .31, .355, .41, .470, .510], [.420, .430, .441, .449, .4530, .4560, .4470, .4360])


def cushion_h(a, b): k = smoothstep(.075, .150, np.abs(a)); return _zc(np.clip(b, 0, .51)) * (1 - k) + _zb(np.clip(b, 0, .51)) * k + .004 * smoothstep(.150, .200, np.abs(a))


def seam_rows(sc_out, F, line, c, lift, keep, gap=.0050):
    """Double row of stitches either side of a wall seam."""
    keep = np.asarray(keep, bool); k0 = int(np.argmin(keep)) if not keep.all() else 0; q, ok = np.roll(line, -k0, 0), np.roll(keep, -k0); runs, cur = [], []
    for p, g in zip(q, ok):
        if g: cur.append(p)
        else: runs.append(cur) if len(cur) > 3 else None; cur = []
    if len(cur) > 3: runs.append(cur)
    for q in runs:
        for d in (-gap, gap): sc_out.append(('stitch', wall_thread(F, resample(np.array(q) + [0, 0, d], .0054, False), c)))


def front_cushion(sc, X, s):
    F = Frame((X, -.930, 0), (1, 0, 0), (0, 1, 0)); o = resample(round_poly([(-.2080, .012), (-.2140, .20), (-.2100, .5020), (.2100, .5020), (.2140, .20), (.2080, .012)], [.03, .2, .078, .078, .2, .03], 10), .013); p = Pad(F, cushion_h, o, lambda a, b: .0300 + .010 * smoothstep(.38, .47, b)); c = F.pt(0, .25, .36)
    band = ushape(.1480, .3560, .046, .0140); core = ushape(.0860, .2780, .030, .0150); jn = [np.array([(sx * .1360, .3440), (sx * .1840, .3700), (sx * .2060, .3780)]) for sx in (-1, 1)]
    out = [p.panel('leather', p.rim(), [band], [(j, .0040, .0026) for j in jn], 0, .024, hr=.0045)]
    lv = [[(sx * .087, .235), (sx * .112, .222), (sx * .149, .165)] for sx in (-1, 1)] + [[(sx * .149, .250), (sx * .118, .180), (sx * .087, .150)] for sx in (-1, 1)] + [[(sx * .087, .110), (sx * .118, .085), (sx * .149, .030)] for sx in (-1, 1)]
    out += quilt(p, band, core, lambda a, b: b > .235, (0, .318), lv, [[(-.070, y), (.070, y)] for y in (.215, .140, .065)])
    out.append(('leather', p.wall(.0620, [(.0004, .078), (-.0002, .110), (-.0030, .142), (-.0110, .160), (-.0340, .165)], c))); seam_rows(out, F, p.seam, c, 0, p.seam[:, 1] > .03)
    for m, g in out: sc.add('seats', m, g, 60)
    base(sc, X, s)


def wall_thread(F, q, c, L=.0036, w=.0009):
    """Stitches on a side wall: q is (a, b, height) along the seam."""
    P = F.pts(q); t = np.diff(P, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); up = F.n; out = P[:-1] - c; out -= up * (out @ up)[:, None]; out /= np.linalg.norm(out, axis=1, keepdims=True); a = P[:-1] + out * .0021; b = a + t * L; m = len(a)
    V = np.concatenate([a - up * w / 2, b - up * w / 2, b + up * w / 2, a + up * w / 2]); return orient_out(Mesh(V, [(i, m + i, 2 * m + i, 3 * m + i) for i in range(m)]), c)


def base(sc, X, s):
    """Black drilled side plates on gold rails."""
    for d in (-1, 1):
        x = X + d * .1560; o = round_poly([(-.985, .075), (-.470, .075), (-.480, .205), (-.560, .275), (-.900, .270), (-.965, .330), (-1.010, .325), (-1.010, .150)], [.01, .02, .03, .04, .03, .02, .02, .02], 4); h = [circle(.020, 18) + [y, .150] for y in (-.86, -.77, -.68, -.59, -.53)] + [circle(.024, 18, .017) + [-.960, .235]]
        for w, n in ((.0025, 1), (-.0025, -1)): V, T = cdt(resample(ccw(o), .02), [ccw(q) for q in h], .04); P = np.column_stack([np.full(len(V), x + w), V]); m = Mesh(P, T, V[T].reshape(-1, 2)); sc.add('seats', 'black2', orient_to(m, (x + n, -.7, .2)), 40)
        sc.add('seats', 'gold', refine(box(.018, .480, .020, .003), .05).move(x, -.735, .035), 40); sc.add('seats', 'gold', join([box(.030, .060, .030, .004).move(x, y, .058) for y in (-.95, -.53)]), 40)
    sc.add('seats', 'black2', refine(box(.300, .440, .020, .004), .06).move(X, -.720, .268), 40); sc.add('seats', 'steel', tube(np.array([(X - .10, -.500, .120), (X - .10, -.455, .108), (X + .10, -.455, .108), (X + .10, -.500, .120)]), .0055, 10), 60)
    sc.add('seats', 'black', join([box(.012, .018, .078, .005, 3).rot('X', -24), tube(np.array([(-.010, 0, .032), (.010, 0, .032)]), .0095, 14)]).move(X + s * .2230, -1.010, .4900), 40)                    # recline lever


_dc = pchip([0, .05, .15, .27, .36, .42, .47, .52, .575], [.012, .020, .026, .010, -.004, .000, .010, .014, .012]); _db = pchip([0, .035, .11, .19, .275, .345, .41, .465, .52, .575], [.046, .060, .070, .061, .034, .016, .020, .032, .034, .032])
_hw = pchip([0, .06, .16, .28, .36, .44, .50, .575], [.2000, .2060, .2110, .2060, .2030, .2050, .2030, .1980]); _dr = pchip([-.02, .15, .30, .40, .50, .575], [-.0760, -.0740, -.0690, -.0680, -.0780, -.0780])


def back_h(a, b): b = np.clip(b, 0, .575); k = smoothstep(.070, .140, np.abs(a)); return _dc(b) * (1 - k) + _db(b) * k


def hinge(X, h): y, z, d = h; a = math.radians(d); return Frame((X, y, z), (-1, 0, 0), (0, -math.sin(a), math.cos(a)))


def front_back(sc, X, s):
    F = hinge(X, HINGE_F); rc = .036; b = np.linspace(.004, .572 - rc, 34); w = float(_hw(.55)); t = np.linspace(0, PI / 2, 9)[1:]
    R = np.vstack([np.column_stack([_hw(b), b]), np.column_stack([w - rc + rc * np.cos(t), .572 - rc + rc * np.sin(t)])]); o = np.vstack([R, (R * [-1, 1])[::-1]])
    p = Pad(F, back_h, None, lambda a, b_: np.full(np.shape(a), .0260)); p.o = ccw(dense_near(o, .013, .392)); c = F.pt(0, .28, -.02)
    band = ushape(.1420, .3960, .048, .0060); band[:, 0] *= 1 - .07 * smoothstep(.0, .40, band[:, 1]); core = ushape(.0820, .3150, .030, .0070); core[:, 0] *= 1 - .06 * smoothstep(0, .31, core[:, 1])
    side = [np.array([(sx * .124, .3800), (sx * .160, .3960), (sx * .205, .3920)]) for sx in (-1, 1)]; out = [p.panel('leather', p.rim(), [band], [(j, .0046, .0028) for j in side], 0, .022, hr=.0050)]
    lv = [[(sx * .083, .270), (sx * .105, .255), (sx * .140, .200)] for sx in (-1, 1)] + [[(sx * .139, .285), (sx * .112, .215), (sx * .083, .185)] for sx in (-1, 1)] + [[(sx * .083, .130), (sx * .112, .105), (sx * .142, .045)] for sx in (-1, 1)]
    out += quilt(p, band, core, lambda a, b_: b_ > .265, (0, .355), lv, [[(-.066, y), (.066, y)] for y in (.255, .190, .125, .060)])
    T = back_h(p.o[:, 0], p.o[:, 1]) - _dr(p.o[:, 1]); out.append(('leather', p.wall(.0460, [(.0006, lambda q: q + (T - q) * .35), (.0004, lambda q: q + (T - q) * .72), (-.0020, T - .0100), (-.0060, T - .0030), (-.0120, T)], c, (.392,)))); seam_rows(out, F, p.seam, c, 0, p.seam[:, 1] > .03, .0055)
    # back shell with two slanted pockets
    P2 = Pad(F, lambda a, b_: -_dr(np.clip(b_, 0, .575)) + .004 * np.cos(np.clip(a / .19, -1, 1) * PI / 2)); Fr = Frame(F.o, -F.r, F.u); pb = Pad(Fr, P2.H); oi = inset(p.o, .0090) * [-1, 1]; pk = [np.array([(-.170, .355), (.010, .205), (.045, .120)]), np.array([(.170, .355), (.030, .238)]), np.array([(-.160, .200), (.0, .085), (.120, .050)])]
    out.append(pb.panel('leather', oi, [], [(q_, .0075, .0038) for q_ in pk] + [(np.array([(-.19, .425), (.19, .425)]), .0045, .0028)], .0040, .026, .0130, look=F.pt(0, .2, -3)))
    for m, g in out: sc.add('seats', m, g, 50)
    # tag loop and hanger strap at the outboard shoulder
    k = -s; g = F.sub(k * .2072, .4650, -.0130); T = Frame(g.o, -F.n * k * -1, F.u); sc.add('seats', 'black', box(.0100, .0340, .0022, .0006, 1).at(T, 0, 0, .0004), 40); sc.add('seats', 'blue', box(.0100, .0050, .0026, .0006, 1).at(T, 0, .0190, .0004), 40)
    h = [F.pt(-k * u, v, w) for u, v, w in ((.150, .5450, -.0500), (.176, .5400, -.0700), (.192, .5000, -.0880), (.196, .4500, -.0900), (.188, .4080, -.0800), (.182, .3950, -.0660))]; sc.add('seats', 'leather', ribbon(resample(spline(np.array(h), 7), .012, False), F.n * .8 + F.r * .3, .0300, .0040), 60)
    return F, p


def dense_near(o, step, b0):
    """Even sampling that also puts three points across the shoulder seam."""
    o = resample(ccw(o), step); out = []
    for i in range(len(o)):
        a, b = o[i - 1], o[i]
        for v in sorted((b0 - .0040, b0, b0 + .0040), reverse=b[1] < a[1]):
            if (a[1] - v) * (b[1] - v) < 0: out.append(a + (b - a) * (v - a[1]) / (b[1] - a[1]))
        out.append(b)
    return np.array(out)


def back_thread(F, q, c, L=.0046, w=.0011):
    P = F.pts(q); t = np.diff(P, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); up = F.n; out = P[:-1] - c; out -= up * (out @ up)[:, None]; out -= t * np.einsum('ij,ij->i', out, t)[:, None]; out /= np.linalg.norm(out, axis=1, keepdims=True); a = P[:-1] + out * .0008; b = a + t * L; m = len(a)
    return orient_out(Mesh(np.concatenate([a - up * w / 2, b - up * w / 2, b + up * w / 2, a + up * w / 2]), [(i, m + i, 2 * m + i, 3 * m + i) for i in range(m)]), c)


def headrest(sc, F):
    """Separate block: rounded front, double seam round each side panel."""
    n = 72; ang = np.linspace(0, 2 * PI, n, endpoint=False); ca = np.sign(np.cos(ang)) * np.abs(np.cos(ang)) ** .42; sa = np.sign(np.sin(ang)) * np.abs(np.sin(ang)) ** .58; rows = []; S = np.concatenate([[.5660, .5668, .5690, .5740, .5820], np.linspace(.592, .680, 8), [.693, .7035, .7108, .7152, .7166]])
    KS = [.566, .5672, .571, .578, .594, .64, .680, .700, .7105, .7155, .7166]; hw = pchip(KS, [.090, .112, .1240, .1300, .1335, .1330, .1270, .1180, .1040, .0800, .0400]); dp = pchip(KS, [.036, .049, .0560, .0610, .0640, .0645, .0600, .0520, .0410, .0270, .0120]); cy = pchip([.566, .60, .65, .69, .7166], [-.0280, -.0270, -.0280, -.0330, -.0380])
    for v in S: x = hw(v) * ca; y = dp(v) * sa; y = y + (sa > 0) * .010 * (1 - (x / hw(v)) ** 2); rows.append(np.column_stack([x, np.full(n, v), y + cy(v)]))
    P = np.array(rows); W = np.array([F.pts(r) for r in P]); c = F.pt(0, .62, -.03); side = np.abs(ca) > .905; sc.add('seats', 'leather', orient_out(closed_ends(W), c), 60)
    for sx in (-1, 1):
        for dx in (.1070, .1130):
            up = [i for i in range(3, len(S) - 3)]; a0 = math.acos(min(1, (dx / .1305)) ** (1 / .42)); q = []
            for sg in (1, -1):
                col = [F.pts(np.array([[sx * dx * hw(v) / .1305, v, sg * dp(v) * abs(math.sin(a0)) ** .58 + (sg > 0) * .010 * (1 - (dx / .1305) ** 2) + cy(v)]]))[0] for v in np.linspace(.584, .690, 14)]; q += col if sg > 0 else col[::-1]
            q = np.array(q); mid = F.pt(sx * dx * .985, .7085, float(cy(.7085))); q = spline(np.vstack([q[:14], [mid], q[14:]]), 5); d = q - c; d /= np.linalg.norm(d, axis=1, keepdims=True); q = resample(q + d * .0004, .0074, False); t = np.diff(q, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); a = q[:-1]; b = a + t * .0046; w = np.cross(t, d[0]); w = F.r * .00055; m = len(a)
            sc.add('seats', 'stitch', orient_out(Mesh(np.concatenate([a - w, b - w, b + w, a + w]), [(i, m + i, 2 * m + i, 3 * m + i) for i in range(m)]), c), 50)
    for u in (-.045, .045): sc.add('seats', 'steel', tube(np.array([F.pt(u, .540, -.030), F.pt(u, .575, -.030)]), .0055, 12), 60)


def harness(sc, F, p, X):
    """Four-point belts: sleeved shoulder straps out from under the headrest, a silver lift-lever buckle at the lap."""
    bk = np.array([X, -.8620, .4700])
    for s in (-1, 1):
        b = np.linspace(.545, .085, 24); a = np.interp(b, [.085, .30, .545], [.030, .054, .070]) * s; up = p.pt(a, b, .0060); start = np.array([F.pt(s * .070, .5730, -.0200), F.pt(s * .070, .5670, .0040)]); end = spline(np.vstack([up[-1], bk + [-s * .020, -.030, .036], bk + [-s * .012, -.004, .014]]), 8)[1:]
        path = resample(np.vstack([start, up, end]), .013, False); path[1:-1] = (path[:-2] + 2 * path[1:-1] + path[2:]) / 4; sc.add('belts', 'web', ribbon(path, (1, 0, 0), .0460, .0022), 60); k = [i for i in range(len(path)) if .130 < (path[i] - F.o) @ F.u < .455]; q = path[k[0]:k[-1] + 1] + F.n * .0016
        T = np.gradient(q, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); S = np.cross(T, F.n); S /= np.linalg.norm(S, axis=1, keepdims=True); N = np.cross(S, T); an = np.linspace(0, 2 * PI, 18, endpoint=False); e = np.sin(np.linspace(0, PI, len(q))) ** .12
        R = np.array([q[i] + S[i] * (.0310 * e[i] * np.sign(np.cos(an)) * np.abs(np.cos(an)) ** .45)[:, None] + N[i] * (.0056 * e[i] * np.sign(np.sin(an)) * np.abs(np.sin(an)) ** .6)[:, None] for i in range(len(q))]); sc.add('belts', 'grip', orient_out(closed_ends(R), tuple(q.mean(0))), 60)
        lp = spline(np.array([(X + s * .2080, -.9150, .3450), (X + s * .1960, -.9050, .4350), (X + s * .1480, -.8850, .4700), (X + s * .0700, -.8640, .4640), bk + [s * .0250, 0, .0020]]), 8); sc.add('belts', 'web', ribbon(resample(lp, .012, False), (0, .85, -.45), .0460, .0022), 60)
    f = Frame(bk, (1, 0, 0), (0, .88, .48)); sc.add('belts', 'steel', plate(rrect(.0560, .0580, .0070, 4), .0090, .0026, 3).at(f), 40); lid = prism([(-.0270, .0), (.0300, .0), (.0320, .0050), (.0160, .0110), (-.0240, .0090)], .0480, .0022, 3); sc.add('belts', 'steel', lid.at(f, 0, .0020, .0090), 40)
    sc.add('belts', 'black', box(.0220, .0640, .0140, .0040, 3).at(f, 0, -.0560, .0040), 40); sc.add('belts', 'steel', box(.0300, .0100, .0060, .0020, 2).at(f, 0, .0330, .0100), 40)


# ---------------------------------------------------------------- rear bench
# Heights over the hinge plane, measured in the cutaway view and two photographs of real airplanes: a full lumbar roll, a crease, and a headrest that leans forward over it.
_B = [-.03, .06, .12, .19, .26, .32, .40, .470, .505, .517, .522, .531, .546, .568, .62, .66, .70, .735, .778]
_rc = pchip(_B, [.046, .054, .056, .052, .042, .032, .026, .018, .011, .006, .020, .038, .053, .063, .070, .067, .058, .043, .024]); _rb = pchip(_B, [.052, .066, .068, .063, .055, .046, .036, .022, .012, .006, .021, .040, .056, .067, .075, .072, .063, .048, .029])
_rr = pchip([-.03, .20, .35, .43, .48, .52, .56, .62, .70, .780], [-.030, -.032, -.036, -.054, -.066, -.062, -.034, -.012, -.022, -.040])
_qz = pchip([0, .12, .24, .29, .335, .40, .445], [.342, .356, .376, .392, .4080, .4040, .3880]); _qb = pchip([0, .12, .24, .335, .40, .445], [.350, .372, .394, .4070, .4030, .3880])
CL, CR = -.2980, .2740                                       # middles of the two outer seats: not quite symmetrical, the left part is the wide one


def pair_k(a): a = np.asarray(a, float); return smoothstep(.075, .150, np.minimum(np.abs(a - CL), np.abs(a - CR)))
def back_n(x, b):
    """Height of the backrests: x across the cabin, b up the back. The wide headrest sits further back towards its shelf."""
    b = np.clip(b, -.03, .778); k = pair_k(x); return _rc(b) * (1 - k) + _rb(b) * k - .020 * smoothstep(.530, .570, b) * smoothstep(-.300, -.120, x) * (np.asarray(x) < .095)
def rear_face(x, b): return float(back_n(np.float64(x), b))
def leaf(cx, q): return [[(cx + sx * a, b) for a, b in l] for sx in (-1, 1) for l in q]


def rear(sc):
    """One bench cushion under a backrest that is split 60/40. Headrests are part of the backs and draw in towards the top; the wide one steps down to a shelf by the split."""
    y0 = -1.7350; ys = .3350
    # cushion: a single piece with a quilted arch for each outer seat
    F = Frame((0, y0, 0), (1, 0, 0), (0, 1, 0)); H = lambda a, b: (lambda k: _qz(np.clip(b, 0, .445)) * (1 - k) + _qb(np.clip(b, 0, .445)) * k)(pair_k(a)); o = resample(ccw(round_poly([(.4980, .004), (.4980, .4400), (-.4980, .4400), (-.4980, .004)], [.02, .044, .044, .02], 9)), .013); p = Pad(F, H, o, .0170); c = F.pt(0, .2, .30)
    bands = [ushape(.1600, .3480, .046, .0060) + [cx, 0] for cx in (CL, CR)]; cores = [ushape(.0960, .2830, .032, .0070) + [cx, 0] for cx in (CL, CR)]
    jn = [np.array([(CL + .1560, ys), (CR - .1560, ys)])] + [np.array([(cx + s * .1500, .3330), (cx + s * .1760, .3560), (s * .4860, .3780)]) for cx, s in ((CL, -1), (CR, 1))]
    out = [p.panel('leather', p.rim(), bands, [(j, .0042, .0027) for j in jn], 0, .026, hr=.0045)]
    for cx, bn, co in zip((CL, CR), bands, cores): out += quilt(p, bn, co, lambda a, b: b > .230, (cx, .314), leaf(cx, ([(.097, .235), (.124, .220), (.161, .165)], [(.161, .250), (.130, .180), (.097, .150)], [(.097, .110), (.130, .085), (.161, .028)])), [[(cx - .074, y), (cx + .074, y)] for y in (.199, .110, .030)])
    out.append(('leather', p.wall(.0270, [(.0002, .070), (-.0004, .115), (-.0050, .150), (-.0200, .168)], c))); seam_rows(out, F, p.seam, c, 0, p.seam[:, 1] > .03)
    for m, g in out: sc.add('seats', m, g, 60)
    # backs, folding forward about their hinge
    B = hinge(0, HINGE_R)
    for nm, (cx, e0, e1) in {'l': (CL, SPLIT - .002, -.5040), 'r': (CR, SPLIT + .002, .4900)}.items():
        BH = lambda a, b: back_n(-np.asarray(a, float), b); s = np.sign(cx); w = abs(e1)
        top = [(.0880, .7460), (.1650, .7640), (.2400, .7660), (.3140, .7590), (.3800, .7420), (.4030, .640), (.4300, .570), (.4380, .528)] if nm == 'l' else [(.1140, .7320), (.1450, .7460), (.2080, .7510), (.3200, .7440), (.3920, .7210), (.4180, .640), (.4400, .560), (.4420, .528)]
        low = [(.4860, .5160), (.5000, .486), (.5000, .400), (.5040, .270), (.5020, .140), (.4950, -.018)]; tr = [.030, .10, .10, .10, .040, .10, .03, .006]; lr = [.016, .05, .10, .15, .15, .02]
        inn = ([(-e0, -.018), (-e0, .6280), (.0650, .6350)], [.012, .040, .028]) if nm == 'l' else ([(e0, -.018), (e0, .5900)], [.012, .06])
        pts = inn[0] + top + [(q - (0 if nm == 'l' else .014), v) for q, v in low]; er = inn[1] + tr + lr; sg = 1 if nm == 'l' else -1; o = resample(ccw(round_poly([(sg * q, v) for q, v in pts], er, 7)), .012)
        def zone(a, b):                                       # which part of the rim a point is on: 1 over the top of the headrest, 1 down the outboard side of the back
            u = np.asarray(a, float) * sg; b = np.asarray(b, float); low = (u < .080) if nm == 'l' else np.zeros(np.shape(u), bool); return np.where(low, 0, smoothstep(.708, .736, b)), smoothstep(.38, .46, u) * smoothstep(.520, .470, b)
        def rho(a, b): t, r = zone(a, b); return .0130 + .0250 * t + .0170 * r - .0030 * smoothstep(.030, .010, np.abs(np.asarray(a) + SPLIT))
        p = Pad(B, BH, o, rho); band = ushape(.1600, .4150, .050, -.0160) + [-cx, 0]; core = ushape(.0960, .3200, .032, -.0150) + [-cx, 0]; full = np.array([(-.115 if nm == 'l' else -.090, .517), (sg * .60, .517)])
        sm = [(full, .0090, .0050)] + [(np.array([(-cx + q * .1480, .3980), (-cx + q * .1760, .4260), (-cx + q * .2150, .4440)]), .0044, .0028) for q in ((1, -1) if nm == 'r' else (1,))]
        if nm == 'l': sm.append((spline(np.array([(-.0960, .4410), (-.030, .4410), (.0500, .4390), (.1050, .4220), (.1420, .3850)]), 6), .0046, .0028))
        out = [p.panel('leather', p.rim(), [band], sm, 0, .024, hr=.0050)]; out += quilt(p, band, core, lambda a, b: b > .285, (-cx, .368), leaf(-cx, ([(.097, .290), (.120, .270), (.161, .212)], [(.161, .305), (.127, .232), (.097, .200)], [(.097, .142), (.127, .114), (.161, .045)])), [[(-cx - .081, y), (-cx + .081, y)] for y in (.260, .187, .075)])
        ce = B.pt(-(e0 + e1) / 2, .36, -.02); T = BH(p.o[:, 0], p.o[:, 1]) - _rr(p.o[:, 1]); t_, r_ = zone(p.o[:, 0], p.o[:, 1]); q = p.o[:, 1]
        out.append(('leather', p.wall(np.minimum(.0240 + (T - .0400) * t_ + .0100 * r_, T * .80), [(.0003, lambda q: q + (T - q) * .35), (.0002, lambda q: q + (T - q) * .72), (-.0030, T - .0060), (-.0070, T - .0020), (-.0120, T)], ce))); q = p.seam; seam_rows(out, B, q, ce, 0, (q[:, 1] > .01) & (t_ < .5) & ~((np.abs(q[:, 0] + SPLIT) < .02) & (q[:, 1] < .56)), .0050); o = p.o
        Bi = Frame(B.o, -B.r, B.u); pb = Pad(Bi, lambda a, b: -_rr(np.clip(b, -.03, .778))); out.append(('lining', pb.panel('leather', inset(o, .0090) * [-1, 1], [], [], .0040, .045, look=B.pt(0, .2, -3))[1]))
        hf = Frame((cx, y0, .3600), (1, 0, 0), (0, 0, 1)); conv = lambda m: Mesh(np.column_stack([m.v[:, 0] - hf.o[0], m.v[:, 2] - hf.o[2], -(m.v[:, 1] - hf.o[1])]), m.f, m.uv, m.mi); parts = [(m, conv(g)) for m, g in out]
        if nm == 'l':
            sl = (rear_face(-SLOT_[0], SLOT_[1] + .014) - rear_face(-SLOT_[0], SLOT_[1] - .014)) / .028; tv = B.u + B.n * sl; tv /= np.linalg.norm(tv); e = Frame(B.pt(SLOT_[0], SLOT_[1], rear_face(-SLOT_[0], SLOT_[1]) + .0016), B.r * math.cos(.42) - tv * math.sin(.42), tv * math.cos(.42) + B.r * math.sin(.42)); ov = lambda k, z: np.column_stack([circle(.0430 - k, 40, .0175 - k), np.full(40, z)]); parts.append(('gloss', conv(orient_to(grid(np.array([ov(k, z) for k, z in ((0, -.006), (0, .0012), (.0016, .0034), (.0044, .0030), (.0066, .0004), (.0074, -.012))]), cu=True).at(e), e.pt(0, 0, 1))))); parts.append(('rubber', conv(plate(circle(.0372, 40, .0116), .0004, 0).at(e, 0, 0, .0012))))
        sc.move('bk_rear_' + nm, hf, parts, sharp=50, kind='fold')
    sc.add('seats', 'lining', refine(box(.970, .360, .200, .012, 2), .06).move(0, y0 + .200, .115), 40); rear_belts(sc)


SLOT_ = (.1780, .5900)                                        # where the middle belt leaves the wide backrest


def rear_belts(sc):
    """Three-point belts with red-button buckles. The outer ones come over the shoulders through black guides, the middle one out of the oval in the wide backrest."""
    B = hinge(0, HINGE_R); P = lambda u, b, d: B.pt(u, b, d); on = lambda u, b, lift=.008: P(u, b, rear_face(-u, b) + lift)
    def buckle(at, up):
        up = np.array(up, float) / np.linalg.norm(up); n = np.array([0, .86, .50]); n = n - up * (n @ up); n /= np.linalg.norm(n); f = Frame(at, np.cross(up, n), up); sc.add('belts', 'black', plate(rrect(.0360, .0600, .0070), .0150, .0040, 3).at(f), 40); sc.add('belts', 'red', plate(rrect(.0300, .0120, .0030), .0030, .0010).at(f, 0, .0220, .0142), 40)
        sc.add('belts', 'black2', plate(rrect(.0440, .0290, .0050), .0120, .0030, 3).at(f, 0, .0480, .0016), 40); sc.add('belts', 'web', ribbon(np.array([f.pt(0, -.026, .005), f.pt(0, -.055, .002), f.pt(0, -.085, -.010)]), f.r, .0240, .0030), 60); return f
    def taut(a, b, n=26):
        """Straight strap from a to b, resting on the backrest where that stands in the way."""
        q = a + (b - a) * np.linspace(0, 1, n)[:, None]; u, v, w = ((q - B.o) @ B.r, (q - B.o) @ B.u, (q - B.o) @ B.n); f = np.array([rear_face(-i, j) + .009 for i, j in zip(u, v)]); f = np.where(v < -.005, -1, f)
        w = np.maximum(w, f); [w.__setitem__(slice(1, -1), np.maximum((w[:-2] + 2 * w[1:-1] + w[2:]) / 4, f[1:-1])) for _ in range(12)]; return B.o + B.r * u[:, None] + B.u * v[:, None] + B.n * w[:, None]
    for s, u0, hx, bx in ((1, .4560, -.2100, -.1400), (-1, .4600, .2700, .2050)):
        hip = np.array([hx, -1.6500, .4020]); f = buckle(hip, (hx - bx, .010, .032)); top = f.pt(0, .0580, .0080)
        path = np.vstack([spline(np.array([P(s * (u0 + .012), .6320, -.050), P(s * (u0 + .008), .6150, .000), P(s * (u0 - .004), .5800, .062), P(s * (u0 - .026), .5250, .076)]), 7), taut(P(s * (u0 - .026), .5250, .076), top)[1:]]); sc.add('belts', 'web', ribbon(resample(path, .013, False), (1, 0, .10 * s), .0460, .0022), 60)
        lap = spline(np.array([top, on(s * (abs(hx) + .110) * 1.0, .0250, .030), on(s * (abs(hx) + .190), .0120, .022), (-s * .4980, -1.7000, .3560)]), 9); sc.add('belts', 'web', ribbon(resample(lap, .013, False), (0, -.60, .80), .0460, .0022), 60)
        g = Frame(P(s * (u0 + .010), .6260, -.036), (1, 0, 0), B.u); sc.add('belts', 'black', bezel(rrect(.066, .024, .008), rrect(.050, .010, .004), .0080, .0018, -.006).at(g, 0, 0, .002), 40)
        a = np.array([-s * .400, -2.560, .900]); sc.add('belts', 'web', ribbon(resample(np.array([P(s * (u0 + .012), .6320, -.050), P(s * u0, .6500, -.110), a]), .03, False), (.2, 0, 1), .0460, .0022), 60); sc.add('belts', 'black', box(.050, .020, .070, .006).move(*a), 40)
    hip = np.array([-.0220, -1.6480, .4000]); f = buckle(hip, (-.045, .000, .075)); top = f.pt(0, .0580, .0080); u, v = SLOT_
    path = np.vstack([spline(np.array([on(u, v, -.016), on(u - .001, v - .010, .0060), on(u - .006, v - .040, .016), on(.1600, .5000, .040)]), 7), taut(on(.1600, .5000, .040), top)[1:]]); sc.add('belts', 'web', ribbon(resample(path, .013, False), (-1, 0, .20), .0460, .0022), 60)
    lap = spline(np.array([top, f.pt(-.030, .040, .004), (-.0700, -1.6720, .3900), (-.1050, -1.6950, .3620)]), 8); sc.add('belts', 'web', ribbon(resample(lap, .012, False), (0, -.60, .80), .0460, .0022), 60)


def build(sc):
    for s in (-1, 1): X = s * FX; front_cushion(sc, X, s); F, p = front_back(sc, X, s); headrest(sc, F); harness(sc, F, p, X)
    rear(sc)
