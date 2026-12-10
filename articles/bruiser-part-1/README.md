# How I steered Claude agents to build a 3D robot from one piece of concept art

*Part 1: building and texturing a game robot in Blender with Claude Fable 5.2 agents, and the few critical points where I stepped in with drawings, screenshots and short answers.*

By @PSDWizzard on X. This is the Markdown copy of the X Article, for saving or handing to your agent.

![The Bruiser, texture round 3](https://raw.githubusercontent.com/kenneth705/hero-skills/main/articles/bruiser-part-1/images/00_cover.jpg)

This is the Bruiser.

In this tutorial I go over the tools and techniques I use to let Claude Fable 5.2 create a game-ready asset.

This is not handing over concept art and coming back two days later to a finished piece.

The reason it works is that there is human involvement at several stages of development.

I will go over all of that.

## What you need

You are going to need a few things.

- AnyMachine ([github.com/apekshik/anymachine](https://github.com/apekshik/anymachine)). It was recently updated, so if you installed it before, update it.
- AnyPainter Studio ([github.com/kenneth705/anypainter](https://github.com/kenneth705/anypainter)). This is an agentic version of software similar to Substance Painter, designed by me. It needs a fal key only for generating new textures.
- The skills that tell the agents how to use these ([github.com/kenneth705/hero-skills](https://github.com/kenneth705/hero-skills)). The anypainter-texturing skill ships inside the AnyPainter repo.
- Blender 5.2 with the Blender Lab MCP server ([blender.org/lab/mcp-server](https://blender.org/lab/mcp-server); add-on 1.0.0, server 1.0.2).
- Claude Code with Claude Fable 5.2.

## What the tools do

AnyMachine is a workflow we developed at fal for hard-surface modelling.

I recently took on the job of improving it. If you used it in the past without great results, please try it again.

First my Fable 5.2 agents build the high-res version and texture it. Then they retopologize it, rig it, and get it ready for the game. That second half is part two.

## Let the agents do most of it

This is the main point of the whole piece.

The agents do most of the work themselves, including their own setup and their own review. The skills tell them how.

A builder agent writes the robot as Python scripts, part by part, in its own Blender window. It renders the same 18 cameras every round, next to the concept art from the same angle. It never scores itself.

A fresh reviewer agent, new every round, scores 12 parts out of 10 and lists its top 8 fixes. A reviewer that has seen earlier rounds grades the progress. A cold one grades the asset.

The orchestrator, the main Claude session, writes the briefs, reads the reports, shows me pictures and asks me short questions.

The only design input was one concept turnaround sheet, shown below. I made it with GPT Image 2.6. No image-to-3D and no mesh generators.

![The original concept art](https://raw.githubusercontent.com/kenneth705/hero-skills/main/articles/bruiser-part-1/images/03_concept_sheet.jpg)

**I step in with feedback at a few critical points. Those points are the rest of this article.**

![Who does what](https://raw.githubusercontent.com/kenneth705/hero-skills/main/articles/bruiser-part-1/images/02_roles.jpg)

## 01. Draw on the concept when the score stalls

For the first five rounds the agents worked alone. The reviewer's score went 4.0, 5.0, 5.0, 5.8, 5.8, and stopped.

The reviewer called the armour "uniform CAD plates". The builders kept laying out rows of separate flat plates.

So I stopped describing it. I painted over the concept's arm, gave each piece of armour its own colour, and drew a green line wherever that piece changes plane. I did it in Photoshop, but any software that edits images will work.

> "You can see that you're making big, large, wide plates versus a mesh that maybe wraps around the arm itself. I colored each mesh its own color, and then I have a plane change with a green line in it."

**It worked because it carried one rule an agent can count: one colour = one mesh, a green line = a bend.**

The next round built exactly my four meshes. My drawing went into the reviewer's checklist, and the same method spread to the drill arm, shoulders, torso, thighs and feet.

To be honest, the score barely moved: 6.0, then 5.7, then 6.0. The drawing fixed the design language, not the number. The number is really only there to push the review agent to tell the agent building the model to keep polishing.

![Round 5, my paint-over, round 6](https://raw.githubusercontent.com/kenneth705/hero-skills/main/articles/bruiser-part-1/images/01_paintover.jpg)

## 02. Say what is already fine

After round 8 the reviewer had a long list. I only cared about one thing:

> "Okay, I don't really mind the differences in anything other than that center chest plate because it's actually curved a little bit round, but made of flat planes to do that."

I sent three images: the plate outlined with its plane changes, the same outline as a depth map, and a clean crop.

Round 9 touched nothing else. A fresh evaluator scored each pass against my drawing: 6.0, 6.5, 7.0.

Midway, the orchestrator asked one either/or question about how the plate should bend. I answered "Yes, body level".

**Ask the orchestrator to bring you questions like that, not essays.**

![Chest plate: round 8, my drawing, round 9](https://raw.githubusercontent.com/kenneth705/hero-skills/main/articles/bruiser-part-1/images/05_chest_plate.jpg)

## 03. Say when to stop

After the third pass I sent a screenshot with a circle on it:

> "It's round enough. You just need to have some stuff behind it now."

Three passes on the parts behind the plate scored 5.5, 6.5 and 7.0. Then: "I think this looks fine. Let's move on to the texturing workflow now."

**Once you accept something, freeze it.** A small-fixes pass changed the accepted plate anyway. It was reverted and checked against the accepted render.

![My circle, and the parts built behind the plate](https://raw.githubusercontent.com/kenneth705/hero-skills/main/articles/bruiser-part-1/images/06_behind_plate.jpg)

## 04. Look at it in your own tools

Texturing ran in AnyPainter. It bakes mesh maps and evaluates a layer stack of fills, edge wear, dirt, rust and decals. The stack is plain data, so the agent writes it. By the last round it had 203 layers.

The first full pass scored 5.2. I opened it in my own Blender and said:

> "I definitely feel like it's way too uniform. This thing is a massive, massive titan. It's been walking on the earth, maybe for 100 years at this point, drilling stuff up, digging for dirt, and processing resources."

Round 2 added panel-to-panel variation, scavenged panels, gouges, soot, oil and 24 decals. It scored 5.7.

![The same geometry through three texture rounds](https://raw.githubusercontent.com/kenneth705/hero-skills/main/articles/bruiser-part-1/images/08_texture_rounds.jpg)

## 05. Answer narrow questions narrowly

The texture reviewer said texture alone would top out near 7.0 on this geometry. The orchestrator asked whether to allow a geometry pass for dents, found parts and mud. I said "Yes, add geometry".

The agents added about 90 dents, eight found parts with their own bolts and straps, and mud. Then I looked at it:

> "this looks great, but lets remove the mud from the feet and the digger spinner they will be added in game as they walk or use there tools"

The reviewer also wanted the drill-arm chains cut back and the arm gaps closed. I said "the chains and arm gaps are fine", and both fixes were dropped.

**The reviewer's list is advice. I decide which items to take.**

![Mud on the feet, then off](https://raw.githubusercontent.com/kenneth705/hero-skills/main/articles/bruiser-part-1/images/07_mud.jpg)

## 06. Ask why, and point at the picture

My second texture note came with a screenshot of the head and shoulder:

> "this needs to be a little brighter on top, and needs edge highlighting. Think Warhammer minis, kind of edge highlighting. Also think why is he red like if no one painted him."

I asked this on purpose. Dirt placed by noise looks like noise. I wanted wear that has a cause.

So the texture agent wrote a short world-logic note first. He is a ground-breaker, chewing rock with the drum. The red is a protective coat made from iron-rich dust, patched at every repair. Then it placed wear by cause: rock dust facing the cutter, rub marks round the shoulder pivots, soot above the vents.

The same note asked for the shoulder sockets to glow. Two agents read that two different wrong ways. I pointed back at my screenshot:

> "these eyes in the screenshot are just sockets in the shoulder on the left side."

The glow went into the two round lenses beside the head.

**When words can mean two things, point at the picture.**

![My screenshot, and the same view after texture round 3](https://raw.githubusercontent.com/kenneth705/hero-skills/main/articles/bruiser-part-1/images/09_second_note.jpg)

## 07. Decide yourself when it is done

The goal I set was a 9 out of 10 from the reviewer. We did not get there.

> "I think the model itself is done."

**The reviewer's scores inform the next round. They do not decide when it is done. I do.**

## The real scores

Geometry went from 4.0 to 6.2 over ten rounds. Textures went 5.2, 5.7, 5.9.

My feedback changed what the robot looks like more than it changed the number.

The last texture review was not kind: the coat went pale salmon, the repaint patches read as camouflage, and the drill picks look like clean chrome.

The textures also still sit on the round 9 geometry, not the final round.

![Every score, and where my feedback came in](https://raw.githubusercontent.com/kenneth705/hero-skills/main/articles/bruiser-part-1/images/10_scores.jpg)

## Models used in each section

- Concept sheet: GPT Image 2.6, in ChatGPT. I made this one myself. The same model is on fal ([fal.ai/models/openai/gpt-image-2.6/sunburst/text-to-image](https://fal.ai/models/openai/gpt-image-2.6/sunburst/text-to-image)).
- Modelling, all ten rounds: Claude Fable 5.2. Every builder agent and every integrator.
- Reviewing: Claude Fable 5.2. A fresh agent each round, 18 reviews in total.
- Texturing: Claude Fable 5.2 agents driving AnyPainter.
- New materials: PATINA on fal ([fal.ai/models/fal-ai/patina/material](https://fal.ai/models/fal-ai/patina/material)). Five materials were generated for the Bruiser. The decals were drawn in code, not generated.
- Close-up reference images after round 2: GPT Image 2.6 on fal ([fal.ai/models/openai/gpt-image-2.6/sunburst/edit](https://fal.ai/models/openai/gpt-image-2.6/sunburst/edit)).
- Orchestration: Claude Fable 5.2, in Claude Code.

## Coming in part two

The Bruiser is 4.2 million triangles. That is a source model, not something a game can draw.

Part two covers retopology into a game mesh, rigging, and animation.

Part two is coming soon.
