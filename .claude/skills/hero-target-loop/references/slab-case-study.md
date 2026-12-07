# Case study: the Slab motorcycle (`bike_mcp/`, 2026-12-02/03)

Everything here is what was actually done, with paths relative to the project folder. Use it as a worked example, not as
rules: the numbers belong to this bike.

Project: `<project>/bike_mcp/`. A drivable motorcycle from one concept painting
(`refs/bike_concept.png`), built by script in Blender 5.2 for Unreal 5.9.

## Timeline and scores

| stage | what | reviewer score |
|---|---|---|
| r01-r04 geometry (concrete look) | Fable builder through the Blender MCP, persistent Fable reviewer | 4.7, 5.5, 6.1, 6.6 |
| r04 texture v10-v14 | AnyPainter stack, fresh reviewer | 5.7, 6.0, 6.2, 6.4, 6.6; reviewer: "ceiling 7.0 on this geometry" |
| direction change | "less like stone and more like old dirty plastic ... retro-future apocalyptic"; "make sure the geometry is right" | |
| r06-r08 geometry + texture v20-v28 | plastic shells, rebuilt cockpit and engine casing, one-piece nose; builders went headless | r08 textured, part-by-part: 5.6 |
| **target sheet** | the user: "here is the target quality for this" (photoreal sheet titled "MCP R08", made from the r08 textured bike: hero, both profiles, front, rear 3/4, cockpit, engine, rear wheel and tail) | |
| r09-r13 | shape rounds steered by millimetre lists; overshot three ways | not reviewed |
| crops | "these areas are not the right shape but you are getting closer" (nose/headlight, seat/tail, tank-seat junction) | |
| texture v29-v32 | tyre-line fix; target-driven chips; then "turn them down by 50%" -> v32, approved on a tank preview | |
| r12 + v32 | "Holy crap! This one's fucking fire and amazing." | |
| back to MCP | "go back to using the MCP because you did better quality work with the MCP" | |
| r14 + v32 | fresh builder, by eye, live on port 9877; texture re-run | 6.2 (tank 7.0, side panels 7.0, exhaust 4.0); **approved** |

How the target sheet was generated is not recorded (the user made it outside the session). Ask before assuming a
model or prompt.

## Mechanics

**Start a private Blender:** `bike_mcp/start_blender_mcp_9877.sh [file.blend]` (skill copy:
`scripts/start_blender_mcp.sh 9877`). Shell access:
`BLENDER_MCP_PORT=9877 <blender_mcp venv>/bin/python bike_mcp/mcpcall.py <tool> '<json>'`.

**Live shaping helper** (`bike_mcp/scratch/live14.sh "<module.func ...>" <view ...>`): writes a small Python file
that reloads the `src/` modules, calls the named build functions in the open scene, re-applies materials, then
for each view sets the 3D viewport to that rig camera (or an ad-hoc `name=x,y,z:tx,ty,tz:lens` camera), solid
shading with cavity, and saves an OpenGL still to `scratch/live14/<view>.png`; it sends the file with
`mcpcall.py execute_blender_code --file`. A pass is: edit `src/`, run the helper, open the stills. Round r14 took
ten passes, the last four live.

**Geometry round:** `Blender -b --factory-startup --python src/hbuild.py -- <out.blend> all` (full rebuild, about
15 s, ends with the contract check `src/check.py`: collections = bones, exactly seven named materials, one slot
per object, no modifiers, envelope, closed shells, wall thickness, triangle budget) plus a steering-clearance
test -> `snapshots/rNN.blend` -> `Blender -b snapshots/rNN.blend --factory-startup --python src/render_all.py --
<abs>/renders/rNN` (16 cameras) -> `compare_concept.jpg` -> NOTES section. Previous sources backed up to
`scratch/src_rNN_backup/`.

