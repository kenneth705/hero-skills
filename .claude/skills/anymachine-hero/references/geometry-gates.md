# Geometry gates: thresholds, segment counts, budgets

Everything here is read at the **judging pixel density** from G0:
`px_per_m = image_height_px / (2 · distance_m · tan(vfov/2))` (`hero_geo.px_per_m`). The Slab bike's photo-mode macro
shots were about 3000 px/m (a 1080-px frame covering 36 cm), so that is the audit's default.

## What the audit measures (`scripts/geometry_audit.py`)

Run it on the scene **before** parts are joined and triangulated, one object per part. On an already merged mesh
use `--group island` (names are lost, quad% reads 0).

| Column | Meaning | Fail when | Verdict |
|---|---|---|---|
| flat% / maxflat | share of area in dead-flat regions ≥ 25 cm² (neighbouring normals within 1°) | > 50 % | FLAT |
| raw% | share of crease length where one edge turns ≥ 60° (no bevel at all) | > 10 % | RAW-EDGES |
| cham% | share of crease length that is a 1-segment chamfer (45° + 45°) | > 50 % | CHAMFER-ONLY |
| facet px / segs | worst chord error of smooth-shaded curvature, in pixels; segments implied by it | > 0.5 px | FACETED |
| cell mm / dent mm | area-weighted median face size; smallest dent radius the mesh can hold (4 × cell) | cell > 12 mm on a part ≥ 20 cm | COARSE |
| stale | corners whose custom normal is > 60° off the face normal | any | STALE-NORMALS |

How to read the verdicts:

- **FLAT** is "justify or fix". Laser-cut plate is flat in reality: waive it with `--allow-flat spar,downplate` and
  note why, but it still needs thickness and bevelled edges. Skin panels, covers, castings, plastics, seats and
  anything in the rider's or camera's eyeline never get the waiver.
- **RAW-EDGES / CHAMFER-ONLY** are hard fails on anything visible. Tread blocks, knurling and thread crests are the
  only normal exceptions; say so in the notes.
- **FACETED** is a hard fail on silhouette parts (grips, bezels, tubes, tyres, lamp rims, saddle). On a dented
  panel it means the dent is sharper than the mesh can carry: densify there or soften the dent.
- **COARSE** matters only for parts that will be dented, warped or bent. Ignore it on straight tubes and cut plate.
- **STALE-NORMALS** is always a hard fail before a bake.

Use `--strict` in the build so a failing part stops the pipeline (exit code 1). `--json` writes every row for the
reviewer.

## Segment counts by on-screen size

A circle of on-screen diameter `D` pixels needs about `N = 2.2 · √D` segments to stay within half a pixel of round
(`hero_geo.segs_for(radius_m, px_per_m)` does this from metres and rounds up to a multiple of 4).

| On-screen diameter at the judging shot | Segments (full circle) |
|---|---|
| ≤ 16 px (bolt shanks, small pins) | 8–12 |
| 32 px | 12–16 |
| 64 px | 20 |
| 128 px | 28 |
| 256 px | 36 |
| 512 px | 52 |
| 1024 px (fills the frame) | 72 |

At 3000 px/m that is: 9 mm bolt head 12, 34 mm grip 24, 70 mm gauge bezel 36, 110 mm lamp rim 44, tyre in a wheel
close-up 96–128. Arcs get the same angular density (a 90° fillet gets a quarter). Hex is for hex bolts only.
The Slab bike's kit defaults were `cyl(segs=16)`, `tube(segs=8)`, welds 4–6 sides; the median smooth curve on the bike
implied 12 segments, and 777 of 860 curved parts implied fewer than 24.

Along the length of a bent tube or hose, one ring per 10–15° of bend, not a fixed step.

## Edges

- Every visible edge sharper than 30° gets a **2-segment bevel minimum, 3 at hero distance**. Width from the real
  process: sheet edge 0.5–1 mm, machined 0.5–1.5 mm, pressed/folded sheet 3–6 mm (inside radius ≥ thickness), cast
  and moulded 3–8 mm, rubber and leather 5–15 mm.
- A bevel must be at least ~2 px wide at the judging distance to exist at all; below that it only costs triangles.
- Two large planes meeting at one smooth-shaded edge give a soft gradient across each plane ("reads low-poly").
  Either bevel it so the planes stay flat and the edge catches a highlight, or mark it sharp. Never average it.
- Subdivision route: support loops at 1–3 mm (tight) or 4–8 mm (soft cast) each side of the edge, then level 2.

## Panels

- **Thickness.** Sheet steel 0.8–3 mm, aluminium 1.5–3 mm, moulded plastic 2.5–4 mm, glass-fibre 3–5 mm, castings
  4–8 mm. The rim must be visible wherever the panel has a free edge.
- **Curvature.** No real skin panel is flat: crown of at least 1–2 % of its span on pressed or moulded panels;
  oil-canning of 0.5–2 mm on "flat" plate. Brutalist or slab-sided designs keep their planar read and still get
  this; the planes are then joined by rolled creases, not single edges.
