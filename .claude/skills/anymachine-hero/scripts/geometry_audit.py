"""Geometry-fidelity audit for a procedural hard-surface model. Read-only: never saves the .blend.

Answers one question per part: is there enough real geometry here to carry hero-quality materials and damage,
or is this a flat-faced low-poly part that texturing will not rescue?

Run (headless):
  blender -b <scene.blend> --python geometry_audit.py -- [options]

Options (after the "--"):
  --px-per-m N     pixel density of the CLOSEST review shot, in pixels per metre at the subject (default 3000,
                   i.e. a 1080-px-tall frame covering 36 cm). px_per_m = image_height / (2 * dist * tan(vfov/2)).
  --min-size M     skip parts whose bounding-box diagonal is under M metres (default 0.04: bolts, rivets)
  --group MODE     object (default) | island (split merged meshes into connected pieces)
  --only SUBSTR    only parts whose name contains SUBSTR (repeatable, comma-separated)
  --top N          print the N largest parts by surface area (default 40; 0 = all)
  --json PATH      also write every row as JSON
  --allow-flat A,B waive the FLAT gate for parts whose name contains A or B (cut plate that really is flat; it must
                   still pass the edge gates). Write the reason in the build notes.
  --flat-cm2 N     smallest dead-flat region that counts (default 25)
  --strict         exit with code 1 if any audited part FAILS (use it as a build gate)
  --mode M         hero (default) | game. Game audits the SHIPPED low mesh at the gameplay-camera px/m: only
                   FACETED, STALE-NORMALS and OVERBUILT fail; FLAT, RAW-EDGES, CHAMFER-ONLY and COARSE are reported
                   in lower case (the bake and weighted normals carry them). See references/geometry-gates.md.
  --budget N       hard cap on total triangles of every audited object, instances included (OVER-BUDGET fails)

Per part it prints:
  tris        triangle count (n-gons counted as fan triangles)
  quad%       share of faces that are quads (0 on an already-triangulated export mesh; judge the pre-export mesh)
  cell mm     area-weighted median face size (sqrt of face area): the facet size most of the surface is made of
  flat%       share of surface area lying in dead-flat regions of at least --flat-cm2 (default 25 cm2).
              A flat region is a set of connected faces whose normals agree within 1 degree.
  maxflat     largest dead-flat region, cm2
  raw%        share of crease length (dihedral >= 25 deg) that has NO bevel: one edge turning >= 60 deg.
  cham%       share of crease length that is a 1-segment chamfer (two 40-60 deg edges either side of one flat strip)
  facet px    worst chord error of smooth-shaded curvature, in pixels at --px-per-m. Over 0.5 px a round part
              shows its polygons in silhouette (hex grips, lumpy bezels).
  segs        segment count implied by the coarsest smooth-shaded curve (360 / dihedral)
  stale       loop corners whose custom normal is more than 60 deg off the face normal (normals written before
              deformation). Any non-zero count will speck a tangent-space bake.
  dent mm     the smallest dent radius this mesh can hold without faceting (about 4 x cell)
  verdict     PASS, or the gates it fails: FLAT, RAW-EDGES, CHAMFER-ONLY, FACETED, STALE-NORMALS, COARSE

Thresholds are at the top of the file. They are calibrated on the Slab bike (see references/evidence.md in the
skill): its body panels failed FLAT and FACETED at the reviewer's macro distance, which matches what the reviewer saw.
"""
import bpy, bmesh, sys, math, json, statistics

