"""Clay review renders: every material replaced by one semi-gloss grey, so the picture shows geometry and nothing else.
Read-only: never saves the .blend.

  blender -b <scene.blend> --python clay_render.py -- --out <dir> [--macro tank,nacelle,grip_L] [--px-per-m 3000]
                                                       [--cam name:x,y,z:tx,ty,tz:lens] [--res 1440x1080] [--samples 48] [--no-overview]

Renders:
  clay_3q.png, clay_3qrear.png, clay_side.png, clay_top.png   whole-asset views, framed automatically
  clay_macro_<name>.png   one per --macro entry (objects whose name contains the text), framed so the image has
                          --px-per-m pixels per metre at the part: the same distance the audit judges facets at
  clay_<name>.png         one per --cam (explicit camera: position, target, lens in mm)

The clay is semi-gloss on purpose: a moving highlight is what exposes faceting, single-edge creases and stale
normals. A matte clay hides exactly the faults this gate exists to catch.
"""
import bpy, sys, os, math
from mathutils import Vector

a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def val(flag, default):
    return a[a.index(flag) + 1] if flag in a else default
OUT = val("--out", None)
if not OUT: raise SystemExit("clay_render: --out <dir> is required")
os.makedirs(OUT, exist_ok=True)
RX, RY = (int(v) for v in val("--res", "1440x1080").split("x"))
PXM = float(val("--px-per-m", "3000")); SAMPLES = int(val("--samples", "48"))
MACRO = [s for s in val("--macro", "").split(",") if s]
CAMS = [a[i + 1] for i, t in enumerate(a) if t == "--cam"]

scene = bpy.context.scene
scene.render.engine = 'CYCLES'; scene.cycles.samples = SAMPLES; scene.cycles.use_denoising = True
scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = RX, RY, 100
scene.render.film_transparent = False
try: scene.view_settings.view_transform = 'Standard'
except Exception: pass

clay = bpy.data.materials.new("_Clay"); clay.use_nodes = True
b = next(n for n in clay.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
b.inputs["Base Color"].default_value = (0.42, 0.42, 0.42, 1); b.inputs["Roughness"].default_value = 0.38
b.inputs["Metallic"].default_value = 0.0
bpy.context.view_layer.material_override = clay

world = bpy.data.worlds.new("_ClayWorld"); world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.22, 0.22, 0.23, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.6
scene.world = world

meshes = [o for o in scene.objects if o.type == 'MESH' and not o.hide_render]
for o in scene.objects:
    if o.type == 'LIGHT': o.hide_render = True
def bounds(obs):
    pts = [o.matrix_world @ Vector(c) for o in obs for c in o.bound_box]
    lo = Vector((min(p[i] for p in pts) for i in range(3))); hi = Vector((max(p[i] for p in pts) for i in range(3)))
    return lo, hi
LO, HI = bounds(meshes); MID = (LO + HI) / 2; SIZE = (HI - LO).length

def light(name, direction, energy, size):
    d = bpy.data.lights.new(name, 'AREA'); d.energy = energy; d.size = size
    o = bpy.data.objects.new(name, d); scene.collection.objects.link(o)
    o.location = MID + Vector(direction).normalized() * SIZE * 1.6
    o.rotation_euler = (MID - o.location).to_track_quat('-Z', 'Y').to_euler()
    return o
E = 30.0 * SIZE * SIZE
light("_key", (1.0, -1.2, 1.4), E, SIZE * 0.5)           # one hard-ish key: highlights travel across the facets
light("_fill", (-1.4, -0.4, 0.5), E * 0.25, SIZE * 1.5)
light("_rim", (-0.5, 1.5, 0.9), E * 0.6, SIZE * 0.4)

cam_d = bpy.data.cameras.new("_ClayCam"); cam = bpy.data.objects.new("_ClayCam", cam_d)
scene.collection.objects.link(cam); scene.camera = cam
cam_d.clip_start = 0.01; cam_d.clip_end = 1000

def shoot(name, pos, target, lens):
    cam_d.lens = lens
    cam.location = Vector(pos); cam.rotation_euler = (Vector(target) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = os.path.join(OUT, "clay_%s.png" % name)
    bpy.ops.render.render(write_still=True)
    print("CLAY", scene.render.filepath, flush=True)

def frame(name, direction, lo, hi, lens=70.0, fill=1.2, pxm=None):
    mid = (lo + hi) / 2; size = (hi - lo).length
    vfov = 2 * math.atan(cam_d.sensor_width * RY / RX / 2 / lens) if RX >= RY else 2 * math.atan(cam_d.sensor_width / 2 / lens)
    if pxm:  dist = RY / (2 * pxm * math.tan(vfov / 2))           # fixed pixel density at the subject
    else:    dist = (size / fill) / (2 * math.tan(vfov / 2))
    shoot(name, mid + Vector(direction).normalized() * dist, mid, lens)

if "--no-overview" not in a:
    frame("3q", (1.0, -1.1, 0.55), LO, HI)
    frame("3qrear", (-1.0, 1.1, 0.55), LO, HI)
    frame("side", (0.0, -1.0, 0.08), LO, HI)
    frame("top", (0.15, -0.25, 1.0), LO, HI)
for key in MACRO:
    obs = [o for o in meshes if key in o.name]
    if not obs: print("CLAY no object matches", key); continue
    lo, hi = bounds(obs)
    out = ((lo + hi) / 2 - MID); out.z = abs(out.z) * 0.5 + 0.35 * SIZE * 0.1
    if out.length < 1e-4: out = Vector((1, -1, 0.6))
    side = Vector((0.6, -1.0, 0.0)) if abs(out.y) < 0.05 * SIZE else Vector((0.5, math.copysign(1.0, out.y), 0.0))
    frame("macro_" + key, (out.normalized() + side.normalized() + Vector((0, 0, 0.45))), lo, hi, lens=85.0, pxm=PXM)
for spec in CAMS:
    name, pos, tgt, lens = spec.split(":")
    shoot(name, [float(v) for v in pos.split(",")], [float(v) for v in tgt.split(",")], float(lens))