- **One skin per panel.** Faceted shapes are one continuous shell with rolled creases (on the Slab bike: 6 mm, 2
  segments fixed the ink lines), not separate flat plates butted together. Real joints between separate panels
  get a modelled gap with a visible return flange or a gasket, so the gap has something in it besides black.
- **Density.** Face size ≤ dent radius / 4 wherever damage is planned, and ≤ 10–12 mm on any panel that warps.
  The Slab bike's armour was subdivided to 55–65 mm, then 30–40 mm, for dents of 30–80 mm radius, which need 7–20 mm.
  Both were too coarse.

## Form-driven detail

Ask of every detail: *how was this made?* Then model that process.

| Process | What it looks like in geometry |
|---|---|
| Pressed / stamped sheet | swage lines, stiffening beads and joggles that are part of the skin, with radii; flanged holes; rolled or hemmed edges |
| Casting | draft angles, generous fillets into every boss and rib, parting line, bosses that grow out of the wall, a different (machined) flat where things bolt on |
| Moulding (plastic, rubber) | ribs that fade into the wall with a fillet, uniform wall, soft edges everywhere, sink and shut-lines |
| Machining | crisp small chamfers, concentric steps, flats and counterbores |
| Fabrication | cut plate with real thickness, weld fillets that fuse two parts (not a tube laid in the corner), gussets |

A rib built as a separate box on a flat face reads as "sticks taped on". A caliper built as a box with a boss reads
as a "box blob". Boolean-union the feature into the body, fillet the junction, then finish the normals.

## Budget (hero mode, and the high mesh)

In game mode the shipped LOD0 cap in §Game mode wins over everything in this section; use this section to split
triangles *within* the high, or within a photo-mode LOD the owner asked for.

Decide the split before building, per texture set, and assert it in the build.

1. **Skin and silhouette first.** Panels and round parts that fill the frame get whatever the gates demand. On
   the Slab bike the seven skin panels (4.2 m², most of what the camera sees) had 29.7k of 215.8k triangles (14 %), while
   887 parts under 4 cm had 41.6k (19 %).
2. **Spend on curvature, not on flats.** Density follows curvature and planned deformation; a truly flat cut plate
   needs only its bevels. Do not subdivide evenly "for safety".
3. **Small detail goes to the bake.** AnyMachine's rule stands: anything under about 8 mm (bolt heads, weld beads,
   rivets, panel joints) is bake-only geometry unless it breaks the silhouette at the judging distance.
4. **Instance repeats** (bolts, spokes, fins, chain links): one hero-quality original each.
5. **LODs carry the gameplay budget.** A photo-mode LOD0 can run 300–500k triangles for a vehicle if LOD1 lands
   where the old budget was. The Slab bike held LOD0 to ~200k and paid for it in the panels. Decimation drops custom
   normals and sharp edges, so run the normals finish on every LOD after decimating.
6. Or go **high-to-low**: build the high mesh to these gates with no budget at all, bake its normals onto a lean
   cage, and ship the cage. Use this when the engine budget is fixed and small. The low cage still needs correct
   silhouette segment counts; a normal map cannot round an outline.

## Game mode (the shipped low mesh)

Added after the Mantis (T05): built to the hero gates with no cap, it reached 6.0M drawn triangles while reading
low-poly from every game camera. Everything above this section applies to the **high** mesh (and to hero-mode deliveries). The **low** mesh, the
one the engine draws, follows this section and is audited with `--mode game`.

### Judging distance
The closest *normal* gameplay camera, not photo mode. `px_per_m = image_height / (2 · distance · tan(vfov/2))`.

| Asset, camera | Typical distance | px/m (1080 px, 60° vfov) |
|---|---|---|
| Giant mech / boss (30–50 m), third-person or arena | 25–60 m | 15–40 |
| Large vehicle / walker (5–15 m) | 8–20 m | 45–120 |
| Car / motorcycle, chase camera | 3–6 m | 160–310 |
| First-person weapon / held prop | 0.4–0.8 m | 1200–2300 |

