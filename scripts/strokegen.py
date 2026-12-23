#!/usr/bin/env python3
"""Turn a logo SVG into a stroke draw-on reveal: a timing schedule and an animated SVG.

Each contour gets its own dash, because a dash pattern restarts on every subpath and a
compound path would otherwise draw all of its contours at once. Standard library only.

    python strokegen.py logo.svg --duration 1.8 --order nearest -o reveal.svg --json schedule.json

The JSON schedule is the input of the Remotion and GSAP templates. Times are in seconds
(and frames at --fps). With --hit the drawing time is worked out so that the fill completes on
that moment. Exit codes: 0 ok, 1 ok but a contour is too fast to read, 2 bad input.
"""
from __future__ import annotations

import argparse
import json
import sys
import xml.etree.ElementTree as ET
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import svgpath  # noqa: E402

# name -> (CSS timing function, cubic-bezier control points)
EASINGS = {
    "linear": (0.0, 0.0, 1.0, 1.0),
    "ease-in-out": (0.65, 0.0, 0.35, 1.0),
    "ease-out": (0.33, 1.0, 0.68, 1.0),
    "ease-out-strong": (0.16, 1.0, 0.3, 1.0),
}
MIN_READABLE_FRAMES = 6


def allocate(lengths: list, total: float, overlap: float = 0.3, gamma: float = 0.7,
             minimum: float = 0.2) -> list:
    """Return (start, end) per contour so that the last one ends at `total`.

    Duration is proportional to length**gamma (1 = constant pen speed, 0 = equal times),
    never below `minimum`; the next contour starts when the previous is (1 - overlap) done.
    """
    if not lengths:
        return []
    if not 0 <= overlap <= 1:
        raise ValueError("overlap must be between 0 and 1")
    if total <= 0 or total < minimum:
        raise ValueError("duration must be positive and at least the minimum contour time")
    weights = [max(length, 1e-9) ** gamma for length in lengths]

    def timeline(k, floor):
        out, start = [], 0.0
        for w in weights:
            duration = max(floor, k * w)
            out.append((start, start + duration))
            start += duration * (1 - overlap)
        return out

    def finish(k, floor):
        return max(end for _, end in timeline(k, floor))

    floor = minimum
    if finish(0.0, floor) > total:  # too many contours for the minimum: shrink it to fit
        low, high = 0.0, floor
        for _ in range(80):
            mid = (low + high) / 2
            low, high = (mid, high) if finish(0.0, mid) <= total else (low, mid)
        floor = low
    low, high = 0.0, total / min(weights)
    for _ in range(100):
        mid = (low + high) / 2
        low, high = (mid, high) if finish(mid, floor) <= total else (low, mid)
    return timeline(low, floor)


def build_schedule(doc, duration=1.8, order="nearest", overlap=0.3, gamma=0.7, minimum=0.2,
                   easing="ease-in-out", delay=0.0, fill_lead=0.25, fill_duration=0.45,
                   stroke_width=None, fps=30.0) -> dict:
    if easing not in EASINGS:
        raise ValueError(f"unknown easing {easing!r}; choose from {', '.join(EASINGS)}")
    strokes = svgpath.order_strokes(svgpath.strokes_of(doc), order)
    if not strokes:
        raise ValueError("nothing to draw")
    view_width = doc.viewbox[2]
    width = stroke_width if stroke_width is not None else round(view_width * 0.004, 3)
    times = allocate([s.length for s in strokes], duration, overlap, gamma, minimum)
    contours = []
    for stroke, (start, end) in zip(strokes, times):
        element = stroke.element
        outline_only = element.fill == "none"
        contours.append({
            "key": stroke.key, "element": element.id, "d": stroke.path.d(3),
            "length": round(stroke.length, 3), "closed": stroke.path.closed,
            "colour": element.stroke if element.stroke != "none" else element.fill,
            "width": round(element.stroke_width if outline_only else width, 3),
            "keepStroke": outline_only,
            "start": round(delay + start, 4), "end": round(delay + end, 4),
            "startFrame": round((delay + start) * fps), "endFrame": round((delay + end) * fps),
        })
    draw_end = max(c["end"] for c in contours)
    fills = [{"id": e.id, "d": " ".join(s.d(3) for s in e.subpaths), "colour": e.fill,
              "rule": e.fill_rule, "opacity": e.opacity} for e in doc.elements if e.fill != "none"]
    fill_start = max(delay, draw_end - fill_lead) if fills else draw_end
    fill_end = fill_start + fill_duration if fills else draw_end
    return {
        "viewBox": list(doc.viewbox), "fps": fps, "easing": easing, "bezier": list(EASINGS[easing]),
        "drawStart": round(delay, 4), "drawEnd": round(draw_end, 4),
        "fillStart": round(fill_start, 4), "fillEnd": round(fill_end, 4),
        "duration": round(max(draw_end, fill_end), 4),
        "contours": contours, "fills": fills,
    }