# ---------------------------------------------------------------- thresholds (edit per project)
FLAT_ANGLE = math.radians(1.0)     # faces within this of each other are "the same plane"
FLAT_MIN_CM2 = 25.0                # a flat region smaller than this is fine (5 x 5 cm)
FLAT_FAIL = 0.50                   # fail FLAT when more than this share of area is big dead-flat regions
RAW_EDGE = math.radians(60.0)      # one edge turning this much = no bevel at all
CHAMFER_LO = math.radians(40.0)    # one edge turning 40-60 = single-segment chamfer
CREASE = math.radians(25.0)        # edges turning at least this are "creases" (the denominator)
RAW_FAIL = 0.10                    # fail RAW-EDGES above this share of crease length
CHAMFER_FAIL = 0.50                # fail CHAMFER-ONLY above this share of crease length
FACET_PX_FAIL = 0.5                # fail FACETED when chord error exceeds this many pixels
CURVE_LO = math.radians(4.0)       # smooth edges turning more than this count as curvature
STALE = math.radians(60.0)         # custom normal vs face normal
COARSE_CELL_MM = 12.0              # fail COARSE: panel-sized part whose typical face is bigger than this cannot take dents
COARSE_MIN_SIZE = 0.20             # ... applies to parts with a bbox diagonal of at least this (metres)
OVERBUILT_PX = 0.125               # game mode: coarsest smooth curve under this chord error = >= 2x the segments needed
OVERBUILT_MIN_TRIS = 500           # ... only on parts big enough to matter
DENSE_TRIS_PER_PX2 = 0.5           # game mode: more than this many triangles per on-screen pixel^2 = OVERBUILT
                                   # (catches dense flat or gently crowned plates, which have no curvature to measure)


def args():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    def val(flag, default, cast=float):
        return cast(a[a.index(flag) + 1]) if flag in a else default
    only = []
    for i, t in enumerate(a):
        if t == "--only": only += [s for s in a[i + 1].split(",") if s]
    if "--mode" in a and a[a.index("--mode") + 1] not in ("hero", "game"):
        sys.exit("geometry_audit: --mode must be hero or game")
    if "--mode" in a and a[a.index("--mode") + 1] == "game" and "--px-per-m" not in a:
        sys.exit("geometry_audit: --mode game needs --px-per-m <gameplay camera density> (the 3000 default is macro)")
    return dict(px=val("--px-per-m", 3000.0), min_size=val("--min-size", 0.04), group=val("--group", "object", str),
                top=val("--top", 40, int), json=val("--json", None, str), strict="--strict" in a, only=only,
                flat_cm2=val("--flat-cm2", FLAT_MIN_CM2), mode=val("--mode", "hero", str),
                budget=val("--budget", 0, int),
                allow_flat=[x for x in val("--allow-flat", "", str).split(",") if x])


def islands(bm):
    """connected pieces of a mesh, as lists of faces"""
    seen = set(); out = []
    for f in bm.faces:
        if f.index in seen: continue
        stack = [f]; seen.add(f.index); grp = []
        while stack:
            g = stack.pop(); grp.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in seen:
                        seen.add(h.index); stack.append(h)
        out.append(grp)
    return out


def flat_regions(faces):
    """areas of connected dead-flat regions (neighbouring normals within FLAT_ANGLE of the seed face)"""
    inset = {f.index for f in faces}; seen = set(); out = []
    for f in faces:
        if f.index in seen: continue
        seed = f.normal; stack = [f]; seen.add(f.index); area = 0.0
        while stack:
            g = stack.pop(); area += g.calc_area()
            for e in g.edges:
                for h in e.link_faces:
                    if h.index in inset and h.index not in seen and h.normal.length > 0.5 \
                            and seed.length > 0.5 and h.normal.angle(seed) < FLAT_ANGLE:
                        seen.add(h.index); stack.append(h)
        out.append(area)
    return out


def is_chamfer(e, lf, inset):
    """A 40-60 deg edge is a 1-segment chamfer when the strip of faces on one side of it ends in another edge that
    turns just as hard (45 + 45). On a rounded bevel the neighbouring edges turn less (22 + 45 + 22, 15 + 30 + ...)."""
    d = (e.verts[1].co - e.verts[0].co)
    if d.length < 1e-9: return False
    d.normalize()
    for f in lf:
        strip = [f]
        for e2 in f.edges:                      # triangulated meshes: step across the coplanar diagonal
            if e2 is e: continue
            for g in e2.link_faces:
                if g is not f and g.index in inset and g.normal.length > 0.5 and g.normal.angle(f.normal) < math.radians(2):
                    strip.append(g)
        for g in strip:
            for e2 in g.edges:
                if e2 is e or len(e2.link_faces) != 2: continue
                if e2.verts[0] in e.verts or e2.verts[1] in e.verts: continue     # the same crease, continued
                d2 = (e2.verts[1].co - e2.verts[0].co)
                if d2.length < 1e-9 or abs(d2.normalized().dot(d)) < 0.9: continue
                n0, n1 = e2.link_faces[0].normal, e2.link_faces[1].normal
                if n0.length > 0.5 and n1.length > 0.5 and n0.angle(n1) >= math.radians(35):
                    return True
    return False


