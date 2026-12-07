"""hero_geo: geometry helpers for hero-quality procedural hard-surface parts (Blender 5.x, bmesh + modifiers).

Import from a build script:
    import sys; sys.path.insert(0, "<skill>/scripts"); import hero_geo as hg
or copy the functions you need into the project's own kit. Every function takes and returns a mesh object.

Order of operations for one part (do not reorder):
    1. form       surface() / round_part() / your own bmesh (+ densify(), crown()), dense enough for the CURVATURE
    2. thickness  shell()
    3. edges      round_edges()  or  subd_ready()  (never both on the same edge)
    4. deform     dent(), warp()  (each checks the mesh is dense enough first)
    5. normals    finish_normals()  LAST, after every deformation, boolean and join

Tested by scripts/selftest.py (builds each recipe, then geometry_audit.py must report PASS).
"""
import bpy, bmesh, math
from mathutils import Vector, noise


# ---------------------------------------------------------------- budgets
def px_per_m(image_height_px, distance_m, vfov_deg):
    """pixel density at the subject for a camera: use the CLOSEST shot the asset will be judged at"""
    return image_height_px / (2.0 * distance_m * math.tan(math.radians(vfov_deg) / 2.0))


def segs_for(radius_m, pxm=3000.0, tol_px=0.5, lo=12, hi=128, mult=4):
    """Segments a full circle needs so its polygon outline stays within tol_px of the true curve at pxm pixels/metre.
    Chord error of an N-gon = r * (1 - cos(pi / N)). Rounded up to a multiple of `mult` (keeps quadrants aligned)."""
    r_px = radius_m * pxm
    if r_px <= tol_px: return lo
    n = math.pi / math.acos(max(-1.0, 1.0 - tol_px / r_px))
    n = int(math.ceil(n / mult) * mult)
    return max(lo, min(hi, n))


def cell_for(dent_radius_m):
    """largest face size a panel may have and still take a dent of this radius without faceting"""
    return dent_radius_m / 4.0


# ---------------------------------------------------------------- small utilities
def _apply(ob, mod):
    bpy.context.view_layer.objects.active = ob
    with bpy.context.temp_override(object=ob, active_object=ob, selected_editable_objects=[ob]):
        bpy.ops.object.modifier_apply(modifier=mod.name)


def _new(name, bm, collection=None):
    me = bpy.data.meshes.new(name)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    (collection or bpy.context.scene.collection).objects.link(ob)
    return ob


# ---------------------------------------------------------------- 1. form
def surface(name, fn, nu, nv, close_u=False):
    """A quad grid from a function fn(u, v) -> (x, y, z), u and v in 0..1. Use it for every skin panel: the curvature
    (crown, roll, taper) lives in fn, so the panel is curved by construction instead of being a flat face."""
    bm = bmesh.new()
    cols = nu if close_u else nu + 1
    grid = [[bm.verts.new(fn(i / nu, j / nv)) for j in range(nv + 1)] for i in range(cols)]
    for i in range(nu):
        i2 = (i + 1) % cols
        for j in range(nv):
            bm.faces.new((grid[i][j], grid[i2][j], grid[i2][j + 1], grid[i][j + 1]))
    return _new(name, bm)


