# Compatibility

Statuses: **Tested** (run here), **Documented, not tested**, **Conceptual**.

| Component | Version | Status | Notes |
|---|---|---|---|
| `svgpath.py`, `strokegen.py`, `reveal_timing.py` | Python 3.13, Windows 11 | Tested | Standard library only; written for 3.10+ but only 3.13 was run |
| Animated SVG | Chrome 159 | Tested | Animations sought to 0, 0.9 and 2.0 s and screenshotted, also with reduced motion. Safari and Firefox not run |
| `blender_logo_reveal.py` | Blender 5.3.1, Cycles CPU | Tested | Still and 32-frame animation |
| Same script | Blender 4.2 to 5.2 | Documented, not tested | Sets `use_nodes` only below 5.0; other calls exist in the 4.x API but were not run there |
| Remotion compositions | Remotion 4.0.551, React 19.3.1, Chrome 159 as `chrome-for-testing` | Tested | All six compositions rendered to H.264. Headless Shell, the default, was not used |
| ProRes 4444 export | Remotion 4.0.551 | Tested | `DrawOn` rendered with `--pixel-format=yuva444p10le`; ffprobe read ProRes 4444 |
| Alpha (transparent background) | Remotion 4.0.551 | Tested | `DrawOn` with `background: 'transparent'` in `src/brand.ts`; decoded alpha is 0 outside the logo and 255 inside it. Not loaded into an editing application |
| `templates/gsap-drawsvg.mjs` | GSAP 3.15.1, Chrome 159 | Tested | Timeline seeked at several times; not watched in real time |
| `mux_and_verify.py` | FFmpeg 9.1 | Tested | |
| macOS, Linux | | Documented, not tested | CI runs the Python tests on Ubuntu |

## Blender SVG importer, observed in 5.3.1

Operator `bpy.ops.import_curve.svg` (bundled add-on `io_curve_svg`).

- One curve object per element, named after its `id`, in a new collection.
- 1 user unit of this importer is 1/90 inch; the Y axis is flipped.
- Fill colours are converted to linear and put on a Diffuse BSDF material.
- `<style>` class rules are not applied; `fill-rule` is not read (even-odd filling); `<text>` is skipped without a message; strokes are not expanded.
- `rgb(255, 0, 0)` with a space after the second comma produced no material.

Blender also has a Grease Pencil SVG importer (`bpy.ops.wm.grease_pencil_import_svg`), not used or tested here.

## Licences

**Remotion** is source-available, not open source. Its licence (LICENSE.md in the Remotion repository) grants free use to individuals, for-profit organisations with up to 3 employees, non-profits and evaluators not yet using it commercially. Other companies need a paid Company License (https://www.remotion.dev/docs/license/pricing). The licence file also announces changes for Remotion 5.0. Check the current text before commercial use.

**GSAP**, including DrawSVGPlugin, is free for commercial use under its standard licence, which prohibits use in no-code visual animation builders that compete with Webflow (https://gsap.com/community/standard-license/).

**Blender** is GPL; renders are yours.
