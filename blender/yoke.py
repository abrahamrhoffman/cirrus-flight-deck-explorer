"""Side yoke grip. Its shape is a distance field (a swept arm, a head and a button boss melted together) turned into a mesh, because
no loft follows it. Everything here is the left yoke in airplane axes; the right one is its mirror image."""
import numpy as np
from geo import Mesh, spline, edge_dist, inside, smoothstep

# centre line from the shaft to the head: x, y, z, half width across the arm, half depth towards the pilot
ARM = np.array([(-.4765, -.2700, .6143, .0180, .0180), (-.4768, -.2880, .6143, .0195, .0190), (-.4770, -.3010, .6150, .0206, .0188), (-.4722, -.3120, .6200, .0194, .0176), (-.4635, -.3190, .6300, .0178, .0156), (-.4510, -.3215, .6436, .0166, .0143),
                (-.4385, -.3205, .6572, .0163, .0135), (-.4265, -.3175, .6697, .0163, .0132), (-.4160, -.3130, .6812, .0165, .0130), (-.4075, -.3080, .6920, .0160, .0128)])
BUTTON = np.array([-.3750, -.3080, .6893]); AXIS = np.array([.235, -.955, -.100]); AXIS = AXIS / np.linalg.norm(AXIS)          # red button and the way it faces
HAT = np.array([-.4006, -.3170, .7010]); UP = np.array([.300, -.420, .857]); UP = UP / np.linalg.norm(UP); FLAT = np.array([.280, -.500, .820]); FLAT = FLAT / np.linalg.norm(FLAT)                      # trim switch and the face it stands on


def smin(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)
def smax(a, b, k): return -smin(-a, -b, k)


def capsule(P, a, b, ra, rb=None):
    a, b = np.array(a, float), np.array(b, float); d = b - a; t = np.clip((P - a) @ d / (d @ d), 0, 1); return np.linalg.norm(P - a - t[:, None] * d, axis=1) - (ra + ((ra if rb is None else rb) - ra) * t)


def blob(P, c, r, R=None):
    """Ellipsoid, distance good near the surface."""
    q = (P - np.array(c)); q = q if R is None else q @ np.array(R).T; r = np.array(r, float); k0 = np.linalg.norm(q / r, axis=1); k1 = np.linalg.norm(q / r ** 2, axis=1); return k0 * (k0 - 1) / np.maximum(k1, 1e-9)


class Arm:
    def __init__(self):
        q = spline(ARM, 9); self.c = q[:, :3]; self.rw, self.rd = q[:, 3], q[:, 4]; T = np.gradient(self.c, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True)
        aft = np.array([0, -1.0, .18]); up = np.array([-.7, 0, .7]); S = []
        for t in T: v = aft - t * aft.dot(t); w = up - t * up.dot(t); k = float(smoothstep(.15, .55, np.linalg.norm(v))); v = v * k + w * (1 - k); S.append(v / np.linalg.norm(v))
        S = np.array(S); S = np.array([S[max(0, i - 6):i + 7].mean(0) for i in range(len(S))]); S -= T * np.einsum('ij,ij->i', S, T)[:, None]; S /= np.linalg.norm(S, axis=1, keepdims=True)
        self.T, self.S, self.B = T, S, np.cross(T, S); self.s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(self.c, axis=0), axis=1))]

    def frame(self, P):
        """Nearest place on the centre line: length along it, and offsets towards the pilot and across."""
        d = np.empty(len(P)); idx = np.empty(len(P), int)
        for i in range(0, len(P), 40000): q = ((P[i:i + 40000, None] - self.c[None]) ** 2).sum(2); idx[i:i + 40000] = q.argmin(1)
        o = P - self.c[idx]; al = np.einsum('ij,ij->i', o, self.T[idx]); return self.s[idx] + al, np.einsum('ij,ij->i', o, self.S[idx]), np.einsum('ij,ij->i', o, self.B[idx]), idx, al

    def __call__(self, P):
        t, a, b, i, al = self.frame(P); rd = np.interp(t, self.s, self.rd); rw = np.interp(t, self.s, self.rw); n = 2.5; k = (np.abs(a / rd) ** n + np.abs(b / rw) ** n) ** (1 / n); d = (k - 1) * np.minimum(rd, rw); over = np.maximum(np.maximum(-t, t - self.s[-1]), 0); return np.where(over > 0, np.sqrt(np.maximum(d, 0) ** 2 + over ** 2) + np.minimum(d, 0) * 0, d)


ARM_ = Arm()


def body(P):
    d = ARM_(P); d = smin(d, capsule(P, (-.4115, -.3060, .6880), (-.4022, -.2950, .7142), .0140, .0116), .008); d = smin(d, capsule(P, (-.4040, -.2950, .7110), (-.3800, -.2965, .6970), .0105, .0105), .006); d = smin(d, capsule(P, BUTTON - AXIS * .0190, BUTTON - AXIS * .0055, .0100, .0110), .012)
    d = smin(d, capsule(P, (-.4080, -.3130, .6790), BUTTON - AXIS * .0120 - [0, 0, .0020], .0090, .0085), .010); d = smax(d, (P - HAT) @ FLAT - .0012, .0036)          # web under the button, then a flat face for the trim switch
    return smax(d, -capsule(P, BUTTON + AXIS * .0055, BUTTON + AXIS * .0300, .0080, .0150), .0010)                     # cup round the button


