"""Geometry helpers for the flight deck. Everything is generated from numbers: no imported meshes.

Blender axes: +X right wing, +Y nose, +Z up, metres. Origin: cabin centreline, display face, floor.
"""
import math
import numpy as np
import bpy, bmesh
from mathutils import Matrix, Vector
from mathutils.geometry import delaunay_2d_cdt

PI = math.pi


# ---------------------------------------------------------------- frames
class Frame:
    """A plate in space: u to the viewer's right, v up the plate, w out of it towards the viewer."""

    def __init__(self, o, right, up):
        self.o = np.array(o, float)
        self.r = np.array(right, float); self.r /= np.linalg.norm(self.r)
        u = np.array(up, float); u -= self.r * u.dot(self.r); self.u = u / np.linalg.norm(u)
        self.n = np.cross(self.r, self.u)

    @staticmethod
    def tilt(o, deg):
        """Faces aft; the top leans forward by deg from vertical (90 = flat, facing up)."""
        a = math.radians(deg)
        return Frame(o, (1, 0, 0), (0, math.sin(a), math.cos(a)))

    def pt(self, u=0, v=0, w=0):
        return self.o + self.r * u + self.u * v + self.n * w

    def pts(self, a):
        a = np.asarray(a, float)
        return self.o + a[..., 0:1] * self.r + a[..., 1:2] * self.u + a[..., 2:3] * self.n

    def sub(self, u=0, v=0, w=0, spin=0.0, pitch=0.0):
        s, c = math.sin(spin), math.cos(spin)
        r = self.r * c + self.u * s
        up = -self.r * s + self.u * c
        if pitch:
            sp, cp = math.sin(pitch), math.cos(pitch)
            n = np.cross(r, up)
            up = up * cp + n * sp
        return Frame(self.pt(u, v, w), r, up)

    @property
    def matrix(self):
        m = np.eye(4); m[:3, 0] = self.r; m[:3, 1] = self.u; m[:3, 2] = self.n; m[:3, 3] = self.o
        return Matrix(m.tolist())


# ---------------------------------------------------------------- mesh container
class Mesh:
    def __init__(self, v=None, f=None, uv=None, mi=None):
        self.v = np.zeros((0, 3)) if v is None else np.asarray(v, float)
        self.f = [] if f is None else [tuple(int(i) for i in x) for x in f]
        n = sum(len(x) for x in self.f)
        self.uv = np.zeros((n, 2)) if uv is None else np.asarray(uv, float).reshape(-1, 2)
        self.mi = [0] * len(self.f) if mi is None else list(mi)
        assert len(self.uv) == n, (len(self.uv), n)

    def __add__(self, o):
        k = len(self.v)
        return Mesh(np.vstack([self.v, o.v]), self.f + [tuple(i + k for i in x) for x in o.f],
                    np.vstack([self.uv, o.uv]), self.mi + o.mi)

    def mat(self, i):
        self.mi = [i] * len(self.f); return self

    def flip(self):
        out, k = [], 0
        for x in self.f:
            n = len(x); out.append(self.uv[k:k + n][::-1]); k += n
        self.uv = np.vstack(out) if out else self.uv
        self.f = [x[::-1] for x in self.f]
        return self

    def at(self, fr, u=0, v=0, w=0):
        self.v = fr.pts(self.v + np.array([u, v, w])); return self

    def move(self, x=0, y=0, z=0):
        self.v = self.v + np.array([x, y, z]); return self

    def scale(self, x=1, y=1, z=1):
        self.v = self.v * np.array([x, y, z])
        if x * y * z < 0: self.flip()
        return self

    def rot(self, axis, deg):
        m = np.array(Matrix.Rotation(math.radians(deg), 3, axis)); self.v = self.v @ m.T; return self

    def copy(self):
        return Mesh(self.v.copy(), list(self.f), self.uv.copy(), list(self.mi))

    def boxuv(self, s=1.0):
        """World-scale box projection, so leather grain and wood keep their size on any part."""
        k = 0; uv = np.zeros_like(self.uv)
        for x in self.f:
            p = self.v[list(x)]
            n = np.cross(p[1] - p[0], p[2] - p[0]) if len(x) == 3 else np.cross(p[2] - p[0], p[3] - p[1])
            a = int(np.argmax(np.abs(n)))
            uv[k:k + len(x)] = (p[:, [1, 2]] if a == 0 else p[:, [0, 2]] if a == 1 else p[:, [0, 1]]) * s
            k += len(x)
        self.uv = uv; return self


