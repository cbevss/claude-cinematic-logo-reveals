# Intermediate: Remotion reveals

Six compositions that end on the same logo frame: `DrawOn`, `LightSweep`, `Assemble`, `Turn`, `GlitchResolve` and `Sting` (draw-on, one light pass, a line of copy, hold).

`src/schedule.json` is generated:

```bash
python ../../scripts/strokegen.py ../../templates/orva-logo.svg --json src/schedule.json --hit 2.0 --delay 0.2
```

Run in this folder (Node.js with npm):

```bash
npm install
npx remotion render src/index.tsx Sting out/Sting.mp4 --image-format=png --color-space=bt709 --concurrency=2
```

Replace `Sting` with any composition name. To use an installed Chrome instead of letting Remotion download its own browser, add `--browser-executable="<path to chrome>" --chrome-mode=chrome-for-testing`.

Expected: `Sting.mp4`, 960x540, 30 fps, 150 frames. The logo completes at frame 60, the light pass and the line finish by frame 75, and frames 75 to 149 are identical, which matches the timing plan in `examples/advanced`.

To use your own logo, regenerate `schedule.json`, edit `src/brand.ts`, and set size, frame rate and length in `src/Root.tsx`. For an alpha master set `background` to `'transparent'` and render ProRes 4444 (`references/workflows.md`).

Status: tested with Remotion 4.0.551, React 19.3.1, TypeScript 5.9.3 and an installed Chrome 159. All six compositions were rendered. Remotion's licence requires a paid company licence for larger firms; see `references/compatibility.md`.
