---
name: hero-target-loop
description: The full loop that took a procedural Blender hero asset (the "Slab" bike) from "competent" to approved - build through the live Blender MCP, texture a first pass, then rebuild the reference sheet as a PHOTOREAL target made from the current textured asset, and revise against that target with a fresh Fable 5.2 part-by-part reviewer each round. Use this whenever a hero vehicle, machine, weapon, prop or character built by script in Blender needs to reach "amazing" rather than "fine"; when review scores plateau after geometry and a first texture pass; when the user says the asset is "getting closer but not the right shape", sends crops of a reference, or gives a "target quality" image; when asked to redo a character sheet / turnaround / reference sheet from the current model, make it more photoreal, or "do what we did on the bike"; when setting up builder and reviewer agents for a Blender asset; or when modelling or texturing should go through the Blender MCP instead of headless-only runs. Sits on top of anymachine-hero (geometry gates) and anypainter-texturing (texture stack) and says when to use each.
---

# Hero target loop

What this adds to the two skills it sits on:

- `anymachine-hero` decides what a finished part is and when texturing may start. Use it for the geometry rounds.
- `anypainter-texturing` builds the layer stack, bakes and QA. Use it for the texture rounds.
- **This skill is the outer loop**: who builds, who reviews, what they compare against, and the step that made the
  difference on the Slab bike: once the asset has geometry and a first texture pass, **replace the original concept
  as the quality bar with a photoreal reference sheet made from the asset itself**, then keep revising against it.

Why that step works: an early concept is loose, and both builder and reviewer run out of things to compare. A
photoreal sheet generated from the current textured asset keeps the design you already built (same parts, same
livery, same angles) and shows what it would look like finished. Every remaining gap becomes visible as a
difference between two pictures from the same camera, which is something a builder can close and a reviewer can
score. On the Slab, part-by-part scores went 5.6 to 6.2 in the rounds after the target arrived, and the user's
reactions went from notes to "this one's fire" to approval. Evidence and timeline: `references/slab-case-study.md`.

## The loop

```
0  Set up       brief, contract, fixed cameras, own Blender on the MCP, review rubric
1  Geometry     builder agent, live MCP + scripts  ->  snapshot + clay renders      (anymachine-hero)
2  Texture v1   first full texture pass             ->  textured renders             (anypainter-texturing)
3  Review       fresh Fable 5.2 agent, part by part ->  reviews/<round>_parts.md, scores row
4  TARGET       photoreal sheet from the textured renders -> user approves it -> wire it in
5  Revise       geometry and texture rounds against the target, review after each, until the user approves
```

Steps 1-3 repeat a few times before step 4. Do step 4 when the asset is recognisably itself with materials on,
and the reviews start repeating themselves or scores move less than about 0.3 a round. Doing it earlier gives the
image model a blockout to beautify, and it will invent a different design.

## 0. Set up

Keep everything for the asset in one folder, because each round's agents start cold and read it:

| file | holds |
|---|---|
| `BRIEF.md` | the user's words verbatim, what the asset is, the hard contract (envelope, pivots, bone/collection names, material names, triangle budget), how to work, what to report |
| `NOTES.md` | builder's log, one section per round: what changed, counts, contract check, known weak points |
| `src/*.py` | build scripts, a full-rebuild entry point, a contract check, the render rig |
| `snapshots/rNN.blend`, `renders/rNN/` | one per round, never overwritten |
| `review_prompt_parts.md` | the rubric (start from `references/review_prompt_parts.md`) |
| `reviews/`, `scores.md` | one review file and one table row per reviewed round |

Fixed cameras, the same every round, so rounds can be compared: full views (concept angle, both sides, front and
rear three-quarter, front, rear, top) plus a macro per area the user cares about. Add a macro the moment the user
names an area ("look at the part where the handlebars are" became two cockpit cameras).

Object names are an interface: texture plans address objects by name, so builders keep names stable between
rounds and list any they add or remove.

## Use the live Blender MCP

Shape and look-dev through a GUI Blender over the Blender MCP. The user asked for this explicitly after builders
drifted to headless-only: the work was better when the builder could change something, look, and change it again.
Headless builds are fast but blind, and blind builders steer by numbers (see "Lessons").

- Give each builder or texture agent **its own Blender on its own port**: `scripts/start_blender_mcp.sh 9877 [file.blend]`.
  Port 9876 is the default bridge and may be another session's Blender; never send to it. One agent per port.
- Native tools `mcp__blender__*` talk to the default port. For another port, or from an agent without the tools:
  `BLENDER_MCP_PORT=9877 <blender_mcp venv>/bin/python scripts/mcpcall.py <tool> '<json>'`
  (`list` shows the tools; `execute_blender_code --file x.py` runs a file; `get_screenshot_of_window_as_image`).
