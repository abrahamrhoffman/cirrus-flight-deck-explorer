"""Tileable textures (made with numpy) and the material set. The colours follow the options Cirrus offers for the G7+:
two cabins, five leathers, and either matching leather or black Alcantara for the accents."""
import os
import numpy as np
import cv2
import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.environ.get('FLIGHT_DECK_TEX') or os.path.join(HERE, 'textures')          # generated on every build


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
    if not force and os.path.exists(os.path.join(TEX, 'perf.jpg')): return
    n = 512
    a, b, c = _cells(n, 1500, rng)
    peb = np.clip((b - a) / c * 2.2, 0, 1) ** .55
    h = _wrap_blur(peb, .9) + .10 * _noise(n, 1.1, rng) + .22 * _noise(n, 22, rng)
    out('leather_n.jpg', _normal(h, 1.05))
    h = _noise(n, 1.0, rng) * .5 + _noise(n, 2.6, rng) * .6 + _noise(n, 30, rng) * .5
    out('suede_n.jpg', _normal(h, .42))
    a, b, c = _cells(n, 5200, rng)
    h = np.clip(1 - a / c * 1.3, 0, 1) + .25 * _noise(n, 1.3, rng); out('carpet_n.jpg', _normal(h, 1.5))
    # brushed metal: fine lines along x
    q = rng.standard_normal((n, n)).astype(np.float32); p = 256; q = cv2.GaussianBlur(np.pad(q, ((8, 8), (p, p)), mode='wrap'), (0, 0), sigmaX=60, sigmaY=.7)[8:-8, p:-p]; h = (q - q.mean()) / q.std()
    out('brushed_n.jpg', _normal(h, .30))
    # perforated leather: a tint map with staggered round holes
    y, x = np.mgrid[0:n, 0:n].astype(np.float32); k = n / 16; img = np.full((n, n), 255.0, np.float32)
    for ox, oy in ((0, 0), (.5, .5)): d = np.hypot(((x / k + ox) % 1 - .5) * k, ((y / k + oy) % 1 - .5) * k); img = np.minimum(img, 60 + 195 * np.clip((d - k * .155) / (k * .07), 0, 1))
    img *= 1 - .05 * np.clip(_noise(n, 3, rng), -1, 1); out('perf.jpg', np.clip(np.dstack([img] * 3), 0, 255).astype(np.uint8))


# The options, as sold: cabin (upper lining, lower leather, carpet), seat leather with its thread, accent.
CABINS = {'grey': dict(suede='#b7b0a7', skin='#444547', carpet='#2a2a2b'), 'tan': dict(suede='#c4ae8c', skin='#8c683f', carpet='#231d16')}
LEATHERS = {'obsidian': ('#2b2b2c', '#1c1c1d'), 'lunar': ('#c6beb4', '#a59d93'), 'graphite': ('#62615f', '#50504e'), 'champagne': ('#dcc69e', '#bda67e'), 'mocha': ('#a67d4a', '#87643a')}
PAIRS = {'grey': ('obsidian', 'lunar', 'graphite'), 'tan': ('champagne', 'mocha', 'obsidian')}
ALCANTARA, OBSIDIAN = '#232324', '#29292a'


def scheme(cabin='grey', seats='lunar', accent='alcantara'):
    """Material colours for one configuration: {material: (colour, texture or None)}."""
    lea, thread = LEATHERS[seats]; alc = accent == 'alcantara'; out = {k: (v, None) for k, v in CABINS[cabin].items()}
    out.update(leather=(lea, None), perf=(lea, None), stitch=(thread, None), accent=(ALCANTARA, 'suede_n.jpg') if alc else (lea, 'leather_n.jpg'), grip=(ALCANTARA, 'suede_n.jpg') if alc else (OBSIDIAN, 'leather_n.jpg')); return out


