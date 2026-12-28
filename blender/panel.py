"""Hood, black panel face, the two 14-inch displays, wrap-round dash, touch controllers, autopilot panel, side yokes,
and what sits under the dash. Positions were measured from the maker's interior views (docs/flight-deck-facts.md)."""
import math
import numpy as np
from geo import *
import cabin

MX = np.array([-1, 1, 1])
UNIT = Frame.tilt((0, 0, .7700), 10)                         # both displays and the strip between them share this plane; u is the airplane's x
PFD = Frame.tilt((-.2590, 0, .7700), 10)
_c = math.radians(2.0); _r2 = UNIT.r * math.cos(_c) + UNIT.n * math.sin(_c); MFD = Frame(UNIT.pt(-.0593) + _r2 * .1805, _r2, UNIT.u)          # the second display is turned two degrees towards the pilot
STRIP = Frame.tilt((-.0711, 0, .7700), 10)
SCREEN = (.2928, .1830)                                      # lit area; the glass round it is 4 mm larger each side
TOUCH = Frame.tilt((0, -.1515, .6540), 32.3)
GTC_X = (-.0928, .0928); GTC_SCREEN = (.1240, .0735); GTC_AT = (-.0077, .0016)
AFCS = Frame.tilt((0, -.1980, .5705), 31)
SWITCH = Frame.tilt((-.3286, -.0890, .6732), 87)
YOKE = {-1: (-.4765, -.2300, .6145), 1: (.4765, -.2300, .6145)}

# where the hood line meets the sky, left windshield corner to right
RIDGE = np.array([(-.560, -.2235, .7640), (-.5655, -.205, .7535), (-.5670, -.180, .7460), (-.5640, -.155, .7435), (-.557, -.137, .7470), (-.545, -.117, .755), (-.535, -.099, .763), (-.525, -.081, .772), (-.514, -.063, .781), (-.503, -.048, .792), (-.488, -.037, .804), (-.474, -.028, .817),
                  (-.462, -.022, .833), (-.454, -.020, .854), (-.450, -.022, .877), (-.4425, -.0245, .8905), (-.4285, -.030, .8990), (-.405, -.034, .9060), (-.314, -.035, .9090), (-.190, -.035, .9115), (-.07, -.035, .9138), (.06, -.035, .9143), (.196, -.035, .9118), (.258, -.035, .9092),
                  (.287, -.032, .9035), (.300, -.026, .8925), (.305, -.024, .878), (.311, -.019, .857), (.326, -.018, .838), (.348, -.019, .8230), (.382, -.020, .8120), (.430, -.026, .7985), (.476, -.040, .7825), (.503, -.056, .7710), (.524, -.080, .763), (.543, -.112, .753), (.557, -.137, .7460), (.5640, -.155, .7435),
                  (.5670, -.180, .7460), (.5655, -.205, .7535), (.560, -.2235, .7640)])
# top edge of the satin band, centre to right door post (x, y)
CREST = np.array([(0, -.1300), (.20, -.1300), (.25, -.1322), (.30, -.1352), (.36, -.1380), (.39, -.1396), (.417, -.1417), (.444, -.1459), (.471, -.1533), (.496, -.1646), (.5187, -.1806), (.5344, -.2019), (.5438, -.2272), (.5491, -.2544), (.5526, -.2823), (.5550, -.3180)])
# height of that edge, then the groove under the band and the crest of the padded roll below it (outward from the edge, height), all against distance from the door post
_e = lambda *v: pchip([0, .06, .10, .14, .16, .18, .20, .22, .25, .28, .32, .36, .44, .75], v)
TOP_Z = _e(.6688, .6686, .6703, .6720, .6718, .6712, .6709, .6709, .6710, .6705, .6694, .6690, .6685, .6685)
GROOVE = _e(.0090, .0090, .0090, .0096, .0117, .0142, .0164, .0174, .0171, .0165, .0178, .0190, .0205, .0205), _e(.6425, .6412, .6392, .6395, .6398, .6401, .6404, .6402, .6376, .6348, .6337, .6334, .6311, .6308)
ROLL_TOP = _e(.0272, .0274, .0284, .0322, .0345, .0364, .0374, .0372, .0353, .0334, .0327, .0330, .0365, .0368), _e(.6352, .6318, .6305, .6350, .6374, .6392, .6397, .6386, .6343, .6300, .6276, .6268, .6259, .6259)
ROOT = np.array([(.560, -.2235, .7640), (.5505, -.2270, .7575), (.5513, -.2285, .7470), (.5510, -.2311, .7365), (.5490, -.2380, .7300), (.5468, -.2485, .7237), (.5457, -.2580, .7175), (.5458, -.2676, .7118), (.5467, -.2774, .7075), (.5480, -.2900, .7033), (.5498, -.3010, .7012), (.5542, -.3077, .6995), (.5585, -.3165, .6975), (.5660, -.3260, .6940)])          # where the suede post meets the dash
# the black panel: a flat middle for the displays and an angled lobe either side. (x, z) of the lobes, and of the leather edge that laps over them
SIDE = (-.4345, .2972); SLOPE = (.65, .179); STEP = (-.0030, -.0153)
LOBE = {-1: np.array([(-.4345, .8800), (-.4400, .8660), (-.4470, .8500), (-.4570, .8310), (-.4700, .8145), (-.4850, .8010), (-.5000, .7890), (-.5120, .7785), (-.5230, .7690), (-.5295, .7580), (-.5295, .7471), (-.5270, .7295), (-.5262, .7079), (-.5205, .6890), (-.5100, .6745), (-.4960, .6640), (-.4787, .6585), (-.4564, .6540), (-.4345, .6490)]),
        1: np.array([(.2970, .6400), (.3448, .6440), (.3838, .6476), (.4425, .6531), (.4670, .6570), (.4880, .6605), (.5090, .6685), (.5235, .6790), (.5330, .6945), (.5375, .7134), (.5380, .7290), (.5385, .7440), (.5300, .7570), (.5010, .7680), (.4740, .7785), (.4280, .7945), (.3800, .8080), (.3440, .8190), (.3220, .8310), (.3080, .8470), (.2970, .8660)])}
LAP = np.array([(.5345, .7480), (.5337, .7290), (.5333, .7134), (.5291, .6958), (.5196, .6822), (.5065, .6725), (.4867, .6658), (.4670, .6621), (.4425, .6583), (.4131, .6556), (.3838, .6528), (.3448, .6492), (.3136, .6465), (.2700, .6450), (0, .6450), (-.4000, .6480),
                (-.4349, .6552), (-.4564, .6595), (-.4787, .6642), (-.4940, .6687), (-.5069, .6780), (-.5165, .6911), (-.5221, .7079), (-.5235, .7295), (-.5263, .7471)])
T10 = math.tan(math.radians(10))
def face_y(x, z):
    x, z = np.asarray(x, float), np.asarray(z, float)
    return np.where(x < SIDE[0], STEP[0] + SLOPE[0] * (x - SIDE[0]), np.where(x > SIDE[1], STEP[1] - SLOPE[1] * (x - SIDE[1]), -.0010 - .0350 * np.maximum(x + .0593, 0))) + (z - .770) * T10


def lap(step=None):
    """Leather edge over the panel, right to left, 3 mm proud of it."""
    p = spline(LAP, 5); p = resample(p, step, False) if step else p; return face_pt(p[:, 0], p[:, 1], .0032)


def shelf(d, D, zb):
    """Height of the soft skin between the satin band and the panel: a padded edge, then down to the panel's foot. d and D run forward from the band."""
    near = _near(d); t = np.clip((d - .0440) / np.maximum(D - .0440, .004), 0, 1); return np.where(d < .0440, near, .6690 - (.6690 - zb) * t ** 1.45)


EDGE = .0080                                                 # the padded edge stands this far above the band
_near = pchip([-.01, 0, .0040, .0080, .0160, .0240, .0300, .0440, .06], [.6768, .6768, .6777, .6774, .6740, .6706, .6693, .6690, .6690])


def _skin():
    """The soft dash between panel, windshield posts and satin band as one smooth sheet through measured points, seen from between the seats."""
    P = [tuple(q) for q in lap(.020)]
    for q in RIDGE:
        if abs(q[0]) > .530: P.append(tuple(q))
    P += [tuple(q * m) for q in ROOT[1:] for m in (np.array([1, 1, 1]), MX)]; L = lap(.004); L = L[np.abs(L[:, 0]) < .505]
    for c, n in zip(*rim(.024)):
        P.append(tuple(c))
        if c[1] > -.150: e = L[np.argmin(np.abs(L[:, 0] - c[0] + n[0] * .07))]; P += [tuple(c * (1 - k) + e * k) for k in (.33, .66)]
    return Skin((0, -1.176, 1.149), (0, 0, .74), np.array(P), 1e-7)


def dash_at(a, b, lift=0.0):
    """The sheet with the soft roll laid on it."""
    P = SKIN.at(a, b, lift); C, _ = crest_path(.004); L = lap(.003); q = P.reshape(-1, 3); d = edge_line(q[:, :2], C[:, :2]); e = edge_line(q[:, :2], L[:, :2]); r = ((q[:, None, :2] - C[None, :, :2]) ** 2).sum(2); k = np.exp((r.min(1, keepdims=True) - r) / (2 * .014 ** 2)); z0 = k @ (TOP_Z(from_end(C)) + EDGE) / k.sum(1); L_ = L[np.abs(L[:, 0]) < .505]; r = (q[:, None, 0] - L_[None, :, 0]) ** 2; k = np.exp((r.min(1, keepdims=True) - r) / (2 * .008 ** 2)); zb = k @ L_[:, 2] / k.sum(1)
    D = np.maximum(d + e, .02); w = (1 - smoothstep(.470, .535, np.abs(q[:, 0]))) * smoothstep(-.185, -.140, q[:, 1]); q[:, 2] += w * (shelf(d, D, zb) + (z0 - .6768) * np.clip(1 - d / .0440, 0, 1) - (z0 + (zb - z0) * d / D)); return q.reshape(P.shape)


def edge_line(P, ln):
    """Distance from 2D points to an open polyline."""
    a = ln[:-1]; d = ln[1:] - a; L = np.maximum((d ** 2).sum(1), 1e-18); out = np.empty(len(P))
    for i in range(0, len(P), 1500): q = P[i:i + 1500, None] - a[None]; t = np.clip((q * d[None]).sum(2) / L, 0, 1); out[i:i + 1500] = np.sqrt(((q - t[..., None] * d[None]) ** 2).sum(2)).min(1)
    return out


