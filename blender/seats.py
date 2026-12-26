"""Seats: lofted shells with tufted channels, piping and belts. Front pair plus a 60/40 rear bench."""
import math
import numpy as np
from geo import *
import cabin
from panel import ring, stitches

SEAT_Z = .335          # cushion crown height
FRONT_Y = -.800        # front seat reference (hip line)
REAR_Y = -1.690


FX = .64                                  # half-width (fraction) that gets even sampling
_xf = np.linspace(FX, -FX, 73)
ANG = np.concatenate([np.linspace(-PI / 2, math.acos(FX ** 1.7), 34, endpoint=False), np.arccos(np.sign(_xf) * np.abs(_xf) ** 1.7),
                      np.linspace(math.acos(-(FX ** 1.7)), 3 * PI / 2, 35)[1:-1]])
NA = len(ANG); MID = 34 + 36                # column at the front centre


def col(xf):
    """Front column nearest to x = xf * half-width (positive = +x)."""
    return MID - int(round(xf / FX * 36)) if abs(xf) <= FX else (34 - int(round((abs(xf) - FX) / (1 - FX) * 16)) if xf > 0 else MID + 36 + int(round((abs(xf) - FX) / (1 - FX) * 16)))


def back_section(hw, dep, bol, chan, n_ch, wc, pillow=.0085, back_round=2.6, bw=.17):
    """Closed horizontal section, x across and y front-to-back (front = +y), starting mid-back."""
    c, s = np.cos(ANG), np.sin(ANG)
    x = hw * np.sign(c) * np.abs(c) ** (2 / 3.4); y = dep * np.where(s > 0, np.abs(s) ** (2 / 3.6), -np.abs(s) ** (2 / back_round))
    front = s > .05; q = np.abs(x) / hw
    y = y + front * bol * (np.exp(-((q - .80) / bw) ** 2) - .25)
    if n_ch and chan > 0:
        k = np.abs(x) < wc; u = (x / wc * .5 + .5) * n_ch; f = np.abs((u - np.floor(u)) * 2 - 1)
        y = y + front * k * chan * pillow * (1 - f ** 2.6) - front * k * chan * pillow * .55
    return np.column_stack([x, y])


def loft_back(sc, X, Y, Z, lean, H, head=True, w=1.0, n_ch=6, group='seats', name=None, wc=.60, shoulder=.232, base=.205, neck=.098, hh=.112, headh=.165):
    """Seat back with an integral headrest. Origin at the hinge line; returns surface sampler for belts."""
    hs = np.concatenate([np.linspace(-.02, H, 34), H + np.linspace(.010, headh, 20) if head else []]); rows = []; meta = []
    cl, sl = math.cos(lean), math.sin(lean)
    for h in hs:
        t = np.clip(h / H, 0, 1)
        hw = np.interp(t, [0, .25, .55, .80, .92, 1], [base, base + .012, shoulder, shoulder - .004, shoulder - .030, shoulder - .088]) * w
        dep = np.interp(t, [0, .15, .5, .85, 1], [.050, .056, .052, .044, .036]); bol = np.interp(t, [0, .12, .5, .8, .95, 1], [.030, .046, .040, .026, .008, 0])
        ch = smoothstep(.02, .10, t) * (1 - smoothstep(.86, .95, t))
        if h > H:
            q = (h - H) / headh
            hw = np.interp(q, [0, .12, .30, .62, .86, 1], [shoulder - .088, neck, neck + .010, hh, hh - .012, hh - .048]); dep = np.interp(q, [0, .12, .35, .7, .9, 1], [.036, .030, .040, .044, .036, .014]); bol = np.interp(q, [0, .3, .7, 1], [0, .006, .010, 0]); ch = 0
        curve = .020 * math.sin(np.clip(t, 0, 1) * PI) - .018 * (max(0, h - H) / headh) ** 1.2 * 0
        lum = .016 * math.exp(-((t - .28) / .2) ** 2)
        s = back_section(hw, dep, bol, ch, n_ch, hw * wc); y = s[:, 1] - curve + lum * (s[:, 1] > 0)
        # lean: rotate about x at the hinge
        rows.append(np.column_stack([X + s[:, 0], Y + y * cl - h * sl + (.050 if False else 0), Z + h * cl + y * sl])); meta.append((h, hw, dep))
    P = np.array(rows)
    return P


