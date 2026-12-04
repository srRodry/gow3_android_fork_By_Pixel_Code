import json
import tempfile
import unittest
from pathlib import Path

from tools.perf.gow3_edge_report import latest_present, summarize


class EdgeReportTest(unittest.TestCase):
    def test_presentation_restart_drops_old_fifo_values(self):
        def sample(received, hz, fifo):
            return f"FPS_PACING target=30 display_hz={hz} buffers=3 fifo={fifo} received={received}\n"
        frames = sample(300,60,1) + sample(600,60,1) + sample(120,90,0) + sample(240,60,0)
        self.assertEqual(latest_present(frames),
                         dict(display_hz=[60,90], fifo_seen=[0], present_samples=2))

    def test_real_fps_never_uses_compositor_counts(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            (p/'patch_status.json').write_text(json.dumps({'applied':['Resolution Patch - 720p']}))
            (p/'android-present-pacing.log').write_text(
                'FPS_PACING target=30 display_hz=60 buffers=5 fifo=1 received=300\n')
            (p/'android-game.log').write_text(
                'FPS policy: videoout_limit=30\n'
                'Pixel Vulkan: preferred_heap_block_mib=0 (0=driver default)\n'
                'Frame stats: 29.7 FPS, worst frame 133.5 ms\n'
                'Frame pacing: median 33.3 ms, 3/149 over 34 ms\n'
                'Frame stats: 20.1 FPS, worst frame 166.7 ms\n'
                'Frame pacing: median 33.3 ms, 32/101 over 34 ms\n'
                'Vulkan image allocation 150.0 ms; 1 new memory blocks (128.0 MiB)\n')
            r = summarize(p)
            self.assertEqual(r['mean_real_fps'],24.9)
            self.assertEqual(r['windows_near_target'],1)
            self.assertEqual(r['worst_frame_ms'],166.7)
            self.assertEqual(r['over_34ms'],[35,250])
            self.assertEqual(r['slowest_vk_alloc_ms_mib'],(150,128))
            self.assertIsNone(r['real_fps_first_last_minute'])
            self.assertEqual(r['fifo_seen'],[1])
            self.assertEqual(r['preferred_vk_block_mib'],'0')
            self.assertTrue(r['720p_patch'])
            self.assertFalse(r['msaa_1x_patch'])

    def test_missing_stats_do_not_become_zero_fps(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            (p/'android-game.log').write_text('Pixel diagnostics: off\n')
            r = summarize(p)
            self.assertEqual(r['windows_5s'],0)
            self.assertIsNone(r['mean_real_fps'])
            self.assertIsNone(r['over_34ms'])
            self.assertIsNone(r['720p_patch'])