def crest_path(step=.012):
    r = spline(CREST, 8); p = np.vstack([r[::-1] * [-1, 1], r[1:]]); p = resample(p, step, False); t = np.gradient(p, axis=0); n = np.column_stack([t[:, 1], -t[:, 0], np.zeros(len(t))]); n /= np.linalg.norm(n, axis=1, keepdims=True)
    return np.column_stack([p, np.zeros(len(p))]), n


def from_end(C): s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; return np.minimum(s, s[-1] - s)


# where the leather leaves the band: past the band's end its lower edge turns outboard and slips under the door seal
TUCK = np.array([(.5528, -.2800, .6769), (.5572, -.2900, .6777), (.5625, -.2990, .6790), (.5668, -.3070, .6812), (.5695, -.3150, .6835)])


def rim(step=.012):
    """Padded lower edge of the soft dash, left door seal to right, with the direction into the cabin."""
    C, _ = crest_path(step); e = from_end(C); P = (C + np.column_stack([np.zeros((len(C), 2)), TOP_Z(e) + EDGE]))[e > .050]; P = resample(spline(np.vstack([(TUCK * MX)[::-1], P, TUCK]), 4), step, False)
    t = np.gradient(P, axis=0); n = np.column_stack([t[:, 1], -t[:, 0], np.zeros(len(t))]); return P, n / np.linalg.norm(n, axis=1, keepdims=True)


def bolster(e):
    """Cross-section of the padded roll at distance e from its door-post end: ledge under the band, crest, face, lower bend, underside. One row per point: outward, height."""
    e = np.asarray(e, float); g, gz, k, kz = GROOVE[0](e), GROOVE[1](e), ROLL_TOP[0](e), ROLL_TOP[1](e); b = np.interp(e, [0, .12, .20, .28, .34], [.562, .563, .568, .580, .5855]); c = smoothstep(.20, .32, e)                    # c: 0 round the yoke's corner, 1 along the front
    r = .0070 - .0022 * c; f = k + .293 * r; q = -.0045 * (1 - smoothstep(.07, .13, e)) + .0015 * c; mix = lambda u, v: u * (1 - c) + v * c; R = [(g - .0035, gz - .0022), (g + .0004, gz - .0007)] + [(g + (k - .707 * r - g) * t, gz + (kz + .293 * r - gz) * t + h) for t, h in ((.33, .0006), (.68, .0006))]
    # towards the door post only the ledge goes on; the body under it turns outboard
    t = np.clip((.0580 - e) / .0270, 0, 1); lo = (f + q) - (f + .030) * (1 - np.sqrt(np.maximum(1 - t * t, 0))); w = smoothstep(.0590, .0400, e); low = lambda u: np.maximum(lo + u, -.030)
    R += [(k + r * (math.cos(a) - .707), kz + r * (math.sin(a) - .707)) for a in np.radians([90, 67, 45, 22, 0])] + [(f + .5 * q, (kz - .707 * r + b + .009) / 2 * (1 - w) + .6180 * w), (lo, (b + .009) * (1 - w) + .6145 * w), (low(-.0016), b), (low(mix(-.0045, -.0075)), b - mix(.0085, .0140)), (low(mix(-.0095, -.0145)), b - mix(.0165, .0280)),
          (low(mix(-.0160, -.0205)), b - mix(.0235, .0375)), (low(mix(-.0245, -.0285)), b - mix(.0285, .0440)), (low(mix(-.0360, -.0400)), b - mix(.0325, .0495)), (np.minimum(lo, -.0260), np.full_like(e, .5300))]
    return np.array([np.broadcast_to(x[0], e.shape) for x in R]), np.array([np.broadcast_to(x[1], e.shape) for x in R])


def _along(t, T, Y):
    """Smooth curve through the rows of Y (at parameters T) that never overshoots them, one column per t."""
    h = np.diff(T)[:, None]; d = np.diff(Y, axis=0) / h; a, b, w1, w2 = d[:-1], d[1:], 2 * h[1:] + h[:-1], h[1:] + 2 * h[:-1]; ok = a * b > 1e-18; mid = np.where(ok, (w1 + w2) / (w1 / np.where(ok, a, 1) + w2 / np.where(ok, b, 1)), 0); m = np.vstack([d[:1], mid, d[-1:]]); i = np.clip(np.searchsorted(T, t, side='right') - 1, 0, len(T) - 2); j = np.arange(len(t)); H = T[i + 1] - T[i]; u = np.clip((t - T[i]) / H, 0, 1)
    return (2 * u ** 3 - 3 * u * u + 1) * Y[i, j] + (u ** 3 - 2 * u * u + u) * H * m[i, j] + (3 * u * u - 2 * u ** 3) * Y[i + 1, j] + (u ** 3 - u * u) * H * m[i + 1, j]

def face_pt(x, z, lift=0.0):
    x, z = np.asarray(x, float), np.asarray(z, float); return np.stack([x, face_y(x, z), z], -1) + _face_n(x) * np.asarray(lift, float)[..., None]


def _face_n(x):
    b = np.where(x < SIDE[0], SLOPE[0], np.where(x > SIDE[1], -SLOPE[1], 0.0)); n = np.stack([b, -np.ones_like(b), np.full_like(b, T10)], -1); return n / np.linalg.norm(n, axis=-1, keepdims=True)


def face_frame(x, z, lift=0.0):
    n = _face_n(np.array(x)); r = np.cross((0, 0, 1), n); f = Frame(face_pt(x, z, lift), r, np.cross(n, r)); return f


ENG = face_frame(-.4575, .7680, .0036)
SKIN = _skin()
def SKIN_N(P): d = SKIN.e - P; return d / np.linalg.norm(d, axis=1, keepdims=True)          # towards the eye point


# ---------------------------------------------------------------- small parts
def stitches(path, up, length=.0042, gap=.0026, r=.0006):
    p = resample(path, length + gap, closed=False); out = []
    for a, b in zip(p[:-1], p[1:]): d = b - a; q = a + d * length / (length + gap); out.append(tube(np.array([a, (a + q) / 2 + np.array(up) * r * .5, q]), r, 5))
    return join(out)


def quad(w, h): return Mesh([(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)], [(0, 1, 2, 3)], [(0, 0), (1, 0), (1, 1), (0, 1)])
def ring(outline, r=.0011, w=0.0): return tube(np.column_stack([outline, np.full(len(outline), w)]), r, 6, closed=True)


def screw(r=.0030): return join([revolve([(r, 0), (r, .0007), (r * .8, .0010), (r * .42, .0010), (r * .40, .0002), (.0002, .0002)], 18, cap=False)])


def key(sc, name, fr, w, h, mat='key', d=.0042, r=.0018, parent=None):
    sc.move(name, fr, [(mat, plate(rrect(w, h, r, 4), d, .0011, 2, dish=.0003))], kind='key', parent=parent)


def rocker(sc, name, fr, w=.0102, h=.0215, mark='w', kind='rocker', mat='key'):
    d = .0030 if name.startswith('sw_') and h < .021 else .0052; m = prism([(-h / 2, -.003), (h / 2, -.003), (h / 2, d), (0, d * .60), (-h / 2, d)], w, .0008, 2); parts = [(mat, m)]
    if mark: parts.append(({'w': 'ivory', 'g': 'black2'}[mark], box(w * .46, .0011, .0004, .0001, 1).rot('X', math.degrees(math.atan2(d * .4, h / 2))).move(0, h * .33, d * .60 + d * .4 * .66 + .0001)))
    sc.move(name, fr, parts, kind=kind)


def knurled(r, h, n=26, mat='black2', line=True, top=.0):
    """Tall black knob with a white line, as on the display units."""
    p = [(mat, knob(r, h, n, .92, .14))]
    if line: p.append(('ivory', box(.0011, r * .62, .0005, .0002, 1).move(0, r * .55, h + .0001)))
    return p


def build(sc):
    hood(sc); dash(sc); face(sc)
    for f, nm in ((PFD, 'pfd'), (MFD, 'mfd')): display(sc, f, nm)
    strip(sc); switches(sc); touch(sc); afcs(sc); under(sc); yokes(sc)


# ---------------------------------------------------------------- hood and dash
COWL = (.05, .070, 1.6)                                      # how much the hump narrows, how far it drops, and how early


def cowl(R, O, k=None):
    """The top of the brow, running forward from its lip: nearly flat for six centimetres, then the hump narrows and drops to the glass; the shoulders fall straight to a flat deck."""
    a, drop, pw = k or COWL; xs = R[:, 0]; ax = np.abs(xs); rows = []; hump = smoothstep(.575, .465, ax); sh = np.where(xs < 0, smoothstep(.452, .478, -xs), smoothstep(.318, .352, xs)); base = lambda x: -.205 + .80 * np.clip(1 - (np.abs(x) / .620) ** 4, 0, 1) ** .25
    # where each column meets the glass: straight ahead in the middle, fanning out round the corner on the shoulders
    fan = np.interp(ax, [.33, .5625], [1.32, .10]); Ex = np.sign(xs) * .612 * np.cos(fan) ** .5; Ey = -.205 + .80 * np.sin(fan) ** .5; Ex = np.sign(xs) * np.minimum(np.abs(Ex), cabin.shell_x(Ey, .722) - .008)
    for s in [.022, .046, .070, *np.linspace(.115, 1, 14)]:
        X0 = xs * (1 - a * s ** .8 * hump); X = X0 * (1 - sh) + (xs * (1 - s) + Ex * s) * sh; Y0 = O[:, 1] * (1 - s) + np.maximum(base(X0), R[:, 1] + .02) * s; Yb = Y0 * (1 - sh) + (O[:, 1] * (1 - s) + Ey * s) * sh
        lim = cabin.roof_z(np.minimum(np.abs(X), cabin.HW(Yb) * .985), Yb) - .004; c0 = np.minimum(lim, R[:, 2] - .010 - drop * hump); c1 = np.minimum(R[:, 2] - .010, .716); e = 1 - (1 - s) ** (1.9 + 5.0 * sh); eh = 1 - (1 - max(s - .070, 0) / .930) ** pw; top = O[:, 2] + .0024 * math.sin(PI / 2 * min(s / .070, 1))
        rows.append(np.column_stack([X, Yb, (top * (1 - eh) + np.minimum(c0, top) * eh) * (1 - sh) + (O[:, 2] * (1 - e) + c1 * e) * sh]))
    return rows


