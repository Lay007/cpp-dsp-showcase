#!/usr/bin/env python3
"""Q1.15 FIR vectors with one exact accumulator and four rounding profiles.

Standard library only. The seven cases of generate_fir_vectors.py are reused,
not redefined, and must reproduce its committed output column.
"""
import argparse
import csv
from fractions import Fraction
import hashlib
import io
import json
import math
from pathlib import Path

import generate_fir_vectors as legacy

VERSION = "1.0.0"
ROOT = Path(__file__).resolve().parents[1] / "verification/vectors/fir_q15_profiles"
PROFILES = {
    "half_away": "nearest, ties away from zero (reference contract)",
    "half_even": "nearest, ties to even",
    "half_up": "nearest, ties toward positive infinity: floor(acc/2^15 + 1/2)",
    "floor": "toward negative infinity: acc >> 15 without a rounding constant",
}
ASYMMETRIC = legacy.CASES["stream"][1]
COURSE = [4096, 12288, 12288, 4096]


def nearest(value):
    """Quantize a real design value; refuse values that libm noise could flip."""
    if abs(value - math.floor(value) - 0.5) < 1e-6:
        raise ValueError(f"{value!r} is too close to a rounding tie")
    return math.floor(value + 0.5)


def lowpass():
    # Same design as embedded-dsp Experiment 001: 31 taps, 6 kHz at 48 kHz,
    # Hamming window, unit DC gain, here quantized to Q1.15.
    raw = []
    for k in range(31):
        t = k - 15
        ideal = 0.25 if t == 0 else math.sin(math.pi * t / 4) / (math.pi * t)
        raw.append(ideal * (0.54 - 0.46 * math.cos(math.pi * k / 15)))
    total = math.fsum(raw)
    return [nearest(v / total * 32768) for v in raw]


