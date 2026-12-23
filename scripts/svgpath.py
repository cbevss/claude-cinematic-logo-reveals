#!/usr/bin/env python3
"""Read a logo SVG, measure it and report what will break when it is animated.

Standard library only. Handles path data (M L H V C S Q T A Z, absolute and relative,
implicit repeats, unseparated arc flags), the basic shapes, nested transforms, <use>, and
fill and stroke from attributes, style="" and simple stylesheet selectors.

    python svgpath.py analyse logo.svg                 report as text
    python svgpath.py analyse logo.svg --json          report as JSON
    python svgpath.py analyse logo.svg --order nearest --strict
    python svgpath.py normalise logo.svg -o clean.svg  one <path> per element, transforms baked

Exit codes: 0 ok, 1 the SVG has errors (or warnings with --strict), 2 bad input.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path
from xml.sax.saxutils import quoteattr

IDENTITY = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)  # a b c d e f, as in SVG matrix()
ORDERS = ("document", "left-to-right", "top-to-bottom", "longest-first", "centre-out", "nearest")


# ---------------------------------------------------------------- geometry

def apply(m, p: complex) -> complex:
    a, b, c, d, e, f = m
    return complex(a * p.real + c * p.imag + e, b * p.real + d * p.imag + f)


def linear(m, p: complex) -> complex:
    a, b, c, d, _, _ = m
    return complex(a * p.real + c * p.imag, b * p.real + d * p.imag)


def multiply(m, n):
    """Matrix that applies n first, then m."""
    a, b, c, d, e, f = m
    g, h, i, j, k, l = n
    return (a * g + c * h, b * g + d * h, a * i + c * j, b * i + d * j,
            a * k + c * l + e, b * k + d * l + f)


def _gauss_legendre(n: int):
    """Nodes and weights on [-1, 1] by Newton iteration on the Legendre polynomial."""
    rule = []
    for i in range(1, n + 1):
        x = math.cos(math.pi * (i - 0.25) / (n + 0.5))
        for _ in range(100):
            p0, p1 = 1.0, x
            for k in range(2, n + 1):
                p0, p1 = p1, ((2 * k - 1) * x * p1 - (k - 1) * p0) / k
            slope = n * (x * p1 - p0) / (x * x - 1.0)
            step = p1 / slope
            x -= step
            if abs(step) < 1e-15:
                break
        rule.append((x, 2.0 / ((1.0 - x * x) * slope * slope)))
    return tuple(rule)


GAUSS = _gauss_legendre(16)


def _quadrature(speed, a: float, b: float) -> float:
    half, mid = (b - a) / 2.0, (a + b) / 2.0
    return half * sum(w * speed(mid + half * x) for x, w in GAUSS)


def _adaptive(speed, a, b, whole, depth=0) -> float:
    mid = (a + b) / 2.0
    left, right = _quadrature(speed, a, mid), _quadrature(speed, mid, b)
    if depth >= 30 or abs(left + right - whole) <= 1e-10 * max(1.0, whole):
        return left + right
    return _adaptive(speed, a, mid, left, depth + 1) + _adaptive(speed, mid, b, right, depth + 1)


class Segment:
    def point(self, t: float) -> complex:
        raise NotImplementedError

    def derivative(self, t: float) -> complex:
        raise NotImplementedError

    def length(self) -> float:
        speed = lambda t: abs(self.derivative(t))  # noqa: E731
        return _adaptive(speed, 0.0, 1.0, _quadrature(speed, 0.0, 1.0))

    def extrema(self) -> list[float]:
        return []

    def bbox(self):
        pts = [self.point(t) for t in [0.0, 1.0, *self.extrema()]]
        xs, ys = [p.real for p in pts], [p.imag for p in pts]
        return (min(xs), min(ys), max(xs), max(ys))

    def samples(self, n: int = 24) -> list[complex]:
        return [self.point(i / n) for i in range(n + 1)]


@dataclass
class Line(Segment):
    p0: complex
    p1: complex

    def point(self, t):
        return self.p0 + (self.p1 - self.p0) * t

    def derivative(self, t):
        return self.p1 - self.p0

    def length(self):
        return abs(self.p1 - self.p0)

    def samples(self, n=1):
        return [self.p0, self.p1]

    def transform(self, m):
        return Line(apply(m, self.p0), apply(m, self.p1))

    def reverse(self):
        return Line(self.p1, self.p0)

    def command(self, fmt):
        return f"L{fmt(self.p1)}"


def _roots(a: float, b: float, c: float) -> list[float]:
    """Real roots of a t^2 + b t + c inside (0, 1)."""
    if abs(a) < 1e-12:
        found = [] if abs(b) < 1e-12 else [-c / b]
    else:
        disc = b * b - 4 * a * c
        if disc < 0:
            return []
        root = math.sqrt(disc)
        found = [(-b + root) / (2 * a), (-b - root) / (2 * a)]
    return [t for t in found if 0.0 < t < 1.0]


@dataclass
class Quadratic(Segment):
    p0: complex
    p1: complex
    p2: complex

    def point(self, t):
        s = 1 - t
        return s * s * self.p0 + 2 * s * t * self.p1 + t * t * self.p2

    def derivative(self, t):
        return 2 * ((1 - t) * (self.p1 - self.p0) + t * (self.p2 - self.p1))

    def extrema(self):
        found = []
        for part in ("real", "imag"):
            a, b, c = (getattr(p, part) for p in (self.p0, self.p1, self.p2))
            found += _roots(0.0, a - 2 * b + c, b - a)
        return found

    def transform(self, m):
        return Quadratic(apply(m, self.p0), apply(m, self.p1), apply(m, self.p2))

    def reverse(self):
        return Quadratic(self.p2, self.p1, self.p0)

    def command(self, fmt):
        return f"Q{fmt(self.p1)} {fmt(self.p2)}"


@dataclass
class Cubic(Segment):
    p0: complex
    p1: complex
    p2: complex
    p3: complex

    def point(self, t):
        s = 1 - t
        return s ** 3 * self.p0 + 3 * s * s * t * self.p1 + 3 * s * t * t * self.p2 + t ** 3 * self.p3

    def derivative(self, t):
        s = 1 - t
        return 3 * (s * s * (self.p1 - self.p0) + 2 * s * t * (self.p2 - self.p1) + t * t * (self.p3 - self.p2))

    def extrema(self):
        found = []
        for part in ("real", "imag"):
            a, b, c, d = (getattr(p, part) for p in (self.p0, self.p1, self.p2, self.p3))
            found += _roots(-a + 3 * b - 3 * c + d, 2 * (a - 2 * b + c), b - a)
        return found

    def transform(self, m):
        return Cubic(*(apply(m, p) for p in (self.p0, self.p1, self.p2, self.p3)))

    def reverse(self):
        return Cubic(self.p3, self.p2, self.p1, self.p0)

    def command(self, fmt):
        return f"C{fmt(self.p1)} {fmt(self.p2)} {fmt(self.p3)}"


@dataclass
class Arc(Segment):
    """Elliptical arc as centre + u cos(angle) + v sin(angle), which stays exact under any affine map."""
    centre: complex
    u: complex
    v: complex
    start: float
    sweep: float

    def _at(self, angle):
        return self.centre + self.u * math.cos(angle) + self.v * math.sin(angle)

    def point(self, t):
        return self._at(self.start + self.sweep * t)

    def derivative(self, t):
        angle = self.start + self.sweep * t
        return (self.v * math.cos(angle) - self.u * math.sin(angle)) * self.sweep

    def extrema(self):
        found = []
        lo, hi = sorted((self.start, self.start + self.sweep))
        for part in ("real", "imag"):
            base = math.atan2(getattr(self.v, part), getattr(self.u, part))
            k = math.ceil((lo - base) / math.pi)
            while base + k * math.pi < hi:
                t = (base + k * math.pi - self.start) / self.sweep
                if 0.0 < t < 1.0:
                    found.append(t)
                k += 1
        return found

    def transform(self, m):
        return Arc(apply(m, self.centre), linear(m, self.u), linear(m, self.v), self.start, self.sweep)

    def reverse(self):
        return Arc(self.centre, self.u, self.v, self.start + self.sweep, -self.sweep)

    def to_cubics(self) -> list[Cubic]:
        pieces = max(1, math.ceil(abs(self.sweep) / (math.pi / 2) - 1e-9))
        step = self.sweep / pieces
        k = 4.0 / 3.0 * math.tan(step / 4.0)
        out = []
        for i in range(pieces):
            a, b = self.start + i * step, self.start + (i + 1) * step
            da = self.v * math.cos(a) - self.u * math.sin(a)
            db = self.v * math.cos(b) - self.u * math.sin(b)
            out.append(Cubic(self._at(a), self._at(a) + k * da, self._at(b) - k * db, self._at(b)))
        return out

    def command(self, fmt):
        return " ".join(c.command(fmt) for c in self.to_cubics())


def arc_from_endpoints(p0: complex, rx: float, ry: float, rotation: float,
                       large: int, sweep: int, p1: complex):
    """SVG 2 implementation notes B.2.4 and B.2.5. Returns a segment, or None if omitted."""
    if p0 == p1:
        return None
    rx, ry = abs(rx), abs(ry)
    if rx == 0 or ry == 0:
        return Line(p0, p1)
    phi = math.radians(rotation % 360.0)
    cos, sin = math.cos(phi), math.sin(phi)
    half = (p0 - p1) / 2
    x = cos * half.real + sin * half.imag
    y = -sin * half.real + cos * half.imag
    scale = (x / rx) ** 2 + (y / ry) ** 2
    if scale > 1:
        rx, ry = rx * math.sqrt(scale), ry * math.sqrt(scale)
    den = rx * rx * y * y + ry * ry * x * x
    factor = math.sqrt(max(0.0, (rx * rx * ry * ry - den) / den))
    if bool(large) == bool(sweep):
        factor = -factor
    cx, cy = factor * rx * y / ry, -factor * ry * x / rx
    mid = (p0 + p1) / 2
    centre = complex(cos * cx - sin * cy + mid.real, sin * cx + cos * cy + mid.imag)
    start = math.atan2((y - cy) / ry, (x - cx) / rx)
    end = math.atan2((-y - cy) / ry, (-x - cx) / rx)
    delta = (end - start) % (2 * math.pi)
    if not sweep:
        delta -= 2 * math.pi
    return Arc(centre, complex(rx * cos, rx * sin), complex(-ry * sin, ry * cos), start, delta)


@dataclass
class Subpath:
    segments: list
    closed: bool = False

    def length(self) -> float:
        return sum(s.length() for s in self.segments)

    def bbox(self):
        boxes = [s.bbox() for s in self.segments]
        return union(boxes)

    @property
    def start(self) -> complex:
        return self.segments[0].point(0.0)

    @property
    def end(self) -> complex:
        return self.segments[-1].point(1.0)

    def polygon(self, n: int = 24) -> list[complex]:
        points = [self.start]
        for segment in self.segments:
            points += segment.samples(n)[1:] if not isinstance(segment, Line) else [segment.p1]
        return points

    def signed_area(self) -> float:
        """Shoelace on a flattened copy. Positive means clockwise on screen (y points down)."""
        pts = self.polygon()
        return sum(a.real * b.imag - b.real * a.imag for a, b in zip(pts, pts[1:] + pts[:1])) / 2.0

    def transform(self, m):
        return Subpath([s.transform(m) for s in self.segments], self.closed)

    def reverse(self):
        return Subpath([s.reverse() for s in reversed(self.segments)], self.closed)

    def d(self, decimals: int = 3) -> str:
        def fmt(p):
            return f"{_num(p.real, decimals)} {_num(p.imag, decimals)}"
        body = self.segments
        if self.closed and len(body) > 1 and isinstance(body[-1], Line) and abs(body[-1].p1 - self.start) < 1e-9:
            body = body[:-1]  # Z draws this edge
        return " ".join([f"M{fmt(self.start)}", *(s.command(fmt) for s in body)]) + (" Z" if self.closed else "")


def _num(value: float, decimals: int) -> str:
    text = f"{value:.{decimals}f}"
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return "0" if text in ("-0", "") else text


def union(boxes):
    return (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))


# ---------------------------------------------------------------- path data

_NUMBER = re.compile(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")
_SKIP = re.compile(r"[\s,]*")


class _Scanner:
    def __init__(self, text):
        self.text, self.pos = text, 0

    def skip(self):
        self.pos = _SKIP.match(self.text, self.pos).end()

    def done(self):
        self.skip()
        return self.pos >= len(self.text)

    def command(self):
        self.skip()
        char = self.text[self.pos] if self.pos < len(self.text) else ""
        if char and char in "MmLlHhVvCcSsQqTtAaZz":
            self.pos += 1
            return char
        return None

    def number(self):
        self.skip()
        found = _NUMBER.match(self.text, self.pos)
        if not found:
            raise ValueError(f"expected a number at character {self.pos} of path data")
        self.pos = found.end()
        return float(found.group())

    def flag(self):
        self.skip()
        char = self.text[self.pos:self.pos + 1]
        if char not in ("0", "1"):
            raise ValueError(f"arc flag must be 0 or 1 at character {self.pos} of path data")
        self.pos += 1
        return int(char)


def parse_path(d: str) -> list[Subpath]:
    scan = _Scanner(d)
    subpaths: list[Subpath] = []
    segments: list = []
    current = start = 0j
    command = None
    cubic_control = quad_control = None

    def flush(closed=False):
        nonlocal segments
        if segments:
            subpaths.append(Subpath(segments, closed))
        segments = []

    while not scan.done():
        found = scan.command()
        if found:
            command = found
        elif command is None or command in "Zz":
            raise ValueError("path data must start with a command and Z takes no numbers")
        if not subpaths and not segments and command not in "Mm" and current == 0j and start == 0j and found:
            if d.lstrip()[:1] not in ("M", "m"):
                raise ValueError("path data must begin with a moveto")
        relative = command.islower()
        op = command.upper()
        base = current if relative else 0j

        def pair():
            x = scan.number()
            y = scan.number()
            return base + complex(x, y)

        new_cubic = new_quad = None
        if op == "Z":
            if segments:
                if abs(current - start) > 1e-9:
                    segments.append(Line(current, start))
                flush(True)
            current = start
        elif op == "M":
            flush()
            current = start = pair()
            command = "l" if relative else "L"
        elif op in "LHV":
            if op == "L":
                end = pair()
            elif op == "H":
                end = complex(scan.number() + (current.real if relative else 0), current.imag)
            else:
                end = complex(current.real, scan.number() + (current.imag if relative else 0))
            if end != current:
                segments.append(Line(current, end))
            current = end
        elif op in "CS":
            if op == "C":
                c1 = pair()
            else:
                c1 = 2 * current - cubic_control if cubic_control is not None else current
            c2 = pair()
            end = pair()
            segments.append(Cubic(current, c1, c2, end))
            new_cubic, current = c2, end
        elif op in "QT":
            if op == "Q":
                c1 = pair()
            else:
                c1 = 2 * current - quad_control if quad_control is not None else current
            end = pair()
            segments.append(Quadratic(current, c1, end))
            new_quad, current = c1, end
        elif op == "A":
            rx, ry, rotation = scan.number(), scan.number(), scan.number()
            large, sweep = scan.flag(), scan.flag()
            end = pair()
            arc = arc_from_endpoints(current, rx, ry, rotation, large, sweep, end)
            if arc is not None:
                segments.append(arc)
            current = end
        cubic_control, quad_control = new_cubic, new_quad
    flush()
    return subpaths


# ---------------------------------------------------------------- SVG documents

INHERITED = ("fill", "stroke", "stroke-width", "fill-rule", "color", "visibility")
NAMED = {
    "black": "#000000", "white": "#ffffff", "red": "#ff0000", "green": "#008000", "blue": "#0000ff",
    "yellow": "#ffff00", "cyan": "#00ffff", "magenta": "#ff00ff", "gray": "#808080", "grey": "#808080",
    "orange": "#ffa500", "purple": "#800080", "navy": "#000080", "teal": "#008080", "silver": "#c0c0c0",
    "maroon": "#800000", "olive": "#808000", "lime": "#00ff00", "aqua": "#00ffff", "fuchsia": "#ff00ff",
}
HIDDEN_CONTAINERS = {"defs", "clipPath", "mask", "symbol", "marker", "pattern", "linearGradient",
                     "radialGradient", "filter", "metadata", "title", "desc", "style", "script"}


@dataclass
class Element:
    id: str
    tag: str
    subpaths: list
    fill: str
    stroke: str
    stroke_width: float
    fill_rule: str
    opacity: float
    order: int

    def bbox(self):
        return union([s.bbox() for s in self.subpaths])


@dataclass
class Document:
    viewbox: tuple
    elements: list
    issues: list = field(default_factory=list)

    def issue(self, level, code, message):
        entry = {"level": level, "code": code, "message": message}
        if entry not in self.issues:
            self.issues.append(entry)


def normalise_colour(value: str) -> str:
    text = value.strip().lower()
    if text in ("none", "transparent"):
        return "none"
    if text in NAMED:
        return NAMED[text]
    if re.fullmatch(r"#[0-9a-f]{3}", text):
        return "#" + "".join(c * 2 for c in text[1:])
    if re.fullmatch(r"#[0-9a-f]{6}", text):
        return text
    found = re.fullmatch(r"rgb\(\s*([\d.]+%?)[\s,]+([\d.]+%?)[\s,]+([\d.]+%?)\s*\)", text)
    if found:
        channels = [float(v[:-1]) * 2.55 if v.endswith("%") else float(v) for v in found.groups()]
        return "#" + "".join(f"{min(255, max(0, round(c))):02x}" for c in channels)
    return value.strip()


def is_plain_colour(value: str) -> bool:
    return value == "none" or re.fullmatch(r"#[0-9a-f]{6}", value) is not None


def parse_transform(text: str):
    matrix = IDENTITY
    for name, body in re.findall(r"([A-Za-z]+)\s*\(([^)]*)\)", text or ""):
        n = [float(v) for v in _NUMBER.findall(body)]
        if name == "matrix":
            step = tuple(n)
        elif name == "translate":
            step = (1, 0, 0, 1, n[0], n[1] if len(n) > 1 else 0)
        elif name == "scale":
            step = (n[0], 0, 0, n[1] if len(n) > 1 else n[0], 0, 0)
        elif name == "rotate":
            a = math.radians(n[0])
            step = (math.cos(a), math.sin(a), -math.sin(a), math.cos(a), 0, 0)
            if len(n) == 3:
                step = multiply(multiply((1, 0, 0, 1, n[1], n[2]), step), (1, 0, 0, 1, -n[1], -n[2]))
        elif name == "skewX":
            step = (1, 0, math.tan(math.radians(n[0])), 1, 0, 0)
        elif name == "skewY":
            step = (1, math.tan(math.radians(n[0])), 0, 1, 0, 0)
        else:
            raise ValueError(f"unknown transform {name!r}")
        matrix = multiply(matrix, step)
    return matrix


def _declarations(text: str) -> dict:
    out = {}
    for part in (text or "").split(";"):
        key, sep, value = part.partition(":")
        if sep:
            out[key.strip().lower()] = value.replace("!important", "").strip()
    return out


def _stylesheet(root, doc) -> list:
    rules = []
    for node in root.iter():
        if _tag(node) != "style":
            continue
        css = re.sub(r"/\*.*?\*/", "", node.text or "", flags=re.S)
        for selectors, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css):
            for selector in selectors.split(","):
                selector = selector.strip()
                if re.fullmatch(r"(?:\.|#)?[\w-]+", selector):
                    rank = 2 if selector[0] == "#" else 1 if selector[0] == "." else 0
                    rules.append((rank, len(rules), selector, _declarations(body)))
                else:
                    doc.issue("warning", "css-selector", f"stylesheet selector {selector!r} is not applied; "
                              "export with presentation attributes")
    return sorted(rules, key=lambda r: (r[0], r[1]))


def _tag(node) -> str:
    return node.tag.rsplit("}", 1)[-1] if isinstance(node.tag, str) else ""


def _length(value, default=0.0) -> float:
    if value is None:
        return default
    found = _NUMBER.match(value.strip())
    if not found:
        return default
    unit = value.strip()[found.end():].strip()
    if unit == "%":
        raise ValueError(f"percentage length {value!r} is not supported; export absolute values")
    scale = {"": 1, "px": 1, "pt": 96 / 72, "pc": 16, "in": 96, "cm": 96 / 2.54, "mm": 96 / 25.4}
    return float(found.group()) * scale.get(unit, 1)


def _shape_data(node, tag) -> str:
    g = lambda name: _length(node.get(name))  # noqa: E731
    if tag == "path":
        return node.get("d", "")
    if tag == "line":
        return f"M{g('x1')} {g('y1')} L{g('x2')} {g('y2')}"
    if tag in ("polyline", "polygon"):
        n = _NUMBER.findall(node.get("points", ""))
        if len(n) < 4:
            return ""
        pairs = " L".join(f"{n[i]} {n[i + 1]}" for i in range(0, len(n) - 1, 2))
        return f"M{pairs}" + (" Z" if tag == "polygon" else "")
    if tag in ("circle", "ellipse"):
        cx, cy = g("cx"), g("cy")
        rx, ry = (g("r"), g("r")) if tag == "circle" else (g("rx"), g("ry"))
        if rx <= 0 or ry <= 0:
            return ""
        # Starts at three o'clock and runs clockwise, the same start point and direction browsers use.
        return (f"M{cx + rx} {cy} A{rx} {ry} 0 0 1 {cx} {cy + ry} A{rx} {ry} 0 0 1 {cx - rx} {cy} "
                f"A{rx} {ry} 0 0 1 {cx} {cy - ry} A{rx} {ry} 0 0 1 {cx + rx} {cy} Z")
    if tag == "rect":
        x, y, w, h = g("x"), g("y"), g("width"), g("height")
        if w <= 0 or h <= 0:
            return ""
        rx_raw, ry_raw = node.get("rx"), node.get("ry")
        rx = _length(rx_raw if rx_raw is not None else ry_raw)
        ry = _length(ry_raw if ry_raw is not None else rx_raw)
        rx, ry = min(rx, w / 2), min(ry, h / 2)
        if rx <= 0 or ry <= 0:
            return f"M{x} {y} H{x + w} V{y + h} H{x} Z"
        a = f"A{rx} {ry} 0 0 1"
        return (f"M{x + rx} {y} H{x + w - rx} {a} {x + w} {y + ry} V{y + h - ry} {a} {x + w - rx} {y + h} "
                f"H{x + rx} {a} {x} {y + h - ry} V{y + ry} {a} {x + rx} {y} Z")
    return ""


def load_svg(source) -> Document:
    """Load from a path, or from SVG text beginning with '<'."""
    text = source if isinstance(source, str) and source.lstrip().startswith("<") \
        else Path(source).read_text(encoding="utf-8-sig")
    root = ET.fromstring(text)
    if _tag(root) != "svg":
        raise ValueError("root element is not <svg>")
    box = [float(v) for v in _NUMBER.findall(root.get("viewBox", ""))]
    doc = Document(viewbox=tuple(box) if len(box) == 4 else None, elements=[])
    if doc.viewbox is None:
        width, height = _length(root.get("width")), _length(root.get("height"))
        doc.issue("warning", "no-viewbox", "no viewBox; the artwork will not scale predictably")
        doc.viewbox = (0.0, 0.0, width, height)
    rules = _stylesheet(root, doc)
    ids = {node.get("id"): node for node in root.iter() if node.get("id")}
    used: dict = {}

    def style_of(node, parent):
        style = {k: parent[k] for k in INHERITED if k in parent}
        own = {k: node.get(k) for k in (*INHERITED, "display", "opacity", "fill-opacity", "stroke-opacity")
               if node.get(k) is not None}
        classes = (node.get("class") or "").split()
        for _, _, selector, body in rules:
            if (selector[0] == "#" and node.get("id") == selector[1:]) or \
               (selector[0] == "." and selector[1:] in classes) or selector == _tag(node):
                own.update(body)
        own.update(_declarations(node.get("style")))
        style.update({k: v for k, v in own.items() if v != "inherit"})
        style["_opacity"] = parent.get("_opacity", 1.0) * float(own.get("opacity", 1.0))
        style["_hidden"] = parent.get("_hidden", False) or own.get("display") == "none"
        for name in ("fill-opacity", "stroke-opacity"):
            if own.get(name) not in (None, "1"):
                doc.issue("warning", "paint-opacity", f"{name} is ignored by these tools; use opacity on the "
                          "element, or a solid colour")
        for name, what in (("clip-path", "clip"), ("mask", "mask"), ("filter", "filter")):
            if node.get(name) or name in _declarations(node.get("style")):
                doc.issue("warning", what, f"{name} is ignored by these tools and by Blender's importer; "
                          "apply it to the geometry in the design tool")
        return style

    def walk(node, matrix, parent, depth=0):
        tag = _tag(node)
        if tag in HIDDEN_CONTAINERS and not (tag == "symbol" and depth):
            return
        if tag in ("text", "image", "foreignObject"):
            message = {"text": "live text depends on installed fonts; convert it to outlines",
                       "image": "raster image cannot be drawn on or extruded",
                       "foreignObject": "foreignObject is not supported"}[tag]
            doc.issue("error", f"unsupported-{tag}", message)
            return
        style = style_of(node, parent)
        if style["_hidden"]:
            return
        matrix = multiply(matrix, parse_transform(node.get("transform", "")))
        if tag == "use":
            href = node.get("href") or node.get("{http://www.w3.org/1999/xlink}href") or ""
            target = ids.get(href.lstrip("#"))
            if target is None or depth > 8:
                doc.issue("error", "broken-use", f"<use> target {href!r} is missing or recursive")
                return
            shift = (1, 0, 0, 1, _length(node.get("x")), _length(node.get("y")))
            walk(target, multiply(matrix, shift), style, depth + 1)
            return
        if tag == "svg" and node is not root:
            doc.issue("warning", "nested-svg", "nested <svg> viewport is not applied; flatten the export")
        data = _shape_data(node, tag)
        if data:
            subpaths = [s.transform(matrix) for s in parse_path(data)]
            if subpaths and style.get("visibility") != "hidden":
                colour = normalise_colour(style.get("color", "#000000"))
                fill, stroke = (style.get("fill", "#000000"), style.get("stroke", "none"))
                fill = colour if fill == "currentColor" else normalise_colour(fill)
                stroke = colour if stroke == "currentColor" else normalise_colour(stroke)
                if tag == "line":
                    fill = "none"
                for paint in (fill, stroke):
                    if paint.startswith("url("):
                        doc.issue("warning", "paint-server", f"gradient or pattern paint {paint} is not "
                                  "reproduced: strokegen.py needs --gradient-colour, Blender renders it grey")
                    elif not is_plain_colour(paint):
                        doc.issue("warning", "colour", f"colour {paint!r} is passed through for browsers but "
                                  "renders grey in Blender; write it as #rrggbb")
                name = node.get("id") or f"{tag}-{len(doc.elements) + 1}"
                used[name] = used.get(name, 0) + 1
                if used[name] > 1:
                    name = f"{name}-{used[name]}"
                a, b, c, d, _, _ = matrix
                doc.elements.append(Element(
                    name, tag, subpaths, fill, stroke,
                    _length(style.get("stroke-width"), 1.0) * math.sqrt(abs(a * d - b * c)),
                    style.get("fill-rule", "nonzero"), style["_opacity"], len(doc.elements)))
        for child in node:
            walk(child, matrix, style, depth)

    walk(root, IDENTITY, {})
    if not doc.elements:
        doc.issue("error", "empty", "no drawable geometry found")
    _preflight(doc)
    return doc


def _segments_cross(p1, p2, q1, q2) -> bool:
    def side(a, b, c):
        return (b.real - a.real) * (c.imag - a.imag) - (b.imag - a.imag) * (c.real - a.real)
    return side(q1, q2, p1) * side(q1, q2, p2) < 0 and side(p1, p2, q1) * side(p1, p2, q2) < 0


def _inside(point, polygon) -> bool:
    inside = False
    for a, b in zip(polygon, polygon[1:] + polygon[:1]):
        if (a.imag > point.imag) != (b.imag > point.imag):
            if point.real < a.real + (point.imag - a.imag) / (b.imag - a.imag) * (b.real - a.real):
                inside = not inside
    return inside


def even_odd_differs(element: Element) -> bool:
    """True if a nonzero-filled compound path would look different filled even-odd."""
    closed = [s for s in element.subpaths if s.closed and len(s.segments) > 1]
    if element.fill == "none" or element.fill_rule != "nonzero" or len(closed) < 2:
        return False
    polys = [(s.polygon(8), s.bbox(), 1 if s.signed_area() > 0 else -1) for s in closed]
    for i, (a, box_a, turn_a) in enumerate(polys):
        winding, depth = 0, 0
        for j, (b, box_b, turn_b) in enumerate(polys):
            if i == j:
                continue
            overlap = not (box_a[2] <= box_b[0] or box_b[2] <= box_a[0] or box_a[3] <= box_b[1] or box_b[3] <= box_a[1])
            if overlap and j > i and any(_segments_cross(p, q, r, s)
                                         for p, q in zip(a, a[1:]) for r, s in zip(b, b[1:])):
                return True
            if _inside(a[0], b):
                winding += turn_b
                depth += 1
        # Just inside contour i: nonzero fills if winding + own turn != 0; even-odd if depth is even.
        if (winding + turn_a != 0) != (depth % 2 == 0):
            return True
    return False


def _preflight(doc: Document) -> None:
    seen: dict = {}
    width = doc.viewbox[2] or 1.0
    if doc.elements:
        box = union([e.bbox() for e in doc.elements])
        view = doc.viewbox
        off = [(box[0] + box[2]) / 2 - (view[0] + view[2] / 2), (box[1] + box[3]) / 2 - (view[1] + view[3] / 2)]
        if max(map(abs, off)) > 0.02 * width:
            doc.issue("warning", "off-centre", f"artwork sits {off[0]:.4g}, {off[1]:.4g} units from the centre of "
                      "the viewBox, so a centred layout will look shifted; crop the viewBox evenly")
    for element in doc.elements:
        if even_odd_differs(element):
            doc.issue("warning", "fill-rule", f"{element.id}: overlapping or same-direction contours render "
                      "differently under even-odd (Blender fills even-odd); unite the shapes in the design tool")
        if element.opacity < 1:
            doc.issue("warning", "opacity", f"{element.id}: opacity {element.opacity:g} is kept in the SVG tools "
                      "but Blender renders it opaque")
        if element.fill == "none" and element.stroke == "none":
            doc.issue("warning", "invisible", f"{element.id}: no fill and no stroke")
        if element.fill == "none" and element.stroke != "none":
            doc.issue("info", "stroke-only", f"{element.id}: stroke-only artwork has no area in Blender; "
                      "expand strokes to outlines before extruding")
        if element.fill != "none" and any(not s.closed for s in element.subpaths):
            doc.issue("warning", "open-fill", f"{element.id}: filled path is not closed; the outline stroke "
                      "will have a gap")
        for sub in element.subpaths:
            if sub.length() < 0.005 * width:
                doc.issue("warning", "tiny", f"{element.id}: contour under 0.5 percent of artwork width; "
                          "usually export debris")
            key = sub.d(2)
            if key in seen:
                doc.issue("warning", "duplicate", f"{element.id} repeats a contour of {seen[key]}; "
                          "it will draw twice")
            seen[key] = element.id


# ---------------------------------------------------------------- ordering and reports

@dataclass
class Stroke:
    element: Element
    index: int
    path: Subpath
    length: float

    @property
    def key(self) -> str:
        return f"{self.element.id}.{self.index}"


def strokes_of(doc: Document) -> list[Stroke]:
    return [Stroke(e, i, s, s.length()) for e in doc.elements for i, s in enumerate(e.subpaths)]


def order_strokes(strokes: list, strategy: str = "document") -> list:
    if strategy not in ORDERS:
        raise ValueError(f"unknown order {strategy!r}; choose from {', '.join(ORDERS)}")
    if not strokes or strategy == "document":
        return list(strokes)
    if strategy == "left-to-right":
        return sorted(strokes, key=lambda s: (round(s.path.bbox()[0], 3), round(s.path.bbox()[1], 3)))
    if strategy == "top-to-bottom":
        return sorted(strokes, key=lambda s: (round(s.path.bbox()[1], 3), round(s.path.bbox()[0], 3)))
    if strategy == "longest-first":
        return sorted(strokes, key=lambda s: -s.length)
    boxes = union([s.path.bbox() for s in strokes])
    if strategy == "centre-out":
        centre = complex((boxes[0] + boxes[2]) / 2, (boxes[1] + boxes[3]) / 2)

        def distance(s):
            b = s.path.bbox()
            return abs(complex((b[0] + b[2]) / 2, (b[1] + b[3]) / 2) - centre)
        return sorted(strokes, key=distance)
    # nearest: greedy pen travel from the top left; open contours may be drawn backwards
    left = list(strokes)
    pen = complex(boxes[0], boxes[1])
    out = []
    while left:
        def cost(s):
            forward = abs(s.path.start - pen)
            return forward if s.path.closed else min(forward, abs(s.path.end - pen))
        best = min(left, key=cost)
        left.remove(best)
        if not best.path.closed and abs(best.path.end - pen) < abs(best.path.start - pen):
            best = Stroke(best.element, best.index, best.path.reverse(), best.length)
        out.append(best)
        pen = best.path.end
    return out


def analyse(doc: Document, order: str = "document", decimals: int = 3) -> dict:
    strokes = order_strokes(strokes_of(doc), order)
    if not strokes:
        return {"viewBox": list(doc.viewbox), "contours": [], "issues": doc.issues,
                "total_length": 0.0, "bbox": None}
    box = union([s.path.bbox() for s in strokes])
    travel = sum(abs(b.path.start - a.path.end) for a, b in zip(strokes, strokes[1:]))
    rows = []
    for stroke in strokes:
        e = stroke.element
        rows.append({
            "key": stroke.key, "element": e.id, "length": round(stroke.length, decimals),
            "bbox": [round(v, decimals) for v in stroke.path.bbox()], "closed": stroke.path.closed,
            "direction": ("clockwise" if stroke.path.signed_area() > 0 else "anticlockwise")
            if stroke.path.closed else "open",
            "segments": len(stroke.path.segments), "fill": e.fill, "stroke": e.stroke,
            "d": stroke.path.d(decimals),
        })
    return {
        "viewBox": list(doc.viewbox), "bbox": [round(v, decimals) for v in box], "order": order,
        "total_length": round(sum(s.length for s in strokes), decimals),
        "pen_travel": round(travel, decimals),
        "colours": sorted({c for e in doc.elements for c in (e.fill, e.stroke) if c != "none"}),
        "contours": rows, "issues": doc.issues,
    }


def normalised_svg(doc: Document, decimals: int = 3) -> str:
    """One <path> per element, absolute coordinates, hex colours, arcs written as cubics."""
    view = " ".join(_num(v, decimals) for v in doc.viewbox)
    lines = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{view}">']
    for e in doc.elements:
        attrs = [f"id={quoteattr(e.id)}", f"fill={quoteattr(e.fill)}"]
        if e.fill_rule != "nonzero":
            attrs.append(f'fill-rule="{e.fill_rule}"')
        if e.stroke != "none":
            attrs += [f"stroke={quoteattr(e.stroke)}", f'stroke-width="{_num(e.stroke_width, decimals)}"']
        if e.opacity < 1:
            attrs.append(f'opacity="{_num(e.opacity, 3)}"')
        data = " ".join(s.d(decimals) for s in e.subpaths)
        lines.append(f'  <path {" ".join(attrs)} d="{data}"/>')
    return "\n".join([*lines, "</svg>"]) + "\n"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Analyse or normalise a logo SVG.")
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("analyse", help="lengths, bounds, order and preflight issues")
    one.add_argument("svg", type=Path)
    one.add_argument("--order", choices=ORDERS, default="document")
    one.add_argument("--json", action="store_true")
    one.add_argument("--strict", action="store_true", help="exit 1 on warnings too")
    two = sub.add_parser("normalise", help="write a flat SVG that every tool reads the same way")
    two.add_argument("svg", type=Path)
    two.add_argument("-o", "--out", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        doc = load_svg(args.svg)
    except (OSError, ValueError, ET.ParseError) as problem:
        print(f"error: {args.svg}: {problem}", file=sys.stderr)
        return 2
    errors = [i for i in doc.issues if i["level"] == "error"]
    if args.command == "normalise":
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(normalised_svg(doc), encoding="utf-8", newline="\n")
        for i in doc.issues:
            print(f"{i['level']}: {i['code']}: {i['message']}", file=sys.stderr)
        print(f"wrote {args.out} ({len(doc.elements)} paths)")
        return 1 if errors else 0
    report = analyse(doc, args.order)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"viewBox {report['viewBox']}  artwork bbox {report['bbox']}")
        print(f"{len(report['contours'])} contours, total length {report['total_length']}, order {args.order}")
        if report["contours"]:
            print(f"pen travel between contours {report['pen_travel']}; colours {', '.join(report['colours'])}")
            print(f"{'key':<22}{'length':>10}  {'closed':<7}{'direction':<14}bbox")
        for row in report["contours"]:
            print(f"{row['key']:<22}{row['length']:>10.2f}  {str(row['closed']):<7}{row['direction']:<14}{row['bbox']}")
        for i in report["issues"]:
            print(f"{i['level'].upper():<8}{i['code']}: {i['message']}")
    warned = args.strict and any(i["level"] == "warning" for i in report["issues"])
    return 1 if errors or warned else 0


if __name__ == "__main__":
    sys.exit(main())
