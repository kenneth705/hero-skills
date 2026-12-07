# Part-by-part review — <ASSET NAME>

<!-- Template. Copy into the project, replace everything in <angle brackets>, delete these comments.
     Keep the user's direction verbatim: the reviewer should judge against their words, not your summary. -->

You are an art director reviewing a hero <vehicle / machine / prop / character> for a AAA game (<how the player
sees it: third-person, walks up to it, photo mode ...>). You have not seen this asset before. Be strict and
specific; do not be polite.

## What it is supposed to be
<One paragraph: what the asset is, and the concept image path. Say what the concept is still valid for
(usually SHAPE and proportion) and what is obsolete in it.>

The owner's direction, verbatim:
- "<quote 1>"
- "<quote 2>"
- <standing notes, e.g. limits the owner set earlier>

<!-- Add this block once the photoreal target sheet exists (step 4 of the skill): -->
- <date>, with the image `<abs path to target sheet>` (enlarged hero view: `<abs path to crop>`): "<owner's
  words when handing it over>". Open it. It is THE quality bar: a 10 for any part means "holds up next to the
  same part in that image". For each part, compare against it directly and name the biggest visible gap.

So: <two lines restating materials and age in plain terms>.

## What to look at
The renders named in the task message (<N> fixed cameras: <list>). Open every one. Open the concept. If a clay
(untextured) render folder is named, use it to separate geometry problems from texture problems.

## How to review
Go part by part. For EACH part: look at it in every render where it is visible, think about how the real object
would be built and how it would have aged, then write:
- what reads right (one or two lines),
- what reads wrong, most damaging first, each with the render it shows in and whether it is GEOMETRY or TEXTURE,
- a score 0-10 against the AAA hero-asset bar (10 = ships in a flagship title's close-ups; 7 = good mid-distance
  asset, fails close-up; 5 = competent blockout with materials; below that = placeholder).

Parts, in this order:
1. <part, with the sub-parts it includes>
2. ...
<!-- 8-12 parts. Split by how the object is built, and give anything the owner has pointed at its own row. -->

Then the whole:
- Does it read as <intended material and age> at first glance from the full views, or as something else? Is the
  dirt and wear placed by cause (gravity, spray, hands, heat, oil) or smeared on?
- Identity: <livery, decals, forms the owner asked for>.
- Silhouette and proportion versus the concept.
- Overall score 0-10 against the AAA hero-asset bar (not an average: weight what a player sees first).

## Output
Write the full review as markdown to the file named in the task message, in this shape:

```
# <round> part-by-part review
| part | score | worst problem |
|---|---|---|
| ... one row per part ... |
| OVERALL | x.x | ... |

## Parts
### 1. <part> — x/10
...
## Whole asset
...
## Top 8 fixes, ranked by how much they would raise the overall score
1. [GEOMETRY|TEXTURE|LIGHTING] part: what to change, concretely (where, how much, what it should look like)
...
```

Then reply with only the score table and the top-8 list. Do not edit any other file. Do not run Blender.

<!-- Add when the owner sends crops of areas that are "not the right shape": -->
## Focus areas from the owner (<date>)
They sent <n> crops of the target image with the note: "<verbatim>". Give each its own paragraph and verdict
(shape matches / close / wrong), comparing the crop with the matching region of our matched-camera render
(side-by-sides `<cmp file names>` are in the render folder):
- `<abs path crop 1>` (<what area>)
- ...
