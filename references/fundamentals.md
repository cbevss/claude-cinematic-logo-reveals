# Fundamentals

## Structure of a reveal

| Phase | Job | Frames at 30 fps |
|---|---|---|
| Build | Show the mark being made | 30 to 60 |
| Hit | One frame on which the logo is complete | 1 |
| Settle | Residual energy: a light pass, a small overshoot | 9 to 18 |
| Hold | Nothing moves; the name is read | 45 or more |

Plan in frames, not seconds. Frame `n` is shown at `n / fps` seconds. At 29.97 fps use the ratio 30000/1001: 60 seconds is not 1800 frames.

## Path geometry

The length of a curve is the integral of the speed of its parametrisation, `L = ∫ |B'(t)| dt`. Cubic Beziers and ellipses have no elementary closed form, so `scripts/svgpath.py` uses 16-point Gauss-Legendre quadrature with adaptive subdivision. Arcs are converted from SVG's endpoint form to centre form (SVG 2, B.2.4), with undersized radii scaled up by `sqrt(Λ)` (B.2.5), and stored as `centre + u cos θ + v sin θ`, which stays exact under rotation, scale and skew.

On the test logo and a set of awkward paths, Chrome 159's `getTotalLength()` differed from these values by at most 1.5 parts in 10,000, on arcs and ellipses. That is why the generators do not feed measured lengths to the browser at all: they set `pathLength="1000"` and dash in that unit, so the renderer's own length estimate cancels out (SVG 2, painting: dash values are interpreted relative to `pathLength`).

Bounds come from the curve's extrema, not its control points. For `M0 0 C0 100 100 100 100 0` the control polygon is 100 tall and the curve is 75.

## Dashing

```text
stroke-dasharray:  1000 1000      one dash, one gap, each the whole path
stroke-dashoffset: 1000 * (1 - p) p is progress from 0 to 1
pathLength:        1000
```

- The pattern restarts at the start of every subpath. One `<path>` with several `M` commands animates all of them together.
- A closed path drawn with dashes has caps at its seam until the dash is removed. Remove the dasharray at `p = 1`, or fade the stroke out as the fill arrives.
- Draw direction is the path's direction. Reverse it by negating the offset or rewriting the path.

## Scheduling contours

Given lengths `L_i`, total draw time `T`, overlap `o` and exponent `g`:

```text
duration_i = max(minimum, k * L_i ** g)
start_i+1  = start_i + duration_i * (1 - o)
k chosen so that max(start_i + duration_i) = T
```

`g = 1` is a constant pen speed. `g = 0.7` (the default) keeps long outlines from crawling while short ones stay visible. `o = 0` draws one contour at a time, `o = 1` starts all together. `allocate()` in `scripts/strokegen.py` solves for `k` by bisection and shrinks the minimum only if the contours cannot otherwise fit.

Order matters as much as timing. `nearest` moves a virtual pen to the closest next start, which looks like one hand drawing; `left-to-right` suits wordmarks; `centre-out` suits emblems.

## Easing

| Motion | Curve | cubic-bezier |
|---|---|---|
| Drawing a contour | ease in and out | 0.65, 0, 0.35, 1 |
| Parts arriving | strong ease out | 0.16, 1, 0.3, 1 |
| Light pass | gentle ease in and out | 0.45, 0, 0.55, 1 |
| Opacity fill | linear | 0, 0, 1, 1 |

## Sound and picture

The hit of the sting and the completion frame are one event.

| Limit | Sound early | Sound late | Source |
|---|---|---|---|
| Each stage of a television chain | 5 ms | 15 ms | EBU R 37-2007 |
| At an output for emission | 40 ms | 60 ms | EBU R 37-2007 |
| Detectable by viewers | about 45 ms | about 125 ms | ITU-R BT.1359-1 |

Late sound is tolerated better than early sound. Aim for the same frame and measure the delivered file.

A sting file rarely starts on its hit. `reveal_timing.py` finds the fastest rise in 5 ms RMS level, which picks the impact over a slow riser, and places the file so that moment lands on the hit frame. It suits a sting with one clear transient. For soft swells or several accents, listen and pass `--hit` yourself.

## Safe areas and size

EBU R 95, 16:9: action safe is 3.5 percent in from each edge, graphics safe 5 percent. A logo and any copy belong inside graphics safe. Platform interfaces on vertical video cover far more than this; check the platform's current overlay.

Clear space and minimum size are the brand's rules. Without a guideline, a clear space of one cap height and a lock-up no wider than about 65 percent of a 16:9 frame are reasonable starting points; say they are assumptions.

## Flashing

WCAG 2.3.1: no more than three general or red flashes in any one-second period, unless the flashing area is below the threshold. A general flash is a pair of opposing changes of 10 percent or more in relative luminance where the darker state is below 0.80. Full-frame white impact flashes count; use at most one.
