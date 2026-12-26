"""Tileable textures (made with numpy) and the material set. Palette: spruce, cognac, oat, walnut, brass."""
import os
import numpy as np
import cv2
import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(HERE, 'textures')


def srgb(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)


def _wrap_blur(a, s):
    p = int(s * 4) + 2
    return cv2.GaussianBlur(np.pad(a, p, mode='wrap').astype(np.float32), (0, 0), s)[p:-p, p:-p]


def _noise(n, s, rng):
    a = _wrap_blur(rng.standard_normal((n, n)), s); return (a - a.mean()) / a.std()


def _normal(h, k):
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * k; dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * k
    n = np.dstack([-dx, dy, np.ones_like(h)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
    return ((n * .5 + .5) * 255).round().astype(np.uint8)


def _cells(n, count, rng):
    """Distance to the nearest and second nearest of wrapped random points: pebbled leather grain."""
    from scipy.spatial import cKDTree
    k = int(np.sqrt(count)); g = (np.stack(np.meshgrid(np.arange(k), np.arange(k)), -1).reshape(-1, 2) + rng.uniform(.1, .9, (k * k, 2))) / k * n
    P = np.vstack([g + np.array([i, j]) * n for i in (-1, 0, 1) for j in (-1, 0, 1)])
    y, x = np.mgrid[0:n, 0:n]; d, _ = cKDTree(P).query(np.stack([x, y], -1).reshape(-1, 2), k=2, workers=-1)
    return d[:, 0].reshape(n, n), d[:, 1].reshape(n, n), n / k


def make_textures(force=False):
    os.makedirs(TEX, exist_ok=True); rng = np.random.default_rng(22)
    def out(name, img, q=92):
        p = os.path.join(TEX, name)
        cv2.imwrite(p, img[..., ::-1] if img.ndim == 3 else img, [cv2.IMWRITE_JPEG_QUALITY, q])
    if not force and os.path.exists(os.path.join(TEX, 'walnut.jpg')): return
    n = 512
    a, b, c = _cells(n, 1500, rng)
    peb = np.clip((b - a) / c * 2.2, 0, 1) ** .55
    h = _wrap_blur(peb, .9) + .10 * _noise(n, 1.1, rng) + .22 * _noise(n, 22, rng)
    out('leather_n.jpg', _normal(h, 1.05))
    h = _noise(n, 1.0, rng) * .5 + _noise(n, 2.6, rng) * .6 + _noise(n, 30, rng) * .5
    out('suede_n.jpg', _normal(h, .42))
    a, b, c = _cells(n, 5200, rng)
    h = np.clip(1 - a / c * 1.3, 0, 1) + .25 * _noise(n, 1.3, rng); out('carpet_n.jpg', _normal(h, 1.5))
    # open-pore walnut: stretched noise warped along the grain (x)
    H, W = 512, 1024; y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    def stretched(sx, sy):
        q = rng.standard_normal((H, W)).astype(np.float32); p = 64
        q = cv2.GaussianBlur(np.pad(q, ((p, p), (min(W, int(sx * 4)),) * 2), mode='wrap'), (0, 0), sigmaX=sx, sigmaY=sy)
        q = q[p:-p, min(W, int(sx * 4)):-min(W, int(sx * 4))]; return (q - q.mean()) / q.std()
    warp = stretched(160, 40) * 26 + stretched(60, 16) * 6
    rings = np.sin((y + warp) * 2 * np.pi / 64) * .5 + np.sin((y + warp * 1.4) * 2 * np.pi / 21.333) * .25
    fine = stretched(70, 1.0); pores = np.clip(stretched(16, .8) - 1.55, 0, 1)
    t = np.clip(.5 + .23 * rings + .13 * fine + .12 * stretched(220, 60), 0, 1)[..., None]
    dark, lite = np.array([52, 29, 17.]), np.array([133, 84, 50.])
    img = dark * (1 - t) + lite * t; img *= (1 - .55 * pores)[..., None]
    out('walnut.jpg', np.clip(img, 0, 255).astype(np.uint8))


SPEC = {  # colour, roughness, metallic, texture, tile size in metres, normal strength, extras
    'spruce':   ('#1f302b', .56, 0, 'leather_n.jpg', .075, .75, {}),
    'cognac':   ('#6b371b', .50, 0, 'leather_n.jpg', .085, .65, {}),
    'oat':      ('#c4ae8b', .55, 0, 'leather_n.jpg', .085, .55, {}),
    'suede':    ('#b3a386', .96, 0, 'suede_n.jpg', .11, .7, {}),
    'carpet':   ('#26302b', 1.0, 0, 'carpet_n.jpg', .06, 1.0, {}),
    'walnut':   (None, .34, 0, 'walnut.jpg', .42, 0, {'coat': .5}),
    'brass':    ('#b48a4c', .27, 1, None, 0, 0, {}),
    'steel':    ('#b9bbb8', .32, 1, None, 0, 0, {}),
    'black':    ('#121413', .48, 0, None, 0, 0, {}),
    'black2':   ('#1d201f', .62, 0, None, 0, 0, {}),
    'key':      ('#232726', .55, 0, None, 0, 0, {}),
    'gloss':    ('#060707', .09, 0, None, 0, 0, {'coat': .6}),
    'rubber':   ('#0d0e0e', .8, 0, None, 0, 0, {}),
    'red':      ('#a5150f', .38, 0, None, 0, 0, {}),
    'redlens':  ('#c01510', .16, 0, None, 0, 0, {'emit': ('#ff2a12', .5)}),
    'blue':     ('#1a78a8', .4, 0, None, 0, 0, {'emit': ('#2aa8e0', .35)}),
    'amber':    ('#d8912c', .4, 0, None, 0, 0, {}),
    'ivory':    ('#e6ddc8', .5, 0, None, 0, 0, {}),
    'web':      ('#2b2a26', .85, 0, 'suede_n.jpg', .03, .8, {}),
    'lamp':     ('#fff3dc', .4, 0, None, 0, 0, {'emit': ('#ffdfae', 0.0)}),
    'strip':    ('#fff0d6', .4, 0, None, 0, 0, {'emit': ('#ffc987', 0.0)}),
    'paint':    ('#ece6d8', .22, 0, None, 0, 0, {'coat': .7}),
    'paint2':   ('#23433b', .24, 0, None, 0, 0, {'coat': .7}),
    'steelwing': ('#a9adab', .35, 1, None, 0, 0, {}),
}


def _img(name, data=False):
    im = bpy.data.images.get(name) or bpy.data.images.load(os.path.join(TEX, name)); im.name = name
    im.colorspace_settings.name = 'Non-Color' if data else 'sRGB'; return im


def make_materials():
    out = {}
    for name, (col, rough, metal, tex, size, nk, ex) in SPEC.items():
        m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
        b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
        if col: b.inputs['Base Color'].default_value = (*srgb(col), 1)
        if ex.get('coat'): b.inputs['Coat Weight'].default_value = ex['coat']; b.inputs['Coat Roughness'].default_value = .08
        if ex.get('emit'):
            c, k = ex['emit']; b.inputs['Emission Color'].default_value = (*srgb(c), 1); b.inputs['Emission Strength'].default_value = k
        if tex:
            uv = nt.nodes.new('ShaderNodeUVMap'); uv.uv_map = 'UVMap'
            mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / size, 1 / size * (2 if tex == 'walnut.jpg' else 1), 1)
            t = nt.nodes.new('ShaderNodeTexImage'); t.image = _img(tex, data=nk > 0)
            nt.links.new(uv.outputs[0], mp.inputs[0]); nt.links.new(mp.outputs[0], t.inputs[0])
            if nk > 0:
                nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = nk
                nt.links.new(t.outputs[0], nm.inputs['Color']); nt.links.new(nm.outputs[0], b.inputs['Normal'])
            else: nt.links.new(t.outputs[0], b.inputs['Base Color'])
        out[name] = m
    # window glass: cheap thin sheet (clear with a little reflection)
    g = bpy.data.materials.new('glass'); g.use_nodes = True; nt = g.node_tree; nt.nodes.clear()
    o = nt.nodes.new('ShaderNodeOutputMaterial'); mix = nt.nodes.new('ShaderNodeMixShader'); tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    gl = nt.nodes.new('ShaderNodeBsdfGlossy'); fr = nt.nodes.new('ShaderNodeFresnel'); fr.inputs['IOR'].default_value = 1.32
    tr.inputs[0].default_value = (.93, .965, .95, 1); gl.inputs['Roughness'].default_value = .0
    nt.links.new(fr.outputs[0], mix.inputs[0]); nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(gl.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], o.inputs[0])
    out['glass'] = g
    for s in ('screen_pfd', 'screen_mfd', 'screen_gtc1', 'screen_gtc2'):
        m = bpy.data.materials.new(s); m.use_nodes = True; nt = m.node_tree
        b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        b.inputs['Base Color'].default_value = (.004, .005, .006, 1); b.inputs['Roughness'].default_value = .12
        b.inputs['Emission Color'].default_value = (.02, .05, .09, 1); b.inputs['Emission Strength'].default_value = 1
        out[s] = m
    return out
