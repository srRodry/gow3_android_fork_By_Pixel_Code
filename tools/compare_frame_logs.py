#!/usr/bin/env python3
"""Compare GOW3_FRAME_STATS=1 windows from two runs of the same scene."""
import argparse
from collections import Counter
from pathlib import Path
import re
from statistics import median

FRAME = re.compile(r"Frame stats: ([0-9.]+) FPS, worst frame ([0-9.]+) ms \(vblank (\d+) Hz\)")
PACING = re.compile(r"Frame pacing: median ([0-9.]+) ms, stddev [0-9.]+ ms, p99 ([0-9.]+) ms")
STALL = re.compile(
    r"Stall: ([0-9.]+) ms frame; waits: readback ([0-9.]+) ms, GPU ticks ([0-9.]+) ms, "
    r"recorder ([0-9.]+) ms, host copies ([0-9.]+) ms; \d+ compiles ([0-9.]+) ms; GC ([0-9.]+) ms"
)
STAGES = ("readback", "GPU ticks", "recorder", "host copies", "shader/pipeline", "GC")


def summarize(path, skip):
    windows, stalls = [], []
    latest = None
    with path.open(errors="replace") as log:
        for line in log:
            if match := FRAME.search(line):
                latest = tuple(map(float, match.groups()))
            elif latest is not None and (match := PACING.search(line)):
                windows.append((*latest, *map(float, match.groups()), stalls))
                latest, stalls = None, []
            elif match := STALL.search(line):
                if latest is not None:
                    # A Frame stats line without a pacing line cannot own the next window's stalls.
                    latest, stalls = None, []
                stalls.append(tuple(map(float, match.groups())))
    windows = windows[skip:]
    if not windows:
        raise ValueError(f"{path}: no paired frame/pacing windows after skipping {skip}")
    leaders = Counter()
    for *_, samples in windows:
        for _, *times in samples:
            peak = max(times)
            leaders[STAGES[times.index(peak)] if peak else "unclassified"] += 1
    return {
        "windows": len(windows),
        "hz": {int(w[2]) for w in windows},
        "fps": median(w[0] for w in windows),
        "median_ms": median(w[3] for w in windows),
        "p99_ms": median(w[4] for w in windows),
        "worst_ms": max(w[1] for w in windows),
        "leaders": leaders,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--skip-windows", type=int, default=1, help="discard startup windows per log")
    args = parser.parse_args()
    if args.skip_windows < 0:
        parser.error("--skip-windows must be nonnegative")
    try:
        a, b = (summarize(path, args.skip_windows) for path in (args.baseline, args.candidate))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    if len(a["hz"]) != 1 or a["hz"] != b["hz"]:
        parser.error(f"vblank differs or changes within the samples: {sorted(a['hz'])} / {sorted(b['hz'])}")
    for label, run in (("baseline", a), ("candidate", b)):
        print(f"{label}: {run['windows']} windows at {next(iter(run['hz']))} Hz vblank, "
              f"{run['fps']:.2f} FPS, median {run['median_ms']:.2f} ms, "
              f"p99 {run['p99_ms']:.2f} ms, worst {run['worst_ms']:.2f} ms")
        if run["leaders"]:
            counts = ", ".join(f"{name}={count}" for name, count in run["leaders"].most_common())
            print(f"  Largest reported component per logged stall: {counts}")
    print(f"candidate - baseline: {b['fps'] - a['fps']:+.2f} FPS, "
          f"{b['p99_ms'] - a['p99_ms']:+.2f} ms p99 (median of window p99s)")


if __name__ == "__main__":
    main()
