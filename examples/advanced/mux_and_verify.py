"""Lay the sting under the rendered reveal at the planned time, then measure where the hit landed.

    python mux_and_verify.py --video reveal.mp4 --sting sting.wav --fps 30 --build 2.0

Needs FFmpeg on PATH (or FFMPEG set to its executable). Exit 1 if the measured hit is outside
EBU R 37 emission limits of the picture hit.
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import reveal_timing  # noqa: E402


def mux_command(ffmpeg, video, sting, out, plan):
    delay = f"adelay={round(plan['audio']['start'] * 1000)}:all=1"
    trim = f"atrim=start={plan['audio']['trimHead']},asetpts=PTS-STARTPTS,"
    chain = f"[1:a]{trim}{delay},apad=whole_dur={plan['seconds']['total']}[a]"
    return [ffmpeg, "-v", "error", "-y", "-i", str(video), "-i", str(sting), "-filter_complex", chain,
            "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
            "-t", str(plan["seconds"]["total"]), str(out)]


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Mux a sting to a reveal and verify the hit position.")
    p.add_argument("--video", type=Path, required=True)
    p.add_argument("--sting", type=Path, required=True)
    p.add_argument("--out", type=Path, default=Path("reveal_with_sting.mp4"))
    p.add_argument("--fps", default="30")
    p.add_argument("--build", type=float, default=2.0)
    p.add_argument("--settle", type=float, default=0.5)
    p.add_argument("--hold", type=float, default=2.5)
    a = p.parse_args(argv)
    ffmpeg = os.environ.get("FFMPEG") or shutil.which("ffmpeg")
    if not ffmpeg:
        print("error: ffmpeg not found; put it on PATH or set FFMPEG", file=sys.stderr)
        return 2
    if not a.video.is_file():
        print(f"error: {a.video} not found; render it first", file=sys.stderr)
        return 2
    try:
        found = reveal_timing.find_hit(*reveal_timing.read_wav(a.sting))
        plan = reveal_timing.plan(reveal_timing.parse_fps(a.fps), found["hit"], a.build, a.settle, a.hold)
    except (OSError, ValueError) as problem:
        print(f"error: {problem}", file=sys.stderr)
        return 2
    a.out.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(mux_command(ffmpeg, a.video, a.sting, a.out, plan), check=True)
    with tempfile.TemporaryDirectory() as folder:
        decoded = Path(folder) / "audio.wav"
        subprocess.run([ffmpeg, "-v", "error", "-y", "-i", str(a.out), "-vn", "-c:a", "pcm_s16le",
                        str(decoded)], check=True)
        landed = reveal_timing.find_hit(*reveal_timing.read_wav(decoded))["hit"]
    offset = (landed - plan["seconds"]["hit"]) * 1000
    print(f"picture hit {plan['seconds']['hit']:.3f} s, sound hit {landed:.3f} s, offset {offset:+.1f} ms: "
          f"{reveal_timing.sync_error(offset)}")
    return 0 if reveal_timing.sync_error(offset).startswith("within") else 1


if __name__ == "__main__":
    sys.exit(main())
