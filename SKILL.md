---
name: cinematic-logo-reveals
description: "Builds logo reveals and stings from SVG: stroke draw-on, light sweep, assemble, 3D turn, glitch resolve, timed to an audio hit with a held end card (Remotion, Blender, GSAP). Use for logo animation, intro or outro stings, SVG path drawing, strokes drawing all at once, broken SVG import in Blender, or off-brand colour. Not for animated type (kinetic-typography), 3D lettering (3d-typography) or writing brand rules (brand-identity-consistency)."
license: MIT
compatibility: "Python 3.10+ (standard library) for the SVG and timing scripts. Blender 5.3 for the light sweep; Node.js with Remotion 4 or GSAP 3 for the templates; FFmpeg for muxing."
metadata:
  author: cbevss
  version: "1.0.0"
  collection: cinematic-production-skills
  category: brand
---

# Cinematic logo reveals

Turn a vector logo into a sting with three parts: a **build** that shows how the mark is made, a **hit** where it becomes complete on one frame together with the sound, and a **hold** where nothing moves. The principle: the animation is borrowed time, the finished logo is the deliverable. Every effect must end at exactly zero, leaving the artwork in its approved shape, colour and clear space.

## Settle first

Inspect the project before asking: the logo files, brand guidelines, existing motion, delivery specs, any sting audio.

Ask only what you cannot find:

1. Is there a vector master (SVG, AI, PDF)? A raster logo cannot be drawn on or extruded cleanly; say so and ask for vectors. Do not auto-trace a client's mark without agreement.
2. What may move? Some guidelines forbid showing the mark partially drawn, rotated, split or recoloured. That removes archetypes.
3. Where does it play (broadcast, YouTube end screen, social opener, app splash), at which aspect ratios and frame rate?
4. Is there a sting or music bed? Its hit point fixes the timing.
5. Does anything else appear on the end card (line, URL, legal)?

If there is no guideline, keep the final frame identical to the supplied artwork, use clear space of at least the cap height on all sides, and state both as assumptions.

## Choose the archetype

| Archetype | Use when | Avoid when | Build with |
|---|---|---|---|
| Stroke draw-on | Line-like or geometric marks; craft, design, maps, engineering | Many tiny contours, heavy solid shapes, fine serifs | `scripts/strokegen.py`, `examples/intermediate/src/DrawOn.tsx` |
| Light sweep | The mark should read as an object or premium surface; very short slots | Flat brand with no highlights allowed; thin strokes (the band is invisible) | `src/LightSweep.tsx` (2D), `scripts/blender_logo_reveal.py` (3D) |
| Assemble from parts | The mark is visibly modular | It would break a single drawn gesture | `src/Assemble.tsx` |
| 3D turn | Dimensional identity, physical product world | The wordmark is small; guideline forbids perspective | `src/Turn.tsx`, or Blender for real thickness |
| Glitch resolve | Games, music, security, consumer tech | Health, finance, heritage; anything that must feel stable | `src/GlitchResolve.tsx` |
| Fade and 2 percent scale | Strict guidelines, under 1.5 s, many cutdowns | The sting has to carry the whole ending | a few lines of `interpolate` |

One idea per reveal. A draw-on may take one light pass after the lock-up; it may not also spin and glitch.

Paths beginning `src/` are inside `examples/intermediate/`.

## Workflow

1. **Preflight the artwork.**
   `python "${CLAUDE_SKILL_DIR}/scripts/svgpath.py" analyse logo.svg --order nearest`
   Exit check: no ERROR lines and every WARNING either fixed in the source file or explained. Live text must be outlined, strokes meant to be solid must be expanded, overlapping shapes united.
2. **Plan the timing around the hit.**
   `python "${CLAUDE_SKILL_DIR}/scripts/reveal_timing.py" --audio sting.wav --fps 30 --build 2.0 --settle 0.5 --hold 2.5 --words 2`
   Without audio, pass `--hit` with the hit time inside the planned sound; the picture hit is `--anticipation` plus `--build`. Exit check: all PASS, hit frame and total frames noted. If it says to trim the audio head, either trim or lengthen the build.