**Texture round:** `texturing/run_plastic.sh <snapshot.blend> <job> <version> <render_dir>`: AnyPainter init,
inspect, prepare (`sets_v4.json`), 2K mesh-map bakes, plan `build_plan_vNN.py` validated and run, 4K for the hero
sets (`HERO_SETS`, add the cockpit set when dials must read), QA, then `make_textured.py` renders the same
cameras -> `texturing/textured_<snap>_vNN.blend`, `renders/<snap>_tex1/`. Materials generated with
`fal-ai/patina/material`; decals with `fal-ai/nano-banana-2.1` ("Flat 2D texture decal, orthographic, no
perspective, no shadows: pure white background. <graphic>, old/worn/scratched/partly rubbed away. Only <colours>
on pure white. Wide white margin."). Previews on one part go to `scratch/tex_preview/` before a full run.

**Target wiring:** target saved as `refs/target_quality_mcp_r08.png`, hero crop
`refs/target_quality_hero_crop.png`. Camera `target_hero` in `src/render_rig.py`: location (2.485, 3.209, 0.926),
look-at (0.196, 0, 0.515), 70 mm, 2400x1523, from a least-squares fit of six points (both axles, both ground
contacts, two top points; `scratch/hero_solve.py`, residual about 35 px of 1860). Side-by-sides
`renders/rNN/cmp_00_hero.jpg` and `cmp_01..03_*.jpg` (the user's crop | same region of our `target_hero`), each
crop registered by projecting two known 3D points through the camera. A 5 cm grid drawn through the same camera
over both pictures helped read the target's tail outline.

**Reviewer task message** (the whole prompt besides the rubric): rubric path and "follow it exactly"; round
name; textured folder, "open every PNG"; clay folder and the names of the side-by-sides; the owner-approved list;
output file; "reply with only the score table and the top-8 fix list. Do not edit any other file. Do not run
Blender." Rubric: `bike_mcp/review_prompt_parts.md` (11 parts).

## What went wrong, in detail

1. **Millimetre steering.** After the target arrived the orchestrator translated it into dimension lists. r09-r11
   came back with 12 mm "soap-bar" edge radii; the correction made r12 crisp but with a fat seat wedge and tall
   nose; the next made r13's tail too small and thin. Fix: a fresh builder told to work by eye against the
   target and the crops, five to eight passes, no list; then live on the MCP. r14 landed two of three crops as
   "close".
2. **Headless drift.** Builders were told to work headless from r06 (to stay off another session's Blender on
   9876). The user noticed, and asked for the MCP back. The right answer to the port worry was a second Blender on
   9877, not giving up the live view.
3. **Over-steering an approved look.** The user asked for speckles and scratches "down by 50%". The orchestrator
   also ordered an extra dust trim, and later a decal change, and had to withdraw both when they approved the
   result as shown. Apply what was asked and stop.
4. **Texture mistaken for geometry.** "Weird lines on the back tire" were ribs baked into two generated rubber
   materials plus the projection, fixed in the texture plan (v29). Wavy marble lines in v31 came from swirled
   noise in the hand-grime layers.
5. **Reviewer vs owner.** The r14 reviewer asked to shrink handprints and tide marks that the user had approved.
   Those items were listed as owner-approved and left alone.
6. **Target vs contract.** The target draws the rear tyre about 55 mm taller than the Unreal wheel contract. The
   tail therefore reads lighter than the target. Raised with the user; contract kept until they say otherwise.
7. **Housekeeping.** Disk nearly full (keep scratch renders small, check `df -h /` before 4K bakes). Several
   Cycles renders in one MCP call closed the GUI Blender (use background Blender). Agents with very long
   histories slowed down (start fresh ones from NOTES). An agent's hand-back can arrive while its render is still
   running (check the files exist). Small dial faces were sparkly because near-mirror glass sat on a noisy normal
   map: flatten the normal on glass.

## The user's words that shaped the process

- "have your Fable 5.2 review agent review it: review each part and think about it." -> per-part rubric.
- "here is the target quality for this" -> target becomes the bar.
- "these areas are not the right shape but you are getting closer" + three crops -> crop side-by-sides, focus areas.
- "maybe turning them down by 50%" -> one dial, exact amount.
- "go back to using the MCP because you did better quality work with the MCP, because you could control it
  better ... at least for the sculpting and texturing." -> live MCP as the default.
- "I think, really, the success here was after we got to a certain point and you had done some texturing: going
  back and rebuilding the character sheet based on the current bike to make it more photorealistic, and then
  doing revisions again after that with the Fable 5.2 agent doing the revision." -> this skill.