def join(ms):
    ms = [m for m in ms if m is not None and len(m.f)]
    out = ms[0].copy()
    for m in ms[1:]: out = out + m
    return out


# ---------------------------------------------------------------- surfaces
def grid(P, cu=False, cv=False, flip=False, scale=1.0):
    """Quad surface from an (rows, cols, 3) array. Front side = d/dcol x d/drow."""
    P = np.asarray(P, float); R, C = P.shape[:2]
    idx = np.arange(R * C).reshape(R, C)
    rows, cols = (R if cv else R - 1), (C if cu else C - 1)
    r0 = np.arange(rows); c0 = np.arange(cols); r1 = (r0 + 1) % R; c1 = (c0 + 1) % C
    f = np.stack([idx[np.ix_(r0, c0)], idx[np.ix_(r0, c1)], idx[np.ix_(r1, c1)], idx[np.ix_(r1, c0)]], -1).reshape(-1, 4)
    Pu = np.concatenate([P, P[:, :1]], 1) if cu else P
    Pv = np.concatenate([P, P[:1]], 0) if cv else P
    U = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Pu, axis=1), axis=2).mean(0))]) * scale
    V = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Pv, axis=0), axis=2).mean(1))]) * scale
    a, b = np.meshgrid(c0, r0)
    uv = np.stack([np.stack([U[a], V[b]], -1), np.stack([U[a + 1], V[b]], -1),
                   np.stack([U[a + 1], V[b + 1]], -1), np.stack([U[a], V[b + 1]], -1)], 2).reshape(-1, 2)
    m = Mesh(P.reshape(-1, 3), f, uv)
    return m.flip() if flip else m


def ngon(ring, flip=False):
    ring = np.asarray(ring, float)
    m = Mesh(ring, [tuple(range(len(ring)))], ring[:, :2])
    return m.flip() if flip else m


def rrect(w, h, r, n=6):
    """Rounded rectangle outline, counter-clockwise. r may be one radius or four (tr, tl, bl, br)."""
    rs = [r] * 4 if np.isscalar(r) else list(r)
    out = []
    for (sx, sy, a0), rr in zip([(1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)], rs):
        rr = max(rr, 1e-5)
        cx, cy = sx * (w / 2 - rr), sy * (h / 2 - rr)
        for k in range(n + 1):
            a = math.radians(a0 + 90 * k / n)
            out.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return np.array(out)


def circle(r, n=32, r2=None):
    a = np.arange(n) * 2 * PI / n
    return np.stack([r * np.cos(a), (r2 or r) * np.sin(a)], 1)


def round_poly(pts, radii, n=8):
    """Rounds the corners of a closed polygon with quadratic curves."""
    pts = [np.array(p, float) for p in pts]; N = len(pts)
    if np.isscalar(radii): radii = [radii] * N
    out = []
    for i in range(N):
        a, p, b = pts[i - 1], pts[i], pts[(i + 1) % N]
        da, db = a - p, b - p; la, lb = np.linalg.norm(da), np.linalg.norm(db)
        r = min(radii[i], la * .49, lb * .49)
        s, e = p + da / la * r, p + db / lb * r
        for k in range(n + 1):
            t = k / n; out.append((1 - t) ** 2 * s + 2 * t * (1 - t) * p + t * t * e)
    return np.array(out)


