# Changelog

## 3.0.1-beta-lean — Beta Lean (GPU)

Beta experimental focada em reduzir o custo de GPU por frame no Android.
Baseline medida no aparelho: FPS médio **26,6**; GPU **37,27 ms/frame**
(58% das amostras acima do orçamento de 33,3 ms); **446 stalls**
(mediana 50,0 ms; p95 85,0 ms). Detalhes em `docs/BETA_LEAN_0.1.md`.

### O que muda

- **Perfil Beta Lean** (`tools/android/config/gow3-lean-beta.ini`, opt-in):
  render interno 640×360 com saída 720p (FSR 3 Performance como valor-alvo,
  `preset=3`), `frames_queued=1`, sombras dinâmicas desligadas
  (`disable_dynamic_shadows=1`). O perfil default (`gow3-default.ini`)
  está inalterado.
- **Cache de pipelines preservado**: quando o perfil do driver muda, o
  cache incompatível é renomeado para
  `<serial>.incompatible-<hash-do-perfil>` em vez de apagado
  (`gpu/shadps4/video_core/cache_storage.h/.cpp`,
  `renderer_vulkan/vk_pipeline_serialization.cpp`); `Clear()` só como
  fallback. Na baseline, a troca de driver apagou 4.085 arquivos.
- **Nenhuma remoção de código morto** nesta beta: a varredura não encontrou
  código morto comprovado e removível por deleção pura (0 arquivos).

### Não muda (políticas congeladas)

- Patch do jogo **720p** e **MSAA off**: inalterados.
- Política de **30 FPS** (engine 60, `videoout_limit` 30): inalterada.
- `versionName`/`versionCode` do app (`2.1.6-daedalus.4` / `2010604`):
  inalterados — o APK beta se distingue pela tag `v3.0.1-beta-lean` e
  pelo commit, não pela versão exibida no app.

### Riscos conhecidos

- Beta experimental: pode haver regressão de FPS, stalls piores, artefatos
  gráficos ou crashes. Ver `docs/BETA_LEAN_0.1.md` (como voltar ao default
  em 1 passo).
- O APK é o build de desenvolvimento da CI (`android-dev-apk`, assinado com
  chave local de desenvolvimento), não o release assinado com a chave oficial.
- Artefato de CI com retenção de 14 dias: arquivar o APK + `.sha256` após o
  download.

### Como testar

Ver `docs/BETA_LEAN_0.1.md` (plano de teste A/B). Critério de sucesso:
GPU média **< 33,3 ms/frame** (ou queda ≥ 3 ms vs baseline de 37,27 ms)
**e** stalls em nº/p95 menores, sem crash e sem artefato grave, no mesmo
trecho e mesma duração da baseline.

Linux support on top of the upstream Windows-focused port. See `docs/LINUX.md` for the details
and the commits for the exact changes.

## Android

### Added
- **`GET FROM STEAM` 现在是真实的 Steam 下载**。Home 上的 `GET FROM STEAM` 此前只是 stub，
  提示 “Steam downloads are not part of this build”；现移植了 Bloodborne-Android 的真实
  JavaSteam 实现（`android-launcher/app/src/steam/java/ro/cobrabm/fexdroid/SteamDllDialog.java`）：
  QR 扫码或账号密码 + Steam Guard 登录，只从玩家自有的 Lossless Scaling（Steam app 993090）
  Windows depot 下载 `Lossless.dll` 单文件并校验 SHA-1，不保存任何 Steam 凭据。依赖由
  `tools/android/inputs/fetch_steam_libs.sh` 拉取到 `.local-deps/android/steam-libs`，Gradle
  据此在真实实现与降级 stub（`src/steamStub/java`）间切换；缺依赖时仍会明确提示走
  `IMPORT .DLL`。下载成功后 Home 卡片自动刷新。

### Fixed
- **游戏画面比屏幕更大、菜单文字被切掉**。真机上画面宽高都超出屏幕，右侧和底部的 UI 完全看
  不到。原因不在游戏内部分辨率，而在于送显链路上的尺寸不一致：guest 请求 1920×1080 的窗口，
  Xvfb 屏幕是 1280×720，而 display bridge 只做 1:1 裁剪拷贝、既不缩放也不补黑边，于是 1920×1080
  的帧被裁成左上角 1280×720 后再被拉伸铺满。窗口尺寸现在改为**不超过当前显示尺寸**
  （`Gow3Graphics::ResolveWindowSize`）：放得下就保持原样，放不下就退到显示尺寸；显示尺寸查不
  到或非法时回退到原来的 1920×1080 并记录日志。桌面/Linux 在不小于 1920×1080 的显示上行为
  不变。`Xvfb` 启动参数、runtime 契约、bridge 二进制与触控映射均未改动。

## Linux

### Added
- **Native Linux build and run path** (`build.sh` Linux branch + `run.sh`), validated on
  Ubuntu 26.04 (NVIDIA, proprietary driver) and the Steam Deck (AMD Van Gogh, Mesa RADV).