def split_loft(P, col_mask, flip=False):
    """Two meshes from one closed loft: columns in the mask, and the rest."""
    m = grid(P, cu=True, flip=flip); R, C = P.shape[:2]; F = []; k = 0; uv = m.uv.reshape(-1, 4, 2); a, b = [], []
    for i, f in enumerate(m.f): (a if col_mask[i % C] else b).append(i)
    pick = lambda ids: Mesh(m.v, [m.f[i] for i in ids], uv[ids].reshape(-1, 2))
    return clean(pick(a)), clean(pick(b))


def clean(m):
    u = sorted({i for f in m.f for i in f}); r = {a: b for b, a in enumerate(u)}; return Mesh(m.v[u], [tuple(r[i] for i in f) for f in m.f], m.uv, m.mi)


def cushion(X, Y0, Y1, Z, hw, thick, bol, n_ch, wc=.60, front_drop=.030, rows=34, w_taper=.93):
    """Seat cushion loft from the back (Y0) to the front edge (Y1)."""
    out = []
    ys = np.linspace(0, 1, rows)
    for t in ys:
        e = min(1, min(t / .10, (1 - t) / .13)); r = math.sqrt(max(0, 1 - (1 - e) ** 2)); r = .30 + .70 * r
        W = hw * np.interp(t, [0, .5, 1], [w_taper, 1, .97]) * (.90 + .10 * r); s = back_section(W, thick * r, bol * np.interp(t, [0, .3, .8, 1], [.9, 1, .7, .2]), smoothstep(.10, .2, t) * (1 - smoothstep(.80, .92, t)), n_ch, W * wc, back_round=3.6)
        y = Y0 + (Y1 - Y0) * t; z = Z - thick + s[:, 1] - front_drop * smoothstep(.62, 1.0, t) + .018 * smoothstep(.45, .85, t) - .012 * smoothstep(.35, 0, t)
        out.append(np.column_stack([X + s[:, 0], np.full(NA, y), z]))
    return np.array(out)


def piping(P, xf, R0=2, R1=-3, r=.0021, push=.0012):
    """Cord along a constant column of a loft."""
    c = col(xf); line = P[R0:R1, c]; mid = P[R0:R1].mean(1); d = line - mid; d /= np.linalg.norm(d, axis=1, keepdims=True)
    return tube(resample(line + d * push, .012, False), r, 7)


def seat_parts(P, wc_cols, N):
    a = np.linspace(-PI / 2, 3 * PI / 2, N, endpoint=False); front = np.sin(a) > .05
    return front


def front_seat(sc, s):
    X = s * .305; Z = SEAT_Z
    # base pedestal
    sc.add('seats', 'black2', refine(box(.36, .40, .16, .02, 3), .05).move(X, FRONT_Y + .045, .100), 40)
    sc.add('seats', 'spruce', refine(box(.44, .46, .070, .025, 4), .05).move(X, FRONT_Y + .055, .205), 50)
    C = cushion(X, FRONT_Y - .175, FRONT_Y + .335, Z, .246, .068, .034, 6); body = grid(C, cu=True) + ngon(C[0], True) + ngon(C[-1]); sc.add('seats', 'cognac', cabin.orient_out(body, tuple(C.reshape(-1, 3).mean(0))), 180)
    for f in (.615, -.615): sc.add('seats', 'oat', piping(C, f, 3, -3, r=.0024), 180)
    lean = math.radians(15); H = .580
    P = loft_back(sc, X, FRONT_Y - .185, Z - .055, lean, H); Q = grid(P, cu=True) + ngon(P[0], True) + ngon(P[-1])
    sc.add('seats', 'cognac', cabin.orient_out(Q, tuple(P.reshape(-1, 3).mean(0))), 180)
    for f in (.615, -.615): sc.add('seats', 'oat', piping(P, f, 2, 32, r=.0024), 180)
    # hard shell, map pocket and grab strap on the back face
    cols = np.arange(-20, 21) % NA; ctr = P[3:33].mean(1, keepdims=True); S = P[3:33][:, cols]; d = S - ctr; d /= np.linalg.norm(d, axis=2, keepdims=True); sh = S + d * .0045
    sc.add('seats', 'spruce', cabin.orient_out(grid(sh), tuple(P.reshape(-1, 3).mean(0))), 180); loop = np.vstack([sh[:, 0], sh[-1, 1:], sh[::-1][1:, -1], sh[0, ::-1][1:-1]]); sc.add('seats', 'brass', tube(resample(loop, .012), .0012, 6, closed=True), 180)
    pk = S[2:15, 7:34] + d[2:15, 7:34] * (.012 + .012 * np.sin(np.linspace(0, PI, 13))[:, None, None]); sc.add('seats', 'cognac', cabin.orient_out(grid(pk), tuple(P.reshape(-1, 3).mean(0))), 180); sc.add('seats', 'oat', tube(resample(pk[-1], .01, False), .0020, 7), 180)
    # recline lever and fore-aft bar
    sc.add('seats', 'steel', tube(np.array([(X - s * .10, FRONT_Y + .325, .175), (X - s * .10, FRONT_Y + .345, .165), (X + s * .10, FRONT_Y + .345, .165), (X + s * .10, FRONT_Y + .325, .175)]), .0055, 10), 60)
    sc.add('seats', 'black', box(.014, .075, .022, .006).move(X + s * .232, FRONT_Y - .125, .285), 40)
    harness(sc, X, P, C)