def resample(pts, step, closed=True):
    pts = np.asarray(pts, float)
    P = np.vstack([pts, pts[:1]]) if closed else pts
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    keep = np.concatenate([[True], np.diff(d) > 1e-9]); d, P = d[keep], P[keep]
    n = max(8 if closed else 2, int(round(d[-1] / step)))
    s = np.linspace(0, d[-1], n + 1)
    q = np.stack([np.interp(s, d, P[:, k]) for k in range(P.shape[1])], 1)
    return q[:-1] if closed else q


def spline(pts, n=24, closed=False):
    """Catmull-Rom (centripetal) through points."""
    P = np.asarray(pts, float); N = len(P); out = []
    segs = N if closed else N - 1
    for i in range(segs):
        p0 = P[(i - 1) % N] if closed or i > 0 else 2 * P[0] - P[1]
        p1, p2 = P[i], P[(i + 1) % N]
        p3 = P[(i + 2) % N] if closed or i + 2 < N else 2 * P[-1] - P[-2]
        t0 = 0; t1 = t0 + max(np.linalg.norm(p1 - p0), 1e-6) ** .5
        t2 = t1 + max(np.linalg.norm(p2 - p1), 1e-6) ** .5; t3 = t2 + max(np.linalg.norm(p3 - p2), 1e-6) ** .5
        for k in range(n):
            t = t1 + (t2 - t1) * k / n
            a1 = (t1 - t) / (t1 - t0) * p0 + (t - t0) / (t1 - t0) * p1
            a2 = (t2 - t) / (t2 - t1) * p1 + (t - t1) / (t2 - t1) * p2
            a3 = (t3 - t) / (t3 - t2) * p2 + (t - t2) / (t3 - t2) * p3
            b1 = (t2 - t) / (t2 - t0) * a1 + (t - t0) / (t2 - t0) * a2
            b2 = (t3 - t) / (t3 - t1) * a2 + (t - t1) / (t3 - t1) * a3
            out.append((t2 - t) / (t2 - t1) * b1 + (t - t1) / (t2 - t1) * b2)
    if not closed: out.append(P[-1])
    return np.array(out)


def inset(o, d):
    """Moves an outline inwards by d (counter-clockwise outlines)."""
    o = np.asarray(o, float)
    e = np.roll(o, -1, 0) - o; ln = np.linalg.norm(e, axis=1, keepdims=True); ln[ln < 1e-9] = 1
    n = np.stack([-e[:, 1], e[:, 0]], 1) / ln
    m = n + np.roll(n, 1, 0); q = np.einsum('ij,ij->i', m, n)[:, None]
    q[np.abs(q) < .35] = .35
    return o + m / q * (d if np.isscalar(d) or np.ndim(d) == 0 else np.asarray(d)[:, None])


def plate(outline, depth, bevel=0.0, segs=3, back=False, dish=0.0):
    """Solid plate with a rounded front edge. Lies in XY, front faces +Z, back sits at z = 0."""
    o = np.asarray(outline, float); rings = [(o, 0.0), (o, depth - bevel)]
    if bevel > 0:
        for k in range(1, segs + 1):
            a = PI / 2 * k / segs
            rings.append((inset(o, bevel * (1 - math.cos(a))), depth - bevel + bevel * math.sin(a)))
    P = np.array([np.column_stack([q, np.full(len(q), z)]) for q, z in rings])
    m = grid(P, cu=True)
    last = P[-1].copy()
    if dish:
        c = last.mean(0); mid = c + (last - c) * .82; mid[:, 2] -= dish * .0
        inner = c + (last - c) * .72; inner[:, 2] -= dish
        m = m + grid(np.array([last, mid, inner]), cu=True) + ngon(inner)
    else:
        m = m + ngon(last)
    if back: m = m + ngon(P[0], flip=True)
    return m


