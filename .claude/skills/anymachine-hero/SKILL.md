---
name: anymachine-hero
description: Geometry-first add-on to the AnyMachine method for hero / AAA-quality machines and vehicles built procedurally in Blender (Python, bmesh) and shipped to Unreal or another engine. Use when building or upgrading a hero, close-up, photo-mode or "AAA" machine, vehicle, weapon or hard-surface prop with AnyMachine or any procedural Blender build script; when a procedural model looks low-poly, faceted, boxy, flat, "PS1", or decorated-but-simple; when review scores stall while materials, wear and dirt keep being added; before starting textures, wear, dents or bakes on a procedural model; or when planning triangle budgets, texture sizes and bakes for such an asset. Also use it when a procedural model is too heavy, over-tessellated or runs to millions of triangles; when asked for a "game-ready", "low-poly", "retopo" or LOD version of a procedural machine; or when choosing between a game mesh and a photo-mode / cinematic mesh.
---

# AnyMachine Hero: geometry first

This skill **adds to** AnyMachine; it does not replace it. Do AnyMachine's reference sheets, parts breakdown,
part-by-part build, comparison renders and second pass exactly as written in the project's
`_anymachine/PIPELINE.md` (a checkout of https://github.com/apekshik/anymachine; Part 2 for
static objects, plus `hardsurface/NOTES.md`). Never edit `_anymachine/`. This skill changes **what counts as a
finished part** and **when texturing may start**.

## The lesson

On the Slab bike (a drivable brutalist motorcycle for Unreal) eight review rounds went 3.7 → 4.9 → 5.2 → 6.0 → 6.8 →
7.1 → 7.4 against a 9.5 target, and stopped. The owner opened it in Blender and named the cause:

> "We didn't have enough geometry to begin with. It's almost all flat shapes, very, very simple... You can't smooth
> certain things at certain points; it doesn't matter even if you put a subdivision surface modifier on.
> **You built it as a PS1 model. We decorated it as a PS5 model.**"

Measured afterwards: half the bike's surface area was dead-flat faces; the tank was 4,700 triangles with 68 mm
faces and 55 % of its edges unbevelled; 121 of 131 body parts fail the audit in this skill. Every later round of
materials, wear, dust and repairs was undercut by that. Numbers and the symptom list: `references/evidence.md`.

**Rule: geometry fidelity must equal the intended material fidelity before any texturing, wear or bake work starts.**
Materials cannot add form. A subdivision modifier cannot add form to a cage that has none.

## The opposite lesson: the shipped mesh has a budget

The Mantis (T05, a 40 m mech, 2026-11-28/29) was built to these gates at macro density (~1000 px/m) with no cap and
came out at **6.0M drawn triangles** (all instances counted; 4.4M unique meshes) plus another 1.3M in render-hidden bake-only parts: every armour plate subdivided to level 2–3,
a ring every ~5° on every tube, every rim and groove real geometry. It *looks* low-poly from any game camera. Owner:

> "I just didn't expect it to be that heavy just because it looks low-poly ... There's no way that 6 million ...
> would be game-ready, and there's no reason you need that much geometry ... if there are hidden parts you can't see
> in the game ... it doesn't need to be modeled. It can be removed." — and: "you need to look at this as an
> **organic hard surface model**."

**Rule: form lives in the silhouette and the big curvature; small form lives in the normal map.** Hero density is
for the *high-poly bake source*, never for the mesh the engine draws. Every machine ships a budgeted game mesh.

## Workflow (hard gates; do not skip or reorder)

**G0. Pick the delivery mode, then the judging distance.** Write both in `docs/plan.md`.
- **game** (default for anything going to a game engine, including Unreal): the shipped LOD0 is judged at the
  **closest normal gameplay camera**, not at macro. A 40 m mech seen from 25–40 m in a 1080-px, 60° frame is
  ~23–37 px/m (935 / distance for 1080 px at 60° vfov); a motorcycle under a third-person camera at 4 m is ~230 px/m.
- **hero / photo-mode / cinematic**: judged at the closest photo or cutscene shot (Slab bike macro: 3000 px/m).
  Only when the owner explicitly asks for it. Even then the engine mesh gets a budget (G1); the macro density goes
  into the high-poly that is baked down, or into a separate photo-mode LOD.
