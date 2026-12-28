"""Final Cycles stills. Displays, scenery and switch positions come from the live page (see web/tools/dump.mjs),
so every picture shows one real moment of the simulation.

python blender/stills.py DATA_DIR OUT_DIR [shot,shot] [scale] [samples]
python blender/stills.py DATA_DIR model/flight-deck.blend     saves the scene, lit for day, with every camera
"""
import json, math, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cv2
import numpy as np
import bpy
from mathutils import Matrix, Vector
import build, look, mats

DAY = dict(world=dict(top=(.40, .48, .60), hor=(.80, .84, .88), ground=(.33, .31, .28), k=1.7), sun=3.6, sun_col=(1, .95, .87), size=1.4, fill=.8, soft=1.0, sky=.72, exposure=.30, screen=1.5, legend=.16, lamps=.4)
CALM = dict(DAY, fill=.45, soft=.40, exposure=.26)            # less lamp light, for shots with pale leather close to the camera
DUSK = dict(world=dict(top=(.05, .07, .17), hor=(.95, .50, .24), ground=(.09, .055, .04), k=.75), sun=2.7, sun_col=(1, .50, .20), size=2.0, fill=.10, sky=.85, exposure=.90, screen=.85, legend=.45, lamps=1.0)
NIGHT = dict(world=dict(top=(.004, .006, .014), hor=(.02, .03, .055), ground=(.003, .003, .004), k=.5), sun=.02, sun_col=(.6, .74, 1), size=1, fill=0, sky=2.0, exposure=1.35, screen=.55, legend=.75, lamps=1.7)
SHOTS = {  # data set, light, size, camera position, target, horizontal field of view, interior (grey, Lunar and black Alcantara if left out)
    'pilot':    ('day', DAY, (1440, 900), (-.290, -.800, 1.090), (-.085, .10, .775), 82),
    'tall':     ('day', DAY, (900, 1600), (-.285, -.870, 1.090), (-.115, .15, .74), 48),
    'door':     ('day', DAY, (1440, 900), (-.500, -.930, .985), (.140, -.260, .610), 88),
    'back':     ('day', CALM, (1440, 900), (-.030, -1.700, 1.080), (.0, -.10, .80), 80),
    'bench':    ('day', DAY, (1440, 900), (.020, -.950, 1.090), (-.010, -1.95, .55), 80),
    'panel':    ('dusk', DUSK, (1440, 900), (.060, -.700, .985), (.012, .02, .735), 70),
    'controllers': ('dusk', DUSK, (1080, 1350), (-.060, -.570, .900), (.0, -.170, .575), 46),
    'levers':   ('day', DAY, (1080, 1350), (-.250, -.840, .800), (.022, -.425, .450), 33),
    'stick':    ('day', DAY, (1080, 1350), (-.170, -.640, .930), (-.440, -.235, .680), 40),
    'overhead': ('day', CALM, (1080, 1350), (.050, -.975, .790), (.002, -.642, 1.165), 63),
    'night':    ('night', NIGHT, (1440, 900), (-.290, -.820, 1.090), (-.080, .10, .765), 84),
    'tan':      ('day', DAY, (1440, 900), (.440, -1.000, 1.070), (-.130, -.060, .660), 84, ('tan', 'champagne', 'leather')),
    'mocha':    ('day', DAY, (1440, 900), (-.040, -.930, 1.120), (.180, -1.90, .560), 78, ('tan', 'mocha', 'alcantara')),
}


def equirect(d, w=6400):
    """Six square views in cabin axes -> one panorama laid out the way Blender expects."""
    path = os.path.join(d, 'sky.jpg')
    if os.path.exists(path): return path
    hh = w // 2; u, v = np.meshgrid((np.arange(w) + .5) / w, (np.arange(hh) + .5) / hh); a = -(u - .5) * 2 * np.pi; e = (.5 - v) * np.pi
    D = np.stack([np.cos(a) * np.cos(e), np.sin(e), -np.sin(a) * np.cos(e)], -1).astype(np.float32); out = np.zeros((hh, w, 3), np.uint8)      # x, up, aft
    F = [((1, 0, 0), (0, 1, 0)), ((-1, 0, 0), (0, 1, 0)), ((0, 1, 0), (0, 0, 1)), ((0, -1, 0), (0, 0, -1)), ((0, 0, 1), (0, 1, 0)), ((0, 0, -1), (0, 1, 0))]
    dep = np.stack([D @ np.array(f[0], np.float32) for f in F], -1); best = dep.argmax(-1)
    for i, (f, up) in enumerate(F):
        im = cv2.imread(os.path.join(d, f'face{i}.jpg')); n = im.shape[0]; r = np.cross(f, up); m = best == i; q = D[m]; z = q @ np.array(f, np.float32)
        x = ((q @ r.astype(np.float32)) / z * .5 + .5) * n - .5; y = (.5 - (q @ np.array(up, np.float32)) / z * .5) * n - .5
        k = 30000; s = [cv2.remap(im, x[j:j + k].astype(np.float32).reshape(-1, 1), y[j:j + k].astype(np.float32).reshape(-1, 1), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).reshape(-1, 3) for j in range(0, len(x), k)]
        out[m] = np.vstack(s)
    cv2.imwrite(path, out, [cv2.IMWRITE_JPEG_QUALITY, 95]); return path


