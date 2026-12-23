#!/usr/bin/env python3
"""Plan a logo reveal around the hit of an audio sting, in whole frames.

Finds the hit in a PCM WAV (or takes --hit), lands the picture's lock-up on it, and returns
build, settle, hold and audio placement. Standard library only.

    python reveal_timing.py --audio sting.wav --fps 30 --build 1.6 --settle 0.4 --hold 2.0
    python reveal_timing.py --hit 1.2 --fps 30000/1001 --words 4 --json

Exit codes: 0 plan passes every check, 1 a check failed, 2 bad input.
"""
from __future__ import annotations

import argparse
import array
import json
import math
import sys
import wave
from fractions import Fraction
from pathlib import Path

# EBU R 37-2007, table 1: limits for sound against picture at an output intended for emission.
SOUND_EARLY_MS, SOUND_LATE_MS = 40.0, 60.0


def parse_fps(text: str) -> Fraction:
    fps = Fraction(str(text))
    if fps <= 0:
        raise ValueError("fps must be positive")
    return fps


def read_wav(path: Path):
    """Return (mono samples as floats in -1..1, sample rate) for 8, 16, 24 or 32 bit PCM."""
    try:
        with wave.open(str(path), "rb") as handle:
            channels, width, rate = handle.getnchannels(), handle.getsampwidth(), handle.getframerate()
            raw = handle.readframes(handle.getnframes())
    except (wave.Error, EOFError) as problem:
        raise ValueError(f"{path} is not a PCM WAV ({problem}); convert it with: "
                         "ffmpeg -i INPUT -c:a pcm_s16le sting.wav") from None
    if width == 1:
        values = [(b - 128) / 128 for b in raw]
    elif width == 3:
        values = [int.from_bytes(raw[i:i + 3], "little", signed=True) / 8388608 for i in range(0, len(raw), 3)]
    elif width in (2, 4):
        data = array.array("h" if width == 2 else "i", raw)
        if sys.byteorder == "big":
            data.byteswap()
        full = float(1 << (8 * width - 1))
        values = [v / full for v in data]
    else:
        raise ValueError(f"unsupported sample width {width}")
    mono = [max(values[i:i + channels], key=abs) for i in range(0, len(values), channels)]
    return mono, rate


