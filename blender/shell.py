"""The cabin as one sheet. side(y, q, d) walks the left wall and roof: y is fore and aft, q is metres along the
section from the belt line (negative goes down the wall, positive over the roof), d is metres into the cabin."""
import numpy as np
from scipy.interpolate import RBFInterpolator, RectBivariateSpline
from geo import pchip, PI

ZR = pchip([-2.95, -2.6, -2.4, -2.2, -2.0, -1.7, -1.4, -1.1, -.8, -.55, -.40, -.1, .15, .4, .62, .9, 1.4, 2.05], [1.00, 1.125, 1.188, 1.232, 1.258, 1.278, 1.288, 1.290, 1.278, 1.245, 1.205, 1.10, .99, .875, .795, .76, .70, .60])      # roof
HW = pchip([-2.95, -2.6, -2.3, -2.0, -1.7, -1.4, -1.1, -.78, -.66, -.58, -.52, -.475, -.440, -.418, -.392, -.365, -.330, -.253, -.1, 0, .15, .3, .62, .9, 1.4, 2.05], [.35, .43, .49, .54, .585, .615, .628, .632, .628, .619, .610, .600, .588, .5735, .5605, .5595, .5595, .5540, .552, .551, .545, .535, .495, .45, .36, .20])  # half-width above the belt: the front posts stand well into the cabin, the step lies between door seal and window
HB = pchip([-2.95, -2.6, -2.3, -2.0, -1.7, -1.4, -1.1, -.78, -.68, -.60, -.50, -.43, -.39, -.365, -.345, -.30, -.24, -.1, 0, .15, .3, .62, .9, 1.4, 2.05], [.35, .43, .49, .54, .585, .615, .628, .632, .629, .622, .610, .598, .585, .5700, .5635, .562, .562, .562, .562, .555, .545, .50, .45, .36, .20])      # at the belt
_LEAN = pchip([-2.95, -.80, -.62, -.25, -.05, 2.05], [0, 0, 1, 1, 0, 0])
HL = pchip([-2.95, -2.6, -2.3, -2.0, -1.7, -1.4, -1.1, -.7, -.4, -.2, 0, .15, .3, .62, .9, 1.4, 2.05], [.35, .43, .49, .54, .585, .615, .628, .632, .624, .610, .594, .574, .55, .50, .45, .36, .20])      # below it
ZB = pchip([-2.95, .6, 1.2, 2.05], [.66, .66, .60, .47])                                                                              # belt line
NE = pchip([-2.95, -2.4, -1.9, -.6, -.4, .5, 1.1, 2.05], [2.7, 3.2, 4.2, 4.2, 4.0, 3.9, 2.6, 2.2])                                                      # how square the section is across
NZ = pchip([-2.95, -2.4, -1.9, -.95, -.80, -.45, .3, .8, 1.1, 2.05], [2.7, 3.2, 4.2, 4.2, 3.9, 2.13, 2.18, 2.3, 2.3, 2.2])                                                      # and up: low where the posts lean in
_Y = np.concatenate([np.linspace(-2.95, -.90, 90), np.linspace(-.90, .0, 150)[1:], np.linspace(.0, 2.05, 90)[1:]]); _T = np.linspace(0, 1, 201)


def half(y, z): return HW(y + .32 * np.clip(z - .80, -.14, .36) * _LEAN(y))                                                        # the step follows the seal, which leans aft going up
def _ease(y, z): return 1 + (HB(y) / half(y, z) - 1) * np.exp(-((z - ZB(y)) / .075) ** 2)


def _arc(y):
    """Left half of the plain section at y, belt to centre: x, z and length along it."""
    th = np.linspace(PI, PI / 2, 241); c, s = np.abs(np.cos(th)), np.sin(th); n, m = float(NE(y)), float(NZ(y)); c[-1] = 0
    z = ZB(y) + (ZR(y) - ZB(y)) * s ** (2 / m); x = half(y, z) * c ** (2 / n) * _ease(y, z); return x, z, np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(z)))]


