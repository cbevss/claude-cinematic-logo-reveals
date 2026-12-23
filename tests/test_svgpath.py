"""Known-answer tests for path parsing, lengths, bounds, transforms and preflight."""
import math
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import svgpath  # noqa: E402


def length(d):
    return sum(s.length() for s in svgpath.parse_path(d))


def svg(body, view="0 0 100 100"):
    return svgpath.load_svg(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{view}">{body}</svg>')


def codes(doc):
    return {i["code"] for i in doc.issues}


def test_line_and_closepath():
    assert length("M0 0 L3 4") == pytest.approx(5)
    assert length("M0 0 H10 V10 H0 Z") == pytest.approx(40)
    assert length("m1 1 h10 v10 h-10 z") == pytest.approx(40)


def test_quadratic_matches_parabola_closed_form():
    half, height = 50.0, 50.0
    exact = math.sqrt(half ** 2 + 4 * height ** 2) + half ** 2 / (2 * height) * math.asinh(2 * height / half)
    assert length("M0 0 Q50 100 100 0") == pytest.approx(exact, rel=1e-10)


def test_cubic_known_lengths():
    # Control points evenly spaced on a line give a uniform straight segment.
    assert length("M0 0 C10 0 20 0 30 0") == pytest.approx(30, rel=1e-12)
    # A cubic that overshoots and doubles back is longer than the distance between its ends.
    # x(t) = 900t(1-t)^2 - 300t^2(1-t) + 200t^3 has two turning points.
    x = lambda t: 900 * t * (1 - t) ** 2 - 300 * t * t * (1 - t) + 200 * t ** 3  # noqa: E731
    total = sum(abs(x((i + 1) / 200000) - x(i / 200000)) for i in range(200000))
    assert length("M0 0 C300 0 -100 0 200 0") == pytest.approx(total, rel=1e-6)


def test_cubic_quarter_circle_approximation():
    k = 4 / 3 * (math.sqrt(2) - 1)
    value = length(f"M100 0 C100 {100 * k} {100 * k} 100 0 100")
    assert value == pytest.approx(50 * math.pi, rel=3e-4)


def test_arcs():
    assert length("M0 0 A10 10 0 0 1 20 0") == pytest.approx(10 * math.pi)
    # Flags written without separators, as minifiers do.
    assert length("M0 0A10 10 0 0120 0") == pytest.approx(10 * math.pi)
    # Radii too small to reach are scaled up uniformly (SVG 2 B.2.5).
    assert length("M0 0 A1 1 0 0 0 100 100") == pytest.approx(math.pi * math.hypot(100, 100) / 2)
    # Large and small arcs of the same circle add up to its circumference.
    small = length("M10 0 A10 10 0 0 1 0 10")
    large = length("M10 0 A10 10 0 1 0 0 10")
    assert small + large == pytest.approx(20 * math.pi)
    assert length("M0 0 A0 5 0 0 1 3 4") == pytest.approx(5)


def test_ellipse_perimeter_matches_series():
    a, b = 150.0, 40.0
    h = ((a - b) / (a + b)) ** 2
    ramanujan = math.pi * (a + b) * (1 + 3 * h / (10 + math.sqrt(4 - 3 * h)))
    doc = svg('<ellipse cx="200" cy="200" rx="150" ry="40"/>', "0 0 400 400")
    assert doc.elements[0].subpaths[0].length() == pytest.approx(ramanujan, rel=1e-6)


def test_smooth_commands_reflect_the_previous_control_point():
    a = svgpath.parse_path("M0 0 C0 10 10 10 10 0 S20 -10 20 0")[0].segments[1]
    assert a.p1 == complex(10, -10)
    b = svgpath.parse_path("M0 0 Q5 10 10 0 T20 0")[0].segments[1]
    assert b.p1 == complex(15, -10)
    # Without a preceding curve the control point is the current point.
    c = svgpath.parse_path("M0 0 L10 0 S20 10 30 0")[0].segments[1]
    assert c.p1 == complex(10, 0)


def test_implicit_lineto_and_subpaths():
    subs = svgpath.parse_path("M0 0 10 0 10 10 M20 20 l5 0")
    assert [len(s.segments) for s in subs] == [2, 1]
    assert subs[1].start == complex(20, 20)


@pytest.mark.parametrize("bad", ["L1 1", "M0 0 A5 5 0 2 0 1 1", "M0", "M0 0 Z 5"])
def test_malformed_path_data_is_rejected(bad):
    with pytest.raises(ValueError):
        svgpath.parse_path(bad)


def test_bounds_use_curve_extrema_not_control_points():
    assert svgpath.parse_path("M0 0 Q50 100 100 0")[0].bbox() == pytest.approx((0, 0, 100, 50))
    assert svgpath.parse_path("M0 0 A10 10 0 0 1 20 0")[0].bbox() == pytest.approx((0, -10, 20, 0))
    box = svgpath.parse_path("M0 0 C0 100 100 100 100 0")[0].bbox()
    assert box == pytest.approx((0, 0, 100, 75))


def test_transforms_are_applied_in_svg_order():
    doc = svg('<g transform="translate(10 20)"><g transform="scale(2)"><path d="M0 0 L5 0"/></g></g>')
    seg = doc.elements[0].subpaths[0].segments[0]
    assert (seg.p0, seg.p1) == (complex(10, 20), complex(20, 20))


def test_rotated_and_skewed_arc_stays_exact():
    doc = svg('<circle cx="0" cy="0" r="10" transform="scale(3 1) rotate(37)"/>')
    a, b = 30.0, 10.0
    h = ((a - b) / (a + b)) ** 2
    expected = math.pi * (a + b) * (1 + 3 * h / (10 + math.sqrt(4 - 3 * h)))
    assert doc.elements[0].subpaths[0].length() == pytest.approx(expected, rel=1e-5)


def test_shapes():
    doc = svg('<rect width="40" height="20" rx="5"/><polygon points="0,0 10,0 10,10"/><line x2="3" y2="4"/>')
    rect, polygon, line = (e.subpaths[0] for e in doc.elements)
    assert rect.length() == pytest.approx(2 * (30 + 10) + 2 * math.pi * 5)
    assert polygon.length() == pytest.approx(20 + math.hypot(10, 10))
    assert polygon.closed and line.length() == pytest.approx(5)


def test_style_cascade():
    doc = svg('<style>.a{fill:#F00} #b{fill:rgb(0, 0, 255)}</style><g fill="green">'
              '<rect class="a" width="5" height="5"/><rect id="b" width="5" height="5" fill="white"/>'
              '<rect width="5" height="5"/><rect class="a" width="5" height="5" style="fill:#000"/></g>')
    assert [e.fill for e in doc.elements] == ["#ff0000", "#0000ff", "#008000", "#000000"]


@pytest.mark.parametrize("body,code", [
    ('<text>Orva</text><rect width="9" height="9"/>', "unsupported-text"),
    ('<image href="a.png"/><rect width="9" height="9"/>', "unsupported-image"),
    ('<path d="M0 0 H40 V40 H0 Z M20 0 H60 V40 H20 Z"/>', "fill-rule"),
    ('<path d="M0 0 H40 V40 H0 Z M10 10 H30 V30 H10 Z"/>', "fill-rule"),
    ('<path d="M0 0 H40 V40" fill="red"/>', "open-fill"),
    ('<path d="M0 0 H40" fill="none" stroke="red"/>', "stroke-only"),
    ('<rect width="9" height="9"/><rect width="9" height="9"/>', "duplicate"),
    ('<rect width="9" height="9" fill="url(#g)"/>', "paint-server"),
    ('<rect width="9" height="9" fill="tomato"/>', "colour"),
    ('<rect width="9" height="9" fill-opacity=".5"/>', "paint-opacity"),
    ('<rect width="9" height="9" opacity=".5"/>', "opacity"),
    ('<rect width="9" height="9"/>', "off-centre"),
])
def test_preflight(body, code):
    assert code in codes(svg(body))


def test_counter_running_backwards_is_clean():
    assert "fill-rule" not in codes(svg('<path d="M0 0 H40 V40 H0 Z M10 10 V30 H30 V10 Z"/>'))


def test_sample_logo_is_clean_and_normalise_round_trips():
    doc = svgpath.load_svg(ROOT / "templates" / "orva-logo.svg")
    assert not [i for i in doc.issues if i["level"] in ("error", "warning")]
    again = svgpath.load_svg(svgpath.normalised_svg(doc, 4))
    before = svgpath.analyse(doc)
    after = svgpath.analyse(again)
    assert after["total_length"] == pytest.approx(before["total_length"], rel=3e-4)
    assert len(after["contours"]) == len(before["contours"]) == 11
    assert after["colours"] == ["#f2efe8", "#ff6a3d"]
    assert before["contours"][0]["length"] == pytest.approx(2 * math.pi * 80, abs=1e-3)


def test_nearest_order_reduces_pen_travel_and_may_reverse_open_paths():
    body = '<path d="M0 0 H10"/><path d="M90 0 H100"/><path d="M50 0 H11"/>'
    doc = svg(body)
    document = svgpath.analyse(doc, "document")
    nearest = svgpath.analyse(doc, "nearest")
    assert nearest["pen_travel"] < document["pen_travel"]
    assert [r["d"] for r in nearest["contours"]][1] == "M11 0 L50 0"


def test_normalise_escapes_ids():
    doc = svg('<path id="Mark &amp; &quot;co&quot;" d="M0 0 H9 V9 Z"/>')
    assert svgpath.load_svg(svgpath.normalised_svg(doc)).elements[0].id == 'Mark & "co"'