def find_hit(samples: list, rate: int) -> dict:
    """The hit is where short-term level rises fastest, which skips a slow riser before the impact."""
    hop, window = max(1, rate // 1000), max(1, rate // 200)  # 1 ms hop, 5 ms window
    squares = [s * s for s in samples]
    total = [0.0]
    for s in squares:
        total.append(total[-1] + s)
    starts = range(0, max(1, len(samples) - window + 1), hop)
    level = [math.sqrt((total[min(i + window, len(samples))] - total[i]) / window) for i in starts]
    if not level or max(level) < 1e-4:
        raise ValueError("audio is silent")
    padded = [0.0] * 10 + level
    rise = [padded[i + 10] - padded[i] for i in range(len(level))]
    best = max(range(len(rise)), key=rise.__getitem__)
    first = best
    while first > 0 and rise[first - 1] > 0.1 * rise[best]:
        first -= 1
    hit = (first * hop + window) / rate
    peak = max(range(len(samples)), key=lambda i: abs(samples[i])) / rate
    loud = [i for i, v in enumerate(level) if v > max(level) * 0.01]  # -40 dB from the loudest window
    return {"hit": round(hit, 4), "peak": round(peak, 4), "duration": round(len(samples) / rate, 4),
            "audible_end": round((loud[-1] * hop + window) / rate, 4)}


def minimum_hold(words: int) -> float:
    """Working rule, not a standard: 1.5 s for a bare mark, plus reading time at 3 words a second."""
    return round(max(1.5, 0.5 + words / 3 + (1.0 if words else 0.0)), 2)


def plan(fps: Fraction, hit: float, build: float, settle: float = 0.4, hold: float = 2.0,
         tail: float = 0.0, anticipation: float = 0.0, words: int = 0, audio_length: float | None = None,
         end_screen: bool = False) -> dict:
    """Frame-accurate plan. `hit` is the time of the hit inside the audio file."""
    if build <= 0 or min(hit, settle, hold, tail, anticipation) < 0:
        raise ValueError("build must be positive and no duration may be negative")
    frames = lambda seconds: int(Fraction(str(seconds)) * fps + Fraction(1, 2))  # noqa: E731
    seconds = lambda n: float(n / fps)  # noqa: E731
    # The picture hit is the frame where the logo is complete. Audio slides to meet it.
    hit_frame = frames(anticipation) + frames(build)
    audio_start = seconds(hit_frame) - hit
    trim = max(0.0, -audio_start)
    hold_start = hit_frame + frames(settle)
    hold_end = hold_start + frames(hold)
    total = hold_end + frames(tail)
    warnings, checks = [], []

    def check(name, passed, detail):
        checks.append({"name": name, "passed": bool(passed), "detail": detail})

    needed = minimum_hold(words)
    check("hold", seconds(hold_end - hold_start) + 1e-9 >= needed,
          f"{seconds(hold_end - hold_start):.2f} s held, {needed} s needed for {words} words")
    check("hit-frame", hit_frame > 0, f"lock-up on frame {hit_frame}")
    if audio_length is not None:
        end = audio_start + audio_length
        check("audio-fits", end <= seconds(total) + 1 / float(fps),
              f"audio ends at {end:.2f} s, picture at {seconds(total):.2f} s")
    if end_screen:
        length = seconds(total - hold_start)
        check("youtube-end-screen", 5 <= length <= 20,
              f"{length:.2f} s of held picture; end screens run 5 to 20 s")
    if trim > 1e-9:
        warnings.append(f"the hit is {hit:.3f} s into the audio but the picture hit is at "
                        f"{seconds(hit_frame):.3f} s: trim {trim:.3f} s from the audio head, "
                        "or lengthen the build or anticipation")
    return {
        "fps": f"{fps.numerator}/{fps.denominator}" if fps.denominator != 1 else fps.numerator,
        "frames": {"anticipationStart": 0, "buildStart": frames(anticipation), "hit": hit_frame,
                   "holdStart": hold_start, "holdEnd": hold_end, "total": total},
        "seconds": {"hit": round(seconds(hit_frame), 4), "holdStart": round(seconds(hold_start), 4),
                    "total": round(seconds(total), 4)},
        "audio": {"start": round(max(0.0, audio_start), 4), "trimHead": round(trim, 4),
                  "hitInFile": round(hit, 4)},
        "syncWindowMs": {"soundEarly": SOUND_EARLY_MS, "soundLate": SOUND_LATE_MS},
        "checks": checks, "warnings": warnings,
        "passed": all(c["passed"] for c in checks),
    }


def sync_error(offset_ms: float) -> str:
    """Judge a measured offset; positive means the sound arrives after the picture."""
    if -SOUND_EARLY_MS <= offset_ms <= SOUND_LATE_MS:
        return "within EBU R 37 emission limits"
    return "outside EBU R 37 emission limits"


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Plan a logo reveal against an audio hit.")
    source = p.add_mutually_exclusive_group(required=True)
    source.add_argument("--audio", type=Path, help="PCM WAV file of the sting")
    source.add_argument("--hit", type=float, help="time of the hit inside the audio, seconds")
    p.add_argument("--fps", default="30", help="integer, decimal or ratio such as 30000/1001")
    p.add_argument("--build", type=float, default=1.6, help="seconds from first element to lock-up")
    p.add_argument("--anticipation", type=float, default=0.0, help="quiet seconds before the build")
    p.add_argument("--settle", type=float, default=0.4, help="seconds of overshoot and settle after the hit")
    p.add_argument("--hold", type=float, default=2.0, help="seconds perfectly still")
    p.add_argument("--tail", type=float, default=0.0, help="fade or cut handle after the hold")
    p.add_argument("--words", type=int, default=0, help="words of copy on the end card")
    p.add_argument("--end-screen", action="store_true", help="check the hold against YouTube end screens")
    p.add_argument("--json", action="store_true")
    a = p.parse_args(argv)
    try:
        fps = parse_fps(a.fps)
        found = find_hit(*read_wav(a.audio)) if a.audio else None
        result = plan(fps, found["hit"] if found else a.hit, a.build, a.settle, a.hold, a.tail,
                      a.anticipation, a.words, found["audible_end"] if found else None, a.end_screen)
    except (OSError, ValueError, ZeroDivisionError, wave.Error, EOFError) as problem:
        print(f"error: {problem}", file=sys.stderr)
        return 2
    if found:
        result["analysis"] = found
    if a.json:
        print(json.dumps(result, indent=2))
    else:
        if found:
            print(f"audio: hit at {found['hit']} s, peak {found['peak']} s, audible until {found['audible_end']} s")
        f = result["frames"]
        print(f"fps {result['fps']}: build {f['buildStart']}-{f['hit']}, hit frame {f['hit']}, "
              f"hold {f['holdStart']}-{f['holdEnd']}, total {f['total']} frames ({result['seconds']['total']} s)")
        print(f"place audio at {result['audio']['start']} s, trim {result['audio']['trimHead']} s from its head")
        for c in result["checks"]:
            print(f"{'PASS' if c['passed'] else 'FAIL'}  {c['name']}: {c['detail']}")
        for w in result["warnings"]:
            print(f"note  {w}")
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
