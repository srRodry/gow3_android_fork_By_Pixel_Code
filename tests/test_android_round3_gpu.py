"""Host execution of the actual deferred-ops code with a fake timeline."""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VULKAN = ROOT / 'gpu/shadps4/video_core/renderer_vulkan'


class Round3GpuTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which('c++'), 'C++ compiler unavailable')
    def test_deferred_callbacks_wait_for_submitted_and_completed_ticks(self):
        source = (VULKAN / 'vk_scheduler.cpp').read_text()
        pop = source[source.index('void Scheduler::PopPendingOperations()'):
                     source.index('void Scheduler::AllocateWorkerCommandBuffers()')]
        header = (VULKAN / 'vk_scheduler.h').read_text()
        defer = header[header.index('    void DeferOperation('):
                       header.index('    /// Defers an operation', header.index('    void DeferOperation('))]
        fixture = r'''
#include <atomic>
#include <cassert>
#include <cstdint>
#include <functional>
#include <mutex>
#include <queue>
#include <vector>
using u64 = std::uint64_t;
namespace Common { template<class T> using UniqueFunction = std::function<T()>; }
namespace Gow3Toggle {
enum { PendingPollLimit };
bool Disabled(int) { return false; }
}
struct Scheduler {
    struct PendingOp {
        Common::UniqueFunction<void> callback;
        u64 gpu_tick;
    };
    struct Semaphore {
        u64 progress{}, known{}, refreshes{};
        bool IsFree(u64 tick) const { return known >= tick; }
        void Refresh() { known = progress; ++refreshes; }
    } work_semaphore;
    std::recursive_mutex pending_ops_mutex;
    std::queue<PendingOp> pending_ops;
    std::atomic<u64> pending_front_tick{0};
    u64 pending_polls{}, current{1};
    u64 CurrentTick() const { return current; }
    void PopPendingOperations();
''' + defer + '};\n' + pop + r'''
int main() {
    Scheduler s;
    std::vector<int> calls;
    s.PopPendingOperations();
    s.DeferOperation([&] {
        calls.push_back(1);
        s.DeferOperation([&] { calls.push_back(3); });
    });
    s.DeferOperation([&] { calls.push_back(2); });
    for (int i = 0; i < 100; ++i) s.PopPendingOperations();
    assert(calls.empty() && s.work_semaphore.refreshes == 0);
    s.current = 2;
    for (int i = 0; i < 64; ++i) s.PopPendingOperations();
    assert(calls.empty() && s.work_semaphore.refreshes == 2);
    s.work_semaphore.progress = 1;
    for (int i = 0; i < 32; ++i) s.PopPendingOperations();
    assert((calls == std::vector<int>{1, 2}));
    assert(s.pending_front_tick.load() == 2);
    for (int i = 0; i < 100; ++i) s.PopPendingOperations();
    assert(s.work_semaphore.refreshes == 3);
    s.current = 3;
    s.work_semaphore.known = 2;
    s.PopPendingOperations();
    assert((calls == std::vector<int>{1, 2, 3}));
    assert(s.pending_front_tick.load() == 0);
}
'''
        with tempfile.TemporaryDirectory() as d:
            cpp = Path(d) / 'scheduler-test.cpp'
            exe = Path(d) / 'scheduler-test'
            cpp.write_text(fixture)
            subprocess.run(['c++', '-std=c++20', '-Wall', '-Wextra', '-Werror', str(cpp),
                            '-o', str(exe)], check=True)
            subprocess.run([str(exe)], check=True)

    def test_image_diagnostics_do_not_change_allocator_policy_or_format(self):
        instance = (VULKAN / 'vk_instance.cpp').read_text()
        image = (VULKAN.parent / 'texture_cache/image.cpp').read_text()
        self.assertIn('.pDeviceMemoryCallbacks = Gow3Stats::enabled ?', instance)
        self.assertIn('VMA_ALLOCATION_CREATE_WITHIN_BUDGET_BIT', image)
        self.assertIn('if (instance.WantsImageDebugLabels())', image)
        self.assertIn('Gow3Stats::Timer allocation_timer{Gow3Stats::t_vma_image}', image)


if __name__ == '__main__':
    unittest.main()
