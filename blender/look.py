# quick studio pictures of meshes while modelling: look.shot(out, [(verts, faces, colour)], views)
import bpy, numpy as np, math
def clean():
    bpy.ops.wm.read_factory_settings(use_empty=True)
def mesh(name, V, F, col=(.6, .45, .36), rough=.55, smooth=True):
    m = bpy.data.meshes.new(name); m.from_pydata([tuple(p) for p in V], [], [tuple(int(i) for i in f) for f in F]); m.update()
    if smooth: m.shade_smooth()
    o = bpy.data.objects.new(name, m); bpy.context.scene.collection.objects.link(o); M = bpy.data.materials.new(name); M.use_nodes = True; b = M.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; m.materials.append(M); return o
def stage(res=(420, 620), samples=12):
    s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.samples = samples; s.cycles.use_denoising = True; s.render.resolution_x, s.render.resolution_y = res; s.render.threads_mode = 'FIXED'; s.render.threads = 3; s.view_settings.view_transform = 'AgX'
    w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.10, .11, .13, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 1.6
    for p, e, z in [((-2.2, 3.4, 3.0), 170, 1.6), ((2.8, 2.2, 1.6), 60, 1.2), ((1.2, 3.0, -3), 130, 1.0)]:
        l = bpy.data.lights.new('l', 'AREA'); l.energy = e; l.size = z; o = bpy.data.objects.new('l', l); s.collection.objects.link(o); aim(o, p, (0, 1.2, 0))
    c = bpy.data.cameras.new('c'); o = bpy.data.objects.new('c', c); s.collection.objects.link(o); s.camera = o; c.lens = 70; return o
def aim(o, p, t):
    from mathutils import Vector, Matrix
    p, t = Vector(p), Vector(t); z = (p - t).normalized(); x = Vector((0, 1, 0)).cross(z).normalized(); y = z.cross(x); o.matrix_world = Matrix.Translation(p) @ Matrix((x, y, z)).transposed().to_4x4()
def shot(cam, out, yaw, target, dist, up=0):
    a = math.radians(yaw); aim(cam, (target[0] + math.sin(a) * dist, target[1] + up, target[2] + math.cos(a) * dist), target); bpy.context.scene.render.filepath = out; bpy.ops.render.render(write_still=True)