Compute `px_per_m = image_height / (2 · distance · tan(vfov/2))`. Every threshold below is read at that number.

**G1. Budget before building, and enforce it.** Set a **hard triangle cap for the shipped LOD0, counting every
drawn instance** (table in `references/geometry-gates.md` §Game mode: e.g. hero mech/boss 150–300k, vehicle
50–150k, weapon 10–30k). Give triangles to silhouette and big curvature first, fasteners last (they go to the bake).
Plan texture sets now too (4K ceiling, see below). Assert the total in the build; `geometry_audit.py --mode game
--budget N` fails OVER-BUDGET and flags OVERBUILT parts. → `references/geometry-gates.md`

**G1b. Two meshes in game mode.** *High*: may be built to the hero gates below (G2–G3) with no budget; it exists
only to bake from. Its density is set by **the bake, not by macro**: audit and clay-render the high at the px/m of
the low's baked texture (`px_per_m = sqrt(coverage) × texture_size / sqrt(set surface m²)`, typically 30–150 px/m on a
large machine), or at a named close-up shot the owner asked for. Detail finer than ~2 texels of that bake is wasted
in the high too. The audit's 3000 default is a macro setting; always pass `--px-per-m`. *Low* (ships): built or retopologised to the game rules in
`references/geometry-gates.md` §Game mode: low-poly shells with weighted normals, 0–2 segment bevels only where an
edge is ≥ 2 px on screen, segments from screen size at the gameplay distance, no subdivision, no hidden or interior
geometry (remove by a visibility test, not by guess). Bake the high onto the low (normal, AO, curvature, ID). For a
model that already exists only as a heavy high, retopologise it: **QuadriFlow per section + Shrinkwrap to the
high** for curved shells and organic plates; rebuilt low-segment primitives for rods, tubes and hubs
(`references/geometry-gates.md` §Retopology).

**G2. Build every part as form, at hero density** (hero mode, or the *high* mesh in game mode). For each part, in this order:
1. **Form**: curved by construction (crown, roll, taper), never a flat face with things stuck on. Detail that would
   be cast, stamped, pressed or moulded in reality is modelled *into* the surface (swages, ribs, bosses, flanges,
   returns), not placed on top of a slab.
2. **Thickness**: every panel is a shell with a rim. No zero-thickness or solid-block panels.
3. **Edges**: a real 2–3 segment bevel, or support loops + subdivision, on every visible edge. No raw 90° edges, no
   1-segment chamfers, no two planes meeting at one smooth-shaded edge.
4. **Round parts**: segment count from on-screen size (`segs_for`), never a default 6/8/16.
5. **Deformation** (dents, warps, bends) only on a mesh dense enough to hold it: face size ≤ dent radius / 4.
   Metal dents and creases; plastic and castings crack, chip and sag. Never the other way round.
6. **Normals last**: rebuild after every deformation, boolean and join. Never write custom normals and then deform.
→ recipes and a tested helper module: `references/recipes.md`, `scripts/hero_geo.py`

**G3. Geometry audit must pass.** Run on the pre-export, per-part scene:
```
# hero mode, or the high mesh
blender -b <build.blend> --python <skill>/scripts/geometry_audit.py -- --px-per-m <G0 number> --strict
# game mode: the shipped low mesh (every drawn object, instances included)
blender -b <low.blend> --python <skill>/scripts/geometry_audit.py -- --mode game --px-per-m <G0 number> --budget <G1 cap> --strict
```
Hero: fix every FLAT, RAW-EDGES, CHAMFER-ONLY, FACETED, COARSE and STALE-NORMALS verdict, or waive it in writing with a
reason (`--allow-flat` for plate that really is flat). Game: fix FACETED (at the gameplay distance), STALE-NORMALS,
OVERBUILT (segments ≥ 2× what the camera can see, or > 0.5 triangles per on-screen pixel²), SUBDIVIDED (a Subsurf or
Multires modifier still on a shipped mesh) and OVER-BUDGET; FLAT/RAW/CHAMFER/COARSE are reported only, because the bake and weighted normals carry
them. → `references/geometry-gates.md`

