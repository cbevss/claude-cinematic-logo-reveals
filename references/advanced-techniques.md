# Advanced techniques

## Where to put a sweeping light

A flat face is a mirror for the glossy layer: the camera sees the light only where its mirror image is. With the camera on the axis at height `Dc` above the face and the light plane at height `Dl`, the face point `x` reflects the view ray to

```text
x_light = x * (1 + Dl / Dc)
```

So, for a highlight band of width `b` on a logo `W` wide:

```text
light width  = b * (1 + Dl / Dc)
travel       = from -(W/2 + b) * (1 + Dl/Dc)  to  +(W/2 + b) * (1 + Dl/Dc)
light height = logo height * (1 + Dl / Dc), plus margin
```

`sweep_geometry()` implements this. It assumes a centred, face-on camera; if the camera moves, the sweep moves across the face with it.

- Roughness 0.15 to 0.3 gives a band with soft edges. Near 0 the edge is hard and aliases; near 1 it is a grey wash.
- Radiance is set directly: a one-sided Lambertian rectangle emitting `L` needs `P = L * π * area` watts. The added value on the face is roughly `L * gloss`, so 5 and 0.12 add about 0.6 in linear light, enough to clip an off-white face for a moment. Lower `--radiance` if clipping is unwanted.
- Keep the world black to reflections. The script uses a Light Path node so only camera rays see the background colour; a lit world would tint the face.
- The lamp's power is keyed to zero outside the sweep. A light merely parked off to one side can still leave a faint glossy gradient on the hold.

## Brand colour through a 3D render

`face = Emission(brand colour, converted to linear) + weak Glossy`, view transform Standard, look None, exposure 0, gamma 1. With the lamp off, the most common pixel values in the rendered PNG of the test logo were exactly `#101418`, `#f2efe8` and `#ff6a3d`; the denoiser moves a minority of face pixels by 1 code value. Under AgX or Filmic the same scene would be tone mapped and would not match. If the piece needs AgX for a photographic scene, render the logo end card separately and composite it.

## Thickness without changing the letterforms

A curve's `bevel_depth` pushes the outline out by that amount. `offset = -bevel_depth` pulls it back, leaving the silhouette as drawn and the flat cap slightly smaller. The offset is a naive per-point move: where the curve resolution places points closer together than the offset, at sharp corners, it crosses itself and the cap can fail to fill with no error. On the sample jib (a corner of about 27 degrees) resolution 48 lost the whole face and 24 filled it. The script measures each cap against `area - bevel * perimeter` and steps the resolution down, then drops the bevel and says so.

Keep total depth near 2 percent of logo width for a flat brand mark. Deep extrusion turns a logo into signage and hides counters at any angle.

## Draw-on in 3D

Give the curves a round bevel (`dimensions="3D"`, `bevel_depth` as the line radius) and keyframe `curve.bevel_factor_end` from 0 to 1. In 5.3.1 the factor applies to each spline separately, so splines in one object grow together; split them into separate objects to stagger them.

## A seamless hand-over

- Draw-on to fill: the outline must sit on the fill edge. Same path data, same transform; half the stroke is outside the fill, so fade the stroke out rather than cutting it.
- 3D to flat: end the turn face on with the lamp off, then cut to the vector end card on the hold. With Standard view and emission faces the colours match; the bevel rim is the only difference, so dissolve over 4 to 6 frames.
- Edit into picture: deliver the first frame as a clean background so the editor can cut on it, or deliver alpha.

## Perceived weight on the hit

Choose at most two: the sound impact; a 2 to 4 percent scale overshoot that returns within 8 frames; one light pass; a background luminance step under 10 percent. Stacking all four reads as a template.

## Motion blur

Fast assembling parts strobe at 30 fps once a part moves more than roughly half its own width per frame. Shorten the travel first; add motion blur (Remotion's `@remotion/motion-blur`, or Blender's render setting) second, and switch it off before the hold.
