# Hero skills for Claude Code

Two Claude Code skills for building hero-quality machines and vehicles by script in Blender: the kind of asset
that has to hold up in a close-up, not only at a distance.

These are working notes from real projects (mostly the Slab motorcycle for an unannounced game), turned
into skills. They are not a polished product. The numbers, scores and lessons come from what actually happened on
those assets; adjust them to yours.

## The skills

**`anymachine-hero`** adds geometry-first quality gates to the
[AnyMachine](https://github.com/apekshik/anymachine) method. It decides what counts as a finished part (real form,
thickness, bevels, segment counts from screen size) and blocks texturing until clay renders pass. It also covers
the opposite problem: triangle budgets, a separate game mesh, retopology, bakes and 4K texture limits. It ships a
geometry audit, a clay render script and a helper module for building parts in bmesh.

**`hero-target-loop`** is the outer loop that sits on top. A builder agent works through a live Blender over MCP,
a fresh reviewer agent scores the asset part by part each round, and once the asset has geometry and a first
texture pass, a photoreal reference sheet made from the asset itself becomes the quality bar. The rounds then
revise against that target. It includes the review rubric template, the Slab case study and small scripts for
contact sheets, side-by-sides, camera matching and talking to Blender's MCP from a shell.

Both refer to a third skill, `anypainter-texturing`, for the texture stack. It lives in
[AnyPainter](https://github.com/kenneth705/anypainter), in that repo's `.claude/skills/`.

## Install

Copy the two folders from `.claude/skills/` into either:

- `~/.claude/skills/` to use them in every project, or
- `<project>/.claude/skills/` to use them in one project.

Claude Code picks them up on the next session. Install `anypainter-texturing` the same way if you want the texture
rounds.

## What they depend on

- Claude Code.
- Blender (the notes were written against Blender 5.2) with a Blender MCP add-on enabled, so agents can drive a
  live Blender. `hero-target-loop/scripts/mcpcall.py` needs the Python `mcp` package from that MCP server's venv.
- AnyMachine, for the build method these skills extend.
- AnyPainter, for texturing.
- Python with Pillow, numpy and scipy for the image and camera scripts. Use a project virtualenv.
- Optional: a fal API key, for generating photoreal reference close-ups with an image model. It is read from the
  `FAL_KEY` environment variable only. Nothing in these skills stores or asks for a key.

Unreal Engine is the target engine in the notes, but the gates apply to any engine.

## License

MIT. See `LICENSE`.