### Budget (hard cap on LOD0, every drawn instance counted)
| Class | LOD0 triangles |
|---|---|
| Hand prop | 1–5k |
| First-person weapon | 10–30k |
| Car, motorcycle | 50–150k |
| Walker / large machine | 80–200k |
| Hero mech / boss / set piece | 150–300k (never above ~400k without the owner's yes) |

LOD1 ≈ 50 %, LOD2 ≈ 25 %, LOD3 ≈ 10 % of LOD0. Nanite (UE5) does not remove the cap: it changes how the mesh
streams, not what it costs to author, store, bake and texture.

### Rules for the low mesh
1. **Silhouette and big curvature only.** Segments from `segs_for(radius, gameplay px/m)` (half-pixel chord), so a
   `segs_for` takes a **radius**: at 30 px/m a 1 m-diameter drum needs 12–16 sides, a 2 m-radius hub 28, and a
   10 cm rod is 3 px wide, so 6 sides (call `segs_for(r, pxm, lo=6)`; the default floor of 12 is a hero
   setting). Never subdivide the shipped mesh.
2. **Curved plates are single low shells**, crowned by a few well-placed loops, not by subdivision. One-sided where
   the back is never visible; thickness only where the rim reads at gameplay distance (≥ 2 px).
3. **Edges:** 0–2 segment bevels, only on silhouette and highlight-catching edges that are ≥ 2 px on screen.
   Everything else: hard edge + **Weighted Normal modifier (keep sharp, ~30°)** + sharp-by-angle, and the bevel
   comes from the baked normal map.
4. **Small form goes to the bake:** panel lines, grooves, rims, rivets, bolts, cast lettering, cable wraps, plate
   overlaps under ~2–3 px.
5. **Delete what is never seen:** interiors, parts fully covered by armour, back faces of always-covered plates,
   mechanisms below ~2 px at every gameplay camera. Decide by a visibility test (ray or object-ID renders from a
   sphere of gameplay cameras plus the review cameras), and list what was removed and why.
6. **Instance repeats**; merge small static parts per assembly for draw calls, but keep articulated assemblies
   (legs, arms, head, abdomen segments, turrets, wheels) separate and keep part names and L/R/FL/FR/RL/RR tags.
7. **Build the low quad-dominant; triangulate only at export.** Clean quad loops on plates and shells, ring loops on
   round parts, quad strips along tubes; triangles and poles only where needed, no n-gons. Budget is still counted in
   triangles (a quad = 2). Owner, on a decimated all-triangle low (Mantis v7): "Quad Remesher is really good at doing
   squares. Don't worry about the triangles. We can always triangulate that later." Quad topology unwraps, bakes and
   edits cleanly; collapse-decimated triangle soup does not.

### Audit verdicts in game mode (`--mode game --px-per-m <gameplay> --budget N`)
| Verdict | Fail when |
|---|---|
| FACETED | chord error > 0.5 px at the **gameplay** px/m (a silhouette that shows polygons in play) |
| STALE-NORMALS | any (breaks the bake) |
| OVERBUILT | even the coarsest smooth curve sits under 0.125 px chord error (≥ 2× the segments needed) on a part over 500 triangles |
| OVERBUILT (density) | more than 0.5 triangles per on-screen pixel² on a part over 500 triangles (dense flat or gently crowned plates, which have no curvature to measure) |
| SUBDIVIDED | a Subsurf or Multires modifier still renders on a shipped mesh ("never subdivide the shipped mesh") |
| OVER-BUDGET | total triangles over `--budget`, counted from the evaluated scene at render subdivision levels, every instance included (an instance counts when its instancer renders) and render-hidden objects excluded (exit 1 with `--strict`) |
FLAT, RAW-EDGES, CHAMFER-ONLY and COARSE are printed but do not fail: the weighted normals and the bake carry them.

## Retopology of an existing heavy model

When the only model is a heavy high (procedural hero build, sculpt, scan), make the low from it and keep the high as
the bake source. Never overwrite the high.

1. **Cull first** with the visibility test above; drop bake-only and render-hidden objects from the low.
2. **Curved shells and organic plates** (armour, carapace, heads, fairings): Blender's built-in **QuadriFlow**
   remesher per section (`bpy.ops.object.quadriflow_remesh(target_faces=N, use_preserve_sharp=True,
   use_preserve_boundary=True, use_mesh_symmetry=True)`; target from the section's share of the budget ≈
   triangles / 2), then a Shrinkwrap to the high (**Target Normal Project**, or Project along the normal in both
   directions; *nearest surface point* snaps onto the back of thin shells), apply, then weighted normals.
   QuadriFlow is open source and safe to run headless; Instant Meshes (BSD) is the fallback. QuadriFlow needs a
   **manifold, closed** input: open plates and thin shells fail or come back wrong, so close them first (solidify or
   fill holes on a copy, remesh, then shrinkwrap back to the open high) or remesh the outer face only with Instant
   Meshes. `use_mesh_symmetry` mirrors about the **object origin's** X axis: centre the origin on the mirror plane
   first or leave it off.
   **Quad Remesher is never automated.** Its EULA forbids calling its engine (`xremesh`) directly, calling
   it from anything but the host app's UI, and any script that runs it without a human interacting inside Blender;
   it also bars using its output to train or test AI/ML systems, and Indie/personal licences cover no commercial or
   professional work. If a person wants it, *they* run it by hand in Blender on a section; agents only prepare the
   section and finish the result (Shrinkwrap, normals). Ask the vendor about pipeline licensing before any automation.
3. **Rods, tubes, hubs, pistons, cables**: rebuild as primitives with `segs_for` at the gameplay distance; remeshing
   them wastes quads.
4. **Flat cut plate and brackets**: limited dissolve / planar decimation is enough.
5. Check: silhouette IoU low vs high ≥ 0.97 from the review cameras, budget met, normals clean, then bake.
