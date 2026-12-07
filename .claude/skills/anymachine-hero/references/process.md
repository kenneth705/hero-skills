# Process and art direction

## What worked on the Slab bike: keep it

- **An independent reviewer agent scores every round** out of 10 by category (silhouette, form language,
  mechanical detail, materials, texture, in-engine read, fidelity to the brief) against a fixed target, lists
  ranked fixes tagged by owner, a "preserve" list, and the status of last round's fixes. It sees only the images and
  stats, never the builders' reasoning. Settled decisions are listed so they are not re-litigated.
- **Specialist agents own parts**: body, engine, wheels, materials, wind, pipeline, presentation. Each edits only
  its own module and reports what it needs from the others.
- **Scratch builds isolate work in progress.** Every agent builds and renders to a scratch path (`--scratch`,
  `--nobake`) and never writes the shared `.blend`, exports or field caches while another build is running.
- **Clay renders separate geometry faults from material faults.** If it is wrong in clay, no material fixes it.
- **Review in the engine**, in neutral and mood light, at gameplay and macro distance.

## What this skill changes

- The reviewer's **first** scored round is clay only (gate G4), with the geometry audit table attached. Materials do
  not start until it passes.
- Each round, classify every top fix as *geometry* or *surface*. Geometry fixes go first and block surface work on
  that part. On the Slab bike the geometry items ("clean flat planes", "simple boxes", "plain boxes", "faceting",
  "low-poly") appeared in r5, r6, r7 and r8 while materials work continued around them.
- When the score gain per round falls under about 0.5 with material work in progress, stop and re-audit the
  geometry. The Slab bike's last three rounds gained 0.8, 0.3, 0.3.
- Late geometry changes are expensive: wind fields, UV packing and the full bake all re-run. That cost is the
  reason to gate early, not a reason to avoid fixing form.

## The owner's art direction (preserve it; it needs the geometry to land)

- **Wear is holistic and usage-driven.** It comes from how the machine is ridden, held, serviced and stored:
  where knees grip, boots scuff, hands and tools go, fuel spills, heat cycles. Not uniform edge wear everywhere.
- **A different finish for every bolted-on piece.** Parts made at different times by different processes: varied
  metals (bare, galvanised, cast, painted, blued by heat), scuffed and sun-faded plastic. Neighbouring parts should
  never share one grey.
- **A machine about a hundred years old, kept running.** Asymmetric replacement panels from another machine,
  visible repairs (braze over ground-back paint, riveted patches, stitched cracks, lock-wire), mismatched fasteners.
  Left and right are not mirrors.
- **Dirt follows physics.** Dust and grime come from a wind-tunnel pass and friction fields: deposit in cavities
  and lee sides, leading faces scoured clean, wipe marks where things rub, radial streaks on spinning parts. A thin
  graded film that darkens into recesses, not opaque pale flakes.
- **Damage matches the material** (see the table in `recipes.md`).

Each of these was specified early on the Slab bike and partly delivered; each reads properly only on geometry that has
edges to chip, radii to catch light, thickness to show at a torn edge and enough vertices to hold a dent.
