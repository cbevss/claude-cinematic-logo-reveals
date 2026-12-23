# Advanced: sting with verified sound, and a 3D light sweep

## Sound placed on the hit frame

From the repository root, after rendering `Sting` in `examples/intermediate` (FFmpeg on PATH):

```bash
python examples/advanced/make_sting.py -o examples/advanced/out/sting.wav --hit 1.2
python scripts/reveal_timing.py --audio examples/advanced/out/sting.wav --fps 30 --build 2.0 --settle 0.5 --hold 2.5 --words 2
python examples/advanced/mux_and_verify.py --video examples/intermediate/out/Sting.mp4 --sting examples/advanced/out/sting.wav --out examples/advanced/out/sting.mp4
```

Expected, among other lines:

```text
audio: hit at 1.201 s, peak 1.2002 s, audible until 2.459 s
fps 30: build 0-60, hit frame 60, hold 75-150, total 150 frames (5.0 s)
place audio at 0.799 s, trim 0.0 s from its head
picture hit 2.000 s, sound hit 2.000 s, offset +0.0 ms: within EBU R 37 emission limits
```

The last line measures the hit in the decoded audio against the planned frame time. It does not inspect the picture; frame-step the video for that. The synthesised sting is a test signal, not finished sound design.

Status: tested with Python 3.13 and FFmpeg 9.1.

## Extruded logo with a light sweep

```bash
blender -b -t 4 --python-exit-code 1 --python scripts/blender_logo_reveal.py -- --svg templates/orva-logo.svg --out out/still.png --frame 22 --report out/report.json

blender -b -t 4 --python-exit-code 1 --python scripts/blender_logo_reveal.py -- --svg templates/orva-logo.svg --out out/frames --animation --frames 32 --sweep-start 3 --sweep-end 24 --resolution 640x360 --samples 32
```

Expected: the still shows the highlight on the "O"; frames after the sweep end are flat brand colour (`#f2efe8` and `#ff6a3d` on `#101418`). The report lists, per element, the silhouette size, the cap area, the curve resolution used and whether the bevel was applied.

Status: tested with Blender 5.3.1, Cycles on CPU.