def cdt(outer, holes=(), step=None, lines=(), pad=.45):
    """Triangulates a 2D region with holes. Returns points, triangles."""
    loops = [np.asarray(outer, float)] + [np.asarray(h, float) for h in holes]
    pts, edges = [], []
    for lp in loops:
        k = len(pts); n = len(lp); pts += [tuple(p) for p in lp]; edges += [(k + i, k + (i + 1) % n) for i in range(n)]
    for ln in lines:
        k = len(pts); pts += [tuple(p) for p in ln]; edges += [(k + i, k + i + 1) for i in range(len(ln) - 1)]
    if step:
        o = loops[0]; lo, hi = o.min(0), o.max(0)
        sx, sy = (step, step) if np.isscalar(step) else step
        gx = np.arange(lo[0] + sx / 2, hi[0], sx); gy = np.arange(lo[1] + sy / 2, hi[1], sy)
        G = np.stack(np.meshgrid(gx, gy), -1).reshape(-1, 2); G[:, 0] += (np.round((G[:, 1] - lo[1]) / sy) % 2) * sx * .5
        ok = inside(G, loops[0])
        for h in loops[1:]: ok &= ~inside(G, h)
        G = G[ok]
        B = np.vstack(loops + [np.asarray(l, float) for l in lines])
        if len(G):
            d = np.full(len(G), 9e9)
            for i in range(0, len(B), 400):
                q = (G[:, None] - B[None, i:i + 400]) / np.array([sx, sy]); d = np.minimum(d, np.sqrt((q ** 2).sum(2)).min(1))
            pts += [tuple(p) for p in G[d > pad]]
    v, _, tri, *_ = delaunay_2d_cdt([Vector(p) for p in pts], edges, [], 0, 1e-7)
    V = np.array([tuple(p) for p in v]); T = np.array([tuple(t) for t in tri])
    c = V[T].mean(1); ok = inside(c, loops[0])
    for h in loops[1:]: ok &= ~inside(c, h)
    T = T[ok]
    a = V[T]; s = (a[:, 1, 0] - a[:, 0, 0]) * (a[:, 2, 1] - a[:, 0, 1]) - (a[:, 1, 1] - a[:, 0, 1]) * (a[:, 2, 0] - a[:, 0, 0])
    T[s < 0] = T[s < 0][:, ::-1]
    return V, T[np.abs(s) > 1e-12]


def inside(P, poly):
    P = np.asarray(P, float); x, y = P[:, 0], P[:, 1]; poly = np.asarray(poly, float)
    x0, y0 = poly[:, 0], poly[:, 1]; x1, y1 = np.roll(x0, -1), np.roll(y0, -1)
    out = np.zeros(len(P), bool)
    for a, b, c, d in zip(x0, y0, x1, y1):
        if b == d: continue
        m = (b > y) != (d > y); out ^= m & (x < (c - a) * (y - b) / (d - b) + a)
    return out


def surface(outer, holes, step, fn, lines=(), flip=False, uv=None):
    V, T = cdt(outer, holes, step, lines); P = fn(V[:, 0], V[:, 1])
    U = V if uv is None else uv(V)
    m = Mesh(P, T, U[T].reshape(-1, 2))
    return m.flip() if flip else m


def bezel(outer, hole, depth, bevel=.0008, lip=0.0):
    """Flat frame with one opening: front face, outer wall and inner wall."""
    V, T = cdt(inset(outer, bevel), [hole])
    P = np.column_stack([V, np.full(len(V), depth)])
    m = Mesh(P, T, V[T].reshape(-1, 2))
    o = np.asarray(outer); oi = inset(outer, bevel)
    z = lambda q, h: np.column_stack([q, np.full(len(q), h)])
    m = m + grid(np.array([z(o, 0), z(o, depth - bevel), z(oi, depth)]), cu=True)
    h = np.asarray(hole)
    m = m + grid(np.array([z(h, depth), z(h, lip)]), cu=True)
    return m