# The lining round the front posts as three pairs of views put it, (|x|, y, z) in metres. They agree to about a centimetre.
# In order: aft and front edge of the door seal, edge of the windshield, front edge of the door window, windshield header.
_AFT = [(.5687, -.350, .70), (.5600, -.369, .75), (.5523, -.387, .80), (.5436, -.404, .85), (.5329, -.420, .90), (.5215, -.435, .95), (.5037, -.455, 1.00), (.4906, -.465, 1.03), (.4733, -.478, 1.06), (.4520, -.490, 1.09), (.4208, -.503, 1.12), (.3823, -.512, 1.15), (.3499, -.520, 1.167), (.3107, -.526, 1.180), (.2785, -.531, 1.191)]
_FORE = [(.5698, -.305, .70), (.5570, -.331, .75), (.5480, -.349, .80), (.5384, -.366, .85), (.5284, -.382, .90), (.5155, -.398, .95), (.4982, -.416, 1.00), (.4808, -.429, 1.03), (.4640, -.441, 1.06), (.4408, -.453, 1.09), (.4058, -.467, 1.124), (.3608, -.475, 1.155), (.3350, -.481, 1.167), (.2725, -.493, 1.186), (.2570, -.496, 1.190), (.1890, -.503, 1.210)]
_SCREEN = [(.5520, -.229, .75), (.5505, -.251, .80), (.5402, -.268, .85), (.5278, -.286, .90), (.5127, -.302, .95), (.4922, -.320, 1.00), (.4774, -.333, 1.03), (.4574, -.346, 1.06), (.4319, -.359, 1.09), (.3900, -.385, 1.124)]
_PANE = [(.5881, -.432, .80), (.5799, -.447, .85), (.5735, -.461, .90), (.5643, -.475, .95), (.5496, -.490, 1.00), (.5384, -.499, 1.03), (.5252, -.509, 1.06), (.5080, -.519, 1.09)]
_HEAD = [(.336, -.346, 1.153), (.279, -.350, 1.162), (.244, -.336, 1.168), (.199, -.323, 1.173), (.152, -.316, 1.175), (.105, -.314, 1.177)]


def _pull():
    """A smooth correction that draws the plain sections onto those points and fades out behind and ahead of them: distance outwards as a function of (y, length along the section)."""
    C, D = [], []
    for X, y, z in _AFT + _FORE + _SCREEN + _PANE + _HEAD:
        x_, z_, s = _arc(y); i = int(np.argmin((x_ - X) ** 2 + (z_ - z) ** 2)); a, b = max(i - 1, 0), min(i + 1, len(s) - 1); t = np.array([x_[b] - x_[a], z_[b] - z_[a]]); t /= np.linalg.norm(t); C.append((y, s[i])); D.append((X - x_[i]) * t[1] - (z - z_[i]) * t[0])
    for y, lo, hi in ((-.62, 0, .50), (-.68, 0, .56), (-.80, 0, 1.1), (-.92, 0, 1.1), (.10, 0, .55), (.25, 0, .45)):
        for q in np.arange(lo, hi, .08): C.append((y, q)); D.append(0.0)
    for y in np.arange(-.75, .10, .08): C.append((y, _arc(y)[2][-1])); D.append(0.0); C.append((y, .0)); D.append(.0040 if -.42 < y < -.22 else 0.0)
    return RBFInterpolator(np.array(C), np.array(D), kernel='thin_plate_spline', smoothing=2e-5, degree=1)


_PULL = _pull(); _fade = lambda y: np.clip((y + .92) / .14, 0, 1) * np.clip((.25 - y) / .15, 0, 1)


def _section(y):
    x, z, s = _arc(y); w = float(_fade(y))
    if w > 0:
        d = w * _PULL(np.column_stack([np.full(len(s), y), s])); tx, tz = np.gradient(x), np.gradient(z); n = np.hypot(tx, tz) + 1e-12; x, z = x + d * tz / n, z - d * tx / n; x[-1] = 0; x = np.maximum(x, 0); z = np.maximum.accumulate(z)
    X, Z = np.r_[-x, x[::-1][1:]], np.r_[z, z[::-1][1:]]; d = np.r_[0, np.cumsum(np.hypot(np.diff(X), np.diff(Z)))]; t = _T * d[-1]; return np.interp(t, d, X), np.interp(t, d, Z), d[-1], x, z