def world(L, sky):
    look.world(**L['world']); nt = bpy.context.scene.world.node_tree; bg = next(n for n in nt.nodes if n.type == 'BACKGROUND'); o = next(n for n in nt.nodes if n.type == 'OUTPUT_WORLD')
    t = nt.nodes.new('ShaderNodeTexEnvironment'); t.image = bpy.data.images.load(sky); b2 = nt.nodes.new('ShaderNodeBackground'); b2.inputs[1].default_value = L['sky']; lp = nt.nodes.new('ShaderNodeLightPath'); mx = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(t.outputs[0], b2.inputs[0]); nt.links.new(lp.outputs['Is Camera Ray'], mx.inputs[0]); nt.links.new(bg.outputs[0], mx.inputs[1]); nt.links.new(b2.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], o.inputs[0])


def pose(meta):
    for n, p in meta['poses'].items():
        ob = bpy.data.objects.get(n)
        if not ob: continue
        if 'home' not in ob: ob['home'] = [x for r in ob.matrix_local for x in r]
        H = ob['home']; H = Matrix([H[i * 4:i * 4 + 4] for i in range(4)])
        ob.matrix_local = H @ Matrix.Translation(p[3:6]) @ Matrix.Rotation(p[0], 4, 'X') @ Matrix.Rotation(p[1], 4, 'Y') @ Matrix.Rotation(p[2], 4, 'Z')
    pr = bpy.data.objects.get('ex_prop')
    if pr: pr.hide_render = meta['rpm'] > 500


def node(m, t): return next(n for n in m.node_tree.nodes if n.type == t)