def hood(sc):
    """Padded black brow: rolls off the panel face, over the ridge and forward to the windshield."""
    R = resample(spline(RIDGE, 6), .012, False); R = R[(np.abs(R[:, 0]) < .5625) & (R[:, 1] > -.158)]; n = len(R); t = np.gradient(R, axis=0); inn = np.column_stack([t[:, 2], np.zeros(n), -t[:, 0]]); inn /= np.linalg.norm(inn, axis=1, keepdims=True); ax = np.abs(R[:, 0])      # inwards, in the x-z plane
    w = .0075 + .0065 * smoothstep(.812, .852, R[:, 2]); w = w + (R[:, 2] - .8840 - w) * smoothstep(.890, .904, R[:, 2]); I = R + inn * w[:, None]; F = face_pt(I[:, 0], I[:, 2], .0020); k = smoothstep(.520, .552, ax)[:, None]; q = SKIN.uv(R + inn * .0100); F = F * (1 - k) + SKIN.at(q[:, 0], q[:, 1], .0015) * k
    lean = lambda k: F + (R + inn * (.0085 * np.ones(n))[:, None] - F) * k
    fl = (1 - smoothstep(.545, .5625, ax))[:, None]; K = lean(.90) + np.array([0, -.0030, 0]) * fl; O = R - inn * .0008 + np.column_stack([np.zeros(n), np.full(n, .0130), np.zeros(n)])
    # out on the leather the roll follows the skin and thins to nothing
    ke = np.where(R[:, 0] < 0, smoothstep(.521, .537, ax), smoothstep(.528, .544, ax))[:, None]; dd = .0105 * (1 - smoothstep(.535, .5625, ax)) + .0012; th = (1 - .75 * smoothstep(.535, .5625, ax)); wrap = lambda t, h: (lambda u: SKIN.at(u[:, 0], u[:, 1], h * th))(SKIN.uv(R + inn * (dd * t)[:, None]))
    F, M_, K = (a * (1 - ke) + b * ke for a, b in ((F, wrap(1.0, .0005)), (lean(.45), wrap(.62, .0021)), (K, wrap(.16, .0026)))); O = O * (1 - ke) + (O + np.array([0, 0, .0010])) * ke
    rows = [F, M_, K] + [2 * (1 - s) * s * (2 * R - (K + O) / 2) + (1 - s) ** 2 * K + s * s * O for s in np.linspace(0, 1, 8)[1:]]
    rows += cowl(R, O); xs = R[:, 0]
    sc.add('hood', 'hood', cabin.orient_to(grid(np.array(rows)), (0, -1.0, 1.4)), 180)
    foot(sc, np.vstack([[r[0] for r in rows[9:-1]], rows[-1], [r[-1] for r in rows[9:-1]][::-1]]))
    for sg in (-1,):                                            # dark backing where brow, leather and panel meet on the left, just behind them
        k = (xs * sg > .496) & (xs * sg < .556); bk = [R[k] + [0, .012, -.007], F[k] + [0, .0075, -.0075], F[k] + inn[k] * .0050 + [0, .0140, -.0140]]
        sc.add('hood', 'rubber', cabin.orient_to(grid(np.array(bk)), (0, -1.0, .9)), 60)
    q = rows[-2][np.abs(rows[-2][:, 0]) < .262]; sc.add('hood', 'rubber', ribbon(resample(q, .03, False) + [0, 0, .0004], (0, 1, 0), .012, .003), 180)          # defrost slot


def foot(sc, E):
    """Black trim at the foot of the windshield: sweeps from the edge of the deck up to the glass, with a seal along it."""
    from scipy.spatial import cKDTree
    a, b = np.meshgrid(np.linspace(-.24, .70, 236), np.linspace(0, 1, 401)); a, b = a.ravel(), b.ravel(); n = cabin.SN(a, b); pane = cabin.S(a, b) + n * .018; tree = cKDTree(pane)
    q = resample(E, .009, False); u = q[:, :2] * [.9, 1] + [0, .205]; u /= np.linalg.norm(u, axis=1, keepdims=True); d = np.linspace(0, .10, 126); up = math.tan(math.radians(48)); T = []
    for p, w in zip(q, u):                                      # out and up at a steady slope until the glass
        P = p + np.column_stack([np.outer(d, w), d * up]); i = tree.query(P)[1]; h = ((P - pane[i]) * n[i]).sum(1) > -.0015; T.append(P[int(np.argmax(h)) if h.any() else len(d) - 1])
    T = np.array(T); k = np.array([.25, .5, .25])
    for _ in range(14): T[1:-1] = k[0] * T[:-2] + k[1] * T[1:-1] + k[2] * T[2:]
    e = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; T = q + (T - q) * smoothstep(0, .06, np.minimum(e, e[-1] - e))[:, None]          # dies out at the posts
    q = q - np.column_stack([u * .0040, np.full(len(q), .0010)]); t = np.linspace(0, 1, 10); sc.add('hood', 'rubber', cabin.orient_to(grid(np.array([np.column_stack([(q + (T - q) * v)[:, :2], q[:, 2] + (T - q)[:, 2] * v ** 2.1]) for v in t])), (0, -.9, 1.2)), 180)
    e = np.r_[0, np.cumsum(np.linalg.norm(np.diff(T, axis=0), axis=1))]; e = np.minimum(e, e[-1] - e); k = e > .050; sc.add('hood', 'rubber', tube(T[k], .0008 + .0026 * smoothstep(.05, .30, e[k]), 6), 180)


# yoke opening, seen square on: distance from the door-post end and height of the seam round it
OPENING = np.array([(.0630, .6000), (.0645, .5850), (.0700, .5735), (.0850, .5660), (.1050, .5645), (.1400, .5665), (.1750, .5685), (.1950, .5710), (.2120, .5755), (.2260, .5825), (.2350, .5920), (.2400, .6030), (.2410, .6130), (.2370, .6215), (.2280, .6275), (.2160, .6305), (.2000, .6320), (.1750, .6322), (.1500, .6312), (.1300, .6290), (.1080, .6262), (.0880, .6232), (.0740, .6185), (.0660, .6105)])
BAND_END = .0480                                             # the band stops short of the door post


