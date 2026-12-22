#!/usr/bin/env python3
"""Inject defects into temporary copies of the Q15 FIR and record which test fails.

The working tree is never changed. A mutant that does not compile is INVALID and
is left out of the score. An unmodified copy must pass first.
"""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
KERNEL = "dsp_core/include/dsp_core/fixed_fir.hpp"

# id, original, mutated, expected effect
MUTANTS = (
    ("CPP1", "-((-sum + 16384) / 32768)", "-((-sum + 16383) / 32768)", "negative ties round toward zero"),
    ("CPP2", "std::clamp<std::int64_t>(rounded, -32768, 32767)", "rounded", "overflow wraps instead of saturating"),
    ("CPP3", "std::int64_t sum = 0;", "std::int32_t sum = 0;", "the accumulator wraps above 2^31"),
    ("CPP4", "std::min(n + 1, taps.size())", "std::min(n, taps.size())", "the newest tap is skipped at the start"),
    ("CPP5", "n >= input.size() ? n - input.size() + 1 : 0", "n >= input.size() ? n - input.size() + 2 : 0",
     "the tail loses one product"),
)


def execute(command):
    done = subprocess.run(command, capture_output=True, text=True, timeout=600)
    return done.returncode, done.stdout + done.stderr


def attempt(work, name, change, options):
    """Return (built, failed tests, executed tests, end of the log)."""
    copy = work / name
    files = subprocess.check_output(["git", "-C", str(ROOT), "ls-files", "-z"], text=True).split("\0")[:-1]
    for item in files:
        (copy / item).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / item, copy / item)
    if change:
        text = (copy / KERNEL).read_bytes().decode()
        if text.count(change[0]) != 1:
            raise SystemExit(f"{name}: expected one occurrence of {change[0]!r}")
        (copy / KERNEL).write_bytes(text.replace(*change).encode())
    build = str(copy / "build")
    for command in (["cmake", "-S", str(copy), "-B", build, "-DBUILD_TESTING=ON", "-DDSP_BUILD_DEMOS=OFF",
                     "-DDSP_BUILD_BENCHMARKS=OFF", *options],
                    ["cmake", "--build", build, "--config", "Release", "--target", "dsp_core_tests"]):
        code, log = execute(command)
        if code:
            return False, [], 0, log[-800:]
    _, log = execute(["ctest", "--test-dir", build, "-C", "Release", "--timeout", "120", "-R", "FixedFir|FirProfiles"])
    results = dict(re.findall(r"Test +#\d+: (\S+) \.+ *\**(\w+)", log))
    if not results:
        raise SystemExit(f"{name}: no tests were executed\n{log[-800:]}")
    return True, sorted(k for k, v in results.items() if v != "Passed"), len(results), log[-800:]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--output", type=Path, help="write the results as JSON")
    parser.add_argument("--jobs", type=int, default=3)
    parser.add_argument("--cmake-option", action="append", default=[], help="passed to every configuration")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="fixed-fir-mutation-") as temporary, ThreadPoolExecutor(args.jobs) as pool:
        work = Path(temporary)
        built, failed, total, log = attempt(work, "control", None, args.cmake_option)
        if not built or failed:
            raise SystemExit(f"unmodified copy: failed {failed}\n{log}")
        print(f"control: {total} tests pass")

        def one(mutant):
            name, original, mutated, effect = mutant
            built, failed, _, _ = attempt(work, name, (original, mutated), args.cmake_option)
            return {"id": name, "file": KERNEL, "original": original, "mutated": mutated, "expected_effect": effect,
                    "status": "INVALID" if not built else "KILLED" if failed else "SURVIVED", "failed_tests": failed}

        report = list(pool.map(one, MUTANTS))
    for row in report:
        print(f"{row['id']}: {row['status']} by {', '.join(row['failed_tests']) or '-'} ({row['expected_effect']})")
    executed = [r for r in report if r["status"] != "INVALID"]
    killed = sum(r["status"] == "KILLED" for r in executed)
    print(f"score {killed}/{len(executed)} executed mutants, {len(report) - len(executed)} invalid")
    if args.output:
        args.output.write_text(json.dumps({"control_tests": total, "executed": len(executed), "killed": killed,
                                           "mutants": report}, indent=1) + "\n", encoding="utf-8", newline="\n")
    if killed != len(report):
        raise SystemExit("a mutant survived or did not compile")


if __name__ == "__main__":
    main()
