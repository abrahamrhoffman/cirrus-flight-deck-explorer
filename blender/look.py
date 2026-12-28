"""Camera, light and world shared by previews and final renders."""
import math, os
import numpy as np
import bpy
from mathutils import Vector


def camera(pos, target, fov=70, name='cam'):
    c = bpy.data.cameras.new(name); o = bpy.data.objects.new(name, c); bpy.context.scene.collection.objects.link(o)
    o.location = pos; o.rotation_euler = (Vector(target) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
    c.sensor_fit = 'HORIZONTAL'; c.lens_unit = 'FOV'; c.angle = math.radians(fov); c.clip_start = .01; c.clip_end = 90000
    return o


def world(top=(.10, .26, .58), hor=(.72, .80, .88), ground=(.30, .25, .20), k=1.0):
    w = bpy.data.worlds.new('sky'); bpy.context.scene.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
    o = nt.nodes.new('ShaderNodeOutputWorld'); bg = nt.nodes.new('ShaderNodeBackground'); g = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); mp = nt.nodes.new('ShaderNodeMapRange'); r = nt.nodes.new('ShaderNodeValToRGB')
    mp.inputs['From Min'].default_value = -1; mp.inputs['From Max'].default_value = 1
    e = r.color_ramp.elements; e[0].position = 0; e[0].color = (*ground, 1); e[1].position = 1; e[1].color = (*top, 1)
    for p, c in ((.46, ground), (.50, hor), (.56, tuple((a * .55 + b * .45) for a, b in zip(hor, top)))):
        x = e.new(p); x.color = (*c, 1)
    nt.links.new(g.outputs['Generated'], sep.inputs[0]); nt.links.new(sep.outputs[2], mp.inputs[0]); nt.links.new(mp.outputs[0], r.inputs[0])
    nt.links.new(r.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = k; nt.links.new(bg.outputs[0], o.inputs[0])
    return w


def sun(elev=38, az=-140, k=4.0, col=(1, .93, .82), size=1.2):
    """az: compass-style, 0 = ahead, 90 = right wing."""
    l = bpy.data.lights.new('sun', 'SUN'); l.energy = k; l.color = col; l.angle = math.radians(size); o = bpy.data.objects.new('sun', l)
    a, e = math.radians(az), math.radians(elev); d = Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))
    o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); bpy.context.scene.collection.objects.link(o); return o


def fill(k=1.0):
    """Soft bounce from outside each side window, as bright ground and cloud would give."""
    for s in (-1, 1):
        for y, e in ((-.55, 34), (-1.5, 20)):
            l = bpy.data.lights.new('fill', 'AREA'); l.shape = 'RECTANGLE'; l.size = 1.1; l.size_y = .7; l.energy = e * k; l.color = (1, .985, .965); o = bpy.data.objects.new('fill', l)
            o.location = (s * 1.25, y, 1.05); o.rotation_euler = (Vector((0, y, .5)) - Vector(o.location)).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = False; o.visible_glossy = False; bpy.context.scene.collection.objects.link(o)


def softbox(k=1.0):
    """Two wide panels under the headliner, one lighting forward and one aft, for the long soft highlights on satin metal."""
    for y, to in ((-1.12, (0, -.10, .55)), (-1.02, (0, -1.95, .50))):
        l = bpy.data.lights.new('fill', 'AREA'); l.shape = 'RECTANGLE'; l.size = .92; l.size_y = .30; l.energy = 7 * k; l.color = (1, .985, .96); o = bpy.data.objects.new('fill', l)
        o.location = (0, y, 1.155); o.rotation_euler = (Vector(to) - Vector(o.location)).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = False; bpy.context.scene.collection.objects.link(o)


def cycles(w, h, spp, bounces=8, denoise=True, exposure=0.0, look='AgX - Medium High Contrast'):
    s = bpy.context.scene; s.render.engine = 'CYCLES'; c = s.cycles; c.device = 'CPU'; c.samples = spp; c.use_adaptive_sampling = True; c.adaptive_threshold = .02
    c.max_bounces = bounces; c.diffuse_bounces = min(5, bounces); c.glossy_bounces = 4; c.transparent_max_bounces = 12; c.transmission_bounces = 4
    c.caustics_reflective = False; c.caustics_refractive = False; c.sample_clamp_indirect = 6
    c.use_denoising = denoise
    if denoise: c.denoiser = 'OPENIMAGEDENOISE'
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = w, h, 100
    s.view_settings.view_transform = 'AgX'
    try: s.view_settings.look = look
    except TypeError: pass
    s.view_settings.exposure = exposure; s.render.threads_mode = 'AUTO'; s.render.use_persistent_data = True


def shoot(path, cam, fmt='JPEG', q=90):
    s = bpy.context.scene; s.camera = cam; s.render.image_settings.file_format = fmt
    if fmt == 'JPEG': s.render.image_settings.quality = q
    s.render.filepath = os.path.abspath(path); bpy.ops.render.render(write_still=True)