def dash(sc):
    C, N = crest_path(); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; e_ = from_end(C); H = np.column_stack([np.zeros((len(C), 2)), TOP_Z(e_)]); put = lambda pr: np.array([C + H + N * a + np.array([0, 0, b]) for a, b in pr])
    # soft skin from the crest up to the hood
    r = resample(spline(RIDGE, 6), .010, False); rt = resample(spline(ROOT, 6), .006, False); edge, En = rim(); side = lambda s: r[(r[:, 0] * s > .531)]
    R1 = side(1); L1 = side(-1); b_ = lap(.0055); loop_ = np.vstack([edge, rt[::-1][:-1], R1[::-1], b_, L1[::-1], (rt * MX)[1:]])
    def flat(q):                                                # where the sheet itself passes under these plan positions
        lo, hi = np.full(len(q), .645), np.full(len(q), .700)
        for _ in range(18): z = (lo + hi) / 2; uv = SKIN.uv(np.column_stack([q[:, :2], z])); far = SKIN.at(uv[:, 0], uv[:, 1])[:, 1] > q[:, 1]; hi = np.where(far, z, hi); lo = np.where(far, lo, z)
        return uv
    ln = [flat((C - N * d)[np.abs(C[:, 0]) < .455 - 1.1 * max(d - .0095, 0)]) for d in (.0030, .0060, .0095, .0140, .0190, .0240, .0310, .0390)]; q1 = (C - N * .0390)[np.abs(C[:, 0]) < .4225]; bo = b_[np.argsort(b_[:, 0])]; q2 = q1.copy(); q2[:, 1] = np.interp(q1[:, 0], bo[:, 0], bo[:, 1]); ln += [flat(q1 + (q2 - q1) * t) for t in (.18, .36, .54, .71, .87)]; m = surface(cabin.ccw(SKIN.uv(loop_)), [], (.0100, .0060), dash_at, ln)
    ue = SKIN.uv(edge); off = edge - dash_at(ue[:, 0], ue[:, 1]); near = ((m.v[:, None, :2] - edge[None, :, :2]) ** 2).sum(2); i = near.argmin(1); m.v = m.v + off[i] * (1 - smoothstep(.001, .014, np.sqrt(near[np.arange(len(i)), i])))[:, None]          # its padded edge sits exactly on the crest
    # iron out the corners, where the guide lines end
    E2 = np.array([(f[i], f[(i + 1) % len(f)]) for f in m.f for i in range(len(f))]); u_, cnt = np.unique(np.sort(E2, 1), axis=0, return_counts=True); fixed = np.zeros(len(m.v), bool); fixed[u_[cnt == 1].ravel()] = True; deg = np.bincount(u_.ravel(), minlength=len(m.v)).astype(float); ax_ = np.abs(m.v[:, 0]); w_ = .5 * smoothstep(.418, .440, ax_) * (1 - smoothstep(.505, .530, ax_)) * ~fixed * (deg > 0)
    for _ in range(10):
        a_ = np.zeros_like(m.v)
        for k in range(3): a_[:, k] = np.bincount(u_[:, 0], m.v[u_[:, 1], k], len(m.v)) + np.bincount(u_[:, 1], m.v[u_[:, 0], k], len(m.v))
        m.v = m.v + w_[:, None] * (a_ / np.maximum(deg, 1)[:, None] - m.v)
    sc.add('dash', 'skin', cabin.orient_to(m, (0, -1.0, 1.2)), 180)
    q = SKIN.uv(b_); q = SKIN.at(q[:, 0], q[:, 1]); d = SKIN_N(q); sc.add('dash', 'rubber', cabin.orient_to(grid(np.array([q + d * .0002, q - d * .0016, q - d * .0160])), (0, -1.0, .72)), 60)          # edge turned in against the panel
    # suede of the windshield post wraps down to meet it
    ws = pchip(cabin.WS[:, 1], cabin.WS[:, 0])
    for sg in (-1, 1):
        a = rt * [sg, 1, 1]; q = np.clip(a[:, 2] - .66 + .048, .02, None); y = np.minimum(a[:, 1] - .004, ws(q) - .003); b = cabin.side(y, q, .0004, sg); c = cabin.side(np.minimum(a[:, 1] - .002, ws(np.clip(q - .034, .001, None)) - .001), q - .034, np.clip(cabin.shell_x(a[:, 1], a[:, 2]) - np.abs(a[:, 0]) + .0015, .0012, .015), sg); b2 = cabin.side(np.minimum(a[:, 1] - .003, ws(np.clip(q - .018, .001, None)) - .002), q - .018, .0004, sg); k = np.linspace(0, 1, 11)[:, None, None]
        uv = SKIN.uv(a); t_ = np.gradient(uv, axis=0); m_ = np.column_stack([t_[:, 1], -t_[:, 0]]) / np.linalg.norm(t_, axis=1, keepdims=True); m_ = m_ * np.sign((m_ * (ue.mean(0) - uv)).sum(1).mean()); uv = uv + m_ * .0060 * smoothstep(.0, .020, np.r_[0, np.cumsum(np.linalg.norm(np.diff(a, axis=0), axis=1))])[:, None]; a0 = a + SKIN_N(a) * -.0030; sc.add('dash', 'suede', cabin.orient_to(grid(np.concatenate([SKIN.at(uv[:, 0], uv[:, 1], -.0040)[None], (1 - k) ** 3 * a0 + 3 * k * (1 - k) ** 2 * c + 3 * k * k * (1 - k) * b2 + k ** 3 * b])), (0, -.9, .95)), 180)          # its first row runs on under the leather
    nz = lambda k: float(_near(k)) - .6688; fine, Fn = rim(.0055); lip = np.array([fine + Fn * a + np.array([0, 0, b - EDGE]) for a, b in ((-.0150, nz(.0150) - .0040), (-.0080, nz(.0080) - .0024), (-.0030, EDGE - .0010), (-.0004, EDGE - .0001), (.0012, .0066), (.0014, .0048), (.0002, .0030), (-.0034, .0020))]); sc.add('dash', 'skin', cabin.orient_to(grid(lip), (0, -.9, .8)), 60)
    # the satin band stops either side of the controllers and short of the door posts, and turns in there; dark behind it
    B0, B1, R_ = .2005, .1935, .0085; T = s[-1]; ci = lambda a: np.stack([np.interp(a, s, C[:, k]) for k in range(3)], 1); ni = lambda a: (lambda q: q / np.linalg.norm(q, axis=1, keepdims=True))(np.stack([np.interp(a, s, N[:, k]) for k in range(3)], 1)); fe = lambda a: np.minimum(a, T - a)
    def band(e):
        g, gz = GROOVE[0](e), GROOVE[1](e) - TOP_Z(e); x1, z1 = g - .0012, gz + .0045; o = np.zeros_like(e)
        return np.array([o - .0052, o, x1 * .22 + .0012, x1 * .48 + .0018, x1 * .76 + .0014, x1, g - .0014, g - .0050]), np.array([o + .0040, o + .0002, z1 * .22, z1 * .48, z1 * .76, z1, gz + .0022, gz + .0002]) + TOP_Z(e)
    for sg in (-1, 1):
        half = (C[:, 0] * sg > B0 + .002) & (e_ > BAND_END + .0075); tail = np.linspace(BAND_END, BAND_END + .0070, 9); a = np.r_[np.interp(sg * np.linspace(B1, B0, 9), C[:, 0], s), s[half][::sg], (T - tail if sg > 0 else tail)[::-1]]; c = ci(a); nn = ni(a); e = fe(a)
        t = np.maximum(np.clip((B0 - c[:, 0] * sg) / (B0 - B1), 0, 1), np.clip((BAND_END + .0070 - e) / .0070, 0, 1)); c = c - nn * ((B0 - B1) * (1 - np.sqrt(1 - t * t)))[:, None]
        d = np.clip(R_ - np.minimum(np.abs(c[:, 0]) - B1, e - BAND_END), 0, R_); drop = (R_ - np.sqrt(R_ * R_ - d * d)) / .040; bx, bz = band(e); v_ = np.array([0, .06, .24, .48, .74, .91, .97, 1.0]); rows = []
        for q in v_: w_ = np.clip(drop + (1 - drop) * q, 0, 1); rows.append(c + nn * _along(w_, v_, bx)[:, None] + np.column_stack([np.zeros((len(a), 2)), _along(w_, v_, bz)]))
        sc.add('dash', 'band', cabin.orient_to(grid(np.array(rows)), (0, -.9, .9)), 60)
    k = np.abs(C[:, 0]) < B0 + .012; bx, bz = band(e_[k]); sc.add('dash', 'skin', cabin.orient_to(grid(np.array([C[k] + N[k] * (x - .0068)[:, None] + np.column_stack([np.zeros((k.sum(), 2)), z]) for x, z in zip(bx, bz)] + [C[k] + N[k] * (bx[-1] + .004)[:, None] + np.column_stack([np.zeros((k.sum(), 2)), bz[-1] - .0010])])), (0, -.9, .9)), 60)
    for sg in (-1, 1):                                          # black recess between the band's end and the door seal
        e = np.linspace(-.004, BAND_END + .014, 23); a = T - e if sg > 0 else e; aft = C[-1] - C[-2] if sg > 0 else C[0] - C[1]; c = ci(a) - aft / np.linalg.norm(aft) * np.minimum(e, 0)[:, None]; nn = ni(a); g, gz = GROOVE[0](np.maximum(e, 0)), GROOVE[1](np.maximum(e, 0))
        q, m_ = (x[::-1] if sg > 0 else x for x in (fine, Fn)); r_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; i = ((q[:, :2] - c[-1, :2]) ** 2).sum(1).argmin(); w_ = (e - e[0]) / (e[-1] - e[0]) * r_[i]; q, m_ = (np.stack([np.interp(w_, r_, x[:, k]) for k in range(3)], 1) for x in (q, m_)); top = q + m_ * -.0034 + [0, 0, .0020 - EDGE]          # the lip and the crest part company here, so go along both in step
        rows = [top, top + m_ * -.0030 + [0, 0, -.0035]] + [c + nn * x + np.column_stack([np.zeros((len(e), 2)), np.full(len(e), z)]) for x, z in ((-.0095, .6610), (-.0098, .6550), (-.0095, .6480), (-.0070, .6428))] + [c + nn * (g + .0012)[:, None] + np.column_stack([np.zeros((len(e), 2)), gz - .0016])]
        for r_ in rows[1:]: r_[:, 0] = np.sign(r_[:, 0]) * np.minimum(np.abs(r_[:, 0]), cabin.shell_x(r_[:, 1], r_[:, 2]) - .0012)
        sc.add('dash', 'rubber', cabin.orient_to(grid(np.array(rows)), (0, -.75, 1.0)), 60)
    g_ = GROOVE[0](e_) - .0046; sc.add('dash', 'rubber', cabin.orient_to(grid(np.array([C + N * g_[:, None] + np.column_stack([np.zeros((len(C), 2)), GROOVE[1](e_) + k]) for k in (.0035, -.0050)])), (0, -.9, .9)), 60)          # shadow gap between band and roll
    # padded roll: a ledge under the band, a crest, a face with an opening for each yoke, and the underside
    q0 = bolster(np.array([.60])); v = np.r_[0, np.cumsum(np.hypot(np.diff(q0[0][:, 0]), np.diff(q0[1][:, 0])))]
    def roll(a, b, k=0.0): x, z = bolster(fe(a)); return ci(a) + ni(a) * (_along(b, v, x) - k)[:, None] + np.column_stack([np.zeros((len(a), 2)), _along(b, v, z)])
    lead = np.r_[np.linspace(0, v[1], 3), np.linspace(v[1], v[4], 7)[1:], np.linspace(v[4], v[6], 6)[1:]]; w0 = v[6]; sc.add('dash', 'skin', cabin.orient_to(grid(np.array([roll(s, np.full(len(s), q)) for q in lead])), (0, -.75, .95)), 180)
    def depth_at(e, z): t = np.linspace(v[4], v[-1], 160); h = np.array([_along(np.full(1, q), v, bolster(np.array([e]))[1])[0] for q in t]); return np.interp(-z, -h, t)          # where on the section the roll has this height
    op = resample(np.column_stack([OPENING[:, 0], [depth_at(*q) for q in OPENING]]), .0060); op = spline(op, 2, closed=True); op = resample(cabin.ccw(np.asarray(op)), .0050); IN, DEEP = .0065, .0120; h0 = inset(op, IN); hs = [h0, cabin.ccw(np.column_stack([T - h0[:, 0], h0[:, 1]]))]
    A0 = .0550; vb = np.concatenate([np.linspace(a, b, k + 1)[:-1] for a, b, k in zip(v[6:-1], v[7:], (3, 3, 4, 5, 2, 2, 2, 2, 2, 2, 3))] + [v[-1:]]); sm = np.r_[A0, s[(s > A0 + .003) & (s < T - A0 - .003)], T - A0]
    o = np.vstack([np.column_stack([sm, np.full(len(sm), w0)])[:-1], np.column_stack([np.full(len(vb), T - A0), vb])[:-1], np.column_stack([sm[::-1], np.full(len(sm), v[-1])])[:-1], np.column_stack([np.full(len(vb), A0), vb[::-1]])[:-1]])
    lines = [np.vstack([(q := inset(h, -e)), q[:1]]) for h in hs for e in (.0005, .0014, .0028, .0046, IN - .0007, IN, IN + .0007)]; away = lambda P: edge_dist(P, hs)
    for r_ in (7, 8, 11, 12, 13, 14, 15, 16):
        P = np.column_stack([s, np.full(len(s), v[r_])]); ok = (away(P) > IN + .004) & ~(inside(P, hs[0]) | inside(P, hs[1])) & (e_ > .0625); ok[[0, -1]] = False
        for run in np.split(np.arange(len(s)), np.where(np.diff(ok.astype(int)) != 0)[0] + 1):
            if ok[run[0]] and len(run) > 2: lines.append(P[run])
    ea = np.r_[0, .008, .016, .023, .0275, .058 - .027 * np.sin(np.radians(np.arange(90, 7, -3.5))), A0]              # finest where the body turns away under the ledge
    for sg in (-1, 1):
        a, b = np.meshgrid(T - ea if sg > 0 else ea, vb); m = roll(a.ravel(), b.ravel()).reshape(*a.shape, 3); sc.add('dash', 'skin', cabin.orient_to(grid(m), (0, -.75, .60)), 180)
    def rolled(a, b): d = away(np.column_stack([a, b])); t = 1 - np.minimum(d, IN) / IN; return roll(a, b, DEEP * t * (.55 + .45 * t) + .0006 * np.exp(-((d - IN) / .0006) ** 2))
    sc.add('dash', 'skin', cabin.orient_to(surface(o, hs, (.018, .009), rolled, lines), (0, -.75, .60)), 180)
    for h, sg in zip(hs, (1, -1)):
        P0 = roll(h[:, 0], h[:, 1], DEEP); P1 = roll(h[:, 0], h[:, 1], .018); P2 = P0 - ni(h[:, 0]) * .055
        c = np.array([sg * -.47, -.24, .600]); sc.add('dash', 'black', cabin.orient_to(grid(np.array([P0, P1, P2]), cu=True), c), 60); sc.add('dash', 'rubber', cabin.orient_to(Mesh(P2, [tuple(range(len(P2)))], h), c))
        # white index marks on the lip above the tube
        for j, q in enumerate((.1545, .1612, .1680, .1748, .1815)):
            a = np.array([q if sg > 0 else T - q]); b = depth_at(q, .6322) + .0030; p0, p1 = (roll(a, np.array([b + k]), .0003)[0] for k in (-.0008, .0008)); n_ = np.cross(ci(a + .001)[0] - ci(a)[0], p0 - p1); n_ /= np.linalg.norm(n_); n_ = n_ if n_ @ ni(a)[0] > 0 else -n_; f = Frame((p0 + p1) / 2, np.cross((0, 0, 1), n_), (0, 0, 1)); sc.labels.rect(f, 0, 0, (.0014, .0014, .0026, .0014, .0014)[j], (.0036, .0022, .0044, .0022, .0036)[j], lift=.0008)
    # its ends at the door posts, rolled over: only the ledge reaches this far
    for sg in (0, 1):
        x, z = bolster(np.zeros(1)); x, z = x[:10, 0], z[:10, 0]; u = np.linspace(0, v[9], 30); b = np.column_stack([_along(u, v[:10], x[:, None] * np.ones(30)), _along(u, v[:10], z[:, None] * np.ones(30))]); b = np.vstack([[-.0100, .6400], b, [.0200, .6172], [-.0100, .6172]])
        a = np.array([T if sg else 0.0]); c0, n0 = ci(a)[0], ni(a)[0]; t_ = np.cross(n0, (0, 0, 1)); t_ = t_ * np.sign(t_ @ (0, -1, 0)); m0 = np.array([.0120, .6290]); rows = [(b - m0) * [kx, kz] + m0 for kx, kz in ((1, 1), (.985, .955), (.94, .82), (.87, .60))]; P = [c0 + n0 * q[:, :1] + np.array([0, 0, 1.]) * q[:, 1:] + t_ * h for q, h in zip(rows, (0, .0026, .0050, .0062))]
        sc.add('dash', 'skin', cabin.orient_to(grid(np.array(P)), P[0].mean(0) + t_ * .3), 60); sc.add('dash', 'skin', cabin.orient_to(Mesh(P[-1], [tuple(range(len(b)))], rows[-1]), P[-1].mean(0) + t_))
    # black skirt under the roll
    k = np.abs(C[:, 0]) < .478; q = C[k]; m = N[k]; rows = [q + m * a + [0, 0, b] for a, b in ((-.0255, .5302), (-.030, .528), (-.034, .515), (-.040, .492), (-.044, .484), (-.056, .480), (-.110, .486))]; sc.add('dash', 'hood', cabin.orient_to(grid(np.array(rows)), (0, -.8, .30)), 180)


