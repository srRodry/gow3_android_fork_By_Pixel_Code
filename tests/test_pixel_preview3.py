"""Run the actual launcher switch policy and exercise AHB FIFO choices."""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

class Preview3Tests(unittest.TestCase):
    def test_snapdragon_runner_gates_diagnostics_and_allocator(self):
        runner = (ROOT/'tools/android/bionic/run-bionic.sh').read_text()
        policy = runner.split('# Deep diagnostics are opt-in.',1)[1].split('# R7 forensic probe:',1)[0]
        policy = policy[policy.index('\n') + 1:]
        script = '''set -eu
setting() { case "$1" in frame_stats) echo "$diag" ;; pixel_vma_128) echo "$vma" ;; esac; }
''' + policy + '''
printf '%s,%s,%s,%s' "${GOW3_FRAME_STATS-unset}" "${GOW3_PERF_DIAG-unset}" "${GOW3_GPU_PROFILE-unset}" "${GOW3_PIXEL_VMA_128-unset}"
'''
        for diag, vma, mode, flags in (
            ('', '', 'game', 'unset,unset,0,unset'),
            ('0', '1', 'game', 'unset,unset,0,1'),
            ('1', '0', 'game', '1,1,unset,unset'),
            ('0', '1', 'aot-compile', 'unset,unset,0,unset'),
        ):
            env = dict(diag=diag, vma=vma, mode=mode)
            self.assertEqual(subprocess.check_output(['bash','-c',script],env=env,text=True).splitlines()[-1], flags)

    @unittest.skipUnless(shutil.which('c++'), 'C++ compiler unavailable')
    def test_fifo_not_reset_by_game_vsync(self):
        source = (ROOT/'gpu/shadps4/video_core/renderer_vulkan/vk_swapchain_ahb.cpp').read_text()
        fifo = source[source.index('bool Swapchain::WantsFifo()'):source.index('Swapchain::~Swapchain()')]
        switch = source[source.index('void Swapchain::SetFrameGeneration'):source.index('void Swapchain::Recreate')]
        fixture = r'''
#include <atomic>
#include <cassert>
using u32 = unsigned;
struct Gow3Settings {
    std::atomic<bool> vsync{false};
    static Gow3Settings& Get() { static Gow3Settings settings; return settings; }
};
struct Client {
    bool fifo = false;
    bool Connected() const { return true; }
    bool SetFifo(bool requested) { fifo = requested; return true; }
};
struct Window { u32 GetWidth() { return 1280; } u32 GetHeight() { return 720; } };
u32 BufferCount(u32 mult) { return mult >= 2 ? mult+3 : 3; }
struct Swapchain {
    Client client;
    Window window;
    u32 active_framegen_multiplier=0, image_count=3, width=1280, height=720;
    bool WantsFifo() const;
    void UpdateVsync();
    void SetFrameGeneration(u32 multiplier);
    void PeerGone() { assert(false); }
    void Recreate(u32,u32) {}
};
''' + fifo + switch + r'''
int main() {
    Swapchain swap;
    swap.UpdateVsync();
    assert(!swap.client.fifo && swap.image_count == 3);
    swap.SetFrameGeneration(2);
    swap.UpdateVsync();
    assert(swap.client.fifo && swap.image_count == 5);
    swap.SetFrameGeneration(0);
    swap.UpdateVsync();
    assert(!swap.client.fifo && swap.image_count == 3);
    Gow3Settings::Get().vsync = true;
    swap.UpdateVsync();
    assert(swap.client.fifo);
}
'''
        with tempfile.TemporaryDirectory() as tmp:
            exe = Path(tmp)/'fifo'
            subprocess.run(['c++','-std=c++20','-Wall','-Wextra','-Werror','-x','c++','-','-o',str(exe)],input=fixture,text=True,check=True)
            subprocess.run([exe],check=True)
