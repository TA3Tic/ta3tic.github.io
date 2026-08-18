import bpy, sys, math
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
outbase = argv[0]                       # no extension; Blender appends .png
res = int(argv[1]) if len(argv) > 1 else 1000

fbx = argv[2] if len(argv) > 2 else None

scene = bpy.context.scene

# ---- FBX mode: start from a clean scene and import the file
if fbx:
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    # Blender 5.1's bundled FBX importer dies on any embedded light:
    # it writes lamp.cycles.cast_shadow, which CyclesLightSettings no longer has.
    # Defining the property back on the type lets the write land harmlessly —
    # the lights are stripped a few lines below anyway.
    try:
        from io_scene_fbx import import_fbx as _ifbx
        _orig_light = _ifbx.blen_read_light

        def _safe_light(fbx_tmpl, fbx_obj, settings):
            try:
                return _orig_light(fbx_tmpl, fbx_obj, settings)
            except AttributeError:
                # hand back a throwaway light so the loader can carry on
                return bpy.data.lights.new("FbxLight", type='POINT')

        _ifbx.blen_read_light = _safe_light
        print("SHOT_PATCH wrapped blen_read_light")
    except Exception as e:
        print("SHOT_PATCH failed: %s" % e)

    try:
        bpy.ops.import_scene.fbx(filepath=fbx)
    except Exception as e:
        print("SHOT_RESULT import-failed %s" % e)
        sys.exit(0)

    # The importer leaves every material at default grey. The real diffuse
    # colours are in the file; read them out and put them back.
    try:
        import os
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import fbxcolor
        painted = 0
        cols = fbxcolor.colors(fbx)
        for m in bpy.data.materials:
            key = m.name
            if key not in cols:                      # ".001" suffixes from re-import
                key = key.rsplit(".", 1)[0]
            if key not in cols:
                continue
            r, g, b = cols[key]
            m.diffuse_color = (r, g, b, 1.0)
            if m.use_nodes:
                for n in m.node_tree.nodes:
                    if n.type == 'BSDF_PRINCIPLED':
                        n.inputs['Base Color'].default_value = (r, g, b, 1.0)
                        painted += 1
                        break
        print("SHOT_PAINT %d of %d materials from the FBX" % (painted, len(bpy.data.materials)))
    except Exception as e:
        print("SHOT_PAINT failed: %s" % e)

    # Palette swatch strips ship inside these files; they are not the subject.
    for o in list(bpy.context.scene.objects):
        if o.name.lower().startswith(("strip", "swatch", "palette")):
            bpy.data.objects.remove(o, do_unlink=True)

# ---- strip existing cameras / lights so every model gets identical treatment
for o in list(bpy.data.objects):
    if o.type in {'CAMERA', 'LIGHT'}:
        bpy.data.objects.remove(o, do_unlink=True)

# ---- drop backdrop / ground planes: they swallow the framing
# matched as a name PREFIX, not a substring — "UpperFloor" is real geometry
GROUND_WORDS = ("plane", "ground", "backdrop", "terrain", "yard")
geo = [o for o in scene.objects
       if o.type in {'MESH', 'CURVE', 'SURFACE', 'FONT', 'META'} and not o.hide_render]

def footprint(o):
    cs = [o.matrix_world @ Vector(c) for c in o.bound_box]
    xs = [c.x for c in cs]; ys = [c.y for c in cs]; zs = [c.z for c in cs]
    dx, dy, dz = max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)
    return dx * dy, dz, max(dx, dy)

if geo:
    # footprint of the whole scene, so "covers nearly everything" is the test —
    # comparing against a median catches ordinary decks and walls instead
    sxs, sys_ = [], []
    for o in geo:
        cs = [o.matrix_world @ Vector(c) for c in o.bound_box]
        sxs += [c.x for c in cs]
        sys_ += [c.y for c in cs]
    scene_area = max((max(sxs) - min(sxs)) * (max(sys_) - min(sys_)), 1e-9)

    for o in list(geo):
        area, dz, span = footprint(o)
        flat = span > 0 and dz < span * 0.02
        dominant = area > scene_area * 0.55
        named = o.name.lower().startswith(GROUND_WORDS)
        if flat and (dominant or named):
            o.hide_render = True
            print("SHOT_DROP %s (backdrop: %.0f%% of scene)" % (o.name, 100 * area / scene_area))