def revolve(prof, n=32, flute=None, start=0.0, sweep=2 * PI, cap=None):
    """Turns a profile [(radius, z), ...] about Z. flute = (count, depth, first row, last row)."""
    prof = np.asarray(prof, float); full = abs(sweep - 2 * PI) < 1e-6
    a = start + np.arange(n + (0 if full else 1)) * sweep / n
    P = np.zeros((len(prof), len(a), 3))
    for i, (r, z) in enumerate(prof):
        rr = np.full(len(a), r)
        if flute and flute[2] <= i <= flute[3]: rr = r * (1 - flute[1] * (.5 - .5 * np.cos(a * flute[0])))
        P[i] = np.stack([rr * np.cos(a), rr * np.sin(a), np.full(len(a), z)], 1)
    m = grid(P, cu=full)
    if cap is None: cap = prof[-1, 1] >= prof[:, 1].max() - 1e-9      # solid knobs get a top, rings stay open
    if full and cap and prof[-1, 0] > 1e-6: m = m + ngon(P[-1])
    return m


def knob(r, h, flutes=20, fr=.9, top=.12, n=None, depth=.10):
    """Machined knob, base at z = 0."""
    n = n or flutes * 4
    e = min(r * top, h * .3)
    prof = [(r * fr, 0), (r, h * .10), (r, h - e), (r - e * .3, h - e * .3), (r - e, h), (r * .62, h), (r * .58, h - .0004)]
    return revolve(prof, n, (flutes, depth, 1, 2), cap=True)


def tube(path, r, n=10, closed=False, caps=True, squash=1.0, up=None):
    """Round or squashed tube along a path; r may vary along it."""
    P = np.asarray(path, float); N = len(P)
    R = np.full(N, r) if np.isscalar(r) else np.asarray(r, float)
    if closed: T = np.roll(P, -1, 0) - np.roll(P, 1, 0)
    else: T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-12
    ref = np.array(up, float) if up is not None else (np.array([0, 0, 1.0]) if abs(T[0][2]) < .9 else np.array([1.0, 0, 0]))
    a = np.arange(n) * 2 * PI / n; rings = []; x = None
    for i in range(N):
        if up is not None: x = np.cross(T[i], ref)
        else: x = np.cross(T[i], ref) if x is None else x - T[i] * x.dot(T[i])
        x = x / (np.linalg.norm(x) + 1e-12); y = np.cross(T[i], x)
        rings.append(P[i] + R[i] * (np.cos(a)[:, None] * x + squash * np.sin(a)[:, None] * y))
    Q = np.array(rings)
    m = grid(Q, cu=True, cv=closed, flip=False)
    if caps and not closed:
        m = m + ngon(Q[0], flip=True) + ngon(Q[-1])
    return m


def ribbon(path, side, w, t=.0016, n=2):
    """Flat webbing along a path; side gives the width direction at each point."""
    P = np.asarray(path, float); S = np.asarray(side, float)
    if S.ndim == 1: S = np.repeat(S[None], len(P), 0)
    T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True)
    S = S - T * np.einsum('ij,ij->i', S, T)[:, None]; S /= np.linalg.norm(S, axis=1, keepdims=True)
    N = np.cross(S, T)
    prof = [(-.5, 0), (-.47, .5), (.47, .5), (.5, 0), (.47, -.5), (-.47, -.5)]
    Q = np.array([[P[i] + S[i] * a * w + N[i] * b * t for a, b in prof] for i in range(len(P))])
    m = grid(Q, cu=True)
    return m


def box(w, d, h, r=.002, seg=2, base=False):
    """Rounded box. base=True puts the bottom at z = 0."""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts: v.co = Vector((v.co.x * w, v.co.y * d, v.co.z * h + (h / 2 if base else 0)))
    r = min(r, w * .49, d * .49, h * .49)
    if r > 0: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=r, segments=seg, profile=.5, affect='EDGES', clamp_overlap=True)
    m = from_bm(bm); bm.free()
    return m.boxuv()