def trim(*how):
    """One of the interiors on offer: (cabin, seat leather, accent)."""
    for k, (col, tex) in mats.scheme(*how).items():
        m = bpy.data.materials[k]; c = (*mats.srgb(col), 1)
        if k == 'perf': m.node_tree.nodes['tint'].inputs[7].default_value = c; continue
        node(m, 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = c
        if tex: node(m, 'TEX_IMAGE').image = mats._img(tex, data=True); node(m, 'BSDF_PRINCIPLED').inputs['Roughness'].default_value = .93 if 'suede' in tex else .46


def screens(d, k):
    for s in ('pfd', 'mfd', 'gtc1', 'gtc2'):
        m = bpy.data.materials['screen_' + s]; m.use_nodes = True; nt = m.node_tree; b = node(m, 'BSDF_PRINCIPLED'); t = next((n for n in nt.nodes if n.type == 'TEX_IMAGE'), None) or nt.nodes.new('ShaderNodeTexImage')
        im = bpy.data.images.load(os.path.join(d, s + '.png')); t.image = im; t.extension = 'EXTEND'; b.inputs['Base Color'].default_value = (.004, .005, .005, 1); b.inputs['Roughness'].default_value = .16; b.inputs['Specular IOR Level'].default_value = .10; nt.links.new(t.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = k
        for l in list(nt.links):
            if l.to_socket == b.inputs['Base Color']: nt.links.remove(l)


LAMPS = []
def lamps(meta, k):
    for o in LAMPS: bpy.data.objects.remove(o, do_unlink=True)
    LAMPS.clear(); kn = meta['kn']; on = 1 if meta['up'].get('panel') else 0

    def area(pos, to, size, e, sy=None, col=(1, .86, .70)):
        if e <= 1e-4: return
        l = bpy.data.lights.new('lamp', 'AREA'); l.shape = 'RECTANGLE' if sy else 'DISK'; l.size = size; l.energy = e; l.color = col
        if sy: l.size_y = sy
        o = bpy.data.objects.new('lamp', l); o.location = pos; o.rotation_euler = (Vector(to) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = False; bpy.context.scene.collection.objects.link(o); LAMPS.append(o)
    a = kn['accent'] * on * k; T = (1, .86, .68)
    for x, y, z, v in ((-.0305, -.3325, 1.136, 'taskL'), (.0305, -.3325, 1.136, 'taskR'), (-.0365, -1.4245, 1.150, 'taskRL'), (.0365, -1.4245, 1.150, 'taskRR')): area((x, y, z), (x * 8.6, y - .28, .44), .024, 2.0 * kn[v] * k, col=T)
    for sx in (-1, 1):
        area((sx * .30, .02, .470), (sx * .30, .10, 0), .20, 1.1 * a, .03); area((sx * .540, -.02, .225), (sx * .590, -.02, .150), .26, .09 * a, .012); area((sx * .30, -1.13, .230), (sx * .30, -1.35, 0), .24, .55 * a, .03); area((sx * .0980, -1.10, 1.2340), (sx * .30, -1.10, 1.330), 1.00, .90 * a, .010)
    b = node(bpy.data.materials['lamp'], 'BSDF_PRINCIPLED'); b.inputs['Emission Color'].default_value = (*mats.srgb('#ffdfae'), 1); b.inputs['Emission Strength'].default_value = 9.0 * max(kn['taskL'], kn['taskR'], kn['taskRL'], kn['taskRR']) * k


def plan(out, d, scale, spp):
    """The cabin from above with the roof off: the page uses it as a map. 1.5 m wide, 3.3 m long, nose up."""
    gone = [o for o in bpy.data.objects if o.type == 'MESH' and (o.name.startswith(('st_shell', 'st_glass', 'st_spine', 'st_strap', 'st_visor', 'st_ext', 'st_doors_rubber', 'ex_', 'cv_caps', 'lg_cv', 'hd_caps', 'bt_autoland', 'kn_task', 'lt_task', 'sw_cabin')) or (o.name == 'st_legends'))]
    for o in gone: o.hide_render = True
    look.world(k=2.4); look.cycles(int(600 * scale), int(1320 * scale), spp, exposure=.45); s = bpy.context.scene; s.render.film_transparent = True; s.render.image_settings.color_mode = 'RGBA'
    for o in [o for o in bpy.data.objects if o.type == 'LIGHT']: bpy.data.objects.remove(o, do_unlink=True)
    LAMPS.clear(); look.sun(elev=62, az=-70, k=3.2, size=6); c = look.camera((0, -1.23, 6), (0, -1.2301, 0), 50, 'plan'); c.data.type = 'ORTHO'; c.data.ortho_scale = 3.3; c.data.sensor_fit = 'VERTICAL'; c.rotation_euler = (0, 0, 0)
    look.shoot(os.path.join(out, 'plan.png'), c, 'PNG'); s.render.film_transparent = False
    for o in gone: o.hide_render = False


def light(d, L, meta):
    world(L, equirect(d)); pose(meta); screens(d, L['screen']); lamps(meta, L['lamps'])
    for o in [o for o in bpy.data.objects if o.type == 'LIGHT' and o.name.startswith(('sun', 'fill'))]: bpy.data.objects.remove(o, do_unlink=True)
    s = look.sun(k=L['sun'], col=L['sun_col'], size=L['size']); x, y, z = meta['sun']; s.rotation_euler = Vector((x, -z, y)).to_track_quat('Z', 'Y').to_euler()
    if L['fill']: look.fill(L['fill'])
    if L.get('soft'): look.softbox(L['soft'])
    node(bpy.data.materials['legend'], 'BSDF_PRINCIPLED').inputs['Emission Strength'].default_value = L['legend']


def save_blend(data, path):
    build.build(); d = os.path.join(data, 'day'); light(d, DAY, json.load(open(os.path.join(d, 'meta.json')))); look.cycles(1440, 900, 96, exposure=DAY['exposure']); cams = {}
    for n, (_, _, _, p, q, fov, *_) in SHOTS.items(): cams[n] = look.camera(p, q, fov, n)
    s = bpy.context.scene; s.camera = cams['pilot']; s.render.filepath = '//render.png'; bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(path), compress=True); print(path, f'{os.path.getsize(path) / 1e6:.1f} MB')


def main():
    if sys.argv[2].endswith('.blend'): return save_blend(*sys.argv[1:3])
    data, out = sys.argv[1:3]; names = sys.argv[3].split(',') if len(sys.argv) > 3 and sys.argv[3] != 'all' else [*SHOTS, 'plan']; scale = float(sys.argv[4]) if len(sys.argv) > 4 else 1; spp = int(sys.argv[5]) if len(sys.argv) > 5 else 96
    os.makedirs(out, exist_ok=True); build.build(); now = None
    for n in names:
        if n == 'plan': t = time.time(); trim(); meta = json.load(open(os.path.join(data, 'day', 'meta.json'))); pose(meta); screens(os.path.join(data, 'day'), 1.2); plan(out, data, scale, spp); now = None; print(f'plan {time.time() - t:.0f}s', flush=True); continue
        ds, L, (w, h), p, q, fov, *how = SHOTS[n]; d = os.path.join(data, ds); t = time.time(); trim(*(how[0] if how else ()))
        if (ds, L['fill']) != now:
            light(d, L, json.load(open(os.path.join(d, 'meta.json')))); now = (ds, L['fill'])
        look.cycles(int(w * scale), int(h * scale), spp, exposure=L['exposure']); s = bpy.context.scene; s.render.image_settings.color_mode = 'RGB'; s.cycles.adaptive_threshold = .025; s.cycles.denoising_prefilter = 'ACCURATE'
        c = look.camera(p, q, fov, n); c.data.sensor_fit = 'HORIZONTAL'; look.shoot(os.path.join(out, n + '.png'), c, 'PNG'); print(f'{n} {time.time() - t:.0f}s', flush=True)


if __name__ == '__main__': main()