# outline of the soft pad, drawn on a plane square to the pilot's view of it: right and up from the trim switch, metres
VIEW = np.array([.345, .920, .186]); VIEW = VIEW / np.linalg.norm(VIEW); _R = np.cross(VIEW, (0, 0, 1)); _R = _R / np.linalg.norm(_R); _U = np.cross(_R, VIEW)
PAD = np.array([(-.0290, -.0062), (-.0235, -.0086), (-.0190, -.0125), (-.0146, -.0167), (-.0095, -.0200), (-.0036, -.0224), (.0022, -.0237), (.0089, -.0245), (.0132, -.0254), (.0142, -.0266), (.0115, -.0280), (.0063, -.0303), (.0021, -.0325), (-.0063, -.0369), (-.0125, -.0406), (-.0187, -.0455), (-.0248, -.0507),
                (-.0309, -.0563), (-.0363, -.0621), (-.0416, -.0683), (-.0451, -.0730), (-.0485, -.0754), (-.0516, -.0746), (-.0555, -.0718), (-.0603, -.0670), (-.0651, -.0618), (-.0692, -.0580), (-.0712, -.0548), (-.0680, -.0490), (-.0625, -.0424), (-.0550, -.0340), (-.0474, -.0256), (-.0397, -.0172), (-.0330, -.0095)])
_pad = spline(PAD, 5, closed=True)


def pad(P):
    d = body(P) - .0010; o = P - HAT; q = np.column_stack([o @ _R, o @ _U]); r = np.full(len(P), .05); m = d < .012; r[m] = edge_dist(q[m], [_pad]) * np.where(inside(q[m], _pad), -1, 1)
    deep = (P - np.array([-.4440, -.3185, .6530])) @ VIEW - np.maximum(.0481 + .749 * q[:, 0] + .818 * q[:, 1], -.0180) - .0070          # keeps to the side that faces the pilot
    return smax(smax(d, r, .0016), deep, .0016)


def net(f, lo, hi, h):
    """Surface nets: one vertex in every cell the surface crosses, then pulled onto it."""
    lo, hi = np.array(lo, float), np.array(hi, float); n = np.ceil((hi - lo) / h).astype(int) + 1; ax = [lo[i] + h * np.arange(n[i]) for i in range(3)]; G = np.stack(np.meshgrid(*ax, indexing='ij'), -1).reshape(-1, 3); F = f(G).reshape(n); I = F < 0
    c = np.array([(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]); at = lambda A, o: A[o[0]:n[0] - 1 + o[0], o[1]:n[1] - 1 + o[1], o[2]:n[2] - 1 + o[2]]; P = np.zeros((*(n - 1), 3)); N = np.zeros(n - 1)
    for a in range(8):
        for b in range(a + 1, 8):
            if np.abs(c[a] - c[b]).sum() != 1: continue
            fa, fb = at(F, c[a]), at(F, c[b]); m = at(I, c[a]) != at(I, c[b]); t = np.where(m, fa / np.where(m, fa - fb, 1), 0); P += np.where(m[..., None], c[a] + (c[b] - c[a]) * t[..., None], 0); N += m
    on = N > 0; idx = np.full(n - 1, -1); idx[on] = np.arange(on.sum()); V = lo + h * (np.argwhere(on) + P[on] / N[on][:, None]); Q = []
    for d in range(3):
        u, v = [q for q in range(3) if q != d]; s = [slice(None)] * 3; s0, s1 = list(s), list(s); s0[d], s1[d] = slice(0, -1), slice(1, None); m = I[tuple(s0)] != I[tuple(s1)]; e = np.argwhere(m); ok = (e[:, u] > 0) & (e[:, v] > 0) & (e[:, u] < n[u] - 1) & (e[:, v] < n[v] - 1); e = e[ok]; q = []
        for du, dv in ((-1, -1), (0, -1), (0, 0), (-1, 0)): w = e.copy(); w[:, u] += du; w[:, v] += dv; q.append(idx[w[:, 0], w[:, 1], w[:, 2]])
        q = np.column_stack(q); fl = I[e[:, 0], e[:, 1], e[:, 2]] ^ (d == 1); q[~fl] = q[~fl][:, ::-1]; Q.append(q)
    for _ in range(3):
        e = h * .25; g = np.column_stack([f(V + np.eye(3)[i] * e) - f(V - np.eye(3)[i] * e) for i in range(3)]) / (2 * e); d = f(V); V = V - np.clip(d / np.maximum((g ** 2).sum(1), .2), -h * .6, h * .6)[:, None] * g
    return V, np.vstack(Q)


def thin(V, Q, ratio, sharp=None):
    """Fewer triangles for the same shape."""
    import bpy
    me = bpy.data.meshes.new('t'); me.from_pydata(V.tolist(), [], Q.tolist()); ob = bpy.data.objects.new('t', me); bpy.context.scene.collection.objects.link(ob); m = ob.modifiers.new('d', 'DECIMATE'); m.ratio = ratio
    e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); v = np.array([tuple(x.co) for x in e.vertices]); q = [tuple(p.vertices) for p in e.polygons]; bpy.data.objects.remove(ob); return Mesh(v, q)


def grip(h=.0014, ratio=(.17, .16)):
    lo, hi = (-.506, -.350, .584), (-.352, -.262, .730); V, Q = net(body, lo, hi, h); a = thin(V, Q, ratio[0]); V, Q = net(pad, (-.490, -.340, .606), (-.370, -.294, .704), h * .85); return dict(body=a, pad=thin(V, Q, ratio[1]))