def animated_svg(schedule: dict, background: str | None = None) -> str:
    """A self-contained SVG that plays once with CSS and shows the finished logo if motion is reduced."""
    total = schedule["duration"]
    pct = lambda t: f"{min(100.0, max(0.0, 100 * t / total)):.3f}%"  # noqa: E731
    bezier = "cubic-bezier({},{},{},{})".format(*schedule["bezier"])
    view = " ".join(svgpath._num(v, 3) for v in schedule["viewBox"])
    css, strokes = [], []
    fade_from, fade_to = schedule["fillStart"], schedule["fillEnd"]
    for i, c in enumerate(schedule["contours"]):
        frames = [f"0%,{pct(c['start'])}{{stroke-dashoffset:1000;stroke-opacity:0;"
                  f"animation-timing-function:step-end}}",
                  f"{pct(c['start'] + 0.001)}{{stroke-dashoffset:1000;stroke-opacity:1;"
                  f"animation-timing-function:{bezier}}}",
                  f"{pct(c['end'])}{{stroke-dashoffset:0;stroke-opacity:1}}"]
        if not c["keepStroke"] and schedule["fills"]:
            frames.append(f"{pct(max(fade_from, c['end'] + 0.001))}{{stroke-dashoffset:0;stroke-opacity:1}}")
            frames.append(f"{pct(max(fade_to, c['end'] + 0.002))},100%{{stroke-dashoffset:0;stroke-opacity:0}}")
        else:
            frames.append("100%{stroke-dashoffset:0;stroke-opacity:1}")
        css.append(f"@keyframes s{i}{{{''.join(frames)}}}#s{i}{{animation:s{i} {total}s linear both}}")
        kind = "s" if c["keepStroke"] or not schedule["fills"] else "s o"  # o: temporary outline
        strokes.append(f'  <path id="s{i}" class="{kind}" d="{c["d"]}" pathLength="1000" stroke="{c["colour"]}" '
                       f'stroke-width="{c["width"]}"/>')
    css.append(f"@keyframes f{{0%,{pct(fade_from)}{{fill-opacity:0}}{pct(fade_to)},100%{{fill-opacity:1}}}}")
    css.append(f".f{{animation:f {total}s linear both}}"
               ".s{fill:none;stroke-dasharray:1000 1000;stroke-linecap:butt;stroke-linejoin:round}")
    css.append("@media (prefers-reduced-motion:reduce){.s,.f{animation:none!important}.s{stroke-dasharray:none}.o{display:none}}")
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{view}">', f"  <style>{''.join(css)}</style>"]
    if background:
        x, y, w, h = (svgpath._num(v, 3) for v in schedule["viewBox"])
        out.append(f'  <rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{background}"/>')
    for f in schedule["fills"]:
        opacity = f' opacity="{f["opacity"]}"' if f["opacity"] < 1 else ""
        out.append(f'  <path class="f" d="{f["d"]}" fill="{f["colour"]}" fill-rule="{f["rule"]}"{opacity}/>')
    return "\n".join([*out, *strokes, "</svg>"]) + "\n"


def duration_for_hit(hit: float, delay: float, fill_lead: float, fill_duration: float, has_fills: bool) -> float:
    """Drawing time that makes the logo complete at `hit` seconds."""
    duration = hit - delay + (fill_lead - fill_duration if has_fills else 0.0)
    if duration <= 0 or fill_lead > duration:
        raise ValueError(f"no room to draw before a hit at {hit} s; use a later hit, a smaller --delay "
                         "or a shorter --fill-duration or --fill-lead")
    return duration