# ---- bounding box over renderable geometry
lo = Vector(( 1e18,  1e18,  1e18))
hi = Vector((-1e18, -1e18, -1e18))
found = False
for o in scene.objects:
    if o.type not in {'MESH', 'CURVE', 'SURFACE', 'FONT', 'META'}:
        continue
    if o.hide_render:
        continue
    try:
        corners = [o.matrix_world @ Vector(c) for c in o.bound_box]
    except Exception:
        continue
    if not corners:
        continue
    found = True
    for c in corners:
        for i in range(3):
            lo[i] = min(lo[i], c[i])
            hi[i] = max(hi[i], c[i])

if not found:
    print("SHOT_RESULT no-geometry")
    sys.exit(0)

center = (lo + hi) * 0.5
size = hi - lo
radius = max(size.length * 0.5, 1e-4)

# ---- camera: three-quarter, slightly above
lens, sensor = 55.0, 36.0
half_fov = math.atan((sensor * 0.5) / lens)
dist = radius / math.sin(half_fov) * 1.06

direction = Vector((0.86, -1.0, 0.46)).normalized()
cam_data = bpy.data.cameras.new("ShotCam")
cam_data.lens = lens
cam_data.sensor_width = sensor
cam = bpy.data.objects.new("ShotCam", cam_data)
scene.collection.objects.link(cam)
cam.location = center + direction * dist
cam.rotation_mode = 'QUATERNION'
cam.rotation_quaternion = (-direction).to_track_quat('-Z', 'Y')
scene.camera = cam

# ---- three-point sun rig (scale invariant)
def sun(name, vec, energy, color, angle=0.16):
    d = bpy.data.lights.new(name, type='SUN')
    d.energy = energy
    d.color = color
    d.angle = angle
    ob = bpy.data.objects.new(name, d)
    scene.collection.objects.link(ob)
    ob.location = center + Vector(vec).normalized() * (radius * 6.0)
    ob.rotation_mode = 'QUATERNION'
    ob.rotation_quaternion = (-Vector(vec).normalized()).to_track_quat('-Z', 'Y')
    return ob

sun("Key",  ( 0.65, -0.85,  0.95), 3.4, (1.0, 0.97, 0.92), 0.14)
sun("Fill", (-0.95, -0.55,  0.30), 1.1, (0.80, 0.87, 1.0),  0.45)
sun("Rim",  (-0.35,  1.00,  0.55), 2.6, (0.88, 0.94, 1.0),  0.20)

# ---- world: faint ambient only; film is transparent, composited later
world = scene.world
if world is None:
    world = bpy.data.worlds.new("ShotWorld")
    scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
if bg:
    bg.inputs[0].default_value = (0.045, 0.050, 0.058, 1.0)
    bg.inputs[1].default_value = 1.0

# ---- render settings
try:
    scene.render.engine = 'BLENDER_EEVEE'
except Exception as e:
    print("engine set failed:", e)

r = scene.render
r.resolution_x = res
r.resolution_y = res
r.resolution_percentage = 100
r.film_transparent = True
r.image_settings.file_format = 'PNG'
r.image_settings.color_mode = 'RGBA'
r.filepath = outbase          # deliberately no .png — Blender appends it

vs = scene.view_settings
try:
    vs.view_transform = 'AgX'
    vs.look = 'AgX - Punchy'
except Exception:
    try:
        vs.look = 'None'
    except Exception:
        pass
vs.exposure = 0.35
vs.gamma = 1.0

bpy.ops.render.render(write_still=True)
print("SHOT_RESULT ok radius=%.3f dist=%.3f" % (radius, dist))
