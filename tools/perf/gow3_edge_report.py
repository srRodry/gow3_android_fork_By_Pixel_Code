#!/usr/bin/env python3
"""Summarize Android game logs without counting generated frames as gameplay."""
import argparse
import json
import re
import statistics
from pathlib import Path

FRAME = re.compile(r'^Frame stats: (\d+(?:\.\d+)?) FPS, worst frame (\d+(?:\.\d+)?) ms', re.M)
PACING = re.compile(r'^Frame pacing: .*? (\d+)/(\d+) over 34 ms', re.M)
ALLOC = re.compile(r'Vulkan image allocation ([\d.]+) ms; \d+ new memory blocks \(([\d.]+) MiB\)')
CLOCK = re.compile(r'^UB2_CPU_SAMPLE role=GpuComm .*? limit_khz=(\d+)', re.M)
DISPLAY = re.compile(r'^FPS_PACING .*?display_hz=(\d+) .*?fifo=(\d+) received=(\d+)', re.M)


def first(pattern, text):
    match = re.search(pattern, text, re.M)
    return match[1] if match else None


def latest_present(text):
    samples = []
    for hz, fifo, received in DISPLAY.findall(text):
        hz, fifo, received = map(int, (hz, fifo, received))
        if samples and received < samples[-1][2]:
            samples.clear()
        samples.append((hz, fifo, received))
    # FIFO is a presentation-path signal, not proof on its own of generated frames.
    return {'display_hz': sorted({hz for hz, _, _ in samples}),
            'fifo_seen': sorted({fifo for _, fifo, _ in samples}),
            'present_samples': len(samples)}


def summarize(directory, target=30):
    text = (directory / 'android-game.log').read_text(errors='replace')
    profile_file = directory / 'patch_status.json'
    patches = json.loads(profile_file.read_text())['applied'] if profile_file.is_file() else None
    present_file = directory / 'android-present-pacing.log'
    fps_frames = [(float(a), float(b)) for a, b in FRAME.findall(text)]
    fps = [f for f, _ in fps_frames]
    pacing = [(int(a), int(b)) for a, b in PACING.findall(text)]
    alloc = max(((float(a), float(b)) for a, b in ALLOC.findall(text)), default=None)
    clocks = [int(f) for f in CLOCK.findall(text) if int(f)]
    # Use first/last minute only when both are complete and do not overlap.
    first_last = [round(statistics.mean(w), 2) for w in (fps[:12], fps[-12:])] if len(fps) >= 24 else None
    limits = [statistics.median(w) for w in (clocks[:12], clocks[-12:])] if len(clocks) >= 24 else None
    return {
        'name': directory.name, 'recorded_cap': first(r'videoout_limit=(\d+)', text),
        'windows_5s': len(fps), 'mean_real_fps': round(statistics.mean(fps), 2) if fps else None,
        'worst_window_real_fps': min(fps, default=None),
        'windows_near_target': sum(f >= target - 0.5 for f in fps) if fps else None,
        'worst_frame_ms': max((ms for _, ms in fps_frames), default=None),
        'over_34ms': [sum(a for a, _ in pacing), sum(b for _, b in pacing)]
            if pacing and len(pacing) == len(fps) else None,
        'real_fps_first_last_minute': first_last,
        'gpu_cpu_limit_first_last_ghz': [round(f / 1_000_000, 2) for f in limits] if limits else None,
        'slowest_vk_alloc_ms_mib': alloc,
        'driver_selection': first(r'^Bionic Vulkan selection: (\S+)', text),
        'driver_variant': first(r'^Vulkan: (Turnip .*?); command submission', text),
        'preferred_vk_block_mib': first(r'^Pixel Vulkan: preferred_heap_block_mib=(\d+)', text),
        'output': first(r'^Output size (\d+x\d+)', text),
        'shadows': first(r'^Texture integrity: .*? shadows=(\S+)', text),
        '720p_patch': 'Resolution Patch - 720p' in patches if patches is not None else None,
        'msaa_1x_patch': 'Disable MSAA (1x)' in patches if patches is not None else None,
        **latest_present(present_file.read_text(errors='replace') if present_file.is_file() else ''),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('logs', nargs='+', type=Path, help='Extracted folders with android-game.log')
    parser.add_argument('--target', type=int, default=30)
    args = parser.parse_args()
    reports = [summarize(p, args.target) for p in args.logs]
    keys = ('recorded_cap', 'driver_selection', 'driver_variant', 'preferred_vk_block_mib',
            'output', 'shadows', '720p_patch', 'msaa_1x_patch', 'display_hz', 'fifo_seen')
    print(json.dumps({
        'target': args.target, 'sessions': reports,
        'recorded_setting_differences': [k for k in keys if len({str(r[k]) for r in reports}) > 1],
        'note': 'Match save/route, driver version and starting temperature independently. '
                'Missing lines are unknown. FIFO is not real FPS. CPU frequency is not temperature.',
    }, indent=2))


if __name__ == '__main__':
    main()
