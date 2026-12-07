"""Self-test for hero_geo.py + geometry_audit.py. Builds one part per recipe and one deliberately bad part, saves them
to a scratch .blend, and prints what to expect from the audit.

  blender -b --factory-startup --python selftest.py -- <out.blend>
  blender -b <out.blend> --python geometry_audit.py -- --min-size 0.02

Expected: good_* parts PASS, bad_* parts FAIL.
"""
import bpy, bmesh, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hero_geo as hg

out = sys.argv[sys.argv.index("--") + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
PXM = 3000.0

# 1. sheet-metal skin panel: crowned by construction, 1.5 mm thick, rolled edge, two dents, oil-canned
def tank_side(u, v):
    x = (u - 0.5) * 0.50; z = (v - 0.5) * 0.24
    y = 0.012 * (1 - (2 * u - 1) ** 2) + 0.008 * (1 - (2 * v - 1) ** 2)       # 12 mm + 8 mm crown
    return (x, y, z)
cell = hg.cell_for(0.030)                                # smallest planned dent: 30 mm radius -> 7.5 mm cells
p = hg.surface("good_panel", tank_side, int(0.50 / cell), int(0.24 / cell))
hg.shell(p, 0.0015)
hg.round_edges(p, 0.0006, segments=2)                    # sheet edge: roll it, do not leave a knife line
hg.warp(p, 0.0015, scale=5.0, seed=3)
hg.dent(p, (0.10, 0.012, 0.02), 0.045, 0.006)
hg.dent(p, (-0.14, 0.008, -0.05), 0.030, 0.004)
hg.finish_normals(p)
assert hg.stale_normal_count(p) == 0

# 2. round part: rubber grip, radius 17 mm, segment count from the macro shot, filleted profile
segs = hg.segs_for(0.017, PXM)
prof = hg.fillet_profile([(0.0, 0.0), (0.017, 0.0), (0.017, 0.12), (0.0, 0.12)], 0.003, steps=4)
g = hg.round_part("good_grip", prof, segs)
g.location = (0.0, 0.3, 0.0)
hg.finish_normals(g, sharp_angle=40)
print("SELFTEST grip segments for r=17 mm at %d px/m: %d" % (PXM, segs))

# 3. cast / moulded block via the subdivision route (brake caliper body stand-in)
bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
bmesh.ops.scale(bm, vec=(0.09, 0.05, 0.06), verts=bm.verts)
me = bpy.data.meshes.new("good_cast"); bm.to_mesh(me); bm.free()
c = bpy.data.objects.new("good_cast", me); bpy.context.scene.collection.objects.link(c)
hg.densify(c, 0.03)                                      # even cage first
hg.crown(c, 0.004)                                       # cast faces belly out; a dead-flat box reads as a blob
hg.subd_ready(c, support=0.006, levels=2)                # 6 mm support loops -> generous cast radius
c.location = (0.0, -0.3, 0.0)
hg.finish_normals(c, sharp_angle=40, weighted=False)

# 4. plastic shell: broad sag only, then a crack (no dents)
def cowl(u, v):
    a = (u - 0.5) * math.radians(150)
    return (0.14 * math.sin(a), (v - 0.5) * 0.30, 0.14 * math.cos(a) + 0.02 * (1 - (2 * v - 1) ** 2))
segs_c = max(24, int(hg.segs_for(0.14, PXM) * 150 / 360))
k = hg.surface("good_plastic", cowl, segs_c, 40)
hg.shell(k, 0.003)
hg.round_edges(k, 0.0012, segments=3)
hg.warp(k, 0.0015, scale=3.0, seed=5)
hg.crack(k, [(0.02, -0.15, 0.16), (0.03, -0.09, 0.16), (0.06, -0.05, 0.14)], depth=0.05)
k.location = (0.6, 0.0, 0.0)
hg.finish_normals(k)
assert hg.stale_normal_count(k) == 0

# 5. the failure this skill exists for: a flat slab with a 1-segment chamfer and a 6-sided "round" grip,
#    hardened normals written BEFORE a dent
bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
bmesh.ops.scale(bm, vec=(0.5, 0.02, 0.24), verts=bm.verts)
me = bpy.data.meshes.new("bad_slab"); bm.to_mesh(me); bm.free()
b = bpy.data.objects.new("bad_slab", me); bpy.context.scene.collection.objects.link(b)
m = b.modifiers.new("b", 'BEVEL'); m.width = 0.004; m.segments = 1; m.harden_normals = True
for q in b.data.polygons: q.use_smooth = True
hg._apply(b, m)
hg.densify(b, 0.06)
b.location = (-0.6, 0.0, 0.0)
try:
    hg.dent(b, (0.1, -0.01, 0.0), 0.03, 0.006, auto_densify=False)
    raise SystemExit("SELFTEST FAIL: dent() accepted a coarse mesh")
except ValueError as e:
    print("SELFTEST dent gate refused the coarse slab, as it should:", e)
for v in b.data.vertices:                                 # deform anyway, as the project did
    if (v.co - __import__("mathutils").Vector((0.1, -0.01, 0.0))).length < 0.09: v.co.y += 0.012
b.data.update()

bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.017, radius2=0.017, depth=0.12)
me = bpy.data.meshes.new("bad_grip"); bm.to_mesh(me); bm.free()
h = bpy.data.objects.new("bad_grip", me); bpy.context.scene.collection.objects.link(h)
for q in h.data.polygons: q.use_smooth = True
h.location = (-0.6, 0.3, 0.0)

bpy.ops.wm.save_as_mainfile(filepath=out)
print("SELFTEST saved", out)