def round_part(name, profile, segs, axis='Y'):
    """Lathe: profile [(radius, height)] revolved about `axis` through the origin. Pick segs with segs_for().
    Give the profile its own fillets (3+ points per corner); a 2-point corner is a raw edge."""
    bm = bmesh.new(); rings = []
    for k in range(segs):
        a = 2 * math.pi * k / segs; c, s = math.cos(a), math.sin(a)
        if axis == 'Y': ring = [bm.verts.new((r * c, h, r * s)) for r, h in profile]
        elif axis == 'X': ring = [bm.verts.new((h, r * c, r * s)) for r, h in profile]
        else: ring = [bm.verts.new((r * c, r * s, h)) for r, h in profile]
        rings.append(ring)
    n = len(profile)
    for k in range(segs):
        k2 = (k + 1) % segs
        for i in range(n - 1):
            bm.faces.new((rings[k][i], rings[k][i + 1], rings[k2][i + 1], rings[k2][i]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    ob = _new(name, bm)
    for p in ob.data.polygons: p.use_smooth = True
    return ob


def fillet_profile(points, radius, steps=4):
    """Round every interior corner of a lathe / extrusion profile [(a, b)] with an arc of `radius` in `steps` segments.
    Turns a 2-point corner (raw edge) into real form before the profile is revolved or extruded."""
    out = [points[0]]
    for i in range(1, len(points) - 1):
        p0, p1, p2 = Vector(points[i - 1]), Vector(points[i]), Vector(points[i + 1])
        d0, d1 = (p0 - p1), (p2 - p1)
        r = min(radius, d0.length * 0.45, d1.length * 0.45)
        a, b = p1 + d0.normalized() * r, p1 + d1.normalized() * r
        for s in range(steps + 1):
            t = s / steps                      # quadratic bezier through the corner: tangent-continuous at both ends
            q = (1 - t) * (1 - t) * a + 2 * (1 - t) * t * p1 + t * t * b
            out.append((q.x, q.y))
    out.append(points[-1])
    return out


def densify(ob, cell):
    """Split every edge longer than `cell` (metres) until none is left. Run it BEFORE any dent / warp on meshes that
    did not come from surface(). N-gons are triangulated first so the split has something regular to work on."""
    me = ob.data; bm = bmesh.new(); bm.from_mesh(me)
    ngons = [f for f in bm.faces if len(f.verts) > 4]
    if ngons: bmesh.ops.triangulate(bm, faces=ngons)
    for _ in range(12):
        es = [e for e in bm.edges if e.calc_length() > cell]
        if not es: break
        bmesh.ops.subdivide_edges(bm, edges=es, cuts=1, use_grid_fill=True)
        ngons = [f for f in bm.faces if len(f.verts) > 4]
        if ngons: bmesh.ops.triangulate(bm, faces=ngons)
    bm.to_mesh(me); bm.free(); me.update()
    return ob


def crown(ob, amount):
    """Belly out every face of a boxy cage so nothing is dead flat: each vertex moves along its dominant normal axis
    by amount * (1 - u^2)(1 - v^2), u and v being its position across the other two bounding-box axes. Run on the
    even cage (after densify, before subd_ready / round_edges). Cast and moulded parts: 2-5 % of the part's size."""
    me = ob.data
    lo = Vector((min(v.co[i] for v in me.vertices) for i in range(3)))
    hi = Vector((max(v.co[i] for v in me.vertices) for i in range(3)))
    mid = (lo + hi) / 2; half = (hi - lo) / 2
    for v in me.vertices:
        n = v.normal; k = max(range(3), key=lambda i: abs(n[i]))
        u, w = [(v.co[i] - mid[i]) / half[i] if half[i] > 1e-9 else 0.0 for i in range(3) if i != k]
        v.co[k] += math.copysign(amount * (1 - u * u) * (1 - w * w), n[k])
    me.update()
    return ob


# ---------------------------------------------------------------- 2. thickness
def shell(ob, thickness, inward=True):
    """Give a skin real thickness (sheet 0.8-3 mm, moulded plastic 2.5-4 mm, cast 4-8 mm). The rim it creates is what
    round_edges() then rolls; without it a panel edge is a paper-thin line and gaps render as black ink."""
    m = ob.modifiers.new("shell", 'SOLIDIFY')
    m.thickness = thickness; m.offset = -1.0 if inward else 1.0; m.use_even_offset = True; m.use_quality_normals = True
    _apply(ob, m)
    return ob


# ---------------------------------------------------------------- 3. edges
def round_edges(ob, width, segments=3, angle=30.0):
    """Real rounded bevel on every edge sharper than `angle`. segments >= 2 (3 at hero distance): a 1-segment
    chamfer is still a hard corner in silhouette. Call BEFORE dent()/warp(), then finish_normals() at the end."""
    assert segments >= 2, "1-segment chamfers read as low-poly at macro distance; use 2-3"
    m = ob.modifiers.new("round", 'BEVEL')
    m.width = width; m.segments = segments; m.limit_method = 'ANGLE'; m.angle_limit = math.radians(angle)
    m.miter_outer = 'MITER_ARC'; m.profile = 0.5; m.harden_normals = False   # normals are rebuilt in finish_normals()
    m.use_clamp_overlap = True
    _apply(ob, m)
    return ob


def subd_ready(ob, support=0.002, levels=2, angle=30.0):
    """Subdivision route for cast / moulded / forged forms: put a tight support loop each side of every hard edge
    (bevel, 2 segments, profile 1.0), then Catmull-Clark. The cage must be all quads/tris with even spacing BEFORE
    this is called; subdividing a cage made of big n-gons or long thin faces only gives a smooth blob."""
    b = ob.modifiers.new("support", 'BEVEL')
    b.width = support; b.segments = 2; b.profile = 1.0; b.limit_method = 'ANGLE'; b.angle_limit = math.radians(angle)
    b.use_clamp_overlap = True
    _apply(ob, b)
    s = ob.modifiers.new("subd", 'SUBSURF'); s.levels = levels; s.render_levels = levels
    _apply(ob, s)
    for p in ob.data.polygons: p.use_smooth = True
    return ob


# ---------------------------------------------------------------- 4. deformation
def local_cell(ob, center, radius):
    """median edge length (metres) of the mesh within `radius` of `center` (object space); None if nothing is there"""
    c = Vector(center); me = ob.data; ls = []
    for e in me.edges:
        a, b = me.vertices[e.vertices[0]].co, me.vertices[e.vertices[1]].co
        if (a - c).length < radius or (b - c).length < radius: ls.append((a - b).length)
    if not ls: return None
    ls.sort(); return ls[len(ls) // 2]


def dent(ob, center, radius, depth, direction=None, rim=0.15, auto_densify=True):
    """Press a dent of `radius` and `depth` (metres, object space) into sheet METAL. Smooth bowl with a slight raised
    rim, as displaced metal has. Refuses to run on a mesh too coarse to hold it (cell > radius / 4) unless
    auto_densify, in which case only the faces under the dent are split. Do not use on plastic: see crack()."""
    c = Vector(center); need = cell_for(radius)
    cell = local_cell(ob, c, radius * 1.3)
    if cell is None: raise ValueError("dent: no geometry within %.3f m of %s on %s" % (radius, tuple(c), ob.name))
    if cell > need:
        if not auto_densify:
            raise ValueError("dent: %s is too coarse here (cell %.1f mm, need <= %.1f mm for a %.0f mm dent)"
                             % (ob.name, cell * 1000, need * 1000, radius * 1000))
        me = ob.data; bm = bmesh.new(); bm.from_mesh(me)
        for _ in range(8):
            es = [e for e in bm.edges if e.calc_length() > need
                  and min((e.verts[0].co - c).length, (e.verts[1].co - c).length) < radius * 1.5]
            if not es: break
            bmesh.ops.subdivide_edges(bm, edges=es, cuts=1, use_grid_fill=True)
            ngons = [f for f in bm.faces if len(f.verts) > 4]
            if ngons: bmesh.ops.triangulate(bm, faces=ngons)
        bm.to_mesh(me); bm.free(); me.update()
    me = ob.data
    if direction is None:                       # push against the average surface normal under the dent
        n = Vector((0, 0, 0))
        for v in me.vertices:
            if (v.co - c).length < radius: n += v.normal
        direction = -n.normalized() if n.length > 1e-9 else Vector((0, 0, -1))
    d = Vector(direction).normalized()
    for v in me.vertices:                       # both walls of a shell move together (a dent shows on the inside too)
        t = (v.co - c).length / radius
        if t < 1.0:
            v.co += d * depth * (0.5 + 0.5 * math.cos(math.pi * t))          # bowl
        elif t < 1.6 and rim:
            v.co -= d * depth * rim * math.sin(math.pi * (t - 1.0) / 0.6)    # displaced metal: low raised rim
    me.update()
    return ob


def warp(ob, amplitude, scale=4.0, seed=0.0, max_cell=None):
    """Low-frequency oil-canning: no real sheet is flat. amplitude 0.5-2 mm on machined plate, 2-8 mm on old
    hand-beaten sheet, 1-3 mm broad sag on plastic. Vertices move by a smooth 3D vector field, not along their own
    normals, so both walls of a shell and the tiny faces of a bevel move together and nothing tears."""
    need = max_cell or 1.0 / (8.0 * scale)
    me = ob.data
    ls = sorted((me.vertices[e.vertices[0]].co - me.vertices[e.vertices[1]].co).length for e in me.edges)
    if ls and ls[int(len(ls) * 0.9)] > need * 2.0: densify(ob, need)
    me = ob.data
    off = Vector((seed * 13.1, seed * 7.3, seed * 3.7))
    for v in me.vertices:
        v.co += noise.noise_vector(v.co * scale + off) * amplitude
    me.update()
    return ob


def crack(ob, points, width=0.0012, depth=0.02, jag=0.003, seed=1):
    """Brittle failure for hard PLASTIC, glass-fibre and cast metal: a thin jagged slot cut through the shell along a
    polyline (object space). Plastic does not hold a sheet-metal crease; it cracks, loses a corner, whitens.
    Follow with a stitched / cable-tied repair as separate geometry."""
    import random
    rng = random.Random(seed); pts = [Vector(p) for p in points]
    path = [pts[0]]
    for a, b in zip(pts[:-1], pts[1:]):                       # jagged: brittle cracks run in short straight segments
        n = max(2, int((b - a).length / 0.012))
        side = (b - a).cross(Vector((0, 0, 1)))
        if side.length < 1e-6: side = (b - a).cross(Vector((1, 0, 0)))
        side.normalize()
        for k in range(1, n + 1):
            p = a.lerp(b, k / n)
            path.append(p + side * rng.uniform(-jag, jag) if k < n else p)
    bm = bmesh.new(); up = Vector((0, 0, 1)); secs = []       # one swept, closed, manifold blade (no self-overlap)
    for i, p in enumerate(path):
        t = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
        s = t.cross(up)
        if s.length < 1e-6: s = t.cross(Vector((1, 0, 0)))
        s.normalize(); u = s.cross(t).normalized()
        w = width * (0.25 if i in (0, len(path) - 1) else 1.0)     # cracks taper to a point
        secs.append([bm.verts.new(p + s * sx * w / 2 + u * sz * depth) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    for a, b in zip(secs[:-1], secs[1:]):
        for k in range(4):
            bm.faces.new((a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k]))
    bm.faces.new(list(reversed(secs[0]))); bm.faces.new(secs[-1])
    cutter = _new(ob.name + "_crackcut", bm)
    bpy.context.view_layer.update()
    backup = ob.data.copy(); n0 = len(ob.data.polygons); ok = False
    for solver in ('MANIFOLD', 'FLOAT'):       # EXACT returned an EMPTY mesh for this thin, non-planar blade (tested)
        m = ob.modifiers.new("crack", 'BOOLEAN'); m.operation = 'DIFFERENCE'; m.solver = solver; m.object = cutter
        _apply(ob, m)
        if len(ob.data.polygons) >= n0 * 0.5: ok = True; break
        old = ob.data; ob.data = backup.copy(); bpy.data.meshes.remove(old)      # boolean ate the part: restore, retry
    bpy.data.objects.remove(cutter); bpy.data.meshes.remove(backup)
    if not ok:
        raise RuntimeError("crack: boolean destroyed %s; is the shell closed and the path on it?" % ob.name)
    return ob


# ---------------------------------------------------------------- 5. normals (always last)
def finish_normals(ob, sharp_angle=30.0, weighted=True):
    """Call once per part AFTER every dent, warp, bend, boolean and join. Throws away any custom normals written
    earlier (they point where the surface used to be), fixes winding, then rebuilds smooth shading with
    face-area-weighted normals so flats stay flat and bevels catch the highlight."""
    me = ob.data
    bpy.context.view_layer.objects.active = ob
    with bpy.context.temp_override(object=ob, active_object=ob, selected_editable_objects=[ob]):
        if me.has_custom_normals:
            bpy.ops.mesh.customdata_custom_splitnormals_clear()
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.dissolve_degenerate(bm, dist=1e-6, edges=bm.edges)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free(); me.update()
    with bpy.context.temp_override(object=ob, active_object=ob, selected_editable_objects=[ob]):
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(sharp_angle))
    if weighted:
        m = ob.modifiers.new("wn", 'WEIGHTED_NORMAL'); m.keep_sharp = True; m.mode = 'FACE_AREA'; m.weight = 50
        _apply(ob, m)
    return ob


def stale_normal_count(ob, max_deg=60.0):
    """corners whose custom normal is more than max_deg from the face normal; assert this is 0 before every bake"""
    me = ob.data
    if not me.has_custom_normals: return 0
    lim = math.cos(math.radians(max_deg)); bad = 0
    cn = me.corner_normals
    for p in me.polygons:
        for li in p.loop_indices:
            if cn[li].vector.dot(p.normal) < lim: bad += 1
    return bad