**G4. Clay review gate.** Render semi-gloss clay and have the **independent reviewer agent** score geometry only.
In game mode it runs twice: the **high** at its hero distance for form language and mechanical detail (that is where
detail lives), and the **low with the baked normal map** at the gameplay px/m for silhouette and read. Do not score
mechanical detail on a bare low mesh; it is meant to come from the bake. Pick macro parts for the asset at hand
(the bike's were tank, grip, caliper):
```
blender -b <build.blend> --python <skill>/scripts/clay_render.py -- --out <dir> --px-per-m <G0> --macro tank,grip,caliper
```
Materials, wear, wind and bakes are **blocked** until the clay scores at or above the final target on silhouette,
form language and mechanical detail (game mode: silhouette from the low + bake render, form language and mechanical
detail from the high render; both must pass) (the Slab bike's target was 9.5). Materials do not raise those three scores. If a
later round's top fix is a geometry fault, stop material work and go back to G2.

**G5. Only now: materials, wear, bake, engine.** Follow `references/bake-and-textures.md` and
`references/unreal.md`. Re-run G3 after any change that moves vertices (dents added late, wind-driven damage).

## Non-negotiables (each one failed on the Slab bike)

| Rule | What went wrong without it |
|---|---|
| No dead-flat skin panels (hero / high mesh) | tank, nacelle, tail "simple boxes" for rounds; 50 % of all area flat |
| 2–3 segment bevel on every visible edge (hero / high mesh) | tank planes met at single edges with averaged normals: "reads low-poly" |
| One skin per panel, with thickness (hero / high mesh) | gaps between separate flat plates rendered as black ink lines |
| Segments from screen size | grips were hex prisms, bezel jagged, saddle faceted |
| Densify before denting (hero / high mesh) | 30–80 mm dents on 30–70 mm faces: flat triangles, faceting |
| Damage by material | dented plastic "crumples like cardboard" |
| Form, not stuck-on bits | nacelle ribs "sticks taped on"; calipers "box blobs" |
| Normals rebuilt last | ~3,300 stale custom-normal corners → white specks in the bake |
| Clay gate before materials (game mode: high for detail, low + bake for silhouette) | six rounds of materials on geometry that could not carry them |
| 4K is the texture ceiling | 8K sets were used; the owner calls them "ludicrously large" |
| Shipped mesh has a hard triangle cap (game mode) | Mantis: 6.0M drawn triangles for a model that "looks low-poly" |
| Judge the game mesh at the gameplay camera, not macro | macro gates forced level-3 subdivision and 5° tube rings |
| Small form goes to the normal bake | rims, grooves, plate thickness modelled in geometry nobody could see |
| Delete what is never seen | covered interiors and deep mechanisms kept and drawn |

## Textures: 4K maximum

**4096 is the absolute ceiling for a hero texture set; 2048 is the default for secondary sets.** Never 8K, even
where the Slab bike's notes and scripts say 8K: treat that as a mistake. Get close-up detail from geometry, good
packing and **tiling detail normal/roughness maps in the engine material**, not from bigger maps. Bake margin
8 px and island gap 4 px at 4K (4 px / 2 px at 2K). → `references/bake-and-textures.md`

## Process that worked (keep)

Independent reviewer scoring every round with ranked fixes; specialist agents owning parts; scratch builds for work
in progress; clay renders to separate geometry faults from material faults; review in the engine, not only in
Cycles. Art direction to preserve: holistic usage-driven wear, a different finish per bolted-on piece, asymmetric
repairs on an old machine, wind- and friction-driven dirt. → `references/process.md`

## Files

- `scripts/geometry_audit.py`: per-part geometry gate (read-only; `--strict` exits 1 on failure; `--mode game
  --budget N` audits the shipped low mesh: FACETED at gameplay distance, OVERBUILT, OVER-BUDGET).
- `scripts/hero_geo.py`: `segs_for`, `surface`, `round_part`, `fillet_profile`, `densify`, `crown`, `shell`,
  `round_edges`, `subd_ready`, `dent`, `warp`, `crack`, `finish_normals`, `stale_normal_count`.
- `scripts/clay_render.py`: clay overview + macro renders (read-only).
- `scripts/selftest.py`: builds one part per recipe plus two bad ones; the audit must pass the good and fail the bad.
- `references/geometry-gates.md`, `recipes.md`, `bake-and-textures.md`, `unreal.md`, `process.md`, `evidence.md`.