- `scripts/launch_env.py` — one source for the graphics options, patch selection and
  `GOW3_DMEM_MB`/`GOW3_VBLANK_HZ`, shared by `run.py` (Windows) and `run.sh` (Linux).
- `packaging/linux.sh` — a self-contained Linux/Steam Deck package (bundled libraries, `RPATH`,
  no system install) with `start-gow3.sh` (general) and `start-gow3-deck.sh` (writes the
  `packaging/gow3-deck.ini` preset: 720p + engine 60 + FSR 1).
- `Resolution Patch - 800p` — 1280×800. Note the game's projection is 16:9, so this **stretches
  vertically** to fill the Steam Deck's 16:10 panel; 720p letterboxes with the correct aspect.
- `docs/LINUX.md`; CI (build + tests + the Steam Deck package).

### Performance
- **Faster draw recording (stream buffers)** — backported from PR #1 by @Vansh-Bhardwaj. The
  small per-draw stream buffers now live in cached host memory (`VMA_MEMORY_USAGE_AUTO_PREFER_HOST`)
  instead of device-local VRAM written through the PCIe BAR, which dominated the Vulkan recording
  thread on NVIDIA (the PR measured 34.6 → 128.6 FPS median on a laptop NVIDIA GPU). The default
  follows the GPU vendor — `cached` on NVIDIA, `device` (the old placement, safe for AMD UMA /
  Smart Access Memory) on everything else — and `GOW3_STREAM_MEMORY=device|host|cached` overrides.
  Measured **neutral on the Steam Deck** (UMA): `cached` and `device` give the same frame rate and
  GPU power, so AMD keeps `device`.
- **`IT_SET_PREDICATION` no longer drains the pipeline** — also from PR #1. The opcode is still
  unimplemented (ignored), but it is now treated as pipelineable, so God of War III's per-draw
  predication setup stops forcing a queue drain (15–30k drains/s, ~60% of the GPU thread's time).

### Added
- **Real `IT_SET_PREDICATION` emulation** (opt-in, `GOW3_PREDICATION=1`; off by default). Ported
  from shadPS4's `feat/set-predication` (a7medfayek2). Predicated draws are wrapped in
  `VK_EXT_conditional_rendering`; the ZPASS predicate is built on the GPU timeline from per-draw
  occlusion queries reduced by a small compute pass (no CPU wait), and the guest ZPASS counters
  are written back asynchronously. Bool32/Bool64 predicates sample guest memory on the GPU
  timeline. It fails open when the extension is unavailable, and the ZPASS/SetPredication packets
  are routed through the draw pipe so the video core's command producer stays single-threaded.
  **Off by default.** Measured on the Steam Deck (AMD Van Gogh, RADV, 1080p GPU-bound): enabling
  it costs ~23% frame rate (44 vs 57 FPS) at the same scene and the same (max) GPU clock, and
  *lowers* GPU power (14 vs 16 W) — the GPU stalls on the per-draw occlusion queries and the
  query-result copies, and the culling does not pay for it. Enable only to experiment.

### Fixed
- **Startup crash on the NVIDIA proprietary driver** (`Vulkan::Instance::CreateDevice` →
  `vkGetPipelineKeyKHR`). The driver's `vkGetPipelineKeyKHR(device, nullptr, &key)` writes one
  dword past an internal stack buffer and corrupts the caller's saved `rbx` (reproduced with
  595.91.07). Whether that crashes depends on register allocation — the CI build happened to keep
  `this` in `rbx` and crashed, while a local build kept it in `r12` and survived. The port now
  skips the pipeline-binary global-key request on the NVIDIA proprietary driver and falls back to
  normal compilation; set `GOW3_PIPELINE_BINARY_GLOBAL_KEY=1` to force it (Mesa/AMD keeps the
  disk cache).
- **Frame limit hung the game.** With `fps_limit` set to anything but `0`, the game black-screened
  at startup (GPU idle, guest polling, no crash). The present thread's sub-vblank flip path
  (`immediate_flips`) is now used only when the limit **exceeds** the vblank rate; at or below it
  the outer vblank-paced flip already satisfies the limit. `fps_limit=30/60/120/0` all boot.
- **Corrupted textures and flicker** — `run.sh` now applies `GOW3_UPSCALER=none` and
  `GOW3_READBACK_LINEAR=1`, like `run.py`.
- **Fault while building the heaps** — `run.sh` now derives `GOW3_DMEM_MB` from the selected
  patches (the pool was smaller than the game's allocations).
- `src/actor_hook.h` — C11 `_Static_assert` in a header shared with C++ (GCC rejects it in C++).
- `build.sh` — the `mp3-test` link line was missing `-lm`.
- `tests/test_sema.c` — a negative resolver assertion broken by the gow3 rename.
- **Steam Deck `VK_ERROR_INCOMPATIBLE_DRIVER`** — the package no longer bundles the display/GPU
  stack (`libxcb`/`libX11`/`libdrm`/`libwayland`) that the host's Mesa ICD needs.

### Notes
- Build with `GOW3_LTO=OFF`: conda-forge GCC 16's LTO miscompiles
  `Vulkan::Instance::CreateDevice()`.
