# The five reveals

Every composition named here is in `examples/intermediate/src/`. All end on the same frame: the fills in the same box, in the brand colours.

## Stroke draw-on

How it reads: made with care, engineered, drawn by hand.

1. Analyse and order contours (`nearest` or `left-to-right`).
2. Draw outlines over 1.2 to 1.8 s with 0.3 overlap.
3. Cross-fade from outline to fill over 0.3 to 0.5 s, ending on the hit.

Stroke width about 0.4 percent of the artwork width; thinner lines shimmer after video encoding.

Failure modes: more than about 20 contours reads as noise (group letters, or draw the mark and fade the wordmark); outline tracing of a script logo draws both edges of each stroke, which no pen does. For that, use a **centreline mask**: draw one thick stroke along the middle of each letter inside a `<mask>`, animate its dash, and apply the mask to the filled artwork.

```svg
<mask id="reveal" maskUnits="userSpaceOnUse" x="0" y="0" width="400" height="200">
  <path d="M50 100 H350" fill="none" stroke="#fff" stroke-width="80"
        pathLength="1000" stroke-dasharray="1000 1000" stroke-dashoffset="500"/>
</mask>
<path mask="url(#reveal)" d="M60 70 H340 V130 H60 Z"/>
```

In Chrome 159 this shows none, half and all of the shape at offsets 1000, 500 and 0. The mask stroke must be wider than the thickest part of the letter, and must not uncover a neighbouring letter early: check the mid frames.

## Light sweep

How it reads: an object, premium, calm. The logo is visible early and the light is the event.

- 2D (`LightSweep.tsx`): a skewed gradient band about 16 percent of the logo width, clipped to the artwork, travelling 0.7 to 1.0 s from fully outside to fully outside. One pass.
- 3D (`scripts/blender_logo_reveal.py`): a real reflection, so bevels and side walls respond. See `advanced-techniques.md`.

White marks barely show a white sweep: there is no headroom. Dim the face to about 85 percent during the pass and return it to brand colour before the hold, or sweep the background behind.

## Assemble from parts

How it reads: modular, built, a system.

- Parts travel a short way (0.2 to 0.6 of their distance from centre), not from off screen.
- A strong ease out or a critically damped spring (`damping: 200`), stagger 2 to 4 frames, and the last part lands on the hit.
- Set progress to exactly 1 from the landing frame on. A spring approaches its target but the hold must be exact.

`spring()` defaults are damping 10, stiffness 100, mass 1, which bounce; set the damping on purpose.

## 3D turn

How it reads: physical, dimensional.

- Turn from 70 to 80 degrees to face on, ease out, 1.0 to 1.5 s. Never start at 90: an edge-on plane is invisible.
- The CSS version is a flat card. It has no thickness, so keep it brief.
- For thickness, render in Blender: parent the meshes to an empty and animate its Y rotation to 0 by the hit frame. The bevel script's face, side and glossy materials carry over.
- Long lens (85 to 135 mm equivalent) so the letters do not distort.

## Glitch resolve

How it reads: signal, technology, tension released.

- Slice the artwork horizontally (10 to 20 bands), offset bands by a seeded random amount, fade the amplitude with `(1 - t/T)^2` and reach exactly zero on the resolve frame.
- New offsets every second frame. Use Remotion's `random(seed)`: `Math.random()` differs between the browser tabs that render in parallel.
- 0.5 to 1.0 s is enough. Keep the background still.
- Channel split in the example uses CSS colour filters, an approximation. A true RGB split composites three single-channel copies with additive blending.

## Combining

Build with one archetype, settle with at most a light pass. Cutdowns (6 s and bumper versions) keep the hit and hold and shorten the build; a logo that only fades in is better than a draw-on compressed into ten frames.
