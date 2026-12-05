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

    def test_release_fence_poll_distinguishes_error_from_signal(self):
        source = (SHAD / "video_core/renderer_vulkan/vk_swapchain_ahb.cpp").read_text()
        wait = source[source.index("int WaitSyncFile("):source.index("} // namespace")]
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "test.cpp"
            src.write_text(r'''
#include <cassert>
#include <cerrno>
#include <poll.h>
#include <unistd.h>
''' + wait + r'''
int main() {
    int fd[2];
    assert(pipe(fd) == 0);
    assert(WaitSyncFile(fd[0], 0) == 0);
    assert(write(fd[1], "x", 1) == 1);
    assert(WaitSyncFile(fd[0], 0) == 1);
    assert(close(fd[1]) == 0);
    assert(WaitSyncFile(fd[0], 0) < 0);
    assert(close(fd[0]) == 0);
    assert(WaitSyncFile(fd[0], 0) < 0);
}
''')
            self.compile_and_run(src)

    def test_shader_cache_preserves_legacy_and_reuses_scoped_profile(self):
        source = (SHAD / "video_core/renderer_vulkan/vk_pipeline_serialization.cpp").read_text()
        check = source[source.index("bool PipelineCache::CheckCacheProfile()"):
                       source.index("void PipelineCache::WarmUp(")]
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "test.cpp"
            src.write_text(r'''
#include <cassert>
#include <cstring>
#include <map>
#include <string>
#include <vector>
#include "shader_recompiler/profile.h"
#define LOG_INFO(...)
#define LOG_WARNING(...)
struct {
    bool IsPipelineCacheEnabled() const { return true; }
} EmulatorSettings;
namespace fmt {
std::string format(const char*, u64 hash) { return "profile-" + std::to_string(hash); }
}
u64 XXH3_64bits(const void* data, size_t len) {
    const auto* bytes = static_cast<const u8*>(data);
    u64 hash = 0;
    for (size_t i = 0; i < len; ++i) hash = 31 * hash + bytes[i];
    return hash;
}
namespace Storage {
enum class BlobType { ShaderProfile };
struct DataBase {
    static DataBase& Instance() { static DataBase db; return db; }
    void Open(std::string name = {}) {
        assert(!opened);
        opened = true;
        selected = std::move(name);
    }
    void Close() { opened = false; }
    bool IsOpened() const { return opened; }
    bool ConcurrentReads() const { return true; }
    bool Clear() { entries[selected].clear(); return true; }
    void FinishPreload() {}
    void Load(BlobType, const char*, std::vector<u8>& result) { result = entries[selected]; }
    bool Save(BlobType, const char*, std::vector<u8> data) {
        if (fail_write) return false;
        entries[selected] = std::move(data);
        return true;
    }
    bool opened = false;
    bool fail_write = false;
    std::string selected;
    std::map<std::string, std::vector<u8>> entries;
};
}
struct PipelineCache {
    Shader::Profile profile;
    bool CheckCacheProfile();
};
''' + check + r'''
int main() {
    auto& db = Storage::DataBase::Instance();
    PipelineCache a{};
    PipelineCache b{};
    b.profile.supports_shader_stencil_export = true;
    assert(a.profile.CacheKeyFields() != b.profile.CacheKeyFields());

    auto& legacy = db.entries[""];
    legacy.resize(sizeof(a.profile));
    std::memcpy(legacy.data(), &a.profile, sizeof(a.profile));
    const auto legacy_before = legacy;
    assert(a.CheckCacheProfile() && db.selected.empty());
    db.Close();
    assert(!b.CheckCacheProfile() && !db.selected.empty());
    const auto b_key = db.selected;
    assert(legacy == legacy_before);
    db.Close();
    assert(a.CheckCacheProfile() && db.selected.empty());
    db.Close();
    assert(b.CheckCacheProfile() && db.selected == b_key);
    db.Close();

    db.entries[b_key] = {0};
    db.fail_write = true;
    assert(!b.CheckCacheProfile());
    assert(!db.IsOpened() && legacy == legacy_before);
    db.fail_write = false;
    assert(!b.CheckCacheProfile() && db.IsOpened());
    db.Close();
    assert(b.CheckCacheProfile() && db.selected == b_key);
}
''')
            self.compile_and_run(src)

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