def prism(poly, w, r=.004, seg=2):
    """Side profile [(y, z), ...] pushed out to width w, centred on x = 0, with rounded edges."""
    bm = bmesh.new()
    a = [bm.verts.new((-w / 2, y, z)) for y, z in poly]; b = [bm.verts.new((w / 2, y, z)) for y, z in poly]
    n = len(poly); bm.faces.new(a); bm.faces.new(b[::-1])
    for i in range(n): bm.faces.new((a[i], b[i], b[(i + 1) % n], a[(i + 1) % n])[::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if r > 0: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=r, segments=seg, profile=.5, affect='EDGES', clamp_overlap=True)
    m = from_bm(bm); bm.free()
    return m.boxuv()


def from_bm(bm):
    bm.verts.ensure_lookup_table(); bm.verts.index_update()
    v = np.array([tuple(x.co) for x in bm.verts]); f = [tuple(l.vert.index for l in q.loops) for q in bm.faces]
    return Mesh(v, f)


def refine(m, L=.035, it=6):
    """Splits long edges so baked per-vertex light has enough points on big flat faces."""
    bm = bmesh.new(); vs = [bm.verts.new(p) for p in m.v]; bm.verts.ensure_lookup_table(); uvl = bm.loops.layers.uv.new('uv'); k = 0
    for f in m.f:
        try: q = bm.faces.new([vs[i] for i in f])
        except ValueError: k += len(f); continue
        for l in q.loops: l[uvl].uv = m.uv[k]; k += 1
    tri = lambda: (bm.normal_update(), bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4], quad_method='BEAUTY', ngon_method='EAR_CLIP'))
    tri()                                                    # needs up-to-date normals or concave faces fold over
    for _ in range(it):
        es = [e for e in bm.edges if e.calc_length() > L]
        if not es: break
        bmesh.ops.subdivide_edges(bm, edges=es, cuts=1, use_grid_fill=True)
        tri()
    bm.verts.index_update(); v = np.array([tuple(x.co) for x in bm.verts]); F = [tuple(l.vert.index for l in q.loops) for q in bm.faces]
    uv = np.array([tuple(l[uvl].uv) for q in bm.faces for l in q.loops]); bm.free(); return Mesh(v, F, uv)


def cut(m, test):
    """Drops the faces whose middle passes the test."""
    f, uv, mi, k = [], [], [], 0
    for q, i in zip(m.f, m.mi):
        if not test(m.v[list(q)].mean(0)): f.append(q); uv.append(m.uv[k:k + len(q)]); mi.append(i)
        k += len(q)
    return Mesh(m.v, f, np.vstack(uv), mi)


def closed_ends(P, flip=False):
    """Loft of closed rings with both ends capped."""
    return grid(P, cu=True, flip=flip) + ngon(P[0], flip=not flip) + ngon(P[-1], flip=flip)