def ruled(rows, to): return cabin.orient_to(grid(np.array(rows)), to)


def unit_outline(gap=0.0):
    """Edge of one display unit: square shoulders that flare at the top, rounded feet."""
    o = resample(cabin.ccw(round_poly([(-.1655, -.1125), (.1685, -.1125), (.1685, .0850), (.1735, .1080), (.1735, .1136), (-.1705, .1136), (-.1705, .1080), (-.1655, .0850)], [.0100, .0100, .030, .010, .0008, .0008, .010, .030], 6)), .009); return inset(o, -gap)


def strip_outline(gap=0.0): return inset(resample(cabin.ccw(round_poly([(-.0118, -.1300), (.0118, -.1300), (.0118, .1146), (-.0118, .1146)], [.001, .001, .0050, .0050], 5)), .012), -gap)


def face(sc):
    """Two angled lobes and the flat plate that carries the displays."""
    L = sc.labels; V = {-1: (-.4890, .7085), 1: (.4938, .7075)}
    for s in (-1, 1):
        o = resample(cabin.ccw(LOBE[s]), .010); c = math.cos(math.atan(SLOPE[s > 0])); hv = [circle(.0296, 40) * [c, .985] + np.array(V[s])]; put = lambda a, b, k: face_pt(np.where(np.abs(a - SIDE[s > 0]) < 1e-6, SIDE[s > 0] + s * 1e-6, a), b, .0030 - k)
        sc.add('panel', 'panel', cabin.orient_to(pillow(o, put, .0014, .024, hv, skirt=.010, hr=.0008), (0, -1.0, .9)), 60); cabin.eyeball(sc, face_frame(*V[s], .0030), .0322, 'panel', 'vt_' + 'lr'[s > 0], (s * .29, -.80, 1.00))
    xs = -.0593; sc.add('display', 'rubber', refine(join([plate(np.array([(SIDE[0], -.1260), (xs, -.1260), (xs, .1196), (SIDE[0], .1196)]), .0010, 0).at(UNIT, 0, 0, -.0120), plate(np.array([(-.1805, -.1260), (.1762, -.1260), (.1762, .1196), (-.1805, .1196)]), .0010, 0).at(MFD, 0, 0, -.0120)]), .06), 40)
    for f, x0, x1, hs in ((UNIT, SIDE[0] + .0004, xs, [unit_outline(.0007) + [PFD.o[0], 0], strip_outline(.0006) + [STRIP.o[0], 0]]), (MFD, -.1805, .1762, [unit_outline(.0007)])):
        at = lambda q, z: f.pts(np.column_stack([q, np.full(len(q), z)])); o = np.array([(x0, -.1260), (x1, -.1260), (x1, .1196), (x0, .1196)]); m = surface(resample(o, .02), hs, .03, lambda a, b: at(np.column_stack([a, b]), .0030)); sc.add('display', 'bezel', cabin.orient_to(m, (0, -1.0, .9)), 40)
        for h in hs: sc.add('display', 'rubber', grid(np.array([at(h, .0030), at(h, -.0050)]), cu=True), 60)
        sc.add('display', 'bezel', ruled([at(np.column_stack([np.linspace(x0, x1, 17), np.full(17, .1196)]), z) for z in (.0030, -.0300)], (0, -.5, 1.4)), 40)
    # engine plate: raised rounded triangle, knob at its upper right
    pl = round_poly([(-.4358, .8225), (-.4358, .7390), (-.5290, .7502), (-.4870, .7885)][::-1], [.060, .0060, .0065, .0100], 6); pl = resample(cabin.ccw(pl), .006); pp = lambda a, b, k: face_pt(a, b, .0046 - k)
    sc.add('panel', 'panel', cabin.orient_to(pillow(pl, pp, .0012, .016, skirt=.003), (0, -1, .9)), 40); f = ENG; q = inset(pl, .0022); sc.add('panel', 'band', tube(pp(q[:, 0], q[:, 1], np.full(len(pl), .0001)), .0005, 5, closed=True), 180)
    for a, t, dx, dz in ((180, 'OFF', -.0322, .0012), (150, 'RIGHT', -.0277, .0185), (121, 'LEFT', -.0134, .0268), (91, 'BOTH', .0020, .0304)):
        q = math.radians(a); L.rect(f, .0246 * math.cos(q), .0246 * math.sin(q), .0044, .0012, spin=q, lift=.0014); L.add(f, dx, dz, t, .0030, align='r' if t == 'OFF' else 'c', lift=.0014)
    L.add(f, -.0468, -.0088, 'ENGINE', .0062, lift=.0014); L.add(f, -.0462, -.0168, 'PUSH TO START', .0034, lift=.0014)
    # satin ring that turns with its pointer; inside it the start button: polished bevel, lit ring, spun centre
    sc.add('panel', 'gloss', revolve([(.0185, 0), (.0185, .0010), (.0178, .0016), (.0165, .0016)], 48, cap=False).at(f), 40)
    rg = revolve([(.0171, .0126), (.0176, .0134), (.0176, .0158), (.0168, .0168), (.0154, .0168), (.0149, .0160), (.0147, .0120)], 72, cap=False); nub = plate(np.array([(-.0086, .0140), (.0086, .0140), (.0056, .0172), (.0036, .0202), (.0027, .0240), (.0023, .0268), (-.0023, .0268), (-.0027, .0240), (-.0036, .0202), (-.0056, .0172)]), .0040, .0012, 3).move(0, 0, .0122)
    sc.move('kn_engine', f, [('silver', rg), ('silver', nub), ('black2', revolve([(.0166, .0008), (.0171, .0020), (.0171, .0128)], 48, cap=False)), ('black', revolve([(.0150, .0142), (.0130, .0142)], 48, cap=False))], kind='rotary')
    sc.move('bt_start', f, [('steel', revolve([(.0137, .0120), (.0137, .0152), (.0132, .0160), (.0109, .0171), (.0106, .0168)], 56, cap=False)), ('ivory', revolve([(.0106, .0168), (.0078, .0168)], 48, cap=False)), ('silver', revolve([(.0078, .0166), (.0076, .0171), (.0004, .0171)], 44))], kind='key')


def frame_ramp(a, b, za, zb, n=8):
    """Four mitred faces from rectangle a (x0, y0, x1, y1) at height za to rectangle b at zb."""
    c = lambda r: np.array([(r[0], r[1]), (r[2], r[1]), (r[2], r[3]), (r[0], r[3])], float); A, B = c(a), c(b); t = np.linspace(0, 1, n)[:, None]; out = []
    for i in range(4): p = A[i] * (1 - t) + A[(i + 1) % 4] * t; q = B[i] * (1 - t) + B[(i + 1) % 4] * t; out.append(grid(np.array([np.column_stack([p, np.full(n, za)]), np.column_stack([q, np.full(n, zb)])])))
    return join(out)


def rect_loop(r, n=9):
    c = np.array([(r[0], r[1]), (r[2], r[1]), (r[2], r[3]), (r[0], r[3])], float); t = np.linspace(0, 1, n)[:-1, None]; return np.vstack([c[i] * (1 - t) + c[(i + 1) % 4] * t for i in range(4)])


def display(sc, f, nm):
    """14-inch unit: flat dark face, a wide chamfer down to the glass, card slots on the right, twelve flush keys along the foot."""
    L = sc.labels; w, h = SCREEN; O = unit_outline(); a, b = (-.1580, -.1022, .1580, .1064), (-.1506, -.0936, .1506, .0957); zf, zg = .0038, -.0045
    sc.add('display', 'bezel', refine(bezel(O, rect_loop(a), .0070, .0006, .0069), .04).at(f, 0, 0, zf - .0070), 28); sc.add('display', 'bezel', frame_ramp(a, b, zf, zg, 9).at(f), 28)
    sc.add('display', 'gloss', plate(rect_loop(b, 5), .0004, 0).at(f, 0, 0, zg - .0004), 40); sc.move('screen_' + nm, f.sub(0, .0005, zg + .0002), [('screen_' + nm, quad(w, h))], sharp=None, kind='screen')
    for i in range(12):
        k = f.sub((i - 5.5) * .02432, -.1073, zf - .0006); sc.add('display', 'rubber', plate(rrect(.0146, .0096, .0016, 3), .0002, 0).at(k, 0, 0, .0006), 40); key(sc, f'key_{nm}_{i + 1}', k, .0132, .0083, 'key', .0020, .0012); L.icon(k, 0, 0, 'tri', .0044, 'w', lift=.0021); sc.lid(f'key_{nm}_{i + 1}', 1)
    t = np.linspace(0, PI, 21); lens = np.vstack([np.column_stack([.0480 * np.cos(t), .1098 + .0014 * np.sin(t)]), np.column_stack([-.0480 * np.cos(t), .1098 - .0092 * np.sin(t) ** 1.25])[1:-1]]); sc.add('display', 'bezel', refine(plate(cabin.ccw(lens), .0080, .0005), .03).at(f, 0, 0, zf - .0066), 40)      # blank badge
    for u, v, m in ((-.1523, .1085, 'black'), (-.1615, .1005, 'black'), (.1555, .1080, 'black'), (.1610, -.1066, 'steel')): sc.add('display', m, screw(.0021).at(f, u, v, zf - .0002), 40)
    sc.add('display', 'black', screw(.0019).at(f, -.1545, -.1168, .0028), 40)
    for v, on in ((.0520, 1), (.0180, nm == 'mfd')):
        sc.add('display', 'rubber', plate(rrect(.0042, .0256, .0012, 3), .0002, 0).at(f, .1650, v, zf), 40); sc.add('display', 'black', bezel(rrect(.0050, .0264, .0016, 3), rrect(.0036, .0250, .0010, 3), .0010, .0003).at(f, .1650, v, zf), 40)
        if on: sc.add('display', 'blue', plate(rrect(.0016, .0205, .0005, 2), .0006, .0002).at(f, .1650, v, zf + .0002), 40)


