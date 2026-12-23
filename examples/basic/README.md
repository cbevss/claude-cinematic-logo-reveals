# Basic: a self-playing draw-on SVG

Demonstrates one dash per contour, length-weighted timing and an outline-to-fill cross-fade, with no dependencies beyond Python.

From the repository root:

```bash
python scripts/strokegen.py templates/orva-logo.svg -o examples/basic/orva-drawon.svg --duration 1.8 --background "#101418"
```

Expected: `11 contours, drawing 0.0-1.8 s, fill 1.55-2.0 s, total 2.0 s`, and `orva-drawon.svg` identical to the committed file. Open it in a browser to play it; with reduced motion switched on it shows the finished logo.

Status: the command was run with Python 3.13 and a test compares its output with the committed file. In headless Chrome 159 the animation was sought to 0, 0.9 and 2.0 s, and with reduced motion, and screenshotted.
