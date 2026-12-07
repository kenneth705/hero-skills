# Evidence: what the Slab bike project measured

Project: a drivable brutalist motorcycle for Unreal 5.9, built procedurally in Blender 5.2 with AnyMachine, baked
at 8K, reviewed by an independent agent each round against a 9.5 target.

Scores: r1 3.7 → r2 4.9 → r3 5.2 → r5 6.0 → r6 6.8 → r7 7.1 → r8 7.4 (r4 was not scored). Work stopped at 7.4. In r8 the weakest
categories were still Silhouette 7.0, Form language 7.0, Texture 7.0 and In-engine 7.0; Mechanical detail was the
strongest at 8.0.

## Audit of the built scene

`scripts/geometry_audit.py` at 3000 px/m, run read-only on the project's own pre-merge scratch builds
(`bike/scratch/body.blend`, the last body build; `bike/scratch/body_engine_wheels.blend`, the whole bike one round
earlier) and on the final `bike/slab.blend`.

Whole bike, pre-merge (1,409 parts, 215,832 triangles, 19.9 m²):

- **50 % of the surface area is dead-flat regions** of 25 cm² or more (51 % in the final merged mesh).
- 887 parts smaller than 4 cm hold 41,568 triangles (19 %); the seven skin panels hold 29,740 (14 %).
- The median smooth-shaded curve implies **12 segments**; 777 of 860 curved parts imply fewer than 24.
- 433 corners carry custom normals more than 60° off their face (467 in the final `slab.blend`).

Body module (131 parts over 4 cm, 58,398 triangles, 7.19 m²): 57 % dead flat; **121 of 131 parts fail**.

| Part | Tris | Typical face | Dead-flat area | Unbevelled creases | 1-seg chamfers | Worst facet error | Smallest clean dent |
|---|---|---|---|---|---|---|---|
| tank (0.61 m) | 4,696 | 68 mm | 63 % | 55 % | 33 % | 10.8 px | 270 mm radius |
| nacelle | 4,936 | 42 mm | 56 % | 68 % | 10 % | n/a (no smooth curvature) | 170 mm |
| tail | 3,860 | 47 mm | 53 % | 75 % | 9 % | n/a | 190 mm |
| belly pan | 5,254 | 54 mm | 60 % | 5 % | 86 % | 13.4 px | 215 mm |
| side block L | 2,476 | 36 mm | 19 % | 4 % | 82 % | 6.3 px | 145 mm |
| seat | 2,352 | 12 mm | 47 % | 16 % | 13 % | 3.5 px (≈ 7 segments) | 48 mm |
| clutch cover | 292 | 189 mm | 90 % | 4 % | 94 % | 6.3 px | n/a |
| front caliper body | 380 | 81 mm | 57 % | 0 % | 0 % | 1.2 px (≈ 12 segments) | n/a |
| fork tube | 120 | 66 mm | 95 % | 34 % | 34 % | 1.0 px (20 segments) | n/a |
| rear tyre | 8,844 | 28 mm | 38 % | 79 % (tread) | 0 % | 4.1 px (≈ 18 segments) | n/a |

The dents actually pressed into these panels had radii of 30–80 mm (30–60 mm on the plastic) and depths of 3–20 mm.
No body panel could hold a dent with a radius under 145 mm.

For comparison, `scripts/selftest.py` builds a 0.50 × 0.24 m sheet panel by this skill's recipes (crowned, 1.5 mm
shell, rolled edge, two dents): 11,378 triangles, 7.5 mm faces, 0 % dead flat, 0 % raw edges, 0.37 px facet error.
That is about ten times the tank's triangle density (47k against 4.8k triangles per m²). That ratio is the size of
the gap.

## How the kit produced it

From `bike/slabkit.py` and `bike/kit_body.py`:

- `prism()` extrudes a side-view polygon across the width: two n-gon caps and one quad per outline edge. `box()` is
  a cube. Both take an optional `chamfer` applied as a **1-segment** bevel.
- `harden()` adds a 3 mm, 2-segment bevel with `harden_normals=True`, which writes custom normals **at build time**,
  before `armour()` and `plastic_shell()` warp and dent the part.
- `cyl()` defaults to 16 segments, `cyl_y()` 20, `tube()` 8, `hexbolt()` 6, welds 4–6. Nothing ties a count to size.
- `armour()` subdivided plates to 55–65 mm cells (later ~32–40 mm) and then pushed 5–20 mm dents into them.
- `plastic_shell()` used the same dent-and-warp treatment as steel.
- Detail was added as more separate boxes, plates and cylinders on those faces.

## Symptom → cause → rule

| Reviewer's words (round) | Cause in the geometry | Rule |
|---|---|---|
| "Panels are still clean flat planes with straight edges" (r5) | prism/box panels, no crown, no density | no dead-flat skins; curved by construction |
| "Visible polygon faceting and shading breaks" on tail, saddle (r7) | dents on 30–65 mm faces | densify to dent radius / 4 before deforming |
| "Grips are hexagonal prisms... bezel has a jagged outline" (r7) | fixed low segment counts | segments from on-screen size |
| "Dark ink lines on every panel crease" (r7) | gaps between separate flat plates; AO on convex creases | one skin with rolled creases; AO on a flat-shaded copy |
| "White pointed specks" (r7, r8) | ~3,300 Body corners with custom normals 85–180° off after dents | normals rebuilt last; assert zero stale before bake |
| "Tank reads low-poly... planes meet at single edges with averaged normals" (r8) | no bevel at creases | 2–3 segment bevel on every visible edge |
| "Plastic nacelle and tail now crumple like cardboard" (r8) | metal dent recipe applied to plastic | damage by material |
| "Nacelle ribs read as sticks taped on" (r8) | detail as separate boxes on a slab | form-driven detail, unioned and filleted |
| "Calipers are plain boxes" (r6), "still small blobs" (r7) | box + boss primitives | cast-form recipe: crown, fillets, subdivision |
| "Nacelle and tail are still simple boxes from the rider's view" (r7) | the base form never changed | clay gate before materials |
| "Macro shots run out of texel detail" at 8K (r8) | relying on map size for close-up detail | 4K ceiling + tiling detail maps |

In clay (`scripts/clay_render.py` on the last body build) the tank is a handful of planes meeting at single edges
and the tail is a folded sheet: the faults are visible with no materials at all, which is what the clay gate is for.

## The Mantis (T05, 2026-11-28/29): the over-correction

Built with this skill's hero gates at ~1000 px/m and no triangle cap (`anypainter/machines/t05_mantis_reaper/v6`):
40 m tall, 5,976 meshes, **5,991,546 drawn triangles** (4,438,282 unique; 1,322,232 more in render-hidden bake-only
parts). Causes recorded in its notes: armour plates at subdivision level 2–3, "tubes on bends need a ring every ~5°",
lathe fillets "6 steps at 1000 px/m", `segs_for` tuned to stay under 0.5 px at that density, and 136 covered interior
parts that a cleanup pass later found and removed. At any gameplay camera (~25–45 px/m) it reads as a low-poly model.

Owner, on seeing the count: "I just didn't expect it to be that heavy just because it looks low-poly. I don't
understand why they need that much geometry to build a low-poly item ... you need to look at this as an organic hard
surface model." Response: game mode (G0/G1/G1b, `references/geometry-gates.md` §Game mode, `--mode game --budget`),
and a retopology route (QuadriFlow per section + Shrinkwrap; Quad Remesher only by hand, per its EULA) for models that already exist only as a heavy high.