def strip(sc):
    """Narrow module between the displays: reversion button and altimeter setting knob."""
    L = sc.labels; f = STRIP; z = .0036; sc.add('strip', 'bezel', refine(plate(strip_outline(), .0100, .0006), .035).at(f, 0, 0, z - .0100), 40); p = f.sub(0, 0, z)
    for u in (-.0058, .0058): sc.add('strip', 'black', screw(.0021).at(p, u, .1084, 0), 40)
    sc.add('strip', 'rubber', box(.0226, .0006, .0004, .0001, 1).move(0, .1026, 0).at(p), 40); L.add(p, 0, .0935, 'DISPLAY\nBACKUP', .0027); b = p.sub(0, .0736, 0); sc.add('strip', 'black', revolve([(.0066, 0), (.0066, .0008), (.0060, .0014), (.0055, .0014), (.0054, .0002)], 32, cap=False).at(b), 40)
    sc.move('bt_backup', b, [('redlens', revolve([(.0052, 0), (.0052, .0020), (.0046, .0036), (.0030, .0046), (.0004, .0050)], 30))], kind='key'); L.add(p, 0, .0557, 'BARO', .0031); L.add(p, 0, .0512, 'PUSH STD', .0024)
    b = p.sub(0, .0372, 0); sc.add('strip', 'silver', revolve([(.0091, 0), (.0091, .0008), (.0086, .0013), (.0080, .0012), (.0078, .0002)], 44, cap=False).at(b), 40)
    sc.move('kn_baro', b, [('black2', revolve([(.0074, .0004), (.0074, .0100), (.0070, .0118), (.0060, .0126), (.0040, .0124), (.0004, .0121)], 72, (36, .028, 1, 1)))], kind='rotary')


# ---------------------------------------------------------------- switches
SW_X = {'bat2': -.4310, 'bat1': -.4179, 'alt1': -.4048, 'alt2': -.3917, 'strb': -.3766, 'land': -.3635, 'ice': -.3504, 'oxy': -.3202, 'ipon': -.3054, 'ipmode': -.2923, 'ipmax': -.2792, 'ipbk': -.2661, 'ipws': -.2530}


def switches(sc):
    """Slim module on the soft roll under the pilot's display: paddles in one dark channel, instrument light knob, checklist wheel. The place where
    the G7 has its probe heat switch is blank, because the G7+ heats the probe by itself."""
    L = sc.labels; f = SWITCH; W, H = .2480, .0300; X = {k: v - f.o[0] for k, v in SW_X.items()}; o = resample(cabin.ccw(round_poly([(-W / 2, -H / 2), (W / 2, -H / 2), (W / 2, H / 2), (-W / 2, H / 2)], [.0050, .0040, .0040, .0020], 5)), .010)
    x0, x1 = X['bat2'] - .0125, X['ipws'] + .0085; vc, hc = .0024, .0108; ch = rect_loop((x0, vc - hc / 2, x1, vc + hc / 2), 14)
    sc.add('switch', 'bezel', refine(bezel(o, ch, .0060, .0010, .0005), .03).at(f, 0, 0, -.0060), 40); sc.add('switch', 'black', refine(plate(inset(o, .0006), .0060, 0), .03).at(f, 0, 0, -.0118), 40); sc.add('switch', 'rubber', refine(plate(rect_loop((x0 - .001, vc - .0060, x1 + .001, vc + .0060), 5), .0004, 0), .03).at(f, 0, 0, -.0052), 40)
    vl, vg, vt = -.0066, -.0117, .0106; line = lambda a, b, v: L.rect(f, (a + b) / 2, v, b - a, .00036)
    def bracket(a, b, t, v, h, up):                            # line, word, line, with the ends turned up on the lower row
        w = len(t) * h * .47 + .0014; c = (a + b) / 2; L.add(f, c, v, t, h); line(a, c - w, v); line(c + w, b, v)
        if up: [L.rect(f, q, v + .0009, .00036, .0018) for q in (a, b)]
    names = dict(bat2='BAT 2', bat1='BAT 1', alt1='ALT 1', alt2='ALT 2', strb='STRB', land='LAND', ice='ICE', oxy='OXY', ipon='OFF', ipmode='NORM', ipmax='MAX', ipbk='BKUP', ipws='W/S')
    for k, t in names.items():
        q = f.sub(X[k], vc, -.0010); mk = box(.0060, .0004, .0013, .0001, 1).move(0, -.0051, .0009)
        sc.move('sw_' + k, q, [('paddle', prism([(-.0049, -.0034), (.0049, -.0034), (.0049, .0016), (0, .0009), (-.0049, .0016)], .0098, .0007, 2)), ('ivory', mk)], kind='momentary' if k in ('ipmax', 'ipws') else 'rocker'); L.add(f, X[k], vl, t, .0021)
    for a, b, t in (('bat2', 'alt2', 'ELECTRICAL'), ('strb', 'ice', 'LIGHTS'), ('ipon', 'ipws', 'ICE PROTECT')): bracket(X[a] - .0045, X[b] + .0045, t, vg, .0021, True)
    for a, b in (('bat2', 'alt2'), ('strb', 'ice')): bracket(X[a] - .0055, X[b] + .0055, 'ON', vt, .0019, False)
    for k in ('oxy', 'ipon', 'ipbk'): bracket(X[k] - .0052, X[k] + .0052, 'ON', vt, .0019, False)
    L.add(f, X['ipmode'], vt, 'HIGH', .0019)
    k = f.sub(-.2353 - f.o[0], .0034, 0); sc.add('switch', 'rubber', plate(circle(.0068, 30), .0003, 0).at(k), 40); sc.move('kn_inst', k, [('black2', revolve([(.0052, 0), (.0056, .0008), (.0055, .0114), (.0048, .0126), (.0004, .0126)], 40)), ('ivory', box(.0010, .0040, .0005, .0002, 1).move(0, .0028, .0126))], kind='rotary'); L.add(f, k.o[0] - f.o[0], -.0092, 'INST\nLIGHTS', .0021)
    k = f.sub(-.2172 - f.o[0], .0030, 0); sc.add('switch', 'rubber', plate(rrect(.0120, .0200, .0055, 7), .0004, 0).at(k), 40); wheel(sc, 'wh_check', k, .0095, .0062)
    a = np.linspace(1.75, 4.55, 18); sc.add('switch', 'steel', tube(np.column_stack([.0066 * np.cos(a), .0104 * np.sin(a), np.full(18, .0005)]), .0008, 6).at(k), 180); L.add(f, k.o[0] - f.o[0] - .0004, -.0108, 'CHECKLIST', .0019)


def wheel(sc, name, k, r, w, mat='black2'):
    n = 24; prof = [(.001, -w / 2), (r * .90, -w / 2), (r, -w / 2 + .0008), (r, w / 2 - .0008), (r * .90, w / 2), (.001, w / 2)]; m = revolve(prof, n * 4, (n, .10, 2, 3)).rot('Y', 90); sc.move(name, k.sub(0, 0, -r * .60), [(mat, m)], sharp=50, kind='wheel')


