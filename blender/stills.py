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
import build, look, mats, panel

DAY = dict(world=dict(k=2.2), sun=6.0, sun_col=(1, .93, .82), size=1.1, fill=1.0, sky=.72, exposure=.42, screen=1.5, legend=.16, lamps=.6)
DUSK = dict(world=dict(top=(.05, .07, .17), hor=(.95, .50, .24), ground=(.09, .055, .04), k=.75), sun=2.7, sun_col=(1, .50, .20), size=2.0, fill=.10, sky=.85, exposure=.90, screen=.85, legend=.45, lamps=1.0)
NIGHT = dict(world=dict(top=(.004, .006, .014), hor=(.02, .03, .055), ground=(.003, .003, .004), k=.5), sun=.02, sun_col=(.6, .74, 1), size=1, fill=0, sky=2.0, exposure=1.35, screen=.55, legend=.75, lamps=1.7)
TRIM = {  # the schemes offered on the page (web/src/stage.js); wood is a tint over the walnut picture
    'spruce': dict(spruce='#1f302b', suede='#b3a386', carpet='#26302b', brass='#b48a4c', wood=(1, 1, 1)),
    'tan': dict(spruce='#57483a', suede='#c6b593', carpet='#4a3f33', brass='#b48a4c', wood=(1.4, 1.26, 1.1)),
    'grey': dict(spruce='#3c4046', suede='#b3b6ba', carpet='#34373c', brass='#a9aeb3', wood=(.30, .58, 1.35)),
    'cognac': dict(cognac='#6b371b', oat='#c4ae8b'), 'obsidian': dict(cognac='#1c1d1f', oat='#8f9294'),
    'lunar': dict(cognac='#b9b7b1', oat='#6d6f72'), 'graphite': dict(cognac='#4b4e53', oat='#a9abad'),
}
SHOTS = {  # data set, light, size, camera position, target, horizontal field of view, interior (spruce and cognac if left out)
    'pilot':    ('day', DAY, (1440, 900), (-.285, -.80, 1.085), (-.105, .10, .775), 82),
    'tall':     ('day', DAY, (900, 1600), (-.275, -.87, 1.085), (-.105, .15, .74), 48),
    'back':     ('day', DAY, (1440, 900), (-.02, -1.90, 1.055), (.0, -.10, .80), 80),
    'bench':    ('day', DAY, (1440, 900), (.03, -.93, 1.075), (-.02, -2.0, .50), 82),
    'panel':    ('dusk', DUSK, (1440, 900), (.10, -.655, .955), (.012, .02, .750), 70),
    'controllers': ('dusk', DUSK, (1080, 1350), (.03, -.52, .86), (.0, -.13, .575), 46),
    'levers':   ('day', DAY, (1080, 1350), (-.20, -.80, .70), (.012, -.38, .385), 34),
    'stick':    ('day', DAY, (1080, 1350), (-.105, -.60, .915), (-.455, -.145, .715), 41),
    'overhead': ('day', DAY, (1080, 1350), (.03, -.70, .80), (.0, -.50, 1.215), 40),
    'night':    ('night', NIGHT, (1440, 900), (-.285, -.82, 1.085), (-.10, .10, .765), 84),
    'grey':     ('day', DAY, (1440, 900), (.34, -.98, 1.10), (-.16, .02, .68), 82, ('grey', 'obsidian')),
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


def trim(cabin='spruce', seats='cognac'):
    for k, v in {**TRIM[cabin], **TRIM[seats]}.items():
        if k != 'wood': node(bpy.data.materials[k], 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (*mats.srgb(v), 1); continue
        nt = bpy.data.materials['walnut'].node_tree; mx = nt.nodes.get('tint')
        if not mx:
            mx = nt.nodes.new('ShaderNodeMix'); mx.name = 'tint'; mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1; b = node(bpy.data.materials['walnut'], 'BSDF_PRINCIPLED'); t = node(bpy.data.materials['walnut'], 'TEX_IMAGE'); nt.links.new(t.outputs[0], mx.inputs[6]); nt.links.new(mx.outputs[2], b.inputs['Base Color'])
        mx.inputs[7].default_value = (*v, 1)


def screens(d, k):
    for s in ('pfd', 'mfd', 'gtc1', 'gtc2'):
        m = bpy.data.materials['screen_' + s]; m.use_nodes = True; nt = m.node_tree; b = node(m, 'BSDF_PRINCIPLED'); t = next((n for n in nt.nodes if n.type == 'TEX_IMAGE'), None) or nt.nodes.new('ShaderNodeTexImage')
        im = bpy.data.images.load(os.path.join(d, s + '.png')); t.image = im; t.extension = 'EXTEND'; b.inputs['Base Color'].default_value = (.004, .005, .005, 1); b.inputs['Roughness'].default_value = .16; nt.links.new(t.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = k
        for l in list(nt.links):
            if l.to_socket == b.inputs['Base Color']: nt.links.remove(l)


def compass(hdg):
    """Standby compass card turned to the heading. The real thing reads right to left, so its lettering runs backwards round the drum."""
    from PIL import Image, ImageDraw, ImageFont, ImageOps
    W, H = 2880, 136; im = Image.new('RGB', (W, H), '#e9dfc8'); d = ImageDraw.Draw(im); ft = ImageFont.truetype(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fonts', 'B612-Bold.ttf'), 64)
    for a in range(0, 360, 5): w = 2 if a % 30 else 3; d.rectangle([a * 8 - w, 0, a * 8 + w, 18 if a % 10 else 38], fill='#171310')
    for i, t in enumerate(['N', '3', '6', 'E', '12', '15', 'S', '21', '24', 'W', '30', '33']):
        g = Image.new('L', (140, 80), 0); ImageDraw.Draw(g).text((70, 40), t, font=ft, fill=255, anchor='mm'); g = ImageOps.mirror(g)
        for x in ((i * 240,) if i else (0, W)): im.paste('#171310', (x - 70, 50), g)
    p = os.path.join(mats.TEX, 'compass.png'); im.save(p); o = bpy.data.objects.get('compass_card')
    if o: bpy.data.objects.remove(o, do_unlink=True)
    n = 41; th = np.linspace(-1.35, 1.35, n); y = -.262; z = float(panel.cabin.ZR(y)) - .052 + .001; r = .0169; V = [(r * math.sin(a), y - .0105 - r * math.cos(a), z + s * .0084) for s in (-1, 1) for a in th]; F = [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)]
    me = bpy.data.meshes.new('compass_card'); me.from_pydata(V, [], F); uv = me.uv_layers.new(name='UVMap')
    for l in me.loops: k = l.vertex_index; uv.data[l.index].uv = ((hdg - math.degrees(th[k % n])) / 360, k // n)
    m = bpy.data.materials.new('compass_card'); m.use_nodes = True; t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(p, check_existing=False); b = node(m, 'BSDF_PRINCIPLED'); b.inputs['Roughness'].default_value = .5; m.node_tree.links.new(t.outputs[0], b.inputs['Base Color']); me.materials.append(m)
    o = bpy.data.objects.new('compass_card', me); bpy.context.scene.collection.objects.link(o)


LAMPS = []
def lamps(meta, k):
    for o in LAMPS: bpy.data.objects.remove(o, do_unlink=True)
    LAMPS.clear(); kn = meta['kn']; on = 1 if meta['up'].get('panel') else 0

    def area(pos, to, size, e, sy=None, col=(1, .72, .45)):
        if e <= 1e-4: return
        l = bpy.data.lights.new('lamp', 'AREA'); l.shape = 'RECTANGLE' if sy else 'DISK'; l.size = size; l.energy = e; l.color = col
        if sy: l.size_y = sy
        o = bpy.data.objects.new('lamp', l); o.location = pos; o.rotation_euler = (Vector(to) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = False; bpy.context.scene.collection.objects.link(o); LAMPS.append(o)
    a = kn['accent'] * on * k; T = (1, .80, .56)
    for x, y, v in ((-.047, -.40, 'taskL'), (.047, -.40, 'taskR'), (-.030, -1.485, 'taskRL'), (.030, -1.485, 'taskRR')): area((x, y, 1.198 if y > -1 else 1.195), (x * 6, y - .30, .2), .02, 2.2 * kn[v] * k, col=T)
    for sx in (-1, 1):
        area((sx * .085, -1.52, 1.205), (sx * .6, -1.52, .9), 1.1, 2.0 * a, .012); area((sx * .30, .12, .535), (sx * .30, .16, 0), .16, 1.3 * a, .03); area((sx * .52, -.10, .365), (sx * .56, .15, .12), .05, .09 * a)
    area((0, -1.10, .10), (0, -1.6, .0), .12, .8 * a, .03)
    for n, v, c in (('strip', 5.0 * a, '#ffc987'), ('lamp', 9.0 * max(kn['taskL'], kn['taskR'], kn['taskRL'], kn['taskRR']) * k, '#ffdfae')):
        b = node(bpy.data.materials[n], 'BSDF_PRINCIPLED'); b.inputs['Emission Color'].default_value = (*mats.srgb(c), 1); b.inputs['Emission Strength'].default_value = v


def plan(out, d, scale, spp):
    """The cabin from above with the roof off: the page uses it as a map. 1.5 m wide, 3.3 m long, nose up."""
    gone = [o for o in bpy.data.objects if o.type == 'MESH' and (o.name.startswith(('st_shell', 'st_glass', 'st_trim', 'st_spine', 'st_compass', 'compass_card', 'st_ext', 'ex_', 'cv_caps', 'lg_cv', 'hd_caps', 'bt_autoland', 'kn_task', 'lt_task')) or (o.name == 'st_legends'))]
    for o in gone: o.hide_render = True
    look.world(k=2.4); look.cycles(int(600 * scale), int(1320 * scale), spp, exposure=.45); s = bpy.context.scene; s.render.film_transparent = True; s.render.image_settings.color_mode = 'RGBA'
    for o in [o for o in bpy.data.objects if o.type == 'LIGHT']: bpy.data.objects.remove(o, do_unlink=True)
    LAMPS.clear(); look.sun(elev=62, az=-70, k=3.2, size=6); c = look.camera((0, -1.23, 6), (0, -1.2301, 0), 50, 'plan'); c.data.type = 'ORTHO'; c.data.ortho_scale = 3.3; c.data.sensor_fit = 'VERTICAL'; c.rotation_euler = (0, 0, 0)
    look.shoot(os.path.join(out, 'plan.png'), c, 'PNG'); s.render.film_transparent = False
    for o in gone: o.hide_render = False


def light(d, L, meta):
    world(L, equirect(d)); pose(meta); screens(d, L['screen']); compass(meta.get('hdg', 0)); lamps(meta, L['lamps'])
    for o in [o for o in bpy.data.objects if o.type == 'LIGHT' and o.name.startswith(('sun', 'fill'))]: bpy.data.objects.remove(o, do_unlink=True)
    s = look.sun(k=L['sun'], col=L['sun_col'], size=L['size']); x, y, z = meta['sun']; s.rotation_euler = Vector((x, -z, y)).to_track_quat('Z', 'Y').to_euler()
    if L['fill']: look.fill(L['fill'])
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
        if n == 'plan': t = time.time(); meta = json.load(open(os.path.join(data, 'day', 'meta.json'))); pose(meta); screens(os.path.join(data, 'day'), 1.2); plan(out, data, scale, spp); now = None; print(f'plan {time.time() - t:.0f}s', flush=True); continue
        ds, L, (w, h), p, q, fov, *how = SHOTS[n]; d = os.path.join(data, ds); t = time.time(); trim(*(how[0] if how else ()))
        if ds != now:
            light(d, L, json.load(open(os.path.join(d, 'meta.json')))); now = ds
        look.cycles(int(w * scale), int(h * scale), spp, exposure=L['exposure']); s = bpy.context.scene; s.render.image_settings.color_mode = 'RGB'; s.cycles.adaptive_threshold = .025; s.cycles.denoising_prefilter = 'ACCURATE'
        c = look.camera(p, q, fov, n); c.data.sensor_fit = 'HORIZONTAL'; look.shoot(os.path.join(out, n + '.png'), c, 'PNG'); print(f'{n} {time.time() - t:.0f}s', flush=True)


if __name__ == '__main__': main()
