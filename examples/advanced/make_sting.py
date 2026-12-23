"""Synthesise a test sting: a rising noise swell, an impact and a short tail. Standard library only.

    python make_sting.py -o sting.wav --hit 1.2

It exists so the timing tools have a file with a known hit time. It is not a finished sound.
"""
from __future__ import annotations

import argparse
import array
import math
import random
import sys
import wave
from pathlib import Path

RATE = 48000


def sting(hit: float = 1.2, tail: float = 1.3, seed: int = 7) -> array.array:
    rng = random.Random(seed)
    total = int((hit + tail) * RATE)
    at = int(hit * RATE)
    out = array.array("h", [0]) * total
    low = 0.0
    for i in range(total):
        t = i / RATE
        value = 0.0
        if i < at:
            progress = i / at
            low += (rng.uniform(-1, 1) - low) * (0.02 + 0.3 * progress)  # filter opens as it rises
            value = 0.25 * progress ** 3 * low
        else:
            age = t - hit
            value = 0.7 * math.exp(-age / 0.28) * math.sin(2 * math.pi * 55 * age + 1.2)
            value += 0.35 * math.exp(-age / 0.05) * rng.uniform(-1, 1)
            value += 0.08 * math.exp(-age / 0.45) * math.sin(2 * math.pi * 880 * age)
        fade = min(1.0, (total - i) / (0.05 * RATE))
        out[i] = int(max(-0.98, min(0.98, value * fade)) * 32767)
    return out


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Synthesise a test sting with a known hit time.")
    parser.add_argument("-o", "--out", type=Path, required=True)
    parser.add_argument("--hit", type=float, default=1.2)
    parser.add_argument("--tail", type=float, default=1.3)
    args = parser.parse_args(argv)
    samples = sting(args.hit, args.tail)
    if sys.byteorder == "big":
        samples.byteswap()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(args.out), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(RATE)
        handle.writeframes(samples.tobytes())
    print(f"wrote {args.out}: hit at {args.hit} s, {len(samples) / RATE:.2f} s long")
    return 0


if __name__ == "__main__":
    sys.exit(main())