# ---------------------------------------------------------------- touch controllers and autopilot
def touch(sc):
    """Two controllers side by side in one satin silver tray that stands on the dash."""
    f = TOUCH; o = rrect(.3970, .1360, .0160, 10) + [-.0009, -.0010]
    rows = [(.0012, -.0076), (0, -.0068), (0, -.0012), (.0005, .0003), (.0054, .0046), (.0103, .0087), (.0110, .0092), (.0122, .0092), (.0126, .0086), (.0126, .0020)]
    q = [np.column_stack([inset(resample(o, .0060), e), np.full(len(resample(o, .0060)), z)]) for e, z in rows]; sc.add('touch', 'silver', cabin.orient_out(grid(np.array(q), cu=True), (0, 0, -.020)).at(f), 32)
    sc.add('touch', 'rubber', refine(plate(inset(o, .0105), .0060, 0), .05).at(f, 0, 0, -.0050), 40); mt = [np.column_stack([inset(o, e), np.full(len(o), z)]) for e, z in ((.0085, -.0068), (.0480, -.0140), (.0600, -.0400))]; sc.add('touch', 'black', refine((grid(np.array(mt[::-1]), cu=True) + ngon(mt[-1], flip=True)).at(f), .05), 40)      # mount, drawn in so it stays out of sight
    gx0, gy0, gx1, gy1 = -.0719, -.0372, .0565, .0398; hx0, hx1, hy1 = -.0809, .0668, .0469; zf, zg = .0080, .0010
    t = np.linspace(0, 1, 33); arc = np.column_stack([hx0 + (hx1 - hx0) * t, -.0408 - .0018 * t - .0100 * np.sin(PI * t) ** .85]); m_ = 9; up = np.linspace(0, 1, m_)
    hole = np.vstack([arc, np.column_stack([np.full(m_, hx1), arc[-1, 1] + (hy1 - arc[-1, 1]) * up])[1:], np.column_stack([hx1 + (hx0 - hx1) * up, np.full(m_, hy1)])[1:], np.column_stack([np.full(m_, hx0), hy1 + (arc[0, 1] - hy1) * up])[1:-1]])
    ramp = lambda a, b: grid(np.array([np.column_stack([a, np.full(len(a), zf)]), np.column_stack([b, np.full(len(b), zg)])])); seg = lambda p, q, n: np.array(p) + (np.array(q, float) - p) * np.linspace(0, 1, n)[:, None]
    sides = join([ramp(seg((hx1, arc[-1, 1]), (hx1, hy1), m_), seg((gx1, gy0), (gx1, gy1), m_)), ramp(seg((hx1, hy1), (hx0, hy1), m_), seg((gx1, gy1), (gx0, gy1), m_)), ramp(seg((hx0, hy1), (hx0, arc[0, 1]), m_), seg((gx0, gy1), (gx0, gy0), m_))])
    base = seg((gx0, gy0), (gx1, gy0), 33); rest = grid(np.array([np.column_stack([base + (arc - base) * k, np.full(33, zg + (zf - zg) * (1 - (1 - k) ** 1.7))]) for k in (0, .15, .35, .6, .8, 1)]))          # the scoop under the glass where a hand rests
    for i, u in enumerate(GTC_X):
        p = f.sub(u, -.0006, 0); n = i + 1; sc.add('touch', 'bezel', refine(bezel(resample(rrect(.1846, .1132, .0036, 4), .012), hole, .0060, .0008, .0059), .035).at(p, 0, 0, zf - .0060), 28)
        for m in (sides, rest): sc.add('touch', 'bezel', cabin.orient_to(m.copy().at(p), p.pt(0, 0, .5)), 28)
        sc.add('touch', 'rubber', tube(np.column_stack([arc, np.full(33, zf)]), .0005, 5).at(p), 180); sc.add('touch', 'gloss', plate(rect_loop((gx0, gy0, gx1, gy1), 5), .0004, 0).at(p, 0, 0, zg - .0004), 40)
        sc.move(f'screen_gtc{n}', p.sub(*GTC_AT, zg + .0002), [(f'screen_gtc{n}', quad(*GTC_SCREEN))], sharp=None, kind='screen')
        a = np.linspace(0, PI, 15); tab = np.vstack([np.column_stack([.0150 * np.cos(a), .0008 * np.sin(a)]), np.column_stack([-.0150 * np.cos(a), -.0034 * np.sin(a) ** 1.2])[1:-1]]); sc.add('touch', 'bezel', plate(cabin.ccw(tab), .0011, .0004).at(p, GTC_AT[0], .0535, zf - .0002), 40)
        for u_, v_ in ((-.0838, .0494), (.0838, .0494), (-.0838, -.0480), (.0838, -.0480)): sc.add('touch', 'black', screw(.0020).at(p, u_, v_, zf - .0002), 40)
        c = p.sub(.0780, 0, zf); sc.add('touch', 'green', revolve([(.0019, 0), (.0017, .0006), (.0002, .0009)], 16).at(p, .0710, .0456, zf), 60)
        k = c.sub(0, .0316, 0); sc.add('touch', 'silver', revolve([(.0087, 0), (.0087, .0008), (.0081, .0013), (.0074, .0010)], 40, cap=False).at(k), 40)
        sc.move(f'kn_gtc{n}_outer', k, [('black2', revolve([(.0077, .0004), (.0077, .0092), (.0072, .0100), (.0052, .0100)], 80, (20, .055, 0, 1), cap=False))], kind='rotary')
        sc.move(f'kn_gtc{n}_inner', k.sub(0, 0, .0098), [('black2', revolve([(.0056, 0), (.0056, .0128), (.0053, .0136), (.0046, .0140)], 60, (24, .030, 0, 1), cap=False)), ('bezel', revolve([(.0046, .0140), (.0030, .0136), (.0004, .0134)], 32))], kind='rotary')
        for j, v in enumerate((.0106, -.0023, -.0152)): key(sc, f'key_gtc{n}_{j + 1}', c.sub(0, v, -.0004), .0148, .0090, 'key', .0026, .0014); sc.add('touch', 'rubber', plate(rrect(.0160, .0102, .0018, 3), .0002, 0).at(c, 0, v, 0), 40); sc.labels.rect(c, 0, v, .0068, .0009, 'w', lift=.0024); sc.lid(f'key_gtc{n}_{j + 1}', 1)
        k = c.sub(0, -.0335, 0); sc.add('touch', 'silver', revolve([(.0062, 0), (.0062, .0007), (.0056, .0011), (.0050, .0008)], 32, cap=False).at(k), 40)
        sc.move(f'kn_gtc{n}_small', k, [('black2', revolve([(.0047, .0004), (.0047, .0104), (.0043, .0112)], 54, (18, .045, 0, 1), cap=False)), ('bezel', revolve([(.0043, .0112), (.0026, .0109), (.0004, .0108)], 28))], kind='rotary')


KEYS = {'apr': (-.0340, .0135), 'hdg': (-.0540, -.0170), 'nav': (-.0336, -.0170), 'ap': (-.0145, .0050), 'fd': (-.0140, -.0100), 'lvl': (.0016, .0050), 'flc': (.0400, .0120), 'vnv': (.0405, -.0030), 'vs': (.0415, -.0175), 'alt': (.0600, -.0175)}


def afcs(sc):
    L = sc.labels; f = AFCS; o = rrect(.1560, .0520, .0060, 6); sc.add('afcs', 'black', plate(o, .0100, .0016, 3).at(f, 0, 0, -.0100), 40); p = f
    for nm, u, v, t, tu, tv in (('kn_hdg', -.0550, .0076, 'HDG', -.0550, .0212), ('kn_alt', .0585, .0072, 'ALT SEL', .0575, .0212)):
        k = p.sub(u, v, 0); sc.add('afcs', 'silver', revolve([(.0094, 0), (.0094, .0008), (.0088, .0014), (.0080, .0010)], 44, cap=False).at(k), 40); hd = nm == 'kn_hdg'; r = .0072 if hd else .0078
        sc.move(nm, k, [('black2', revolve([(r * .96, .0004), (r, .0014), (r, .0118), (r * .98, .0126)], 144, (36, .035, 0, 2) if hd else (12, .10, 0, 2), cap=False)), ('black2', revolve([(r * .98, .0126), (r * .97, .0160), (r * .84, .0186), (r * .55, .0200), (.0004, .0203)], 44))], kind='rotary')
        L.add(p, tu, tv, t, .0034); L.add(p, u, v - .0130, 'PUSH SYNC', .0019)
    for k, (u, v) in KEYS.items():
        lv = k == 'lvl'; key(sc, 'key_' + k, p.sub(u, v, 0), .0142, .0106, 'blue' if lv else 'key', .0036, .0022); L.rect(p, u, v, .0100, .0060, 'k', lift=.0036) if lv else None; L.add(p, u, v, k.upper(), .0031, 'w', lift=.0039); sc.lid('key_' + k, 2 if lv else 1)
        if k == 'ap':
            for a, b, w, h in ((0, .0037, .0110, .0006), (0, -.0037, .0110, .0006), (-.0052, 0, .0006, .0074), (.0052, 0, .0006, .0074)): L.rect(p, u + a, v + b, w, h, 'w', lift=.0038)
            sc.lid('key_ap', 4)
    for u, v in ((-.0340, .0207), (-.0145, .0121), (-.0140, -.0030), (.0400, .0045)): L.icon(p, u, v, 'down', .0036, 'w')
    for u in (-.0247, .0106): L.rect(p, u, 0, .0009, .0470, 'w')
    sc.add('afcs', 'amber', revolve([(.0018, 0), (.0016, .0005), (.0002, .0008)], 16).at(p, -.0055, .0170, 0), 60)
    for u, v in ((-.0705, .0060), (.0725, .0010)): sc.add('afcs', 'rubber', plate(circle(.0014, 12), .0003, 0).at(p, u, v, 0))
    k = p.sub(.0243, -.0005, 0); sc.add('afcs', 'rubber', plate(rrect(.0098, .0270, .0030), .0004, 0).at(k)); wheel(sc, 'wh_pitch', k, .0140, .0074); L.add(p, .0152, .0128, 'DN', .0023); L.add(p, .0152, -.0138, 'UP', .0023); L.rect(p, .0152, -.0005, .0005, .0170, 'w'); L.icon(p, .0152, .0086, 'up', .0028, 'w'); L.icon(p, .0152, -.0096, 'down', .0028, 'w')
    # neck behind it: overhanging lip with two ports, then the open cubby between two legs
    sc.add('afcs', 'black2', refine(prism([(-.040, .640), (-.140, .640), (-.1755, .6045), (-.2065, .5535), (-.2110, .5440), (-.1868, .5335), (-.1730, .5110), (-.1560, .5000), (-.040, .5000)], .1560, .0045, 3), .03), 40)
    u = Frame((0, -.1776, .5180), (1, 0, 0), (0, -.523, .852)); [L.add(u, s * .0255, 0, 'USB-C', .0026) for s in (-1, 1)]
    for s in (-1, 1): sc.add('afcs', 'rubber', plate(rrect(.0180, .0110, .0010, 2), .0006, 0).at(u, s * .0430, 0, .0004)); sc.add('afcs', 'ivory', bezel(rrect(.0140, .0076, .0037, 7), rrect(.0106, .0042, .0020, 7), .0012, .0002).at(u, s * .0430, 0, .0008), 40); cabin.port(sc, u.sub(s * .0430, 0, .0008), 'usb')
    for s in (-1, 1): sc.add('afcs', 'black2', refine(prism([(-.040, .590), (-.150, .600), (-.2060, .5560), (-.2110, .5440), (-.1900, .5280), (-.2195, .4835), (-.2235, .4790), (-.2300, .4770), (-.2570, .4780), (-.2570, .4500), (-.1500, .3300), (-.040, .3300)], .0110, .0034, 3), .035).move(s * .0738), 40)
    sc.add('afcs', 'black2', refine(prism([(-.050, .510), (-.066, .510), (-.090, .4650), (-.1500, .4520), (-.2560, .4720), (-.2560, .4620), (-.1500, .4400), (-.050, .4400)], .1500, .0030, 2), .03), 40)


