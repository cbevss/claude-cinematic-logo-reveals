"""Draw-on schedule, timing plan, sweep geometry, command lines and the Blender render."""
import json
import math
import os
import shutil
import subprocess
import sys
from fractions import Fraction
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "examples" / "advanced"))
import blender_logo_reveal as blender_tool  # noqa: E402
import make_sting  # noqa: E402
import reveal_timing  # noqa: E402
import strokegen  # noqa: E402
import svgpath  # noqa: E402

LOGO = ROOT / "templates" / "orva-logo.svg"


def run(script, *args):
    return subprocess.run([sys.executable, str(script), *map(str, args)], capture_output=True, text=True)


@pytest.mark.parametrize("script", [
    "scripts/svgpath.py", "scripts/strokegen.py", "scripts/reveal_timing.py",
    "scripts/blender_logo_reveal.py", "examples/advanced/make_sting.py",
    "examples/advanced/mux_and_verify.py",
])
def test_help(script):
    done = run(ROOT / script, "--help")
    assert done.returncode == 0, done.stderr
    assert "usage" in done.stdout


def test_allocation_ends_on_time_and_follows_length():
    times = strokegen.allocate([100, 400, 100], 2.0, overlap=0.25, gamma=1.0, minimum=0.1)
    assert max(end for _, end in times) == pytest.approx(2.0)
    short, long, _ = [end - start for start, end in times]
    assert long / short == pytest.approx(4.0, rel=1e-6)
    assert times[1][0] == pytest.approx(short * 0.75)


def test_full_overlap_starts_everything_together():
    times = strokegen.allocate([10, 20], 1.0, overlap=1.0, gamma=1.0, minimum=0.0)
    assert [start for start, _ in times] == [0.0, 0.0]


def test_minimum_shrinks_when_it_cannot_fit():
    times = strokegen.allocate([5] * 40, 1.0, overlap=0.0, minimum=0.2)
    assert max(end for _, end in times) == pytest.approx(1.0)


def test_schedule_and_svg(tmp_path):
    out, data = tmp_path / "r.svg", tmp_path / "s.json"
    done = run(ROOT / "scripts" / "strokegen.py", LOGO, "-o", out, "--json", data, "--duration", "1.8")
    assert done.returncode == 0, done.stderr
    schedule = json.loads(data.read_text(encoding="utf-8"))
    assert len(schedule["contours"]) == 11
    assert schedule["drawEnd"] == pytest.approx(1.8, abs=1e-3)
    assert len({c["key"] for c in schedule["contours"]}) == 11
    assert all(c["d"].count("M") == 1 for c in schedule["contours"]), "one dash per contour"
    text = out.read_text(encoding="utf-8")
    assert text.count('pathLength="1000"') == 11
    assert "prefers-reduced-motion" in text
    assert ".o{display:none}" in text and text.count('class="s o"') == 11, "no outline left on the still logo"
    svgpath.ET.fromstring(text)


def test_stroke_only_art_has_no_fill_phase():
    doc = svgpath.load_svg('<svg viewBox="0 0 24 24"><path d="M2 2 H22" fill="none" stroke="#222"/></svg>')
    schedule = strokegen.build_schedule(doc, duration=1.0)
    assert schedule["fillStart"] == schedule["fillEnd"] == schedule["duration"] == 1.0
    assert schedule["contours"][0]["keepStroke"] and schedule["contours"][0]["width"] == 1.0
    assert 'class="s o"' not in strokegen.animated_svg(schedule)


def test_hit_option_completes_the_logo_on_the_hit(tmp_path):
    data = tmp_path / "s.json"
    done = run(ROOT / "scripts" / "strokegen.py", LOGO, "--hit", "2.2", "--delay", "0.12",
               "--fps", "30000/1001", "--json", data)
    assert done.returncode == 0, done.stderr
    schedule = json.loads(data.read_text(encoding="utf-8"))
    assert schedule["fillEnd"] == pytest.approx(2.2, abs=1e-3)
    assert min(c["start"] for c in schedule["contours"]) == pytest.approx(0.12)
    assert run(ROOT / "scripts" / "strokegen.py", LOGO, "--hit", "0.3").returncode == 2


def test_gradient_artwork_is_refused_or_replaced(tmp_path):
    source, data = tmp_path / "g.svg", tmp_path / "s.json"
    source.write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 50 50">'
                      '<rect width="40" height="40" fill="url(#g)"/></svg>', encoding="utf-8")
    refused = run(ROOT / "scripts" / "strokegen.py", source, "--json", data)
    assert refused.returncode == 2 and "--gradient-colour" in refused.stderr
    assert run(ROOT / "scripts" / "strokegen.py", source, "--gradient-colour", "#08d", "--json", data).returncode == 0
    assert json.loads(data.read_text(encoding="utf-8"))["fills"][0]["colour"] == "#0088dd"


def test_non_pcm_audio_says_how_to_convert(tmp_path):
    fake = tmp_path / "sting.wav"
    fake.write_bytes(b"ID3 not a wave file")
    done = run(ROOT / "scripts" / "reveal_timing.py", "--audio", fake)
    assert done.returncode == 2 and "pcm_s16le" in done.stderr


def test_too_fast_contours_are_reported(tmp_path):
    done = run(ROOT / "scripts" / "strokegen.py", LOGO, "--duration", "0.4", "--overlap", "0")
    assert done.returncode == 1
    assert "under 6 frames" in done.stderr


