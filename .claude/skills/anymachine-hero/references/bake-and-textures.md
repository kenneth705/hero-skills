# Bake and textures

## Size: 4K is the ceiling

- **4096 × 4096 is the absolute maximum for a hero set. 2048 is the default for secondary sets.** Never 8K. The
  owner's words for 8K: "ludicrously large". The Slab bike baked three 8K sets and its build script still says
  `--size 8192`; that is a mistake to correct, not a setting to copy.
- 8K did not solve the problem it was reached for. At 8K the reviewer still wrote "macro shots run out of texel
  detail". Close-up detail comes from geometry (this skill), then from tiling detail maps, not from map size.

### Planning texel density under the ceiling

`px_per_cm = sqrt(coverage × size² / surface_area_cm²)`. The Slab bike's body set is 7.19 m² of surface: at 4K and
0.72 coverage that is 13 px/cm. A macro shot at 3000 px/m shows 30 screen px per cm, so the baked map is magnified
about 2.3× there. Plan for that:

1. **Split sets by how close the camera gets, not by module.** One 4K set for what the camera lingers on (for a
   vehicle: cockpit, tank top, the hero side of the engine), 2K sets for the rest. Fewer, better-packed sets beat
   more large ones.
2. **Scale islands by visibility.** Eyeline surfaces at full density; undersides, inner faces and anything behind
   another part at half or a quarter. Delete faces that can never be seen before unwrapping.
3. **Share UVs for repeats**: bolts, spokes, fins, chain links, left/right twins of plain brackets. Keep unique UVs
   only where wear must be unique (asymmetric repairs, the replaced panel).
4. **Tiling detail in the engine material** carries the close-up: a 512–1024 tiling detail normal and roughness
   per material class (paint orange-peel, cast grain, leather grain, rubber, brushed and galvanised metal), blended
   in by distance and masked by the baked ID or ORM. The baked set carries form, wear placement and colour; the
   tiling set carries grain.
5. **Small bake-only detail** (under ~8 mm) must still be at least 3–4 texels wide at the planned density, or drop
   it; a 2 mm rivet at 13 px/cm is 2.6 texels and will shimmer.

### Margins and gaps (restated for 4K)

| Set size | Bake margin (dilation) | Gap between islands |
|---|---|---|
| 4096 | **8 px** | **4 px** |
| 2048 | 4 px | 2 px |

These equal the 16 px margin and 8 px gap the Slab bike used at 8K. The margin must never exceed twice the gap, or
dilation overwrites the neighbouring island. Padding costs coverage (on the Slab bike: about 0.78–0.80 down to 0.70–0.74);
accept it. Too little padding shows as specks and seams at lower mips.

## Bake lessons (each one cost a round)

- **AO needs a World.** A scene made with `read_factory_settings(use_empty=True)` has no World, and Cycles then uses
  a 10 m AO distance: on a 2 m machine every texel that can see another part bakes black. Create a temporary World,
  set `world.light_settings.distance` to about **0.04 m**, bake, remove it. Print the AO percentiles after baking; a
  flat or near-black AO channel also cuts sky and bounce light in the engine (the Slab bike's fallback AO of 0.4 cut the
  bike's fill light to 40 %).
- **Bake AO on a flat-shaded copy with one plain material.** Smooth and weighted shading normals make every convex
  crease self-occlude (thin dark "ink lines" along facets), and bump normals tilt the AO hemisphere into the
  surface (speckle). Hide the original from render while the copy bakes so it does not occlude its own copy.
- **Fix normals before baking, not after.** Assert zero stale custom normals (`hero_geo.stale_normal_count`). As a
  safety net, reset any corner more than ~75° from its face normal to the face normal, and clamp the baked tangent
  normal's z to ≥ 0.05 before renormalising: BC5 rebuilds z as positive, so an inward-pointing texel becomes a
  bright speck in the engine.
- **Specks are not always padding.** The Slab bike's white specks were first blamed on the packer margin; the cause was
  stale normals on the dented tank. Check normals first.
- **Emissive and lamp faces bake neutral grey** (0.18) into base colour. Their own emission colour baked in as a
  bright block that can bleed into neighbours at lower mips.
- **Translucent glass gets its own material slot**, excluded from the bake and from LOD merges, like lights and
  lamps. Build what is behind it (reflector, bulb, fluting) as real geometry.
- **Refuse the bake if topology changed** since the UVs were packed (AnyMachine's rule), and exit non-zero if no
  texture was written.
- **Preview small, bake once.** 512–1024 preview bakes locally while iterating; the full-size bake only after the
  geometry and clay gates have passed. Every geometry change after a full bake means wind fields, UVs and bake
  again.
- **Convex edges get wear, concave get dirt.** Cavity/AO-driven dirt on convex creases reads as cel-shading; use
  chipped paint and a worn bright edge there. Keep edge-chip masks off fasteners under ~8 mm: the reviewer's
  suspected cause of a sawtooth of white triangles around rivets (not confirmed before work stopped).