def audit(name, faces, corner_normals, A):
    inset = {f.index for f in faces}
    area = sum(f.calc_area() for f in faces)
    if area <= 0: return None
    vs = {v for f in faces for v in f.verts}
    xs = [v.co.x for v in vs]; ys = [v.co.y for v in vs]; zs = [v.co.z for v in vs]
    dims = (max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs))
    diag = math.sqrt(sum(d * d for d in dims))
    if diag < A["min_size"]: return None
    tris = sum(len(f.verts) - 2 for f in faces)
    quads = sum(1 for f in faces if len(f.verts) == 4)
    edges = {e for f in faces for e in f.edges}
    lens = [e.calc_length() for e in edges]
    med_edge = statistics.median(lens) if lens else 0.0
    # area-weighted median face size: the facet size that most of the SURFACE is made of (bevel slivers don't hide it)
    fs = sorted((math.sqrt(f.calc_area() * (2.0 if len(f.verts) == 3 else 1.0)), f.calc_area()) for f in faces)
    acc = 0.0; cell = fs[-1][0]
    for size, a in fs:
        acc += a
        if acc >= area / 2: cell = size; break

    fr = flat_regions(faces)
    big = [a for a in fr if a * 1e4 >= A["flat_cm2"]]
    flat_share = sum(big) / area
    max_flat = max(fr) * 1e4 if fr else 0.0

    crease_len = raw_len = cham_len = 0.0
    worst_px = 0.0; worst_ang = 0.0
    for e in edges:
        lf = [f for f in e.link_faces if f.index in inset]
        if len(lf) != 2: continue
        f0, f1 = lf
        if f0.normal.length < 0.5 or f1.normal.length < 0.5: continue
        ang = f0.normal.angle(f1.normal); L = e.calc_length()
        if L <= 0: continue
        if ang >= CREASE:
            crease_len += L
            if ang >= RAW_EDGE: raw_len += L
            elif ang >= CHAMFER_LO and is_chamfer(e, lf, inset): cham_len += L
        # smooth-shaded curvature: how far does the chord sit from the true curve, in pixels?
        if e.smooth and f0.smooth and f1.smooth and CURVE_LO < ang < RAW_EDGE:
            ws = [f.calc_area() * (2.0 if len(f.verts) == 3 else 1.0) / L for f in lf if len(f.verts) <= 4]
            if not ws: continue               # n-gon caps: no meaningful facet width
            w = min(ws)                       # the narrower facet across this edge sets the local radius
            r = w / (2.0 * math.tan(ang / 2.0))
            sag = r * (1.0 - math.cos(ang / 2.0))
            px = sag * A["px"]
            if px > worst_px: worst_px, worst_ang = px, ang

    stale = 0
    if corner_normals is not None:
        for f in faces:
            if f.normal.length < 0.5: continue
            for l in f.loops:
                cn = corner_normals[l.index]
                if cn.length > 0.5 and cn.angle(f.normal) > STALE: stale += 1

    row = dict(name=name, tris=tris, quad_pct=round(100.0 * quads / max(1, len(faces))), area_m2=round(area, 4),
               dims_m=[round(d, 3) for d in dims], edge_mm=round(med_edge * 1000, 1), cell_mm=round(cell * 1000, 1),
               flat_pct=round(100 * flat_share), max_flat_cm2=round(max_flat, 1),
               raw_pct=round(100 * raw_len / crease_len) if crease_len else 0,
               chamfer_pct=round(100 * cham_len / crease_len) if crease_len else 0,
               facet_px=round(worst_px, 2), segs=int(round(2 * math.pi / worst_ang)) if worst_ang else 0,
               stale=stale, dent_mm=round(cell * 4000), tris_per_m2=round(tris / area))
    v = []; notes = []
    soft = notes if A["mode"] == "game" else v          # game mode: report these, don't fail on them
    if flat_share > FLAT_FAIL and not any(x in name for x in A["allow_flat"]): soft.append("FLAT")
    if crease_len and raw_len / crease_len > RAW_FAIL: soft.append("RAW-EDGES")
    if crease_len and cham_len / crease_len > CHAMFER_FAIL: soft.append("CHAMFER-ONLY")
    if worst_px > FACET_PX_FAIL: v.append("FACETED")
    if stale: v.append("STALE-NORMALS")
    if diag >= COARSE_MIN_SIZE and cell * 1000 > COARSE_CELL_MM: soft.append("COARSE")
    dense = tris / max(area * A["px"] ** 2, 1e-9)         # triangles per on-screen pixel^2
    row["tris_per_px2"] = round(dense, 3)
    if A["mode"] == "game" and tris >= OVERBUILT_MIN_TRIS and (
            (worst_ang and worst_px < OVERBUILT_PX) or dense > DENSE_TRIS_PER_PX2):
        v.append("OVERBUILT")
    row["verdict"] = ",".join(v) if v else "PASS"
    if notes: row["verdict"] += " (" + ",".join(n.lower() for n in notes) + ")"
    return row


