# Unreal (5.x) lessons

Review in the engine from the first textured round. An asset that is right in Cycles can be wrong in Unreal:
The Slab bike's tyres were correct dark rubber in Cycles and khaki-olive in Unreal through the last two rounds, and the
cause was still open when work stopped (it was not lighting, and not mips).

## Lighting

- **SkyLight lower hemisphere.** `lower_hemisphere_color` only takes effect when `lower_hemisphere_is_black` is
  True. Set both deliberately; left wrong, the lower hemisphere tints the whole asset.
- **Remove stale PostProcessVolumes.** `PostProcessVolume` is a Brush subclass, so a scene-clearing loop that skips
  brushes keeps every old one: the Slab bike scene ended up with 10 stacked volumes fighting over exposure.
- **Add a cool sky fill.** A warm key alone flattened every material into orange-brown (chrome read pink,
  galvanised read tan, white read cream). A shadowless directional fill at about 7500 K and a quarter of the key
  intensity, opposite the sun, restored material separation.
- **Keep one neutral light set** (6500 K key, neutral white balance) and shoot every review in it as well as in
  the mood lighting. Materials are judged in neutral light.
- Use manual exposure, and write base colour / roughness / metallic buffer views for the reviewer.

## Capture

- **Texture streaming was not the cause** of the Unreal-only softness. Forcing all textures resident,
  `r.TextureStreaming 0` and LOD0 made no measurable difference in an A/B. Test it once, then look elsewhere
  (content, material, capture resolution).
- **The Mac editor window caps captures at 1440 × 1080** whatever `-ResX` says. For macro shots use the
  high-resolution screenshot path at 2× (`FHighResScreenshotConfig` + `TakeHighResScreenShot`, or the `HighResShot 2`
  console command) so a gauge or a bolt gets enough pixels to be judged.
- **Video frames:** `-dumpmovie` with `-benchmark -fps=60` gives a fixed timestep and frame-accurate output; the
  same flags make scripted drive tests independent of frame rate.

## Material and import gotchas

- New `ComponentMask` expressions default to R+G only: set all four channel flags.
- A flat or fallback AO value in ORM.R multiplies sky and Lumen fill: check the channel's histogram after import.
- BC5 normals rebuild z ≥ 0: never ship inward-pointing tangent normals (see the bake notes).
- Lamps, lights and glass are separate material slots with their own engine materials.
- Add tiling detail normal/roughness per material class in the master material; this, not texture size, is what
  holds a macro shot (4K ceiling).
- FBX from Blender: `apply_scale_options="FBX_SCALE_UNITS"` with `convert_scene_unit=True` on import; Interchange
  ignores `FbxImportUI`, so disable the Interchange FBX path for scripted imports; delete old assets before
  re-importing or the stored import options are reused.
- Chaos vehicles use the root body's bone frame as the vehicle frame: normalise the root bone after FBX import.
- Headless Python needs `-AllowCommandletRendering` or materials will not compile.

Project-specific detail: the project's `Unreal/NOTES.md`.