def along(P, col, r0, r1, lift, n=26):
    ctr = P.mean(1); idx = np.linspace(r0, r1, n); c = col % P.shape[1]
    line = np.array([np.interp(idx, np.arange(len(P)), P[:, c, k]) for k in range(3)]).T; m = np.array([np.interp(idx, np.arange(len(P)), ctr[:, k]) for k in range(3)]).T
    d = line - m; d /= np.linalg.norm(d, axis=1, keepdims=True); return line + d * lift, d


def harness(sc, X, P, C):
    """4-point: two shoulder straps to a central buckle, two lap straps."""
    bk = np.array([X, FRONT_Y + .010, SEAT_Z + .043])
    for s in (-1, 1):
        # out of a slot below the headrest, down the back rest, round to the buckle
        up, d = along(P, col(s * .43), 31.2, 9, .0085, 26); tail = up[-1]
        slot = np.array([up[0] - d[0] * .016 + [0, 0, .004], up[0] - d[0] * .002 + [0, 0, .002]])
        end = spline(np.vstack([tail, tail * .55 + (bk + [s * .016, -.055, .062]) * .45, bk + [s * .014, -.018, .012]]), 9)[1:]
        path = resample(np.vstack([slot, up, end]), .012, False); path[1:-1] = (path[:-2] + 2 * path[1:-1] + path[2:]) / 4
        sc.add('belts', 'web', ribbon(path, (1, 0, 0), .046, .0022), 60)
        g = Frame(up[0] - d[0] * .0075, (1, 0, 0), np.cross(d[0], (1, 0, 0))); sc.add('belts', 'black', bezel(rrect(.066, .020, .009), rrect(.052, .009, .004), .0045, .0014, -.006).at(g), 40)
        j = Frame(up[13] + d[13] * .0014, (1, 0, 0), np.cross(d[13], (1, 0, 0))); sc.add('belts', 'steel', plate(rrect(.056, .026, .005), .0030, .0012).at(j), 40); sc.add('belts', 'web', plate(rrect(.046, .008, .001), .0006, 0).at(j, 0, 0, .0030), 40)
        # lap strap
        side = np.array([X + s * .225, FRONT_Y - .135, SEAT_Z - .035]); mid = np.array([X + s * .150, FRONT_Y - .060, SEAT_Z + .038])
        lp = spline(np.vstack([side, mid, bk + [s * .045, -.004, .006], bk + [s * .020, 0, .002]]), 8); sc.add('belts', 'web', ribbon(resample(lp, .012, False), np.array([0, .75, -.6]), .046, .0022), 60)
    b = Frame(bk, (1, 0, 0), (0, .80, .30)); sc.add('belts', 'black', plate(rrect(.056, .056, .014, 6), .015, .004, 3).at(b, 0, 0, -.004), 40); sc.add('belts', 'red', plate(rrect(.022, .016, .004), .0030, .0010).at(b, 0, 0, .0105), 40)


