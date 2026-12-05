"""Run host checks for frame cadence, cache shutdown and readback pressure."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SHAD = ROOT / "gpu/shadps4"


@unittest.skipUnless(shutil.which("c++"), "C++ compiler required")
class StallFixTests(unittest.TestCase):
    def compile_and_run(self, source):
        with tempfile.TemporaryDirectory() as tmp:
            binary = Path(tmp) / "test"
            subprocess.run(
                ["c++", "-std=c++20", "-Wall", "-Wextra", "-Werror", "-pthread",
                 "-I", str(SHAD), str(source), "-o", str(binary)],
                check=True,
            )
            subprocess.run([str(binary)], check=True, timeout=10)

    def test_readback_limit_and_warmup(self):
        for name in ("test_readback_queue.cpp", "test_warmup_inbox.cpp"):
            with self.subTest(name=name):
                self.compile_and_run(ROOT / "tests" / name)

    def test_vblank_count_and_pipeline_io_shutdown(self):
        cache = (SHAD / "video_core/cache_storage.cpp").read_text()
        worker = cache[cache.index("void ProcessIO("):cache.index("constexpr std::string GetBlob")]
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "test.cpp"
            src.write_text(r'''
#include <cassert>
#include <condition_variable>
#include <future>
#include <mutex>
#include <queue>
#include <vector>
#include "common/polyfill_thread.h"
#include "core/libraries/videoout/frame_pacing.h"
namespace Common { void SetCurrentThreadName(const char*) {} }
std::mutex m_request;
std::condition_variable_any request_cv;
std::queue<std::packaged_task<void()>> req_queue;
''' + worker + r'''
int main() {
    using namespace Libraries::VideoOut;
    static_assert(FlipVblankInterval(60, 30) == 2);
    static_assert(FlipVblankInterval(90, 30) == 3);
    static_assert(FlipVblankInterval(60, 0) == 0);
    static_assert(FlipVblankInterval(60, 120) == 0);
    static_assert(FlipVblankInterval(60, 24) == 0);
    static_assert(CountedFlipSlot(2, false, 10, 10));
    static_assert(!CountedFlipSlot(2, true, 10, 11));
    static_assert(CountedFlipSlot(2, true, 10, 12));
    std::vector<int> writes;
    for (int i = 0; i < 128; ++i) {
        req_queue.emplace([&, i] { writes.push_back(i); });
    }
    std::stop_source stop;
    stop.request_stop();
    ProcessIO(stop.get_token());
    assert(req_queue.empty());
    assert(writes.size() == 128);
    for (int i = 0; i < 128; ++i) assert(writes[i] == i);
}
''')
            self.compile_and_run(src)