# ---------------------------------------------------------------- below the dash
def under(sc):
    L = sc.labels; f = Frame((-.2170, -.0949, .5080), (1, .034, 0), (0, -.26, 1)); sc.add('under', 'green', revolve([(.0042, 0), (.0040, .0010), (.0002, .0016)], 20).at(f, -.0300, 0, .0004), 60); L.add(f, .0050, 0, 'BRAKE RESET', .0040, lift=.0010)
    # parking brake: a silver tee on a short shaft, standing out of a shallow dish under the roll
    f = Frame((-.3100, -.0996, .5064), (1, .024, 0), (0, -.26, 1)); h = tube(np.array([(-.0300, 0, 0), (-.0255, 0, .0006), (-.0120, 0, .0014), (0, 0, .0017), (.0120, 0, .0014), (.0255, 0, .0006), (.0300, 0, 0)]), [.0030, .0046, .0060, .0064, .0060, .0046, .0030], 16, squash=.86).move(0, 0, .0160)
    sc.add('under', 'black2', ring(rrect(.0800, .0215, .0080, 6), .0007, .0004).at(f), 60); sc.add('under', 'black', revolve([(.0078, -.03), (.0078, .0014), (.0066, .0026), (.0050, .0026)], 24).at(f), 40)
    sc.move('hd_park', f, [('steel', tube(np.array([(0, 0, -.06), (0, 0, .0135)]), .0040, 14)), ('silver', h)], sharp=60, kind='pull'); L.add(f, 0, 0, 'PARKING BRAKE', .0023, 'k', lift=.0237); sc.lid('hd_park', 1)
    f = Frame((.1770, -.1492, .5605), (1, 0, 0), (0, .35, 1)); sc.add('under', 'redplate', plate(rrect(.0640, .0088, .0008, 2), .0006, 0).at(f, 0, 0, .0010), 40); L.add(f, 0, 0, 'FIRE EXTINGUISHER', .0040, lift=.0018)
    e = Frame((.1500, .060, .4700), (0, -1, 0), (0, 0, 1)); sc.add('under', 'red', revolve([(.012, .125), (.024, .118), (.0345, .100), (.0350, .0), (.0350, -.100), (.0320, -.112), (.001, -.114)][::-1], 32).at(e), 60)          # extinguisher
    sc.add('under', 'steel', revolve([(.011, .120), (.011, .150), (.013, .152), (.013, .168), (.001, .169)], 20).at(e), 40); sc.add('under', 'silver', join([box(.018, .012, .060, .004).move(0, .022, .150), tube(np.column_stack([.014 * np.cos(np.linspace(0, 2 * PI, 25))[:-1], np.full(24, .046), .165 + .014 * np.sin(np.linspace(0, 2 * PI, 25))[:-1]]), .0012, 6, closed=True)]).at(e), 40)
    # rudder pedals: black plates, a round pressing with curved slots at the toe, two windows, four holes along the heel
    def arc(r0, r1, a0, a1, n=9): t = np.radians(np.linspace(a0, a1, n)); return np.vstack([np.column_stack([r1 * np.cos(t), r1 * np.sin(t)]), np.column_stack([r0 * np.cos(t), r0 * np.sin(t)])[::-1]]) + [0, .0490]
    for s, a in ((-1, 'l'), (1, 'r')):
        for i, dx in ((1, -.0980), (2, .0980)):
            o = Frame((s * .2990 + dx, .2300, .4080), (1, 0, 0), (0, 0, 1)); hl = [circle(.0064, 14) + [u, -.0580] for u in (-.0488, -.0163, .0163, .0488)]
            for u in (-.0290, .0290): hl += [rrect(.0330, .0210, .0012, 2) + [u, -.0145], rrect(.0300, .0048, .0010, 2) + [u, .0085]]
            hl += [arc(.0300, .0352, *q) for q in ((-32, 24), (156, 212), (66, 114))]; pl = resample(cabin.ccw(round_poly([(-.0690, -.0920), (.0690, -.0920), (.0690, -.0450), (.0600, .0200), (.0500, .0920), (-.0500, .0920), (-.0600, .0200), (-.0690, -.0450)], [.012, .012, .05, .10, .016, .016, .10, .05], 6)), .012); V, T = cdt(pl, [cabin.ccw(h) for h in hl]); q = lambda z: np.column_stack([V, np.full(len(V), z)]); m = Mesh(q(.004), T, V[T].reshape(-1, 2))
            for lp in [pl] + [cabin.ccw(h) for h in hl]: m = m + grid(np.array([np.column_stack([lp, np.full(len(lp), z)]) for z in (.004, -.002)]), cu=True, flip=lp is pl)
            rg = [revolve([(r + .0018, .004), (r + .0009, .0052), (r - .0009, .0052), (r - .0018, .004)], 36, cap=False) for r in (.0405, .0215)]; m = join([m, box(.120, .010, .010, .002).move(0, -.0900, .001)] + [g.move(0, .0490, 0) for g in rg]).rot('X', -24).move(0, -.1932, -.0007)
            sc.move(f'pd_{a}{i}', o, [('bezel', m), ('black', join([box(.012, .14, .012, .003).move(d, -.066, -.006) for d in (-.045, .045)]))], kind='pedal')
    # ahead of the carpet: a black rudder tube in brass bearings, and an open well with return springs and brake lines
    def run(pts, r, mt, n=8): sc.add('under', mt, tube(spline(np.array(pts, float), 5) * m_, r, n), 60)
    for s in (-1, 1):
        m_ = np.array([s, 1, 1]); blk = lambda x, y, z, w, d, h, mt='black': sc.add('under', mt, box(w, d, h, .0015).move(s * x, y, z), 50)
        sc.add('under', 'rubber', cabin.orient_up(grid(np.array([[(s * x, y, .0022) for x in np.linspace(.070, .520, 6)] for y in (.166, .250, .340, .440)]))), 60); blk(.2050, .1450, .0016, .034, .050, .0020, 'rubber')
        sc.add('under', 'black', tube(np.array([(s * x, .158, .080) for x in np.linspace(.078, .446, 9)]), .0055, 14), 60)
        for x, y, w, h in ((.4540, .148, .012, .092), (.0800, .158, .010, .088), (.2640, .168, .014, .074)): blk(x, y, h / 2, w, .036, h)
        for x in (.4440, .0900): sc.add('under', 'gold', revolve([(.0004, 0), (.0066, .0004), (.0078, .0030), (.0078, .0100), (.0062, .0130), (.0004, .0132)], 18).at(Frame((s * x, .158, .080), (0, 1, 0), (0, 0, 1)), 0, 0, -.0066), 40)
        for x, y in ((.4540, .1290), (.2640, .1490)): sc.add('under', 'gold', revolve([(.0052, 0), (.0048, .0026), (.0004, .0032)], 6).at(Frame((s * x, y, .030), (1, 0, 0), (0, 0, 1))), 30)
        for px in (.2010, .3970):
            run([(px + .012, .2400, .1080), (px + .010, .2250, .0840), (px + .010, .2170, .0620)], .0046, 'red'); run([(px + .010, .2170, .0620), (px + .010, .2100, .0360), (px + .010, .2080, .0040)], .0030, 'black')
            e = px - .1080 if px > .3 else px - .0900; run([(e, .1720, .0880), (e - .004, .1730, .0960), (e - .016, .1730, .0980)], .0044, 'line'); run([(e, .1720, .0880), (e + .002, .1760, .1000)], .0046, 'line'); run([(e + .002, .1760, .1000), (e + .005, .1860, .1240)], .0034, 'gold')
            run([(e + .005, .1860, .1240), (e + .010, .1980, .1460), (e + .026, .2220, .1720), (px - .040, .2620, .1900)], .0028, 'black' if px > .3 else 'line')
        run([(.2730, .1730, .0980), (.2560, .1620, .0960), (.2380, .1580, .0900), (.2100, .1560, .0862)], .0014, 'ivory', 6)


# ---------------------------------------------------------------- side yokes
def yokes(sc):
    """Each yoke slides fore and aft in its slot and turns about the shaft. Gloss black grip with a soft pad, trim hat, red disconnect button."""
    import yoke as Y
    L = sc.labels; G = Y.grip(); hatp = [(.0083, -.0040), (.0083, .0030), (.0076, .0038), (.0068, .0042), (.0066, .0092), (.0076, .0100), (.0077, .0126), (.0071, .0136), (.0064, .0137), (.0060, .0130), (.0052, .0130), (.0048, .0124), (.0040, .0124), (.0036, .0118), (.0028, .0118), (.0024, .0113), (.0004, .0113)]
    ridge = np.array([.0306, -.0151, -.0210])
    for s, a in ((-1, 'l'), (1, 'r')):
        o = np.array(YOKE[s]); f = Frame(o, (1, 0, 0), (0, 0, 1)); W = lambda p: np.column_stack([p[:, 0] - o[0], p[:, 2] - o[2], -(p[:, 1] - o[1])]); mir = np.array([-s, 1, 1])                  # world to yoke axes: right, up, aft
        def loc_(m): q = Mesh(W(m.v * mir), m.f, m.uv, m.mi); return q.flip() if s > 0 else q
        def fr(p, n, r): n = n * mir; r = r * mir * (-s); r = r - n * r.dot(n); return Frame(p * mir, r, np.cross(n, r))                                       # frame on the grip, mirrored for the right seat
        raw = lambda m: Mesh(W(m.v), m.f, m.uv, m.mi); tube_ = refine(box(.0148, .1650, .0140, .0010, 2), .03).move(s * .4765, -.1880, .6145)                        # square satin tube that slides out of the dash
        neck = revolve([(.0176, -.014), (.0184, -.010), (.0184, .008), (.0176, .012)], 40, cap=False).at(Frame((s * .4765, -.2700, .6143), (1, 0, 0), (0, 0, 1)))
        sc.move('st_' + a, f, [('gloss', loc_(G['body'])), ('grip', loc_(G['pad'])), ('black2', raw(neck)), ('silver', raw(tube_))], sharp=62, kind='stick')
        g = Frame(np.array([s * .4765, -.2080, .6216]), (0, 1, 0) if s > 0 else (0, -1, 0), (-1, 0, 0) if s > 0 else (1, 0, 0)); L.rect(g, 0, 0, .0300, .0092, 'k', lift=.0002); L.add(g, 0, .0021, 'TRIM', .0024, lift=.0006); L.add(g, -.0095, -.0020, 'UP', .0020, lift=.0006); L.add(g, .0095, -.0020, 'DN', .0020, lift=.0006); sc.lid('st_' + a, 4)          # trim scale on the tube
        x_ = np.array([1.0, 0, 0]); sc.move('ht_trim_' + a, fr(Y.HAT, Y.UP, x_ * 1), [('black2', revolve(hatp, 44))], parent='st_' + a, sharp=50, kind='hat')
        sc.move('bt_apdisc_' + a, fr(Y.BUTTON, Y.AXIS, x_), [('red', revolve([(.0056, -.0060), (.0056, .0026), (.0050, .0036), (.0004, .0041)], 30))], parent='st_' + a, kind='key')
        q = Frame(np.array([-.4035, -.2838, .6990]) * mir, (-1, 0, 0), (0, 0, 1)); sc.move('bt_ptt_' + a, q, [('black', box(.0140, .0200, .0080, .0030, 3))], parent='st_' + a, kind='key')
        for t, p, h, sp in (('TRIM', (-.3893, -.2996, .7091), .0023, 0), ('AP DISC', (-.3822, -.3074, .7022), .0017, math.radians(62))): L.add(fr(np.array(p), Y.FLAT, ridge / np.linalg.norm(ridge)), 0, 0, t, h, spin=-s * sp, lift=.0006)
        sc.lid('st_' + a, 2)