def rear(sc):
    Z = SEAT_Z - .010; lean = math.radians(20)
    sc.add('seats', 'spruce', refine(box(1.03, .42, .22, .02, 3), .05).move(0, REAR_Y + .035, .120), 40)
    C = cushion(0, REAR_Y - .200, REAR_Y + .290, Z, .520, .070, .020, 14, wc=.62, w_taper=.955); sc.add('seats', 'cognac', cabin.orient_out(grid(C, cu=True) + ngon(C[0], True) + ngon(C[-1]), tuple(C.reshape(-1, 3).mean(0))), 180)
    # backs hinge forward: 60 % on the left, 40 % on the right
    for nm, X, w, n, hx in (('bk_rear_l', -.199, 1.40, 8, (-.165, .145)), ('bk_rear_r', .313, .905, 5, (.0,))):
        hinge = Frame((X, REAR_Y - .195, Z - .045), (1, 0, 0), (0, 0, 1)); base = .216 if nm[-1] == 'l' else .218
        P = loft_back(sc, 0, 0, 0, lean, .500, head=False, w=w, n_ch=n, wc=.61, shoulder=.214, base=.214)
        tc = tuple(P.reshape(-1, 3).mean(0)); parts = [('cognac', cabin.orient_out(grid(P, cu=True) + ngon(P[0], True) + ngon(P[-1]), tc))]
        for xf in (.62, -.62): parts.append(('oat', piping(P, xf, 2, -4, r=.0024)))
        for h in (hx if nm[-1] == 'l' else (0,)):
            pad = []
            for t in np.linspace(0, 1, 18):
                e = math.sqrt(max(0, 1 - abs(2 * t - 1) ** 3.0)); e = max(e, .22); g = back_section(.112 * (.80 + .20 * e), .040 * e, .008 * e, 0, 0, .1); hh = .540 + .128 * t
                pad.append(np.column_stack([h + g[:, 0], g[:, 1] * math.cos(lean) - hh * math.sin(lean) + .012, hh * math.cos(lean) + g[:, 1] * math.sin(lean)]))
            pad = np.array(pad); tq = tuple(pad.reshape(-1, 3).mean(0))
            parts.append(('cognac', cabin.orient_out(grid(pad, cu=True) + ngon(pad[0], True) + ngon(pad[-1]), tq)))
            for xf in (.60, -.60): parts.append(('oat', piping(pad, xf, 1, -1, .0018)))
            for u in (-.045, .045): parts.append(('steel', tube(np.array([(h + u, -z * math.sin(lean) + .004, z * math.cos(lean)) for z in (.470, .560)]), .0052, 12)))
        # blender axes -> frame axes (u=x, v=z, w=-y)
        conv = lambda m: Mesh(np.column_stack([m.v[:, 0], m.v[:, 2], -m.v[:, 1]]), m.f, m.uv, m.mi)
        sc.move(nm, hinge, [(a, conv(b)) for a, b in parts], sharp=180, kind='fold')
        # release loop
        sc.add('belts', 'red', ribbon(spline([(X + (.18 if nm[-1] == 'l' else .12), REAR_Y - .455, .820), (X + (.18 if nm[-1] == 'l' else .12), REAR_Y - .470, .845), (X + (.18 if nm[-1] == 'l' else .12), REAR_Y - .485, .820)], 6), (1, 0, 0), .018, .0016), 60) if False else None
    # 3-point belts and buckles: seat centre, side of the shoulder strap, then x of guide, chest, ribs, buckle and lap belt points
    for x, s, ax, cx, rx, hx, lx in ((-.405, -1, -.470, -.448, -.398, -.272, (-.520, -.478, -.392)), (-.085, 1, .080, .015, -.065, -.220, (.100, .035, -.085)), (.315, 1, .480, .415, .335, .150, (.500, .435, .315))):
        a = np.array([ax, REAR_Y - .420, Z + .470]); hip = np.array([hx, REAR_Y - .080, Z + .010]); m1 = np.array([cx, REAR_Y - .260, Z + .400]); m2 = np.array([rx, REAR_Y - .130, Z + .220])
        sc.add('belts', 'web', ribbon(resample(spline([a + [0, -.03, .02], a, m1, m2, hip + [0, .012, .035]], 9), .013, False), (1, 0, .15 * s), .046, .0022), 60)
        sc.add('belts', 'web', ribbon(resample(spline([(lx[0], REAR_Y - .165, Z - .010), (lx[1], REAR_Y - .050, Z + .020), (lx[2], REAR_Y + .000, Z + .026), hip + [0, .030, .020]], 9), .013, False), (0, .8, -.4), .046, .0022), 60)
        gd = a + [0, -.004, .012]; sc.add('belts', 'black', box(.066, .016, .020, .006, 3).move(*gd), 40)
        if abs(x) > .2: sc.add('belts', 'web', ribbon(resample(spline([gd, gd + [s * .05, -.045, .0], gd + [s * .085, -.09, -.05]], 6), .013, False), (1, .4, 0), .046, .0022), 60)
        else: sc.add('belts', 'web', ribbon(resample(spline([gd, gd + [0, -.07, .02], gd + [0, -.20, -.13], gd + [0, -.24, -.45]], 6), .013, False), (1, 0, 0), .046, .0022), 60)
        b = Frame(hip + [0, .035, .030], (1, 0, 0), (0, .9, .45)); sc.add('belts', 'black', plate(rrect(.034, .054, .008), .014, .004, 3).at(b), 40); sc.add('belts', 'red', plate(rrect(.024, .014, .004), .003, .001).at(b, 0, .012, .0135), 40)


def build(sc):
    for s in (-1, 1): front_seat(sc, s)
    rear(sc)