3. **Generate the motion.**
   `python "${CLAUDE_SKILL_DIR}/scripts/strokegen.py" logo.svg --hit 2.0 --delay 0.2 --json schedule.json -o reveal.svg`
   For Remotion, copy `examples/intermediate/`, write the schedule to `src/schedule.json`, set colours and `logoWidth` in `src/brand.ts`, and size, frame rate and length in `src/Root.tsx`. For GSAP use `templates/gsap-drawsvg.mjs`. `--hit` is the picture hit in seconds from step 2; the fill completes there. Exit check: no "under 6 frames" warning, and the printed fill end equals the hit. Gradient artwork needs `--gradient-colour`; dissolve to the original on the hit.
4. **Render stills before motion**: first frame, mid-build, hit frame, one frame into the hold, last frame. Exit check: the hit frame and every hold frame are the complete, correct logo.
5. **Render the reveal**, then lay the sound so its hit lands on the hit frame. `examples/advanced/mux_and_verify.py` muxes and measures the offset. Exit check: sound no more than 40 ms early or 60 ms late; aim for the same frame.
6. **Verify the master** against `references/quality-control.md`, at least the colour, geometry and hold checks.

## Timing values

Working values for a 30 fps sting; they are craft starting points, not standards.

| Part | Typical | Note |
|---|---|---|
| Quiet frames before anything moves | 0 to 0.3 s | Gives a cut or riser room |
| Build | 1.0 to 2.0 s | Under 0.6 s a draw-on reads as a flicker |
| One contour | at least 6 frames | Shorter pops instead of drawing |
| Stagger between parts | 2 to 4 frames | Last part lands on the hit |
| Settle after hit | 0.3 to 0.6 s | One light pass or a small overshoot, not both |
| Perfect stillness | at least 1.5 s, more with copy | YouTube end screens need the last 5 to 20 s |
| Total | 3 to 5 s as an outro; 1 to 2 s as an opener | Put a short brand cue early in social ads, not a 4 s intro |

## Rules and reasons

- **One dash per contour.** A dash pattern restarts at every subpath, so one `<path>` with three `M` commands draws all three at once. Split, as `strokegen.py` does.
- **Fill from the original compound path, stroke from the split contours.** Filling the pieces separately loses the counters.
- **Hide a contour until its start.** Do not rely on a fully offset dash painting nothing in every renderer.
- **Time by length, compressed.** Constant pen speed makes a long ring crawl and a dot flash. `--gamma 0.7` compresses the difference.
- **The hold is frozen.** No drift, breathing scale or looping shimmer. Viewers read the name then.
- **Brand colour is checked in pixels, not in code.** In Blender use an emission face with the Standard view transform: a lit BSDF under AgX changes the hex. In Remotion MP4 delivery use `--image-format=png --color-space=bt709`.
- **Blender's SVG importer is not a browser.** It ignores stylesheet classes (shapes turn black), ignores `fill-rule` (fills even-odd), drops `<text>` and ignores stroke widths. Always normalise first; the script does.
- **Set bevels so the silhouette does not grow.** A curve bevel widens the outline by its depth, which thickens the wordmark. Pull back with `offset = -bevel_depth`, then check the face still filled.
- **A moving light on a flat face is a reflection problem.** Its path follows from camera distance and light distance; see `references/advanced-techniques.md`. Guessing gives a sweep that misses.
- **No more than three flashes in any second** (WCAG 2.3.1). Keep glitch changes to the artwork, never full frame.
- **Never invent brand rules or sound rights.** Flag unlicensed audio and fonts.

## Failure, cause, fix