def render_hidden_collections():
    """collections that will not render: hide_render on the collection or any parent, or excluded in the view layer"""
    hidden = set()
    def walk(lc, off):
        off = off or lc.exclude or lc.collection.hide_render
        if off: hidden.add(lc.collection.name)
        for ch in lc.children: walk(ch, off)
    walk(bpy.context.view_layer.layer_collection, False)
    return hidden


def renders(ob, hidden_cols):
    return not ob.hide_render and not all(c.name in hidden_cols for c in ob.users_collection)


def show_render_visible(hidden_cols):
    """in memory only (the file is never saved): make everything that renders visible to the depsgraph, and evaluate
    subdivision at its render level, so the budget counts what the engine export would get"""
    def walk(lc):
        if lc.collection.name not in hidden_cols:
            lc.exclude = False; lc.hide_viewport = False; lc.collection.hide_viewport = False
        for ch in lc.children: walk(ch)
    walk(bpy.context.view_layer.layer_collection)
    for ob in bpy.data.objects:
        if renders(ob, hidden_cols):
            ob.hide_viewport = False
            try: ob.hide_set(False)
            except RuntimeError: pass
        for m in getattr(ob, "modifiers", []):
            if m.type in ('SUBSURF', 'MULTIRES'):
                m.show_viewport = m.show_render
                if m.type == 'SUBSURF': m.levels = m.render_levels
                else: m.levels = m.render_levels
    bpy.context.view_layer.update()


