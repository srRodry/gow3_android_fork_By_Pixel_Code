"""Keep the optional Edge 30 settings wired to the existing Android launch path."""
import re
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tests.test_android_eboot_resolution import HASH, ROOT, launch_env, patches


class Edge30ProfileTests(unittest.TestCase):
    def setUp(self):
        root = ROOT / 'android-launcher/app/src/main/java/com/gow3/android'
        profile = (root / 'data/Edge30Profile.kt').read_text()
        self.settings = dict(re.findall(r'"([^"]+)" to "([^"]+)"', profile))
        self.home = (root / 'feature/home/HomeScreen.kt').read_text()

    def plan(self, diagnostics, env, valid=True):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            ini = folder / 'gow3.ini'
            ini.write_text(''.join(f'{key}={value}\n' for key, value in self.settings.items())
                           + f'frame_stats={diagnostics}\n')
            identity = {'title_id': 'CUSA01715', 'app_version': '01.02',
                        'eboot_sha256': HASH if valid else '0' * 64, 'eboot_matches': valid,
                        'reason': 'validated' if valid else 'unsupported-eboot'}
            with patch.object(patches, 'patch_profile_status', return_value=identity):
                return launch_env.derive(folder, ini, folder / 'state.json', env)

    def test_profile_is_explicit_and_does_not_override_driver(self):
        self.assertEqual(self.settings, {'render_resolution': '720p', 'engine_fps': '60',
                                         'fps_limit': '30', 'vsync': '1', 'frames_queued': '2'})
        self.assertIn('if (isBionic)', self.home)
        self.assertIn('if (saveAll(Edge30Profile.settings))', self.home)

    def test_verified_game_uses_existing_720p_patch_and_no_high_fps_patch(self):
        plan = self.plan('0', {'GOW3_ANDROID_PORT': '1'})
        self.assertIn('Resolution Patch - 720p', plan['patch_names'])
        self.assertNotIn('Resolution Patch - 480p', plan['patch_names'])
        self.assertFalse(any(x.startswith('Frame Rate Patch') for x in plan['patch_names']))
        self.assertNotIn('GOW3_FRAME_STATS', plan['updates'])

    def test_unknown_game_is_not_patched_by_profile(self):
        plan = self.plan('0', {'GOW3_ANDROID_PORT': '1'}, valid=False)
        self.assertNotIn('Resolution Patch - 720p', plan['patch_names'])
        self.assertNotIn('GOW3_PATCH_INPUT_RES', plan['updates'])

    def test_diagnostics_are_android_opt_in_and_respect_environment(self):
        self.assertEqual(self.plan('1', {'GOW3_ANDROID_PORT': '1'})['updates']['GOW3_FRAME_STATS'], '1')
        self.assertNotIn('GOW3_FRAME_STATS', self.plan('1', {})['updates'])
        self.assertNotIn('GOW3_FRAME_STATS', self.plan('1', {'GOW3_ANDROID_PORT': '1',
                                                           'GOW3_FRAME_STATS': '0'})['updates'])


if __name__ == '__main__':
    unittest.main()