def test_committed_outputs_match_the_code():
    doc = svgpath.load_svg(LOGO)
    committed = json.loads((ROOT / "examples/intermediate/src/schedule.json").read_text(encoding="utf-8"))
    fresh = strokegen.build_schedule(doc, duration=1.6, delay=0.2)
    assert [c["key"] for c in committed["contours"]] == [c["key"] for c in fresh["contours"]]
    for a, b in zip(committed["contours"], fresh["contours"]):
        assert a["start"] == pytest.approx(b["start"], abs=1e-3)
        assert a["end"] == pytest.approx(b["end"], abs=1e-3)
    basic = strokegen.animated_svg(strokegen.build_schedule(doc, duration=1.8), "#101418")
    assert (ROOT / "examples/basic/orva-drawon.svg").read_text(encoding="utf-8") == basic


def test_hit_detection_finds_the_impact_not_the_riser(tmp_path):
    wav = tmp_path / "sting.wav"
    assert make_sting.main(["-o", str(wav), "--hit", "1.2"]) == 0
    found = reveal_timing.find_hit(*reveal_timing.read_wav(wav))
    assert found["hit"] == pytest.approx(1.2, abs=0.005)
    assert 2.0 < found["audible_end"] <= 2.5


def test_silence_is_an_error():
    with pytest.raises(ValueError):
        reveal_timing.find_hit([0.0] * 4800, 48000)


def test_plan_places_the_hit_on_a_frame():
    result = reveal_timing.plan(Fraction(30), hit=1.2, build=2.0, settle=0.5, hold=2.0)
    assert result["frames"] == {"anticipationStart": 0, "buildStart": 0, "hit": 60,
                                "holdStart": 75, "holdEnd": 135, "total": 135}
    assert result["audio"] == {"start": 0.8, "trimHead": 0.0, "hitInFile": 1.2}
    assert result["passed"]


def test_plan_trims_a_long_lead_in_and_handles_drop_rates():
    fps = reveal_timing.parse_fps("30000/1001")
    result = reveal_timing.plan(fps, hit=1.2, build=0.8, hold=2.0)
    assert result["frames"]["hit"] == 24
    assert result["audio"]["trimHead"] == pytest.approx(1.2 - 24 * 1001 / 30000, abs=1e-4)
    assert result["warnings"]


def test_hold_and_end_screen_checks():
    short = reveal_timing.plan(Fraction(25), hit=1, build=1, hold=1.0, words=6)
    assert not short["passed"]
    screen = reveal_timing.plan(Fraction(30), hit=1, build=1.5, settle=0.2, hold=5.0, end_screen=True)
    assert screen["passed"]
    assert reveal_timing.minimum_hold(0) == 1.5
    assert reveal_timing.minimum_hold(6) == 3.5


def test_sync_window():
    assert "within" in reveal_timing.sync_error(33)
    assert "within" in reveal_timing.sync_error(-40)
    assert "outside" in reveal_timing.sync_error(-41)


def test_sweep_mirrors_the_camera():
    geo = blender_tool.sweep_geometry(width=4, height=1.2, camera_height=10, light_height=5, band=0.5)
    assert geo["scale"] == pytest.approx(1.5)
    assert geo["end"] == pytest.approx((2 + 0.5) * 1.5)
    assert geo["light_width"] == pytest.approx(0.75)
    # A ray from the camera to face point x, mirrored in the face, arrives at x * scale.
    x = 1.3
    assert x + x / 10 * 5 == pytest.approx(x * geo["scale"])


def test_camera_and_colour_maths():
    assert blender_tool.camera_distance(4, 0.62) == pytest.approx(4 / 0.62 * 100 / 36)
    assert blender_tool.hex_to_linear("#ffffff") == pytest.approx((1, 1, 1))
    assert blender_tool.hex_to_linear("#808080")[0] == pytest.approx(0.2158605, rel=1e-5)
    assert blender_tool.area_light_power(2, 1, 0.5) == pytest.approx(math.pi)


def test_blender_script_explains_itself_without_bpy(capsys):
    try:
        import bpy  # noqa: F401
        pytest.skip("bpy is importable")
    except ImportError:
        pass
    assert blender_tool.main(["--svg", str(LOGO), "--out", "x.png"]) == 2
    assert "inside Blender" in capsys.readouterr().err


BLENDER = os.environ.get("BLENDER") or shutil.which("blender")


@pytest.mark.skipif(not BLENDER, reason="Blender not found (set BLENDER to its executable)")
def test_blender_import_keeps_shape(tmp_path):
    report = tmp_path / "report.json"
    done = subprocess.run(
        [BLENDER, "-b", "-t", "4", "--python-exit-code", "1", "--python",
         str(ROOT / "scripts" / "blender_logo_reveal.py"), "--", "--svg", str(LOGO),
         "--out", str(tmp_path / "s.png"), "--resolution", "320x180", "--samples", "4",
         "--report", str(report)],
        capture_output=True, text=True, timeout=900)
    assert done.returncode == 0, done.stdout[-3000:] + done.stderr[-3000:]
    data = json.loads(report.read_text(encoding="utf-8"))
    assert data["size_m"][0] == pytest.approx(4.0, rel=0.002)
    assert data["size_m"][2] < 0.1
    doc = svgpath.load_svg(LOGO)
    bevel = data["bevel_svg_units"]
    for element, measured in zip(doc.elements, data["elements"]):
        box = element.bbox()
        # The silhouette keeps the drawn size although a bevel was added.
        assert measured["size_svg_units"] == pytest.approx([box[2] - box[0], box[3] - box[1]], abs=0.6)
        # The flat cap is the drawn area less a bevel-wide rim, which also shows holes stayed holes.
        area = abs(sum(s.signed_area() for s in element.subpaths))
        rim = bevel * sum(s.length() for s in element.subpaths) if measured["bevelled"] else 0.0
        assert measured["front_area_svg_units"] == pytest.approx(area - rim, rel=0.04), element.id
