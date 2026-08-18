import bpy, sys
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
path = argv[0]

for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)

try:
    from io_scene_fbx import import_fbx as _ifbx
    _orig = _ifbx.blen_read_light
    def _safe(a, b, c):
        try:
            return _orig(a, b, c)
        except AttributeError:
            return bpy.data.lights.new("L", type='POINT')
    _ifbx.blen_read_light = _safe
except Exception:
    pass

bpy.ops.import_scene.fbx(filepath=path)

print("=== OBJECTS ===")
for o in bpy.context.scene.objects:
    if o.type != 'MESH':
        print("  %-28s %s" % (o.name, o.type))
        continue
    cs = [o.matrix_world @ Vector(c) for c in o.bound_box]
    xs = [c.x for c in cs]; ys = [c.y for c in cs]; zs = [c.z for c in cs]
    dims = (max(xs)-min(xs), max(ys)-min(ys), max(zs)-min(zs))
    mats = [ms.material.name if ms.material else "-" for ms in o.material_slots]
    print("  %-28s %6.2f x %6.2f x %6.2f  verts=%-6d mats=%s"
          % (o.name, dims[0], dims[1], dims[2], len(o.data.vertices), mats))

print("=== MATERIALS ===")
for m in bpy.data.materials:
    col = None
    if m.use_nodes:
        for n in m.node_tree.nodes:
            if n.type == 'BSDF_PRINCIPLED':
                c = n.inputs['Base Color'].default_value
                col = (round(c[0], 3), round(c[1], 3), round(c[2], 3))
                break
    print("  %-28s base=%s  diffuse=%s" % (m.name, col, tuple(round(v, 3) for v in m.diffuse_color[:3])))