def smoothstep(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def pchip(xs, ys):
    from scipy.interpolate import PchipInterpolator
    o = np.argsort(xs); return PchipInterpolator(np.asarray(xs, float)[o], np.asarray(ys, float)[o], extrapolate=True)


# ---------------------------------------------------------------- padded panels
def edge_dist(P, loops):
    """Distance from 2D points to the nearest segment of any closed outline."""
    P = np.asarray(P, float); out = np.full(len(P), 9e9)
    for lp in loops:
        a = np.asarray(lp, float); d = np.roll(a, -1, 0) - a; L = np.maximum((d ** 2).sum(1), 1e-18)
        for i in range(0, len(P), 2000):
            q = P[i:i + 2000, None] - a[None]; t = np.clip((q * d[None]).sum(2) / L, 0, 1); out[i:i + 2000] = np.minimum(out[i:i + 2000], np.sqrt(((q - t[..., None] * d[None]) ** 2).sum(2)).min(1))
    return out


def pillow(outer, fn, r=.006, step=.03, holes=(), skirt=.006, rings=3, hr=None, lines=(), uv=None):
    """A soft panel with rolled edges. fn(a, b, drop) puts a 2D point in space, drop metres below the full height. r = 0 leaves the outer edge open."""
    outer = np.asarray(outer, float); holes = [np.asarray(h, float) for h in holes]; hr = r if hr is None else hr
    th = np.linspace(0, PI / 2, rings + 1); ln = [np.asarray(q, float) for q in lines]
    for t in th[1:]:
        if r > 0: ln.append(np.vstack([(q := inset(outer, r * (1 - math.cos(t)))), q[:1]]))
        for h in holes: ln.append(np.vstack([(q := inset(h, -hr * (1 - math.cos(t)))), q[:1]]))
    V, T = cdt(outer, holes, step, ln, .5)
    drop = np.zeros(len(V))
    if r > 0: d = np.minimum(edge_dist(V, [outer]), r); drop = r - np.sqrt(np.maximum(r * r - (r - d) ** 2, 0))
    if holes: d = np.minimum(edge_dist(V, holes), hr); drop = np.maximum(drop, hr - np.sqrt(np.maximum(hr * hr - (hr - d) ** 2, 0)))
    U = V if uv is None else uv(V); m = Mesh(fn(V[:, 0], V[:, 1], drop), T, U[T].reshape(-1, 2))
    for lp, k, fl in ([(outer, r, True)] if r > 0 else []) + [(h, hr, False) for h in holes]:
        if skirt: m = m + grid(np.array([fn(lp[:, 0], lp[:, 1], np.full(len(lp), k)), fn(lp[:, 0], lp[:, 1], np.full(len(lp), k + skirt))]), cu=True, flip=fl)
    return m


def weld(m, tol=1e-5):
    """Merges equal points so smooth shading runs across the joins."""
    k = np.round(m.v / tol).astype(np.int64); _, first, inv = np.unique(k, axis=0, return_index=True, return_inverse=True); inv = inv.ravel(); F, U, k0 = [], [], 0
    uv = m.uv; MI = []
    for f, mi in zip(m.f, m.mi):
        g = [int(inv[i]) for i in f]; u = uv[k0:k0 + len(f)]; k0 += len(f); keep = [i for i in range(len(g)) if g[i] != g[i - 1]]
        if len(set(g[i] for i in keep)) < 3: continue
        F.append(tuple(g[i] for i in keep)); U.append(u[keep]); MI.append(mi)
    return Mesh(m.v[first], F, np.vstack(U), MI)


class Skin:
    """A smooth surface through measured points, seen from one eye point (thin-plate spline on inverse depth, so planes stay planes)."""

    def __init__(self, eye, aim, pts, smooth=0.0):
        from scipy.interpolate import RBFInterpolator
        self.e = np.array(eye, float); f = np.array(aim, float) - self.e; f /= np.linalg.norm(f); r = np.cross(f, (0, 0, 1)); r /= np.linalg.norm(r); self.R = np.array([r, np.cross(r, f), f])
        q = self.uvd(pts); self.f = RBFInterpolator(q[:, :2], 1 / q[:, 2], smoothing=smooth, kernel='thin_plate_spline', degree=1)

    def uvd(self, P):
        q = (np.atleast_2d(np.asarray(P, float)) - self.e) @ self.R.T; return np.column_stack([q[:, 0] / q[:, 2], q[:, 1] / q[:, 2], q[:, 2]])

    def uv(self, P): return self.uvd(P)[:, :2]

    def at(self, a, b, lift=0.0):
        a, b = np.broadcast_arrays(np.asarray(a, float), np.asarray(b, float)); s = a.shape; q = np.column_stack([a.ravel(), b.ravel()]); d = 1 / self.f(q); d = d - np.broadcast_to(lift, s).ravel()
        P = np.column_stack([q[:, 0] * d, q[:, 1] * d, d]) @ self.R + self.e; return P.reshape(*s, 3)

    def xz(self, x, z, it=30):
        """The surface point with the given x and z."""
        x, z = np.broadcast_arrays(np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(z, float))); y = np.full(x.shape, -.02)
        for _ in range(it): q = self.uvd(np.column_stack([x, y, z])); P = self.at(q[:, 0], q[:, 1]); g = (P - self.e); t = (z - self.e[2]) / np.where(np.abs(g[:, 2]) < 1e-9, 1e-9, g[:, 2]); y = .5 * y + .5 * (self.e[1] + g[:, 1] * t)
        return np.column_stack([x, y, z])


