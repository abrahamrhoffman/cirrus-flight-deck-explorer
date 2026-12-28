"""Bakes light into the vertices with Cycles and writes model/flight-deck.glb.

Every vertex carries two extra colours, both square-root encoded:
  _DAY   light from sky and ground through the windows (colour, bounce included)
  _LAMP  three separately dimmable groups: R task lights, G accent and footwell strips, B display glow
Moving parts are nodes whose local axes are x = right, y = up the panel, z = out of the panel.
"""
import json, math, os, struct, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import bpy
from mathutils import Matrix, Vector
import build, look, mats

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP = ('glass', 'smoke', 'legend', 'screen_pfd', 'screen_mfd', 'screen_gtc1', 'screen_gtc2')
DAY_K, LAMP_K = 2.0, 1.0                       # full scale of the 8-bit values


def collect():
    """Flat arrays per object, in world space for baking and local space for export."""
    out = []; bpy.context.view_layer.update()
    for ob in bpy.data.objects:
        if ob.type != 'MESH': continue
        me = ob.data; me.calc_loop_triangles(); n = len(me.loops); nv = len(me.vertices)
        co = np.empty(nv * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
        lv = np.empty(n, np.int32); me.loops.foreach_get('vertex_index', lv)
        nr = np.empty(n * 3, np.float32); me.corner_normals.foreach_get('vector', nr); nr = nr.reshape(-1, 3)
        uv = np.empty(n * 2, np.float32); me.uv_layers['UVMap'].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
        T = len(me.loop_triangles); tl = np.empty(T * 3, np.int32); me.loop_triangles.foreach_get('loops', tl); tm = np.empty(T, np.int32); me.loop_triangles.foreach_get('material_index', tm)
        out.append(dict(ob=ob, name=ob.name, co=co, lv=lv, nr=nr, uv=uv, tri=tl.reshape(-1, 3), tm=tm, mats=[m.name for m in me.materials], M=np.array(ob.matrix_world)))
    return out


def bake(parts, spp):
    """One joined mesh, one triangle soup: bake to corner colours, then share between equal corners."""
    use = [p for p in parts if not all(m in SKIP for m in p['mats'])]; V, MI, names = [], [], []; k = 0; sl = {}
    for p in use:
        for m in p['mats']:
            if m not in names: names.append(m)
        c = p['tri'].reshape(-1); w = p['co'][p['lv'][c]] @ p['M'][:3, :3].T + p['M'][:3, 3]; nn = p['nr'][c] @ p['M'][:3, :3].T
        V.append((w, nn)); MI.append(np.array([names.index(m) for m in p['mats']])[p['tm']]); sl[p['name']] = (k, k + len(c)); k += len(c)
    P = np.concatenate([v[0] for v in V]); N = np.concatenate([v[1] for v in V]); MI = np.concatenate(MI)
    # nudge each corner towards its triangle centre and off the surface, so shared edges do not self-shadow
    C = P.reshape(-1, 3, 3).mean(1).repeat(3, 0); Q = P + (C - P) * .06
    me = bpy.data.meshes.new('bake'); me.from_pydata(Q.tolist(), [], np.arange(len(Q)).reshape(-1, 3).tolist())
    for n in names: me.materials.append(bpy.data.materials[n])
    me.polygons.foreach_set('material_index', MI.astype(np.int32)); me.uv_layers.new(name='UVMap'); me.shade_smooth(); me.normals_split_custom_set(N.tolist())
    at = me.color_attributes.new('L', 'FLOAT_COLOR', 'CORNER'); me.color_attributes.active_color = at
    ob = bpy.data.objects.new('bake', me); bpy.context.scene.collection.objects.link(ob)
    s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'; s.cycles.samples = spp; s.cycles.use_adaptive_sampling = False; s.cycles.max_bounces = 6; s.cycles.diffuse_bounces = 5; s.cycles.sample_clamp_indirect = 4
    s.cycles.caustics_reflective = s.cycles.caustics_refractive = False; b = s.render.bake; b.target = 'VERTEX_COLORS'; b.use_pass_direct = True; b.use_pass_indirect = True; b.use_pass_color = False
    # the originals would z-fight with the joined copy: hide them, keep the glass out of the way too
    for p in parts: p['ob'].hide_render = True
    for o in bpy.data.objects: o.select_set(False)
    ob.select_set(True); bpy.context.view_layer.objects.active = ob
    key = np.round(np.concatenate([P * 20000, N * 40], 1)).astype(np.int64); _, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.ravel(); cnt = np.bincount(inv)

    # neighbours along triangle edges, for one light smoothing pass over what noise is left
    I3 = inv.reshape(-1, 3); ea = np.concatenate([I3[:, 0], I3[:, 1], I3[:, 2], I3[:, 1], I3[:, 2], I3[:, 0]]); eb = np.concatenate([I3[:, 1], I3[:, 2], I3[:, 0], I3[:, 0], I3[:, 1], I3[:, 2]]); deg = np.maximum(np.bincount(ea, minlength=len(cnt)), 1)

    def run(tag, n):
        t = time.time(); s.cycles.samples = n; bpy.ops.object.bake(type='DIFFUSE'); a = np.empty(len(Q) * 4, np.float32); at_ = ob.data.color_attributes['L']; at_.data.foreach_get('color', a); a = a.reshape(-1, 4)[:, :3]
        a = np.nan_to_num(a); a = np.stack([np.bincount(inv, a[:, i]) / cnt for i in range(3)], 1); a = .55 * a + .45 * np.stack([np.bincount(ea, a[eb, i], minlength=len(a)) / deg for i in range(3)], 1); a = a[inv]; print(f'  {tag}: mean {a.mean():.3f}, max {a.max():.2f}, {time.time() - t:.0f}s', flush=True); return a

    lights = []
    def area(pos, to, size, e, shape='DISK', sy=None):
        l = bpy.data.lights.new('b', 'AREA'); l.shape = shape; l.size = size; l.energy = e
        if sy: l.size_y = sy
        o = bpy.data.objects.new('b', l); o.location = pos; o.rotation_euler = (Vector(to) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler(); s.collection.objects.link(o); lights.append(o)
    def clear():
        for o in lights: bpy.data.objects.remove(o, do_unlink=True)
        lights.clear()
    for m in bpy.data.materials:                    # no stray emission while baking
        if m.use_nodes:
            for n in m.node_tree.nodes:
                if n.type == 'BSDF_PRINCIPLED': n.inputs['Emission Strength'].default_value = 0
    look.world(k=1.0); day = run('day', spp * 2)
    look.world(k=0.0)
    for sx in (-1, 1): area((sx * .0305, -.3325, 1.1360), (sx * .27, -.62, .45), .024, 1.7)
    for sx in (-1, 1): area((sx * .0365, -1.4245, 1.1500), (sx * .30, -1.70, .40), .024, 1.2)
    task = run('task lights', spp); clear()
    for sx in (-1, 1): area((sx * .30, .02, .470), (sx * .30, .10, 0), .20, .60, 'RECTANGLE', .03)                   # under the dash
    for sx in (-1, 1): area((sx * .540, -.02, .225), (sx * .590, -.02, .150), .26, .05, 'RECTANGLE', .012)           # inside the knee pockets
    for sx in (-1, 1): area((sx * .30, -1.13, .230), (sx * .30, -1.35, 0), .24, .30, 'RECTANGLE', .03)               # back seat floor
    for sx in (-1, 1): area((sx * .0980, -1.10, 1.2340), (sx * .30, -1.10, 1.330), 1.00, .50, 'RECTANGLE', .010)        # along the overhead console
    acc = run('accent and footwell', spp); clear(); P = build.panel
    for fr, u, w, h, e in ((P.PFD, 0, *P.SCREEN, 1.0), (P.MFD, 0, *P.SCREEN, 1.0), (P.TOUCH, P.GTC_X[0], *P.GTC_SCREEN, .22), (P.TOUCH, P.GTC_X[1], *P.GTC_SCREEN, .22)): o = fr.pt(u, 0, .012); area(tuple(o), tuple(o + fr.n), w, e, 'RECTANGLE', h)
    glow = run('display glow', spp); clear()
    lum = lambda a: a @ np.array([.2126, .7152, .0722])
    lamp = np.stack([lum(task), lum(acc), lum(glow)], 1); bpy.data.objects.remove(ob, do_unlink=True)
    for p in parts: p['ob'].hide_render = False
    for p in use: a, b_ = sl[p['name']]; p['day'] = day[a:b_]; p['lamp'] = lamp[a:b_]
    return use


def probe(path):
    """Equirectangular view from between the front seats: reflections for the web version."""
    look.world(k=1.0); look.cycles(512, 256, 160, exposure=0); s = bpy.context.scene; c = bpy.data.cameras.new('p'); o = bpy.data.objects.new('p', c); s.collection.objects.link(o); c.type = 'PANO'; c.panorama_type = 'EQUIRECTANGULAR'
    o.location = (-.10, -.66, .99); o.rotation_euler = (math.pi / 2, 0, 0); s.view_settings.view_transform = 'Standard'; s.view_settings.look = 'None'; s.view_settings.exposure = -1.0; look.shoot(path, o, q=90)


# ---------------------------------------------------------------- GLB writer
class GLB:
    def __init__(self): self.bin = bytearray(); self.j = dict(asset=dict(version='2.0', generator='flight-deck export.py'), scene=0, scenes=[dict(nodes=[])], nodes=[], meshes=[], materials=[], accessors=[], bufferViews=[], textures=[], images=[], samplers=[dict(magFilter=9729, minFilter=9987, wrapS=10497, wrapT=10497)], extensionsUsed=['KHR_mesh_quantization', 'KHR_texture_transform'], extensionsRequired=['KHR_mesh_quantization'])
    def view(self, data, target=None):
        while len(self.bin) % 4: self.bin.append(0)
        d = dict(buffer=0, byteOffset=len(self.bin), byteLength=len(data)); self.bin += data
        if target: d['target'] = target
        self.j['bufferViews'].append(d); return len(self.j['bufferViews']) - 1
    def acc(self, a, ctype, typ, norm=False, target=34962, mm=False, stride=None):
        v = self.view(a.tobytes(), target); 
        if stride: self.j['bufferViews'][v]['byteStride'] = stride
        n = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[typ]; d = dict(bufferView=v, componentType=ctype, count=len(a), type=typ)
        if norm: d['normalized'] = True
        if mm: q = a.reshape(len(a), -1)[:, :n]; d['min'] = [int(x) if a.dtype.kind != 'f' else float(x) for x in q.min(0)]; d['max'] = [int(x) if a.dtype.kind != 'f' else float(x) for x in q.max(0)]
        self.j['accessors'].append(d); return len(self.j['accessors']) - 1
    def image(self, data, mime): self.j['images'].append(dict(bufferView=self.view(data), mimeType=mime)); self.j['textures'].append(dict(source=len(self.j['images']) - 1, sampler=0)); return len(self.j['textures']) - 1
    def save(self, path):
        self.j['buffers'] = [dict(byteLength=len(self.bin))]; js = json.dumps(self.j, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
        while len(self.bin) % 4: self.bin.append(0)
        with open(path, 'wb') as f: f.write(struct.pack('<III', 0x46546C67, 2, 28 + len(js) + len(self.bin))); f.write(struct.pack('<II', len(js), 0x4E4F534A)); f.write(js); f.write(struct.pack('<II', len(self.bin), 0x004E4942)); f.write(self.bin)


def write(parts, path):
    import cv2
    g = GLB(); mat = {}; tex = {}; enc = lambda a, k: np.clip(np.sqrt(np.clip(a, 0, None) / k) * 255 + .5, 0, 255).astype(np.uint8)
    def texture(name):
        if name not in tex:
            im = cv2.imread(os.path.join(mats.TEX, name), cv2.IMREAD_UNCHANGED)
            if name == 'legends.png': ok, b = cv2.imencode('.webp', im, [cv2.IMWRITE_WEBP_QUALITY, 92]); tex[name] = g.image(b.tobytes(), 'image/webp')
            else:
                n = 256; im = cv2.resize(im, (n * im.shape[1] // im.shape[0], n), interpolation=cv2.INTER_AREA); ok, b = cv2.imencode('.jpg', im, [cv2.IMWRITE_JPEG_QUALITY, 84]); tex[name] = g.image(b.tobytes(), 'image/jpeg')
        return tex[name]
    def material(name):
        if name in mat: return mat[name]
        d = dict(name=name)
        if name in mats.SPEC:
            col, rough, metal, tx, size, nk, ex = mats.SPEC[name]; p = dict(roughnessFactor=rough, metallicFactor=metal)
            if col: p['baseColorFactor'] = [*[round(x, 4) for x in mats.srgb(col)], 1]
            if tx:
                t = dict(index=texture(tx), extensions=dict(KHR_texture_transform=dict(scale=[1 / size, 1 / size])))
                if nk: t['scale'] = nk; d['normalTexture'] = t
                else: p['baseColorTexture'] = t
            if ex.get('emit'): d['emissiveFactor'] = [round(x, 4) for x in mats.srgb(ex['emit'][0])]
            d['pbrMetallicRoughness'] = p
        elif name == 'legend':
            t = dict(index=texture('legends.png')); d.update(pbrMetallicRoughness=dict(baseColorTexture=t, metallicFactor=0, roughnessFactor=.5), emissiveTexture=t, emissiveFactor=[.4, .4, .4], alphaMode='BLEND')
            for x in ('EXT_texture_webp',):
                if x not in g.j['extensionsUsed']: g.j['extensionsUsed'].append(x)
        elif name == 'smoke': d.update(pbrMetallicRoughness=dict(baseColorFactor=[.02, .025, .025, .8], metallicFactor=0, roughnessFactor=.05), alphaMode='BLEND')
        elif name == 'glass': d.update(pbrMetallicRoughness=dict(baseColorFactor=[.75, .85, .8, .08], metallicFactor=0, roughnessFactor=.02), alphaMode='BLEND')
        else: d.update(pbrMetallicRoughness=dict(baseColorFactor=[.01, .012, .014, 1], metallicFactor=0, roughnessFactor=.15))
        g.j['materials'].append(d); mat[name] = len(g.j['materials']) - 1; return mat[name]
    Cn = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0], [0, 0, 0, 1.]]); ids = {}; tris = verts = 0
    for p in parts:
        moving = 'moving' in p['ob'] or p['name'].startswith('lg_'); c = p['tri'].reshape(-1); co = p['co'][p['lv'][c]]; nr = p['nr'][c]; uv = p['uv'][c].copy(); uv[:, 1] = -uv[:, 1] if p['mats'][0] not in ('legend',) and not p['mats'][0].startswith('screen') else 1 - uv[:, 1]
        if not moving: co = co @ Cn[:3, :3].T; nr = nr @ Cn[:3, :3].T
        lo, hi = co.min(0), co.max(0); ctr = (lo + hi) / 2; ext = float((hi - lo).max() / 2) or 1e-3; ext *= 1.0001; q = np.round((co - ctr) / ext * 32767).astype(np.int16); prims = []
        for mi, mn in enumerate(p['mats']):
            t = np.repeat(p['tm'] == mi, 3)
            if not t.any(): continue
            textured = mn == 'legend' or mn.startswith('screen') or (mn in mats.SPEC and mats.SPEC[mn][3]); lit = 'day' in p
            nn = np.round(nr[t] * 127).astype(np.int8); cols = [q[t].astype(np.int32), nn.astype(np.int32)]
            if textured: cols.append(np.round(uv[t] * (8192 if mn != 'legend' else 65535)).astype(np.int32))
            if lit: D, La = enc(p['day'][t], DAY_K), enc(p['lamp'][t], LAMP_K); cols += [D.astype(np.int32), La.astype(np.int32)]
            K = np.concatenate(cols, 1); _, first, inv = np.unique(K[:, :K.shape[1]], axis=0, return_index=True, return_inverse=True); inv = inv.ravel()
            # keep first-seen order for better cache use and compression
            order = np.argsort(first); rank = np.empty_like(order); rank[order] = np.arange(len(order)); idx = rank[inv]; f = first[order]; T3 = idx.reshape(-1, 3); T3 = T3[(T3[:, 0] != T3[:, 1]) & (T3[:, 1] != T3[:, 2]) & (T3[:, 0] != T3[:, 2])]
            pad = lambda a, w: np.concatenate([a, np.zeros((len(a), w), a.dtype)], 1)
            at = dict(POSITION=g.acc(pad(q[t][f], 1), 5122, 'VEC3', True, mm=True, stride=8), NORMAL=g.acc(pad(nn[f], 1), 5120, 'VEC3', True, stride=4))
            if textured: at['TEXCOORD_0'] = g.acc(uv[t][f].astype(np.float32), 5126, 'VEC2')
            if lit: at['_DAY'] = g.acc(pad(D[f], 1), 5121, 'VEC3', True, stride=4); at['_LAMP'] = g.acc(pad(La[f], 1), 5121, 'VEC3', True, stride=4)
            ix = T3.reshape(-1); ix = ix.astype(np.uint16 if len(f) < 65535 else np.uint32); prims.append(dict(attributes=at, indices=g.acc(ix, 5123 if ix.dtype == np.uint16 else 5125, 'SCALAR', target=34963), material=material(mn))); tris += len(T3); verts += len(f)
        g.j['meshes'].append(dict(name=p['name'], primitives=prims)); mesh = len(g.j['meshes']) - 1
        # quantised mesh sits on a child node, so the named node keeps a clean pivot
        g.j['nodes'].append(dict(name=p['name'] + '_mesh' if moving else p['name'], mesh=mesh, translation=[float(x) for x in ctr], scale=[ext] * 3)); mn_ = len(g.j['nodes']) - 1
        if moving:
            pa = p['ob'].parent; M = np.array(p['ob'].matrix_local if not pa else pa.matrix_world.inverted() @ p['ob'].matrix_world)
            if not pa: M = Cn @ M
            ex = {k: p['ob'][k] for k in ('kind',) if k in p['ob']}; nd = dict(name=p['name'], matrix=[float(x) for x in M.T.reshape(-1)], children=[mn_])
            if ex: nd['extras'] = ex
            g.j['nodes'].append(nd); ids[p['name']] = len(g.j['nodes']) - 1; p['node'] = ids[p['name']]
        else: g.j['scenes'][0]['nodes'].append(mn_)
    for p in parts:
        if 'node' in p:
            pa = p['ob'].parent
            if pa: g.j['nodes'][ids[pa.name]]['children'].append(p['node'])
            else: g.j['scenes'][0]['nodes'].append(p['node'])
    g.save(path); print(f'{path}: {tris} triangles, {verts} vertices, {os.path.getsize(path) / 1e6:.2f} MB, {len(g.j["meshes"])} meshes')


def paint(path):
    """New colours, roughness and metalness from mats.py for a model that is already baked."""
    b = open(path, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n])
    for m in j['materials']:
        if m['name'] in mats.SPEC:
            col, rough, metal, tx, size, nk, ex = mats.SPEC[m['name']]; p = m['pbrMetallicRoughness']; p.update(roughnessFactor=rough, metallicFactor=metal)
            if col: p['baseColorFactor'] = [*[round(x, 4) for x in mats.srgb(col)], 1]
            if nk and 'normalTexture' in m: m['normalTexture']['scale'] = nk
    js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4); rest = b[20 + n:]
    open(path, 'wb').write(struct.pack('<III', 0x46546C67, 2, 20 + len(js) + len(rest)) + struct.pack('<II', len(js), 0x4E4F534A) + js + rest); print('painted', path)


if __name__ == '__main__':
    if '--paint' in sys.argv: paint(os.path.join(ROOT, 'model', 'flight-deck.glb')); sys.exit()
    spp = int(sys.argv[1]) if len(sys.argv) > 1 else 96; t = time.time(); sc, made = build.build(); parts = collect(); print('parts', len(parts)); bake(parts, spp)
    os.makedirs(os.path.join(ROOT, 'model'), exist_ok=True); write(parts, os.path.join(ROOT, 'model', 'flight-deck.glb'))
    if '--probe' in sys.argv: probe(os.path.join(ROOT, 'model', 'cabin-probe.jpg'))
    print(f'done in {time.time() - t:.0f}s')