_Q = [_section(y) for y in _Y]; _U = np.linspace(0, 1, 121)
_SX = RectBivariateSpline(_Y, _T, np.array([q[0] for q in _Q]), s=0); _SZ = RectBivariateSpline(_Y, _T, np.array([q[1] for q in _Q]), s=0)
LEN = pchip(_Y[::3], [q[2] for q in _Q][::3])                  # belt to belt over the roof, metres
_XU = RectBivariateSpline(_Y, _U, np.array([np.interp(q[4][0] + (q[4][-1] - q[4][0]) * _U, q[4], q[3]) for q in _Q]), ky=1, s=0); _ZV = RectBivariateSpline(_Y, _U, np.array([np.interp(_U * q[3].max(), q[3][::-1], q[4][::-1]) for q in _Q]), ky=1, s=0); _WX = pchip(_Y[::3], [q[3].max() for q in _Q][::3]); _TOP = pchip(_Y[::3], [q[4][-1] for q in _Q][::3])


def S(y, t):
    """Shell point: t runs 0 (left belt) to 1 (right belt)."""
    y = np.asarray(y, float); t = np.clip(np.asarray(t, float), 0, 1); return np.stack([_SX.ev(y, t), y, _SZ.ev(y, t)], -1)


def SN(y, t):
    """Outward unit normal of the shell."""
    e = 1e-3; y = np.asarray(y, float); a = S(y + e, t) - S(y - e, t); t = np.clip(np.asarray(t, float), e, 1 - e); b = S(y, t + e) - S(y, t - e)
    n = np.cross(b, a); return n / np.linalg.norm(n, axis=-1, keepdims=True)


def roof_z(x, y):
    """Height of the lining above a point |x| from the centre line."""
    x, y = np.broadcast_arrays(np.abs(np.asarray(x, float)), np.asarray(y, float)); return _ZV.ev(y, np.clip(x / _WX(y), 0, 1))


def shell_x(y, z):
    """Inner half-width of the cabin at height z."""
    y, z = np.broadcast_arrays(np.asarray(y, float), np.asarray(z, float)); q = np.clip((z - ZB(y)) / (_TOP(y) - ZB(y)), 0, 1); return np.where(z > ZB(y), _XU.ev(y, q), wall_x(y, np.minimum(z, ZB(y))))


def wall_x(y, z):
    """Lower wall half-width: tucks in towards the floor."""
    k = np.clip(np.asarray(z, float) / ZB(y), 0, 1); t = np.clip((k - .74) / .26, 0, 1); w = HL(y) + (HB(y) - HL(y)) * t * t * (3 - 2 * t); return w * (.80 + .20 * np.sin(k * PI / 2) ** .8)


def side(y, q, d=0.0, s=-1):
    y, q, d = np.broadcast_arrays(np.asarray(y, float), np.asarray(q, float), np.asarray(d, float)); t = np.clip(q, 0, None) / LEN(y); up = S(y, t) - SN(y, t) * d[..., None]
    zb = ZB(y); z = zb + q; e = 2e-3; w = wall_x(y, z); g = (wall_x(y, z + e) - wall_x(y, z - e)) / (2 * e); g = np.clip(g, -.4, 1.2); k = 1 / np.sqrt(1 + g * g)
    lo = np.stack([-w + d * k, y, z + d * k * g], -1); P = np.where((q > 0)[..., None], up, lo); return P * np.array([-s, 1, 1])


def outline(pts):
    """(y, q) of points given as (|x|, y, z)."""
    q = np.linspace(-.66, 1.15, 2000); out = []
    for x, y, z in pts: P = side(np.full(len(q), y), q); out.append((y, q[np.argmin((P[:, 0] + abs(x)) ** 2 + (P[:, 2] - z) ** 2)]))
    return np.array(out)