SPEC = {  # colour, roughness, metallic, texture, tile size in metres, normal strength, extras
    'suede':    ('#b7b0a7', .96, 0, 'suede_n.jpg', .060, .30, {}),
    'skin':     ('#444547', .52, 0, 'leather_n.jpg', .085, .45, {}),
    'leather':  ('#c6beb4', .46, 0, 'leather_n.jpg', .085, .50, {}),
    'perf':     ('#c6beb4', .50, 0, 'perf.jpg', .050, 0, {}),
    'accent':   (ALCANTARA, .93, 0, 'suede_n.jpg', .07, .55, {}),
    'grip':     (ALCANTARA, .93, 0, 'suede_n.jpg', .07, .55, {}),
    'stitch':   ('#a59d93', .60, 0, None, 0, 0, {}),
    'hood':     ('#272728', .60, 0, 'leather_n.jpg', .085, .40, {}),
    'lining':   ('#1f1f20', .95, 0, 'carpet_n.jpg', .05, .6, {}),
    'carpet':   ('#2a2a2b', 1.0, 0, 'carpet_n.jpg', .06, 1.0, {}),
    'band':     ('#5a5b5d', .40, .60, 'brushed_n.jpg', .16, .035, {}),
    'flute':    ('#7f7c77', .36, .80, 'brushed_n.jpg', .14, .06, {}),
    'silver':   ('#c9cacb', .36, .90, 'brushed_n.jpg', .11, .07, {}),
    'lever':    ('#c9c8c2', .42, 0, None, 0, 0, {}),
    'satin':    ('#808184', .34, .7, None, 0, 0, {}),
    'steel':    ('#d6d8da', .16, 1, None, 0, 0, {}),
    'gold':     ('#a98440', .38, .9, None, 0, 0, {}),
    'line':     ('#22479a', .42, 0, None, 0, 0, {}),
    'panel':    ('#272728', .66, 0, None, 0, 0, {}),
    'bezel':    ('#2c2c2e', .50, .15, None, 0, 0, {}),
    'black':    ('#1f1f20', .46, 0, None, 0, 0, {}),
    'black2':   ('#282829', .60, 0, None, 0, 0, {}),
    'key':      ('#303031', .52, 0, None, 0, 0, {}),
    'paddle':   ('#55575a', .50, 0, None, 0, 0, {}),
    'plastic':  ('#8f9092', .55, 0, None, 0, 0, {}),
    'gloss':    ('#040505', .07, 0, None, 0, 0, {'coat': .7}),
    'rubber':   ('#141414', .78, 0, None, 0, 0, {}),
    'red':      ('#b0171c', .34, 0, None, 0, 0, {}),
    'redplate': ('#b2121b', .45, 0, None, 0, 0, {}),
    'redlens':  ('#c01510', .16, 0, None, 0, 0, {'emit': ('#ff2a12', .5)}),
    'blue':     ('#1687b8', .4, 0, None, 0, 0, {'emit': ('#2ab4ec', .9)}),
    'cyan':     ('#1fb7c9', .4, 0, None, 0, 0, {'emit': ('#22d0e4', .8)}),
    'green':    ('#1d8f45', .4, 0, None, 0, 0, {'emit': ('#2fe070', .25)}),
    'led':      ('#f4f3ec', .4, 0, None, 0, 0, {'emit': ('#fffdf2', .55)}),
    'amber':    ('#b89a4e', .35, .2, None, 0, 0, {}),
    'ivory':    ('#ece9e2', .5, 0, None, 0, 0, {}),
    'web':      ('#232324', .82, 0, 'suede_n.jpg', .03, .8, {}),
    'lamp':     ('#a3a6a4', .16, 0, None, 0, 0, {'emit': ('#ffdfae', 0.0)}),
    'strip':    ('#fff0d6', .4, 0, None, 0, 0, {'emit': ('#ffc987', 0.0)}),
    'paint':    ('#e8e9ea', .22, 0, None, 0, 0, {'coat': .7}),
    'paint2':   ('#3d434a', .24, 0, None, 0, 0, {'coat': .7}),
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
            mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / size, 1 / size, 1)
            t = nt.nodes.new('ShaderNodeTexImage'); t.image = _img(tex, data=nk > 0)
            nt.links.new(uv.outputs[0], mp.inputs[0]); nt.links.new(mp.outputs[0], t.inputs[0])
            if nk > 0:
                nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = nk
                nt.links.new(t.outputs[0], nm.inputs['Color']); nt.links.new(nm.outputs[0], b.inputs['Normal'])
            else:
                mx = nt.nodes.new('ShaderNodeMix'); mx.name = 'tint'; mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1; mx.inputs[7].default_value = (*srgb(col), 1)
                nt.links.new(t.outputs[0], mx.inputs[6]); nt.links.new(mx.outputs[2], b.inputs['Base Color'])
        out[name] = m
    # window glass: cheap thin sheet (clear with a little reflection)
    g = bpy.data.materials.new('glass'); g.use_nodes = True; nt = g.node_tree; nt.nodes.clear()
    o = nt.nodes.new('ShaderNodeOutputMaterial'); mix = nt.nodes.new('ShaderNodeMixShader'); tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    gl = nt.nodes.new('ShaderNodeBsdfGlossy'); lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = .5; pw = nt.nodes.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 5; fr = nt.nodes.new('ShaderNodeMath'); fr.operation = 'MULTIPLY_ADD'; fr.inputs[1].default_value = .80; fr.inputs[2].default_value = .045
    nt.links.new(lw.outputs['Facing'], pw.inputs[0]); nt.links.new(pw.outputs[0], fr.inputs[0])          # Schlick, the same from either side
    tr.inputs[0].default_value = (.93, .965, .95, 1); gl.inputs['Roughness'].default_value = .0
    nt.links.new(fr.outputs[0], mix.inputs[0]); nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(gl.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], o.inputs[0])
    out['glass'] = g
    # smoked visor blade: the same sheet, much darker
    v = g.copy(); v.name = 'smoke'; next(n for n in v.node_tree.nodes if n.type == 'BSDF_TRANSPARENT').inputs[0].default_value = (.10, .12, .12, 1); out['smoke'] = v
    for s in ('screen_pfd', 'screen_mfd', 'screen_gtc1', 'screen_gtc2'):
        m = bpy.data.materials.new(s); m.use_nodes = True; nt = m.node_tree
        b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        b.inputs['Base Color'].default_value = (.004, .005, .006, 1); b.inputs['Roughness'].default_value = .12
        b.inputs['Emission Color'].default_value = (.02, .05, .09, 1); b.inputs['Emission Strength'].default_value = 1
        out[s] = m
    return out
