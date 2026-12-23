# Production workflows

## A sting from a supplied logo

1. **Collect.** Fill `templates/reveal-brief.md`. Get the vector master and the guideline.
2. **Clean the vector.** In the design tool: outline text, expand strokes, unite overlapping shapes, delete hidden layers and clipping masks, export plain SVG with presentation attributes. Keep a copy of the untouched master.
3. **Preflight.** `python scripts/svgpath.py analyse logo.svg --strict`. Then `normalise` and compare the normalised file with the master by overlaying both in a browser. Differences are bugs.
4. **Board it.** Five stills: start, mid-build, hit, after settle, final. Agree these before animating.
5. **Sound.** Choose or commission the sting first where possible, then `reveal_timing.py --audio`. If picture leads, export the hit frame number for the sound designer.
6. **Animate.** Generate the schedule or render the Blender pass.
7. **Review at phone size, sound off, then sound on.** Then frame-step the last ten build frames and the first ten hold frames.
8. **Deliver** (below) and verify with `quality-control.md`.

## Decision points

| If | Then |
|---|---|
| The slot is under 1.5 s | Fade and 2 percent scale, or a light pass; no draw-on |
| The logo has more than 20 contours | Draw the symbol only; bring the wordmark in as one piece |
| The guideline forbids partial marks | Light sweep or fade; no draw-on, assemble or glitch |
| The end card carries a URL and a line | Lock the logo first, add copy after the hit, extend the hold |
| It is a YouTube end screen | Hold 5 to 20 s, leave the element zones empty, video at least 25 s long |
| It must work on light and dark footage | Deliver with alpha and provide both colour versions of the logo |

## Aspect ratios

Do not scale one layout. For 1:1, 4:5 and 9:16 use the stacked lock-up if the brand has one, keep the same timing and hit frame, add a `<Composition>` per size in `src/Root.tsx`, and set the logo width per ratio (`logoWidth` in `src/brand.ts`: 0.62 suits 16:9, about 0.75 suits 9:16). The sweep, assemble offsets and stroke width follow the artwork, so they need no change.

## Delivery

| Deliverable | How |
|---|---|
| Web and social MP4 | `npx remotion render src/index.tsx Sting out/sting.mp4 --image-format=png --color-space=bt709` |
| Edit-ready master | ProRes 4444 (`--codec=prores --prores-profile=4444 --image-format=png --pixel-format=yuva444p10le`), which keeps alpha when `background` in `src/brand.ts` is `'transparent'` |
| Web page intro | The self-playing SVG from `strokegen.py`; it shows the finished logo under reduced motion |
| Still end card | `npx remotion still ... --frame=<hold frame>`; PNG keeps the hex values |

The first two rows were run here, the second with and without alpha.

## Sign-off

Send the client: the master, the still end card, the timing (hit frame, hold length), the sting's licence record and any assumption you made about clear space or colour. A reveal reused across many videos should be approved once as a file and placed, not rebuilt each time.
