import contextlib
import importlib.util
import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import launch_env
import patches

TOKEN = '9740568c-c1fa-4ace-8150-408e19fae019'
MALI_PATH = ROOT / 'tools/android/bionic/release_mali/launch_env.py'


class EdgeHotfixTests(unittest.TestCase):
    def launch(self, applied=True, fps='30', token=TOKEN, path='snapdragon'):
        env = {'GOW3_ANDROID_PORT': '1', 'GOW3_BIONIC_RUNNER': '/run-bionic.sh'}
        log = io.StringIO()
        report = dict(applied=['Resolution Patch - 720p'] if applied else [], skipped=[],
                      dmem_mb=7104, vblank_hz=60, android_native_resolution=None)
        if path == 'mali':
            mali = importlib.util.spec_from_file_location('launch_env_mali', MALI_PATH)
            module = importlib.util.module_from_spec(mali)
            mali.loader.exec_module(module)
        else:
            module = launch_env
        identity = dict(title_id='CUSA01623', app_version='01.02', eboot_sha256='test',
                        eboot_matches=True, reason='validated')
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stderr(log), \
                patch.object(patches, 'patch_profile_status', return_value=identity), \
                patch.object(patches, 'generate_regional_patches', return_value=report), \
                patch.object(patches, 'game_profile_for', return_value=None):
            root = Path(tmp)
            config = root / 'gow3.ini'
            config.write_text(f'pixel_edge30={token}\nfps_limit={fps}\nrender_resolution=720p\nupscaler=off\n')
            result = module.derive(root, config, root / 'state.json', env, root)
        return result['updates'], log.getvalue()

    def test_confirmation_gated_by_patch_and_target(self):
        updates, log = self.launch()
        self.assertIn(f'profile={TOKEN} patch720p=applied target=30', log)
        self.assertEqual(updates['GOW3_COPY_GPU_BUFFERS'], '1')
        for options in ({'applied': False}, {'fps': '60'}, {'token': ''}):
            updates, log = self.launch(**options)
            self.assertNotIn('patch720p=applied', log)
            self.assertNotIn('GOW3_COPY_GPU_BUFFERS', updates)

    def test_mali_confirms_profile_but_keeps_original_gpu_path(self):
        updates, log = self.launch(path='mali')
        self.assertIn('patch720p=applied', log)
        self.assertNotIn('GOW3_COPY_GPU_BUFFERS', updates)

    def test_gpu_snapshot_survives_guest_reusing_its_memory(self):
        import shutil
        import subprocess

        compiler = shutil.which('c++')
        if not compiler:
            self.skipTest('C++ compiler unavailable')
        source = (ROOT / 'gpu/shadps4/video_core/amdgpu/liverpool.cpp').read_text()
        rebind = source.split('const bool owns_commands = !snapshot.empty();', 1)[1].split('FIBER_ENTER', 1)[0]
        take = source.split('std::vector<u32> snapshot;\n    auto scan_dcb = dcb;', 1)[1].split('// The copy for', 1)[0]
        fixture = r'''
#include <cassert>
#include <coroutine>
#include <cstdint>
#include <span>
#include <utility>
#include <vector>
using u32 = uint32_t;
struct Task {
    struct promise_type {
        Task get_return_object() { return {std::coroutine_handle<promise_type>::from_promise(*this)}; }
        std::suspend_always initial_suspend() { return {}; }
        std::suspend_always final_suspend() noexcept { return {}; }
        void unhandled_exception() { assert(false); }
        void return_void() {}
    };
    std::coroutine_handle<promise_type> co;
    ~Task() { co.destroy(); }
};
Task consume(std::span<const u32> dcb, std::span<const u32> ccb, std::vector<u32> snapshot) {
    const bool owns_commands = !snapshot.empty();
''' + rebind + r'''
    assert(owns_commands);
    assert(dcb.size() == 2 && dcb[0] == 0xc0001000 && dcb[1] == 42);
    co_await std::suspend_always{};
    assert(ccb.size() == 1 && ccb[0] == 43);
}
namespace EmulatorSettings { bool IsCopyGpuBuffers() { return true; } }
Task enqueue(std::span<const u32> dcb, std::span<const u32> ccb) {
    std::vector<u32> snapshot;
    auto scan_dcb = dcb;
''' + take.replace('EmulatorSettings.IsCopyGpuBuffers()', 'EmulatorSettings::IsCopyGpuBuffers()') + r'''
    assert(scan_dcb.data() != dcb.data());
    return consume(dcb, ccb, std::move(snapshot));
}
int main() {
    u32 dcb[] = {0xc0001000, 42};
    u32 ccb[] = {43};
    auto task = enqueue(dcb, ccb);
    dcb[0] = 0;
    task.co.resume();
    ccb[0] = 0;
    task.co.resume();
    assert(task.co.done());
}
'''
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / 'snapshot'
            subprocess.run([compiler, '-std=c++20', '-Wall', '-Wextra', '-Werror',
                            '-x', 'c++', '-o', str(output), '-'], text=True, input=fixture, check=True)
            subprocess.run([str(output)], check=True)


class LeanProfileTests(unittest.TestCase):
    """Beta Lean profile confirmation, mirroring the Edge 30 hotfix tests above."""

    def launch(self, applied=True, resolution='360p', token=TOKEN, path='snapdragon'):
        env = {'GOW3_ANDROID_PORT': '1', 'GOW3_BIONIC_RUNNER': '/run-bionic.sh'}
        log = io.StringIO()
        report = dict(applied=['Disable Dynamic Shadows'] if applied else [], skipped=[],
                      dmem_mb=7104, vblank_hz=60, android_native_resolution=None)
        if path == 'mali':
            mali = importlib.util.spec_from_file_location('launch_env_mali', MALI_PATH)
            module = importlib.util.module_from_spec(mali)
            mali.loader.exec_module(module)
        else:
            module = launch_env
        # The 360p render is a direct patch resolution: derive() only keeps it
        # when the eboot matches a verified executable, like on the real device
        # (CUSA01623 1.02). A fake sha falls back to 'native' render.
        identity = dict(title_id='CUSA01623', app_version='01.02',
                        eboot_sha256=patches.CUSA01715_0102_ANDROID_SHA,
                        eboot_matches=True, reason='validated')
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stderr(log), \
                patch.object(patches, 'patch_profile_status', return_value=identity), \
                patch.object(patches, 'generate_regional_patches', return_value=report), \
                patch.object(patches, 'game_profile_for', return_value=None):
            root = Path(tmp)
            config = root / 'gow3.ini'
            config.write_text(f'pixel_lean={token}\nrender_resolution={resolution}\n'
                              'disable_dynamic_shadows=1\nfps_limit=60\nupscaler=off\n')
            result = module.derive(root, config, root / 'state.json', env, root)
        return result['updates'], log.getvalue()

    def test_confirmation_gated_by_render_and_shadows(self):
        _, log = self.launch()
        self.assertIn(f'profile={TOKEN} render360p=applied shadows=off', log)
        _, log = self.launch(applied=False)
        self.assertNotIn('shadows=off', log)
        _, log = self.launch(resolution='720p')
        self.assertNotIn('render360p=applied', log)
        _, log = self.launch(token='')
        self.assertNotIn('PIXEL_LEAN', log)

    def test_mali_confirms_lean_profile(self):
        _, log = self.launch(path='mali')
        self.assertIn(f'profile={TOKEN} render360p=applied shadows=off', log)