| Symptom | Cause | Fix |
|---|---|---|
| All contours draw simultaneously | Compound path dashed as one | Split with `strokegen.py` |
| Stroke ends short or has a gap on closed shapes | Dash length differs from the renderer's path length | `pathLength="1000"` with dasharray `1000 1000` |
| Logo imports black or partly black into Blender | CSS classes or `<style>` | `svgpath.py normalise` first |
| Counter filled, or a hole where shapes overlap | `fill-rule` mismatch | Unite shapes or reverse the inner contour |
| Imported logo is microscopic | 1 SVG unit becomes 1/90 inch | Scale the mesh to the width you need |
| Outline warped after scaling curves | `Curve.transform` on vector handles | Convert to mesh, then transform the mesh |
| A face is missing, only walls render | Negative curve offset crossed itself at a sharp corner | Lower `resolution_u`, or no bevel on that part |
| Sweep not visible | Light outside the mirror angle, or roughness near 0 or 1 | Use the script's geometry; roughness 0.15 to 0.3 |
| MP4 colours differ from the PNG | Player assumed a matrix or range the file does not use | `--image-format=png --color-space=bt709` |
| Sound feels late though placed "on the frame" | Audio file has lead-in before its hit | Measure the hit with `reveal_timing.py --audio` |
| Part of the logo is missing in the draw-on | Gradient, clip path or mask in the source | Read the preflight warnings; `--gradient-colour`, or flatten in the design tool |

## Acceptance criteria

- Preflight has no errors; contour count matches the artwork.
- The logo completes on the planned frame, and the sound hit is within +60 ms (late) and -40 ms (early) of it.
- All hold frames are identical in the PNG frames and hold at least the planned time. (Compressed video differs slightly for a few frames after motion stops.)
- Held-frame colours equal brand hex in the PNG master (denoised Blender frames: within 1); within 2 code values per channel in the delivered video, which is tagged BT.709 and decoded as tagged.
- Silhouette proportions match the artwork (no bevel growth, no stretch); clear space is respected.
- Text and logo sit inside the graphics safe area (5 percent per side for 16:9 television).
- Flash limit met; still readable as the brand with sound off and at phone size.

## Scripts

Run with Python 3.10 or newer. Each has `--help`.

| Script | Does | Command |
|---|---|---|
| `scripts/svgpath.py` | Lengths, bounds, order, preflight; flat normalised SVG | `python "${CLAUDE_SKILL_DIR}/scripts/svgpath.py" normalise logo.svg -o clean.svg` |
| `scripts/strokegen.py` | Draw-on schedule (JSON) and self-playing SVG | `python "${CLAUDE_SKILL_DIR}/scripts/strokegen.py" logo.svg -o reveal.svg --json schedule.json` |
| `scripts/reveal_timing.py` | Finds the audio hit; frame-exact build, settle, hold | `python "${CLAUDE_SKILL_DIR}/scripts/reveal_timing.py" --audio sting.wav --fps 30` |
| `scripts/blender_logo_reveal.py` | Import, extrude, brand materials, light sweep, render | `blender -b -t 4 --python-exit-code 1 --python "${CLAUDE_SKILL_DIR}/scripts/blender_logo_reveal.py" -- --svg logo.svg --out sweep.png` |

## Read when

| File | Open it when |
|---|---|
| `references/fundamentals.md` | You need the maths: path lengths, dashing, scheduling, sync, safe areas |
| `references/workflows.md` | Producing a whole sting, variants for several ratios, or client sign-off |
| `references/archetypes.md` | Choosing or building one of the five reveals |
| `references/advanced-techniques.md` | Blender sweep geometry, materials, handwriting-style masks, seamless lock-ups |
| `references/troubleshooting.md` | Something renders wrong |
| `references/quality-control.md` | Before calling a master done |
| `references/compatibility.md` | Checking versions, licences (Remotion needs a company licence for larger firms) and what was tested |
| `references/sources.md` | Verifying a claim |
| `examples/basic/README.md` | Smallest case: self-playing SVG |
| `examples/intermediate/README.md` | Remotion compositions for each archetype |
| `examples/advanced/README.md` | Sting, timing plan, mux and verification; Blender sweep |
| `templates/reveal-brief.md` | Collecting requirements from a client |
| `templates/orva-logo.svg` | A fictional logo for trying the scripts |

## Related skills

If a neighbour is not installed, state the boundary and do the basics here.

- `kinetic-typography`: animated words and supers on the end card.
- `3d-typography`: building dimensional lettering from fonts.
- `brand-identity-consistency`: defining and checking colour, clear space and minimum size.
- `cinematic-sound-design`: designing the sting itself.
- `particle-simulation`: dust, sparks or particle assembly beyond a few parts.