def sweep(path, side, prof, close=False):
    """Loft of a profile [(out, up), ...] along a path; side is the outward direction at every point, up is +Z."""
    P = np.asarray(path, float); S = np.asarray(side, float); pr = np.asarray(prof, float)
    return np.array([P + S * a + np.array([0, 0, 1.0]) * b for a, b in pr])


def bend(a, b, c, n=5):
    """Quadratic arc from a to c with control b."""
    t = np.linspace(0, 1, n)[:, None]; a, b, c = (np.asarray(q, float) for q in (a, b, c)); return (1 - t) ** 2 * a + 2 * t * (1 - t) * b + t * t * c


# ---------------------------------------------------------------- to Blender
class Scene:
    """Collects parts. Static parts are merged by group; moving parts keep their own pivot and name."""

    def __init__(self, mats):
        self.mats = mats; self.static = {}; self.moving = {}; self.lids = {}

    def lid(self, owner, n):
        """The last n legends ride on a moving part."""
        self.lids.setdefault(owner, []).extend(self.labels.items[-n:])

    def add(self, group, mat, mesh, sharp=38):
        self.static.setdefault((group, mat, sharp), []).append(mesh)

    def move(self, name, frame, parts, sharp=38, parent=None, **props):
        """parts: [(material, mesh in frame coordinates), ...]; the frame origin is the pivot."""
        assert name not in self.moving, name
        self.moving[name] = dict(frame=frame, parts=parts, sharp=sharp, parent=parent, props=props)

    def build(self):
        col = bpy.context.scene.collection; made = {}
        for (group, mat, sharp), ms in self.static.items():
            m = join(ms); ob = obj(f'st_{group}_{mat}_{sharp}', m, [self.mats[mat]], sharp)
            ob['static'] = 1; ob['group'] = group; col.objects.link(ob)
        for name, d in self.moving.items():
            names = []
            for mt, _ in d['parts']:
                if mt not in names: names.append(mt)
            m = join([p.copy().mat(names.index(mt)) for mt, p in d['parts']])
            ob = obj(name, m, [self.mats[x] for x in names], d['sharp'])
            ob.matrix_world = d['frame'].matrix; ob['moving'] = 1
            for k, v in d['props'].items(): ob[k] = v
            col.objects.link(ob); made[name] = ob
        for name, d in self.moving.items():
            if d['parent']:
                ob, pa = made[name], made[d['parent']]; w = ob.matrix_world.copy()
                ob.parent = pa; ob.matrix_parent_inverse = Matrix.Identity(4)
                ob.matrix_basis = self.moving[d['parent']]['frame'].matrix.inverted() @ w
        return made


def obj(name, m, mats, sharp=38):
    me = bpy.data.meshes.new(name)
    me.from_pydata(m.v.tolist(), [], m.f)
    uv = me.uv_layers.new(name='UVMap'); uv.data.foreach_set('uv', m.uv.astype(np.float32).ravel())
    for x in mats: me.materials.append(x)
    me.polygons.foreach_set('material_index', np.array(m.mi, np.int32))
    me.validate(); me.update()
    if sharp is None: me.shade_flat()
    else:
        me.shade_smooth()
        if sharp < 180: me.set_sharp_from_angle(angle=math.radians(sharp))
    return bpy.data.objects.new(name, me)