def main():
    A = args(); rows = []
    hidden_cols = render_hidden_collections()
    show_render_visible(hidden_cols)          # in memory: budget counts render-visible objects at render subdivision
    deps = bpy.context.evaluated_depsgraph_get()
    # parts that ship only through a rendering instancer (source collection excluded or render-hidden, the usual setup)
    instanced = set()
    for e in bpy.data.objects:
        if e.instance_type == 'COLLECTION' and e.instance_collection and renders(e, hidden_cols):
            instanced.update(o.name for o in e.instance_collection.all_objects)
    for ob in bpy.data.objects:
        if ob.type != 'MESH' or not ob.data.polygons: continue
        if A["mode"] == "game" and not (renders(ob, hidden_cols) or ob.name in instanced):
            continue                                                        # bake-only / hidden parts are not shipped
        if A["only"] and A["group"] == "object" and not any(s in ob.name for s in A["only"]): continue
        me = ob.evaluated_get(deps).data if A["mode"] == "game" else ob.data   # game: what the engine gets (modifiers applied)
        cn = None
        try:
            cn = [c.vector.copy() for c in me.corner_normals]
        except Exception:
            cn = None
        bm = bmesh.new(); bm.from_mesh(me)
        bm.transform(ob.matrix_world)          # measure in world units (metres)
        bm.normal_update(); bm.faces.ensure_lookup_table()
        if cn is not None:                     # corner normals are in object space; rotate to match
            R = ob.matrix_world.to_3x3().inverted().transposed()
            cn = [(R @ c).normalized() if c.length > 0 else c for c in cn]
        if A["group"] == "island":
            for i, grp in enumerate(islands(bm)):
                r = audit("%s#%d" % (ob.name, i), grp, cn, A)
                if r: rows.append(r)
        else:
            r = audit(ob.name, list(bm.faces), cn, A)
            if r:
                subd = [m.name for m in ob.modifiers if m.type in ('SUBSURF', 'MULTIRES') and m.show_render
                        and getattr(m, "render_levels", 0) > 0]
                if A["mode"] == "game" and subd:       # "never subdivide the shipped mesh"
                    r["verdict"] = ("SUBDIVIDED" if r["verdict"].startswith("PASS") else
                                    r["verdict"].split(" ")[0] + ",SUBDIVIDED") + r["verdict"][len(r["verdict"].split(" ")[0]):]
                rows.append(r)
        bm.free()
    rows.sort(key=lambda r: -r["area_m2"])
    shown = rows if not A["top"] else rows[:A["top"]]
    hdr = "%-28s %7s %5s %7s %5s %8s %5s %5s %8s %5s %6s %7s  %s" % (
        "part", "tris", "quad%", "cell mm", "flat%", "maxflat", "raw%", "cham%", "facet px", "segs", "stale", "dent mm", "verdict")
    print("\nGEOMETRY AUDIT  mode=%s  px/m=%.0f  parts=%d (showing %d by area)" % (A["mode"], A["px"], len(rows), len(shown)))
    print(hdr); print("-" * len(hdr))
    for r in shown:
        print("%-28s %7d %5d %7.1f %5d %8.1f %5d %5d %8.2f %5d %6d %7d  %s" % (
            r["name"][:28], r["tris"], r["quad_pct"], r["cell_mm"], r["flat_pct"], r["max_flat_cm2"], r["raw_pct"],
            r["chamfer_pct"], r["facet_px"], r["segs"], r["stale"], r["dent_mm"], r["verdict"]))
    fails = [r for r in rows if not r["verdict"].startswith("PASS")]
    tot = sum(r["tris"] for r in rows); area = sum(r["area_m2"] for r in rows)
    flat = sum(r["area_m2"] * r["flat_pct"] / 100 for r in rows)
    print("-" * len(hdr))
    print("TOTAL tris=%d  area=%.2f m2  dead-flat area=%.0f%%  failing parts=%d/%d  stale corners=%d" % (
        tot, area, 100 * flat / area if area else 0, len(fails), len(rows), sum(r["stale"] for r in rows)))
    # the budget counts EVERY drawn mesh object (render-visible), including parts too small to audit
    # evaluated (modifiers applied) and counting every instance: collection instances, instancers, linked duplicates
    drawn = 0; per_mesh = {}
    for inst in deps.object_instances:
        ob = inst.object
        if ob.type != 'MESH': continue
        if inst.is_instance and inst.parent:              # an instance ships if its instancer renders
            if not renders(inst.parent.original, hidden_cols): continue
        elif not renders(ob.original, hidden_cols): continue
        key = ob.data.original.name if not ob.modifiers else ob.name
        if key not in per_mesh:
            per_mesh[key] = sum(len(pl.vertices) - 2 for pl in ob.data.polygons)
        drawn += per_mesh[key]
    over = A["budget"] and drawn > A["budget"]
    if A["budget"]:
        print("BUDGET %d / %d drawn triangles (all render-visible meshes): %s" % (
            drawn, A["budget"], "OVER-BUDGET" if over else "within budget"))
    if A["mode"] == "game":
        ob = [r for r in rows if "OVERBUILT" in r["verdict"]]
        print("OVERBUILT parts=%d holding %d triangles" % (len(ob), sum(r["tris"] for r in ob)))
    if A["json"]:
        json.dump(dict(px_per_m=A["px"], mode=A["mode"], budget=A["budget"], audited_tris=tot,
                       over_budget=bool(over), drawn_tris=drawn, rows=rows), open(A["json"], "w"), indent=1)
        print("wrote", A["json"])
    if A["strict"] and (fails or over):
        sys.exit(1)


main()