- **Scripts stay the source of truth.** Live work means: edit `src/`, reload the module and rebuild the affected
  parts in the open scene, take a viewport still from a rig camera, look, repeat. Never leave a shape that exists
  only in the live scene. The round's snapshot comes from a clean scripted rebuild, so it is reproducible.
  A small "rebuild these functions, shoot these views" helper is worth writing once per project
  (the Slab's is in the case study).
- Final Cycles renders run in background Blender (`Blender -b --factory-startup`, or the MCP's `*_for_cli` tools).
  Several Cycles renders in one call can make a GUI Blender exit.
- Close the Blender you started when the round ends, and say that the port is free.

## 1-2. Geometry and texture rounds

One geometry round: brief with the previous review's top fixes pasted in -> builder agent -> scripts ->
full rebuild -> contract check passes -> `snapshots/rNN.blend` -> all cameras to `renders/rNN/` -> side-by-side with
the reference -> NOTES section. The builder reports counts, what changed and what is still weak. It does not
score itself.

One texture round: snapshot -> texture job and plan version -> renders to `renders/rNN_texM/` from the same
cameras. Preview a changed look on one part before paying for the full run, and show that preview to the user.

Send the user pictures every round without being asked: the reference angle plus the areas they have commented
on. `scripts/contact_sheet.py` puts a round on one sheet without stretching anything.

## 3. Review: fresh Fable 5.2, part by part

After every round that produced renders, start a **new** reviewer agent (model `fable`). A fresh one each time,
because a reviewer that has seen earlier rounds grades the progress; a cold one grades the asset, which is what
the user sees. It gets only:

- the rubric path and "follow it exactly",
- the round name, the textured render folder ("open every PNG"), the clay folder of the same geometry so it can
  tell geometry problems from texture problems,
- the list of things the user has already approved, to be marked "owner-approved" if criticised,
- the output path `reviews/<round>_parts.md`, and "reply with only the score table and the ranked fix list; do not
  edit other files; do not run Blender".

The rubric (`references/review_prompt_parts.md`) makes it go part by part: for each part, what reads right, what
reads wrong tagged GEOMETRY or TEXTURE with the render it shows in, and a score. Then the whole asset, an overall
score, and the top 8 fixes ranked by how much they would raise it. Per-part scores are the point: an overall
number hides that the tank is a 7 and the exhaust a 4.

Then: add the row to `scores.md`, paste the top fixes into the next brief, and tell the user the scores and the
flaws in plain words. Reviewers are noisy (about ±0.5) and sometimes contradict each other or the user. The user
wins: anything they approved stays, and the reviewer's request to undo it is dropped, not negotiated.

## 4. The photoreal target sheet

This is the step to protect. Do it once the trigger in "The loop" is met.

1. **Make the input.** Render the current textured asset from the fixed cameras and lay them out as one sheet
   (`scripts/contact_sheet.py`): hero three-quarter, both profiles, front, rear three-quarter, and the macros.
2. **Generate the photoreal sheet from it.** Give an image-editing model the sheet (and the original concept as a
   style reference if there is one) and ask for the same asset, same views, same layout, rendered as a
   photoreal production reference: real materials, real wear, real lighting, nothing redesigned. On the Slab the
   user produced this sheet themselves from the r08 textured renders and handed it over with "here is the target
   quality for this"; the model and prompt they used were not recorded, so ask them which they want, or offer two or
   three candidates from different models and let them pick. The user choosing the target is part of why it works:
   it is their taste made concrete. Do not adopt a target they have not seen.
3. **Ingest it.** Save the original bytes under `refs/` (`target_quality_<round>.png`), plus an enlarged crop of
   the hero view. Keep the user's exact words about it next to the file.
4. **Say what it is.** Tell every agent: it is the quality and design-language bar, not a new design to trace.
   The contract (dimensions, pivots, names, budgets) still holds. Where the target and the old concept differ in
   look, the target wins. Where the target breaks the contract (the Slab target drew the rear tyre about 55 mm
   taller than the wheel contract allows), note the conflict and ask the user which wins; do not decide silently.
5. **Wire it in.**
   - Rubric: add the target as THE bar: "a 10 for any part means it holds up next to the same part in that image.
     Compare each part against it directly and name the biggest visible gap."
   - Camera: add a camera that matches the target's hero view and render it every round. `scripts/fit_camera.py`
     solves it from six or so point pairs (3D point on the asset, pixel in the target). Lens and distance trade
     off against each other, so narrow `lens_range` if the fit drifts; a residual around 30-40 px is fine because
     the target is a reinterpretation, not a photo of the mesh.
   - Side-by-sides: after every round, `scripts/side_by_side.py` target | ours from that camera, for the whole
     hero and for each area under discussion. Put them in the round's render folder and name them in the
     reviewer's task.
   - Briefs: write, in your own words, what the target does that the asset does not yet do, for geometry and for
     texture separately, and send it to the builders.

## 5. Revise against the target

Now the rounds have something exact to chase.

- **Work by eye, not by millimetre list.** Give the builder the side-by-sides and tell it to iterate live until
  its render sits next to the target without the eye snagging, expecting five to eight passes. Lists of
  dimensions written by the orchestrator overshot three rounds running on the Slab (soft "soap-bar" edges, then a
  fat seat, then a tail too small); one builder working by eye through the live MCP fixed it in a round.
- **When the user sends crops** ("these areas are not the right shape but you are getting closer"): save the
  crops under `refs/<who>_shape_notes_<date>/`, make a side-by-side of each crop against the same region of the
  matched-camera render, add them to the rubric as focus areas that each get a paragraph and a verdict (shape
  matches / close / wrong), and send the user the new side-by-sides each round.
- **When the user gives an example of an amount** ("turn the speckles down by 50%", or an image of the wear level
  they mean): treat it as the setting, apply exactly that, and do not add your own extra adjustment on top.
  Change one dial per round on things they are judging, so they can tell what moved.
- **Freeze what they praise.** When the user praises a part or a whole render, that part and that render's files
  are frozen: keep the blend and renders untouched, and build the next variant beside them so they can pick.
  Withdraw any pending change of yours that would alter it.
- **Texture follows geometry.** After a geometry round the user will see, re-run the approved texture stack on
  the new snapshot and show old and new from the matched camera, side by side.
- **Fresh agents.** Start a new builder or texture agent with the notes when one has been running for many
  rounds; long-running agents get slow and start repeating their own habits.
- **Who does what, and the goal.** A Fable 5.2 agent does the modelling; a new Fable 5.2 reviewer scores every
  round; the goal is 9 out of 10 on the part-by-part rubric.
- **When a round stalls, make close-up targets.** The user's rule (2026-12-03): "if you cant get the number to
  increase over 1.5 points in each round use gpt images 2.6 to make the close up of the areas we having issues
  with. like the character sheet I gave you." So when a round gains less than 1.5 points, take the reviewer's
  weakest parts and focus areas, render our current close-up of each, and have GPT Image 2.6 (on fal) rebuild each
  one as a photoreal close-up in the style of the target sheet: same part, same angle, nothing redesigned. Show
  them to the user, save them under `refs/closeups_<round>/`, add them to the rubric as the bar for those parts,
  and give the next modelling round a side-by-side of each (close-up target | ours). Same cautions as the sheet:
  quality bar, not a new design; the contract still holds.
- **Retopo / game mesh uses the high-res as its target.** When the job is a lower face count of an approved
  model, the bar is the approved high-res itself: the close-up "style shots" are renders of the high-res from
  the same cameras, not generated images ("for the retopo we can use closes of the highres"). Review the game
  mesh side by side against them.
- Stop when the user approves. Reviewer scores inform the next round; they do not decide when the asset is done.

## Keep the user's reviews

The user's ordinary comments are the review. For each one about an image: keep the exact image they looked at,
their exact words, what they asked to change, and which revised image answers it. Keep the references they hand
over (the target sheet, crops, a wear example) with their words. Praise is not approval of things they did not
look at, and silence is never approval.

## Lessons from the Slab, short form

| what went wrong | what fixed it |
|---|---|
| Scores stalled around 6.6 on the first direction; reviewer said textures could not lift the geometry further | geometry rounds first (anymachine-hero), then the target sheet |
| Builders went headless-only; quality and control dropped | own GUI Blender on the MCP per agent, scripts as source of truth |
| Orchestrator's millimetre lists overshot round after round | builder works by eye against side-by-sides, live |
| A persistent reviewer drifted lenient | fresh reviewer every round, per-part scores |
| Reviewer asked to undo things the user liked | pass an owner-approved list; the user wins |
| Orchestrator added "one more tweak" to an approved look | apply exactly what was asked; freeze what is praised |
| Weird lines on a tyre looked like bad geometry | check texture first: generated materials can carry baked-in lines |
| Agent handed back while its Blender job was still running | have agents report with a message when the files exist; verify the files yourself before telling the user |

## Files

- `references/review_prompt_parts.md`: rubric template to copy into the project and fill in.
- `references/slab-case-study.md`: the Slab timeline, scores, exact commands, helper scripts and failures. Read it
  when setting up a new asset the same way, or when something here seems to need justification.
- `scripts/start_blender_mcp.sh`, `scripts/mcpcall.py`: own-port GUI Blender and shell access to the MCP.
- `scripts/contact_sheet.py`, `scripts/side_by_side.py`, `scripts/fit_camera.py`: the sheet that feeds the target
  step, the target | ours composites, and the camera match. Pillow / numpy / scipy from a project `.venv`.
