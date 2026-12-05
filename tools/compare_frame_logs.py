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
GPU = re.compile(r"GPU profile: ([0-9.]+) ms/frame over \d+ frames")
READBACK = re.compile(r"Readback profile: queued (\d+), completed \d+, demand/budget waits (\d+), "
                      r"canceled \d+, pending [0-9.]+ MiB, peak ([0-9.]+) MiB")
STAGES = ("readback", "GPU ticks", "recorder", "host copies", "shader/pipeline", "GC")


def summarize(path, skip):
    windows, stalls, gpu, readbacks = [], [], [], []
    latest = None
    with path.open(errors="replace") as log:
        for line in log:
            if match := GPU.search(line):
                gpu.append(float(match[1]))
            elif match := READBACK.search(line):
                readbacks.append(tuple(map(float, match.groups())))
            elif match := FRAME.search(line):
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
        "gpu": gpu[skip:],
        "readbacks": readbacks[skip:],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--skip-windows", type=int, default=1, help="discard startup windows per log")
    parser.add_argument("--target-fps", type=int, default=30)
    args = parser.parse_args()
    if args.target_fps <= 0:
        parser.error("--target-fps must be positive")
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
        if run["gpu"]:
            gpu_ms = median(run["gpu"])
            budget = 1000 / args.target_fps
            print(f"  GPU profile ({len(run['gpu'])} windows): {gpu_ms:.2f} ms/frame, "
                  f"{budget - gpu_ms:+.2f} ms vs {args.target_fps} FPS budget")
        if run["readbacks"]:
            print(f"  Readbacks ({len(run['readbacks'])} windows): "
                  f"median {median(row[1] for row in run['readbacks']):.1f} demand/budget waits/window, "
                  f"peak {max(row[2] for row in run['readbacks']):.2f} MiB")
        if run["leaders"]:
            counts = ", ".join(f"{name}={count}" for name, count in run["leaders"].most_common())
            print(f"  Largest reported component per logged stall: {counts}")
    print(f"candidate - baseline: {b['fps'] - a['fps']:+.2f} FPS, "
          f"{b['p99_ms'] - a['p99_ms']:+.2f} ms p99 (median of window p99s)")


if __name__ == "__main__":
    main()
