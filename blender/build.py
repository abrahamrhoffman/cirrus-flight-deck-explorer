"""Builds the whole cockpit. Usage: python build.py [out.blend]"""
import sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
import mats, geo, panel
from labels import Labels


def add_labels(sc, M, made):
    if not sc.labels.items: return
    png = os.path.join(mats.TEX, 'legends.png'); owners = {id(i): o for o, v in getattr(sc, 'lids', {}).items() for i in v}; ms = sc.labels.bake(png, owners)
    mt = bpy.data.materials.new('legend'); mt.use_nodes = True; nt = mt.node_tree
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); t = nt.nodes.new('ShaderNodeTexImage')
    im = bpy.data.images.load(png); im.alpha_mode = 'CHANNEL_PACKED'; t.image = im
    nt.links.new(t.outputs[0], b.inputs['Base Color']); nt.links.new(t.outputs[0], b.inputs['Emission Color']); nt.links.new(t.outputs[1], b.inputs['Alpha'])
    b.inputs['Emission Strength'].default_value = .12; b.inputs['Roughness'].default_value = .5
    try: mt.surface_render_method = 'BLENDED'
    except Exception: pass
    M['legend'] = mt
    for own, m in ms.items():
        if own is None:
            ob = geo.obj('st_legends', m, [mt], None); ob['static'] = 1; ob['group'] = 'legends'; bpy.context.scene.collection.objects.link(ob)
        else:
            W = np.array(sc.moving[own]['frame'].matrix.inverted()); m.v = m.v @ W[:3, :3].T + W[:3, 3]
            ob = geo.obj('lg_' + own, m, [mt], None); bpy.context.scene.collection.objects.link(ob); ob.parent = made[own]


def add_lid_legends(sc, M, made):
    """Legends that ride on a hinged lid get their own small atlas and move with it (lid legends)."""
    for owner, items in (('ln_fuel', getattr(sc, 'lid_labels', None)), ('cv_caps', getattr(sc, 'caps_labels', None))):
        if not items: continue
        for it in items: sc.labels.add(it[0], it[1], it[2], it[3], it[4], it[5])
        sc.lids = getattr(sc, 'lids', {}); sc.lids[owner] = [i for i in sc.labels.items[-len(items):]]


def build(parts=None):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats.make_textures(); M = mats.make_materials(); sc = geo.Scene(M); sc.labels = Labels()
    import importlib
    for nm in parts or ['cabin', 'panel', 'console', 'seats', 'overhead']:
        importlib.import_module(nm).build(sc)
    made = sc.build(); add_lid_legends(sc, M, made); add_labels(sc, M, made)
    return sc, made


if __name__ == '__main__':
    t = time.time(); sc, made = build()
    out = sys.argv[1] if len(sys.argv) > 1 else 'flight-deck.blend'
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(out), compress=True)
    tri = sum(len(p.vertices) - 2 for o in bpy.data.objects if o.type == 'MESH' for p in o.data.polygons)
    print(f'{len(bpy.data.objects)} objects, {tri} triangles, {time.time() - t:.1f}s -> {out}')
