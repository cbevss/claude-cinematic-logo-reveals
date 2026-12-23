# Troubleshooting

## SVG and draw-on

| Symptom | Cause | Fix |
|---|---|---|
| Every contour draws at once | One dash over a compound path | One `<path>` per contour (`strokegen.py`) |
| Stroke appears only on fill-only art when expected on lines | Artwork has no strokes; outlines were generated around the fill | Intended for draw-on; for single-line art use a centreline mask |
| A dot sits where a path will start | A cap painted for a zero or tiny dash | Hide the path until its start time |
| Seam notch on a closed outline after drawing | Dash caps instead of a line join | Remove `stroke-dasharray` at progress 1 |
| `preflight: fill-rule` warning | Overlapping or same-direction contours | Unite the shapes, or reverse the inner contour |
| `has a gradient fill` error from `strokegen.py` | The schedule holds colours, not gradients | `--gradient-colour #rrggbb` for the draw-on, then dissolve to the original artwork on the hit |
| `is not a PCM WAV` | Float WAV, MP3 or AAC sting | `ffmpeg -i INPUT -c:a pcm_s16le sting.wav` |
| `unsupported-text` error | Live text in the file | Convert to outlines in the design tool |
| Logo is offset or cropped | `viewBox` missing, uneven or smaller than the artwork (`off-centre` warning) | Re-export, or set the viewBox to the printed artwork bbox plus an equal margin |

## Blender

| Symptom | Cause | Fix |
|---|---|---|
| Shapes are black | Colour set by class or `<style>`, which the importer ignores | `svgpath.py normalise` first |
| A shape has no material | `rgb(r, g, b)` with a space before the third value, or `url(#gradient)` paint | Normalise (writes hex); assign gradients in Blender |
| Stroke-only art is invisible | Imported as unfilled 3D curves with no width | Expand strokes, or set `bevel_depth` to half the stroke width |
| Logo is a few centimetres wide | 1 SVG unit is 1/90 inch | Scale the mesh |
| Outline spikes or warps after scaling | `Curve.transform` recomputes vector handles one by one | Transform the mesh instead |
| Walls render but a face is missing | Self-crossing negative offset | Lower `resolution_u` |
| Flicker on overlapping parts | Coplanar faces | Offset in depth by a tiny step per layer |
| Script "succeeds" after a traceback | Exit code 0 by default | `--python-exit-code 1` |

## Remotion and delivery

| Symptom | Cause | Fix |
|---|---|---|
| `The "height" prop ... must be an integer` | A scale such as 0.6666667 gives 360.000018 | Use a scale that multiplies exactly, or change the composition size |
| First render downloads a browser | Remotion fetches Chrome Headless Shell | Allow it, or `--browser-executable=<chrome> --chrome-mode=chrome-for-testing` |
| MP4 background is not the brand hex | Default output is full-range BT.470BG or untagged; the player assumes BT.709 | `--image-format=png --color-space=bt709` |
| Random glitch differs between frames on re-render | `Math.random()` | `random(seed)` from `remotion` |
| Audio hit drifts from the picture | Lead-in inside the sting file, or placed by eye | `reveal_timing.py --audio`, then measure the muxed file |
