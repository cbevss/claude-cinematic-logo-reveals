<p align="center">
  <img src="assets/banner.svg" alt="Cinematic Logo Reveals: Logo animation with a build, a hit and a hold" width="100%">
</p>

# Cinematic Logo Reveals

> With this skill installed, Claude can turn an SVG logo into a timed reveal that lands on its sound and ends on the approved artwork.

[![Validate](https://github.com/cbevss/claude-cinematic-logo-reveals/actions/workflows/validate.yml/badge.svg)](https://github.com/cbevss/claude-cinematic-logo-reveals/actions/workflows/validate.yml)
[![Release](https://img.shields.io/github/v/release/cbevss/claude-cinematic-logo-reveals?sort=semver)](https://github.com/cbevss/claude-cinematic-logo-reveals/releases)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Agent Skills](https://img.shields.io/badge/Agent%20Skills-compatible-informational)](https://agentskills.io)
[![Claude Code](https://img.shields.io/badge/Claude%20Code-skill-8A63D2)](https://code.claude.com/docs/en/skills)

A logo sting has three parts: a build that shows how the mark is made, a hit where it becomes complete together with the sound, and a hold where nothing moves. This skill gives Claude the method, the numbers and the tools for that, from checking the client's SVG to measuring the colour of the delivered file.

The logo in every preview belongs to Orva, a brand invented for this repository.

![Draw-on, fill, one light pass and hold for the Orva logo](assets/previews/remotion-sting.gif)

The `Sting` composition in `examples/intermediate`, rendered with Remotion 4.0.551 and converted to GIF with FFmpeg 9.1.

## What it does

- Checks an SVG before animating it: live text, images, open fills, overlapping contours that would fill differently in Blender, duplicates and export debris.
- Measures path lengths (lines, quadratic and cubic Beziers, elliptical arcs) and orders contours like a pen would.
- Generates a stroke draw-on as a self-playing SVG, or as a schedule for Remotion or GSAP.
- Provides Remotion compositions for five reveals: draw-on, light sweep, assemble, 3D turn and glitch resolve.
- Imports the logo into Blender, extrudes it without changing its silhouette and sweeps a strip light across it, computed from the camera position.
- Finds the hit in a sting file and plans build, settle and hold in whole frames.
- States what keeps a brand intact: exact held-frame colour, clear space, safe areas, flash limits and tool licences.

## Use cases

- An outro for a product video that has to end on the same frame in 16:9, 1:1 and 9:16.
- A two-second opener for social adverts, cut to a supplied sound logo.
- A YouTube end card with a hold long enough for end-screen elements.
- A 3D light pass on a flat mark for a launch film.
- Repairing a reveal where every stroke draws at once, or a logo that turns black in Blender.

## Install

Requires [Claude Code](https://code.claude.com/docs/en/setup). The commands use the [`skills` CLI](https://github.com/vercel-labs/skills), which needs Node.js 22.20 or newer.

Every project on this machine:

```bash
npx skills add cbevss/claude-cinematic-logo-reveals --agent claude-code --global --yes
```

One project (run in the project root):

```bash
npx skills add cbevss/claude-cinematic-logo-reveals --agent claude-code --yes
```

Without Node.js, clone the repository into your skills folder under the skill's name:

```bash
git clone https://github.com/cbevss/claude-cinematic-logo-reveals.git ~/.claude/skills/cinematic-logo-reveals
```

On Windows PowerShell use `git clone https://github.com/cbevss/claude-cinematic-logo-reveals.git "$HOME\.claude\skills\cinematic-logo-reveals"`. For a single project, clone into `.claude/skills/cinematic-logo-reveals` inside it.

Start a new Claude Code session, or run `/reload-skills`, then type `/cinematic-logo-reveals`.

To update: `npx skills update cinematic-logo-reveals --global`. To remove: `npx skills remove cinematic-logo-reveals --global --agent claude-code`.

To install the whole collection, see [Cinematic Production Director](https://github.com/cbevss/claude-cinematic-production-director).

## Use

Claude loads the skill when a request is about animating a logo, or you can call it with `/cinematic-logo-reveals` followed by the task.

```text
Animate brand/logo.svg as a 4 second outro that draws on and lands on the hit in audio/sting.wav.
Every letter in my SVG draws at the same time. Fix it.
Extrude this logo in Blender and sweep a soft light across it without changing the brand colours.
Why does my logo import into Blender as black shapes?
Make 16:9 and 9:16 end cards from our logo with a 6 second hold for YouTube end screens.
Our guideline forbids distorting the mark. Which reveal can we still use?
Check this logo file before we hand it to the motion designer.
```

## Example output

Preflight and measurement of `templates/orva-logo.svg` (first rows):

```text
viewBox [0.0, 0.0, 566.0, 200.0]  artwork bbox [20.0, 20.0, 546.0, 180.0]
11 contours, total length 2791.54, order document
key                       length  closed direction     bbox
ring.0                    502.65  True   clockwise     [20.0, 20.0, 180.0, 180.0]
ring.1                    402.12  True   anticlockwise [36.0, 36.0, 164.0, 164.0]
```

Timing plan against the test sting:

```text
audio: hit at 1.201 s, peak 1.2002 s, audible until 2.459 s
fps 30: build 0-60, hit frame 60, hold 75-150, total 150 frames (5.0 s)
place audio at 0.799 s, trim 0.0 s from its head
PASS  hold: 2.50 s held, 2.17 s needed for 2 words
```

![Eight frames of the sting from first stroke to held end card](assets/previews/sting-contact-sheet.png)

Frames 12, 24, 36, 48, 60, 66, 100 and 149 of the same Remotion render, tiled with FFmpeg.

![Extruded Orva logo with a soft highlight crossing the letter O](assets/previews/blender-sweep-still.png)

Frame 22 from `scripts/blender_logo_reveal.py`, Blender 5.3.1, Cycles on CPU, 48 samples.

![Light sweep crossing the extruded logo](assets/previews/blender-sweep.gif)

The 32-frame animation from the same script at 640x360, played at 24 fps.

## Compatibility

| Component | Status |
|---|---|
| Python scripts (3.13, Windows 11) | Tested |
| Blender 5.3.1 light sweep | Tested |
| Blender 4.2 to 5.2 | Documented, not tested |
| Remotion 4.0.551 compositions (installed Chrome 159) | Tested |
| GSAP 3.15.1 DrawSVG builder (Chrome 159) | Tested |
| FFmpeg 9.1 mux and check | Tested |
| Self-playing SVG (Chrome 159) | Tested |
| ProRes 4444 export, with alpha | Tested |
| Safari and Firefox | Documented, not tested |
| macOS and Linux | Documented, not tested |

Details are in [references/compatibility.md](references/compatibility.md).

## Requirements

To use the guidance: Claude Code. Nothing else.

To run the scripts:

- Python 3.10 or newer (only 3.13 was run). No packages.
- Blender 5.3 for the light sweep.
- Node.js and npm for the Remotion example or the GSAP builder. Remotion needs a paid company licence for for-profit organisations with more than 3 employees ([licence](https://github.com/remotion-dev/remotion/blob/main/LICENSE.md)).
- FFmpeg for the mux step.

## Repository structure

```text
SKILL.md                     the working instructions Claude loads
references/                  maths, archetypes, workflows, techniques, fixes, checks, versions, sources
scripts/svgpath.py           SVG measurement, preflight, normalisation
scripts/strokegen.py         draw-on schedule and animated SVG
scripts/reveal_timing.py     audio hit and frame plan
scripts/blender_logo_reveal.py  extrude and light sweep
scripts/validate.py          repository checks
examples/basic/              self-playing SVG
examples/intermediate/       Remotion compositions
examples/advanced/           sting synthesis, mux and verification, Blender commands
templates/                   sample logo, client brief, GSAP builder
tests/                       pytest suite
assets/                      banner and previews
```

## Testing and validation

```bash
python -m pip install -r tests/requirements.txt
python scripts/validate.py
python -m pytest tests -q
```

The tests check path lengths against closed forms and series, bounds, transforms, the style cascade, preflight findings, schedule allocation, hit detection, timing plans, sweep geometry, every `--help`, and that the committed example outputs match the code. One test runs Blender and compares each imported shape's size and face area with the SVG; it is skipped unless `blender` is on PATH or `BLENDER` is set. GitHub Actions runs the validator and the tests on Ubuntu, without Blender.

Local result on Windows 11 with Python 3.13 and Blender 5.3.1: 59 passed, 0 skipped. Without Blender: 58 passed, 1 skipped.

The Remotion, GSAP and browser checks are not part of the test suite. Not tested: macOS, Linux apart from CI, Safari, Firefox, alpha files inside an editing application, Blender before 5.3, and any client artwork beyond the sample logo and the test fixtures.

## Troubleshooting

- **All strokes draw together.** The path has several subpaths. Split them; `strokegen.py` does.
- **Black shapes in Blender.** The importer ignores CSS classes. Run `svgpath.py normalise` first; the Blender script does this itself.
- **`height ... must be an integer` in Remotion.** Avoid scales such as 0.6666667.
- **Colours look different in the MP4.** Render with `--image-format=png --color-space=bt709`.

More in [references/troubleshooting.md](references/troubleshooting.md).

## FAQ

**Can it animate a PNG logo?** Not with draw-on or extrusion. Ask for the vector master.

**Do I need Remotion?** No. The SVG output and the GSAP builder work without it, and the Blender path is separate.

**Does it make the sound?** It synthesises a test sting only. Use `cinematic-sound-design` or a licensed sound logo.

**Will it change my logo?** The held frame uses your geometry and colours. A bevel in Blender adds a shaded rim inside the outline.

## Known limitations

- The SVG reader covers logo exports, not all of SVG: no live text, masks, clip paths, filters, gradients (a solid colour stands in), nested viewports or percentage lengths. It reports these rather than guessing.
- The stylesheet support is limited to single element, class and id selectors.
- Stroke-only artwork cannot be extruded until the strokes are expanded to outlines.
- The Blender script extrudes fills only; a stroke drawn around a filled shape is left out.
- The overlap check is approximate (flattened curves) and can miss contours that only touch.
- Hit detection suits stings with one clear transient.
- The 3D sweep assumes a centred, face-on camera.
- The glitch example's colour split uses CSS filters, not true channel separation.

## Related skills

- [kinetic-typography](https://github.com/cbevss/claude-kinetic-typography): animated words and supers.
- [3d-typography](https://github.com/cbevss/claude-3d-typography): dimensional lettering from fonts.
- [brand-identity-consistency](https://github.com/cbevss/claude-brand-identity-consistency): brand tokens, clear space and palette checks.
- [cinematic-sound-design](https://github.com/cbevss/claude-cinematic-sound-design): designing and placing the sting.
- [particle-simulation](https://github.com/cbevss/claude-particle-simulation): dust, sparks and particle assembly.

The whole collection is listed at [Cinematic Production Director](https://github.com/cbevss/claude-cinematic-production-director).

## Contributing

Corrections with a source and reproducible reports are welcome; see [CONTRIBUTING.md](CONTRIBUTING.md).

If this skill saves you time, a star helps other people find it.

## License

[MIT](LICENSE). The Orva logo is original artwork for this repository under the same licence. Remotion, GSAP, Blender and FFmpeg are not bundled and keep their own licences.