def replace_gradients(doc, colour: str | None) -> None:
    """Give gradient paints one solid colour. The schedule holds colours, not paint servers."""
    for element in doc.elements:
        for name in ("fill", "stroke"):
            if getattr(element, name).startswith("url("):
                if not colour:
                    raise ValueError(f"{element.id} has a gradient {name}, which would render as nothing. Pass "
                                     "--gradient-colour #rrggbb, then dissolve to the original artwork on the hit")
                setattr(element, name, svgpath.normalise_colour(colour))


def fast_contours(schedule: dict) -> list:
    return [c["key"] for c in schedule["contours"]
            if (c["end"] - c["start"]) * schedule["fps"] < MIN_READABLE_FRAMES - 1e-3]


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Generate a stroke draw-on reveal from a logo SVG.")
    p.add_argument("svg", type=Path)
    p.add_argument("-o", "--out", type=Path, help="animated SVG to write")
    p.add_argument("--json", type=Path, help="schedule JSON to write")
    length = p.add_mutually_exclusive_group()
    length.add_argument("--duration", type=float, default=1.8, help="seconds of drawing (default 1.8)")
    length.add_argument("--hit", type=float, help="time at which the logo must be complete, instead of --duration")
    p.add_argument("--delay", type=float, default=0.0, help="seconds before the first contour")
    p.add_argument("--order", choices=svgpath.ORDERS, default="nearest")
    p.add_argument("--overlap", type=float, default=0.3, help="0 one at a time, 1 all together")
    p.add_argument("--gamma", type=float, default=0.7, help="1 constant pen speed, 0 equal durations")
    p.add_argument("--min", type=float, dest="minimum", help="shortest contour in seconds (default 6 frames)")
    p.add_argument("--easing", choices=sorted(EASINGS), default="ease-in-out")
    p.add_argument("--fill-lead", type=float, default=0.25, help="fill starts this long before drawing ends")
    p.add_argument("--fill-duration", type=float, default=0.45)
    p.add_argument("--stroke-width", type=float, help="user units (default 0.4 percent of viewBox width)")
    p.add_argument("--fps", type=lambda text: float(Fraction(text)), default=30.0, help="30 or 30000/1001")
    p.add_argument("--gradient-colour", help="solid colour that stands in for gradient paints")
    p.add_argument("--background", help="paint a background colour behind the animated SVG")
    a = p.parse_args(argv)
    try:
        doc = svgpath.load_svg(a.svg)
        errors = [i for i in doc.issues if i["level"] == "error"]
        if errors:
            raise ValueError("; ".join(i["message"] for i in errors))
        replace_gradients(doc, a.gradient_colour)
        minimum = a.minimum if a.minimum is not None else MIN_READABLE_FRAMES / a.fps
        for issue in doc.issues:
            if issue["level"] == "warning":
                print(f"preflight warning: {issue['message']}", file=sys.stderr)
        if a.hit is not None:
            a.duration = duration_for_hit(a.hit, a.delay, a.fill_lead, a.fill_duration,
                                          any(e.fill != "none" for e in doc.elements))
        schedule = build_schedule(doc, a.duration, a.order, a.overlap, a.gamma, minimum, a.easing,
                                  a.delay, a.fill_lead, a.fill_duration, a.stroke_width, a.fps)
    except (OSError, ValueError, ZeroDivisionError, ET.ParseError) as problem:
        print(f"error: {problem}", file=sys.stderr)
        return 2
    for path, text in ((a.out, a.out and animated_svg(schedule, a.background)),
                       (a.json, a.json and json.dumps(schedule, indent=1) + "\n")):
        if path:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8", newline="\n")
            print(f"wrote {path}")
    print(f"{len(schedule['contours'])} contours, drawing {schedule['drawStart']}-{schedule['drawEnd']} s, "
          + (f"fill {schedule['fillStart']}-{schedule['fillEnd']} s, " if schedule["fills"] else "no fills, ")
          + f"total {schedule['duration']} s")
    fast = fast_contours(schedule)
    if fast:
        print(f"warning: under {MIN_READABLE_FRAMES} frames, will pop rather than draw: {', '.join(fast)}. "
              "Raise --duration or --min, raise --overlap, or draw fewer contours.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