def noise(seed, count, divisor=1):
    state, values = seed, []
    for _ in range(count):
        state ^= (state << 13) & 0xFFFFFFFF
        state ^= state >> 17
        state ^= (state << 5) & 0xFFFFFFFF
        values.append(((state >> 16) - 32768) // divisor)
    return values


def tones(count, *parts):
    # Frequencies are in cycles per 48 samples (1 = 1 kHz at 48 kHz).
    return [nearest(32768 * sum(a * math.sin(2 * math.pi * f * n / 48 + 0.1) for a, f in parts))
            for n in range(count)]


def cases():
    """Yield name, seed, coverage, input samples (without tail), taps."""
    for name, (x, h) in legacy.CASES.items():
        yield f"legacy_{name}", None, "existing shared fir_q15 case", x, h
    lp = lowpass()
    yield "impulse", None, "impulse, tap order", [-32768] + [0] * 12 + [32767] + [0] * 5, ASYMMETRIC
    yield "step", None, "step, 31 taps", [0] * 8 + [16384] * 72, lp
    yield "dc_positive", None, "positive DC, 31 taps", [32767] * 64, lp
    yield "dc_negative", None, "negative DC, 31 taps", [-32768] * 64, lp
    yield "tone", None, "single tone, 31 taps", tones(300, (0.5, 1)), lp
    yield "two_tone", None, "two tones, 31 taps", tones(523, (0.4, 1), (0.4, 12)), lp
    for taps, count in ((1, 40), (2, 41), (3, 50), (4, 97), (9, 131), (31, 300), (63, 150), (127, 300)):
        seed = 0x5005000 + taps
        yield (f"random_{taps}", seed, "deterministic random signal and taps",
               noise(seed, count), noise(seed ^ 0xA5A5, taps, max(1, math.isqrt(taps))))
    yield "random_lowpass", 0x5005A31, "random signal, 31 taps", noise(0x5005A31, 300), lp
    yield "alternating", None, "alternating full scale", [32767, -32768] * 40, ASYMMETRIC
    yield ("alternating_rails", None, "alternating full scale onto both rails",
           [32767, -32768] * 20, [32767, -32768] * 4 + [32767])
    yield "saturate_positive", None, "positive saturation", [32767] * 12, [32767] * 4
    yield "saturate_negative", None, "negative saturation", [-32768] * 12, [32767] * 4
    yield ("half_lsb", None, "half-LSB ties of both signs",
           list(range(-40, 41)) + [32767, -32767, 32765, -32765], [16384])
    yield ("half_lsb_near", None, "one accumulator count around a tie",
           [s * v for v in range(1, 24, 2) for s, w in ((1, 1), (-1, 1), (1, -1), (-1, -1))
            for v in (v, w)], [16384, 1])
    yield ("rail_ties", None, "ties exactly at both saturation rails",
           [32767, 32767, 1, 0, 0, -32768, -32768, -1, 0, 0, 32767, 32767, 0, -32768, -32768], [16384] * 3)
    yield ("ties_dense", 0x5005B04, "course taps: one result in eight is a tie",
           noise(0x5005B04, 400), COURSE)
    for taps in (31, 63, 127):
        yield (f"accumulator_max_{taps}", None, f"accumulator stress, +{taps}*2^30",
               [-32768] * (taps + 9), [-32768] * taps)
    yield "accumulator_min_127", None, "accumulator stress, negative end", [32767] * 140, [-32768] * 127
    yield ("cancellation", None, "small result after +63*2^30 partial sum",
           [-32768] * 140, [-32768] * 63 + [32767] * 63 + [1])
    boundary = [0] * 270
    for i, n in enumerate((0, 1, 2, 3, 5, 7, 15, 16, 31, 32, 63, 64, 127, 128, 255, 256)):
        boundary[n] = -32768 if i % 2 else 32767
    yield "block_boundary", None, "events at block boundaries", boundary, ASYMMETRIC
    yield "zero_input", None, "zero input", [0] * 40, lp
    yield "zero_taps", None, "zero coefficients", noise(0x5005C00, 40), [0] * 9
    yield "endpoint", None, "-32768 * -32768", [-32768, 32767, -1, 0, 1, -32768], [-32768]
    yield "short_input", None, "input shorter than the filter", [32767, -32768], lp


def quantize(acc):
    """Round by definition on exact fractions, then saturate."""
    exact = Fraction(acc, 32768)
    low = math.floor(exact)
    rest, half = exact - low, Fraction(1, 2)
    up = rest > half
    tie = rest == half
    values = {
        "half_away": low + (up or (tie and exact > 0)),
        "half_even": low + (up or (tie and low % 2 == 1)),
        "half_up": low + (up or tie),
        "floor": low,
    }
    return {name: max(-32768, min(32767, v)) for name, v in values.items()}, tie


def signed_bits(low, high):
    bits = 1
    while not -(1 << (bits - 1)) <= low <= high < 1 << (bits - 1):
        bits += 1
    return bits


def build():
    files, index = {}, []
    for name, seed, covers, x, h in cases():
        assert all(-32768 <= v <= 32767 for v in x + h), name
        padded = x + [0] * (len(h) - 1)
        acc = [0] * len(padded)
        low = high = 0
        for n in range(len(padded)):
            for k in range(min(n + 1, len(h))):
                acc[n] += h[k] * padded[n - k]
                low, high = min(low, acc[n]), max(high, acc[n])
        rows, ties = [], 0
        for value in acc:
            outputs, tie = quantize(value)
            rows.append(outputs)
            ties += tie
        if name.startswith("legacy_"):
            committed = legacy.ROOT / f"{name[7:]}_expected.csv"
            with committed.open(encoding="ascii", newline="") as stream:
                expected = [int(r["q15"]) for r in csv.DictReader(stream)]
            if expected != [r["half_away"] for r in rows]:
                raise SystemExit(f"{name}: differs from {committed.name}")
        out = io.StringIO()
        out.write("n,tap,x,acc," + ",".join(PROFILES) + "\n")
        for n, (sample, value, row) in enumerate(zip(padded, acc, rows)):
            tap = h[n] if n < len(h) else ""
            out.write(f"{n},{tap},{sample},{value}," + ",".join(str(row[p]) for p in PROFILES) + "\n")
        data = out.getvalue().encode("ascii")
        files[f"{name}.csv"] = data
        index.append({
            "name": name, "covers": covers, "seed": seed,
            "taps": len(h), "inputs": len(x), "outputs": len(padded),
            "ties": ties,
            "saturated": sum(not -32768 <= Fraction(v, 32768) <= 32767 for v in acc),
            "accumulator_bits_final": signed_bits(min(acc + [0]), max(acc + [0])),
            "accumulator_bits_partial": signed_bits(low, high),
            "differs_from_half_away": {p: sum(r[p] != r["half_away"] for r in rows)
                                       for p in PROFILES if p != "half_away"},
            "sha256": hashlib.sha256(data).hexdigest(),
        })
    manifest = {
        "schema": 1, "generator": Path(__file__).name, "generator_version": VERSION,
        "contract": {
            "input": "signed Q1.15", "coefficients": "signed Q1.15, tap[0] multiplies x[n]",
            "accumulator": "exact integer, Q2.30 products", "requantize": "once, after accumulation",
            "saturation": [-32768, 32767], "initial_state": "zero",
            "length": "inputs + taps - 1; x already contains the zero tail",
        },
        "profiles": PROFILES, "cases": index,
    }
    files["manifest.json"] = (json.dumps(manifest, indent=1) + "\n").encode("ascii")
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="fail if committed files are stale")
    args = parser.parse_args()
    files = build()
    if args.check:
        present = {p.name for p in ROOT.iterdir() if p.name != "README.md"} if ROOT.is_dir() else set()
        stale = [n for n in files if n not in present or (ROOT / n).read_bytes() != files[n]]
        stale += sorted(present - set(files))
        if stale:
            raise SystemExit("stale vectors: " + ", ".join(stale))
    else:
        ROOT.mkdir(parents=True, exist_ok=True)
        for name, data in files.items():
            (ROOT / name).write_bytes(data)
    cases_ = json.loads(files["manifest.json"])["cases"]
    print(f"FIR Q15 profile vectors: PASS ({len(cases_)} cases, "
          f"{sum(c['outputs'] for c in cases_)} outputs)")


if __name__ == "__main__":
    main()
