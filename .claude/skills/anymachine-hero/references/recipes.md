# Recipes (Blender 5.x, bmesh + modifiers)

All of these are in `scripts/hero_geo.py` and are exercised by `scripts/selftest.py` (Blender 5.2: the good parts
pass the audit, the bad ones fail). Import the module from a build script or copy the functions into the project's
kit. They work on ordinary mesh objects, so they sit on top of an AnyMachine kit (`hs.py`, `slabkit.py`) without
changing it.

```python
import sys; sys.path.insert(0, "<skill>/scripts"); import hero_geo as hg
PXM = hg.px_per_m(1080, 0.5, 40)        # closest shot: 1080 px tall, 0.5 m away, 40 deg vertical FOV -> ~2970 px/m
```

**Order for every part: form → thickness → edges → deformation → normals.** Deforming before the bevel tears the
bevel; writing normals before deforming leaves them pointing where the surface used to be.

## 1. Skin panel: curved by construction, with thickness

```python
def flank(u, v):                                   # u, v in 0..1 -> a point; the crown lives in the function
    x = (u - 0.5) * 0.50; z = (v - 0.5) * 0.24
    y = 0.012 * (1 - (2*u - 1)**2) + 0.008 * (1 - (2*v - 1)**2)
    return (x, y, z)
cell = hg.cell_for(0.030)                          # smallest planned dent radius 30 mm -> 7.5 mm faces
p = hg.surface("tank_flank", flank, int(0.50 / cell), int(0.24 / cell))
hg.shell(p, 0.0015)                                # 1.5 mm sheet
hg.round_edges(p, 0.0006, segments=2)              # rolled sheet edge
```
For a faceted (brutalist) shape, make `fn` piecewise planar with a blend zone of 2–3 grid columns across each
crease, so the planes stay planar and the crease is a rolled radius inside one skin. Do not build one plate per
facet. For outlines that are not rectangular: build the outline with bmesh, `hg.densify(ob, cell)`, then displace
for crown, then shell.

## 2. Round part: segments from screen size, fillets in the profile

```python
segs = hg.segs_for(0.017, PXM)                                  # 34 mm grip at ~3000 px/m -> 24
prof = hg.fillet_profile([(0, 0), (0.017, 0), (0.017, 0.12), (0, 0.12)], 0.003, steps=4)
grip = hg.round_part("grip_L", prof, segs, axis='Y')
```
`fillet_profile` turns every 2-point corner into an arc before the lathe, so the part never has a raw edge. Ribs,
grooves and knurl bands go into the profile (form), not on as separate rings.

## 3. Cast / forged / moulded block: subdivision-ready

```python
c = my_cage("caliper_body")           # all quads/tris, even spacing, features blocked in as real volumes
hg.densify(c, 0.03)                   # no long thin faces, no n-gons
hg.crown(c, 0.004)                    # belly every face out: a dead-flat cast face reads as a box blob
hg.subd_ready(c, support=0.006, levels=2)     # support loops (bevel, 2 segs, profile 1.0) then Catmull-Clark
```
Union bosses, ribs and lugs into the cage (`BOOLEAN`, `UNION`, solver `MANIFOLD`) **before** `subd_ready`, clean
the result (`dissolve_degenerate`, triangulate n-gons), so the subdivision fillets every junction. A subdivision
modifier on the old cage (big n-gon caps, one quad per side) gives a smooth blob with pinches: that is the "it
doesn't matter if you put a subdivision surface on" case. The cage has to be built for it.

Tight machined edges on the same part: `support=0.0015`. Soft cast: `0.004–0.008`.

## 4. Hard-surface edges without subdivision

```python
hg.round_edges(ob, width, segments=3, angle=30)    # asserts segments >= 2
```
Plain bevel, arc miter, **no hardened normals at this stage**. Normals come from `finish_normals` at the very end.
Do this to every plate, bracket, cover and housing. A 1-segment chamfer plus hardened normals shades acceptably at
gameplay distance and reads as low-poly in macro shots and in silhouette.

## 5. Deformation, with a density gate

```python
hg.warp(p, 0.0015, scale=5.0, seed=3)              # oil-canning; moves by a smooth vector field so bevels survive
hg.dent(p, (0.10, 0.012, 0.02), radius=0.045, depth=0.006)   # refuses or locally densifies if faces > radius/4
```
`dent(auto_densify=False)` raises on a coarse mesh; use it in builds to catch the mistake instead of baking it.
`auto_densify=True` splits only the faces under the dent: triangles go where the deformation is.

Damage behaviour by material:

| Material | Does | Does not |
|---|---|---|
| Sheet steel / aluminium | dents with a raised rim, creases, kinks at edges, oil-cans, tears at welds | crack like glass |
| Hard plastic, glass-fibre | cracks in short straight runs, loses corners, stress-whitens, sags broadly (1–3 mm), gets stitched or cable-tied | hold a sharp sheet-metal crease or a hammer dent |
| Cast alloy / iron | chips at edges, breaks a lug clean off, cracks, gets brazed or welded | dent or bend |
| Rubber | perishes, cracks along flex lines, flat-spots, tears | dent |
| Leather / vinyl | sags, splits at seams, wears through at edges | crease like sheet metal |

```python
hg.warp(cowl, 0.0015, scale=3.0)                                    # plastic: broad sag only
hg.crack(cowl, [(0.02, -0.15, 0.16), (0.03, -0.09, 0.16), (0.06, -0.05, 0.14)], depth=0.05)
```
`crack` cuts a thin jagged tapering slot through the shell with a boolean (solver `MANIFOLD`, falling back to
`FLOAT`; `EXACT` returned an empty mesh for this blade in testing). Add the repair (stitches, ties, a riveted patch
of a *different* material) as its own geometry.

## 6. Normals, always last

```python
hg.finish_normals(ob)                  # clear custom normals, fix winding, smooth-by-angle 30 deg, weighted normals
assert hg.stale_normal_count(ob) == 0  # before every bake and every export
```
Run it once per part after the last dent, warp, bend, boolean **and join**, and again on every LOD after
decimation. On the Slab bike, `harden()` wrote custom normals at build time; dents applied afterwards left about 3,300
Body corners 85–180° off their faces, which baked to tangent normals with negative z and showed as white specks in
Unreal.

## 7. High-to-low bake (not run on the Slab bike; verify before relying on it)

When the engine budget is small: build the high mesh to the gates with no triangle limit, build or decimate a low
cage with correct silhouette segment counts, then

```python
scene.render.bake.use_selected_to_active = True
scene.render.bake.cage_extrusion = 0.004          # a few mm; check for misses on concave parts
scene.render.bake.max_ray_distance = 0.008
# select high, make low active, then:
bpy.ops.object.bake(type='NORMAL', normal_space='TANGENT', margin=8)   # 8 px at 4K
```
Triangulate the low mesh before baking and export that same triangulation, and export tangents, so the engine
reconstructs the normal map on the mesh it was baked for.

## 8. Checks to assert in the build

```python
assert hg.stale_normal_count(ob) == 0
# then, as a build step:
# blender -b build.blend --python <skill>/scripts/geometry_audit.py -- --px-per-m 3000 --strict
```
