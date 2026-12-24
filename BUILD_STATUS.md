# Build Status

Last updated: 2026-12-24 08:25 (local machine time)

> Verified facts only. A step is marked done only after its output was checked. No baseline compile, installer, smoke test, or benchmark has completed yet.

## Summary

Unmodified Helium baseline source preparation is complete and **local compilation is paused** on `D:`. The source archives were unpacked, all 466 Helium patches applied, domain/name substitution completed (1,308 files modified), translations applied, version stamped, resources copied, the upstream PGO profile downloaded, and GN generation succeeded. The local build ran via `autoninja` with 12 jobs for `chrome`, `chromedriver`, `setup`, and `mini_installer`. Scov branding is intentionally not applied to this baseline build.

The local build was interrupted intentionally with Ctrl+C at 18,555 / 77,574 actions for shutdown. The compiler workers exited and Siso saved incremental state. Resume with the same output directory. The local build and the hosted trial use separate trees.

## Windows CI

- The [runner probe](https://github.com/CamjamPNG/scov/actions/runs/51253433215) confirmed VS 2026, SDK installation and a 700 MB upload on a standard Windows VM.
- The [harness check](https://github.com/CamjamPNG/scov/actions/runs/51257487025) restored a small ZIP fixture and passed rendering, DevTools, visible window, shutdown and one fresh/warm measurement pair on preinstalled Google Chrome. An earlier run caught a changing child process set. The benchmark now resamples unstable CPU intervals.
- The [Helium x64 trial](https://github.com/CamjamPNG/scov/actions/runs/51257530148/job/158331509687) **failed during checkpoint creation**. Stage 1 reached its planned five-hour cutoff (exit 42). The final compiler progress line showed 29,191 / 76,654 actions.
- The first trial produced a 6,597,273,356-byte ZIP. The 14 warnings came from seven test symlinks reported twice. No checkpoint was uploaded. Stages 2 through 12 were skipped.
- [Fix 637d7ca](https://github.com/CamjamPNG/scov/commit/637d7ca) skipped only those seven `file_chooser`/`flatbuffers` symlinks when archiving. The [hosted fixture](https://github.com/CamjamPNG/scov/actions/runs/51406412825) passed archive and restore checks on a small directory subset.
- The [hosted baseline trial](https://github.com/CamjamPNG/scov/actions/runs/51406759403/job/158840141677) **failed during checkpoint creation** after `stage1` compiled `27,180 / 76,856` actions in `4h43m23s`. With the first seven symlinks excluded, `7z.EXE` (`26.06`) reported `WARNING: Cannot open 7 files` (exit `1`) on seven additional symlinks in `third_party\nearby` (`GTMLogger.h`, `GTMDefines.h`, `securemessage`, `smhasher\include\src`, `ukey2\include\securegcm`), `third_party\perfetto\AGENTS.md`, and `third_party\webdriver\pylib\NOTICE`. No checkpoint artifact was uploaded; `stage2` through `stage12` were skipped. Full checkpoint transfer and Stage 2 restore remain unverified. See [CI limitations](docs/windows-ci.md).

### Distributed compilation experiment

The [separate workflow](https://github.com/CamjamPNG/scov/actions/workflows/windows-accelerated.yml) compiled four small C++ files on four Windows runners. A fifth VM restored all four sccache entries, recorded four hits and zero misses, linked the objects and ran the executable in the [cold test](https://github.com/CamjamPNG/scov/actions/runs/51419768959). In the [repeat test](https://github.com/CamjamPNG/scov/actions/runs/51419792001) all workers skipped compilation and the coordinator again recorded four hits and zero misses. The 11 worker targets exist in the pinned local Ninja graph.

In the [first `scov-sidebar` distributed run](https://github.com/CamjamPNG/scov/actions/runs/51422706591), the `graphics`, `media`, and `core` Stage 0 workers compiled their targets cleanly (e.g., 3,702 calls on `graphics`, 594 on `media`), but `sccache 0.22.0` flagged every Chromium translation unit as non-cacheable because Chromium passes `-fmodules-cache-path=/not_exist_dummy_dir` when `use_clang_modules` is enabled. [tools/ci/cloud_stage.py](tools/ci/cloud_stage.py) now sets `use_clang_modules = false` whenever `cc_wrapper = "sccache"` is active (matching upstream's `remoteexec` guard), and [windows-accelerated.yml](.github/workflows/windows-accelerated.yml) no longer skips `stage1` if a worker shard fails.

In the [second `scov-sidebar` distributed run](https://github.com/CamjamPNG/scov/actions/runs/51428278693), all four Stage 0 workers succeeded (`media` 17m45s, `core` 38m04s, `graphics` 57m40s, `engine` 1h47m53s) and populated `sccache` caches (~438 MiB across 12 total repo cache entries). `stage1` ([job 158995852937](https://github.com/CamjamPNG/scov/actions/runs/51428278693/job/158995852937)) restored all four worker caches, recorded `4,369 / 13,601` `sccache` hits (`32.14%`, `0` non-cacheable calls, `0` cache errors, `924 MiB` local cache), and compiled `17,138 / 84,884` actions in `4h42m53s` before failing in `Archive unfinished build tree` on the exact same seven `nearby`/`perfetto`/`webdriver` symlinks (`WARNING: Cannot open 7 files`, exit `1`). No checkpoint artifact was uploaded and `stage2` through `stage12` were skipped.

## Upstream baseline

| Item | Value |
| --- | --- |
| Upstream project | [imputnet/helium](https://github.com/imputnet/helium) |
| Windows packaging | [`imputnet/helium-windows`](https://github.com/imputnet/helium-windows) tag `0.23.4.1`, commit `a2c0cdd` |
| `helium-chromium` submodule | `e90dedf85ec38c4fdf6baf7374faedf627c8c736` (Helium `0.23.4`, published 2026-12-18) |
| Chromium version | `159.0.8154.112` |
| Upstream license | GPL-3.0 |
| Baseline build | In progress — GN generation succeeded; local compile paused; no artifacts yet |
| Baseline smoke test | Not started |

## Build environment

| Item | Value |
| --- | --- |
| OS | Windows x64 |
| CPU | AMD Ryzen 5 3600, 6 cores / 12 threads |
| RAM | 32 GB |
| Free disk space | `D:` ~136 GiB free; `C:` ~7.7 GiB free |
| Visual Studio / SDK | VS 2026 Build Tools `18.13.12514.329` at `D:\BuildTools2026`; MSVC `14.52.37025`; ATL/ATLMFC installed; Windows SDK `10.0.28000.0` at `D:\WindowsKits`; Debugging Tools `dbghelp.dll` installed |
| Toolchain check | Compiled and ran a C++20 test using SDK 28000 headers and ATL from a `vcvars64.bat` shell — passed |
| Other tools | `zstd` `1.5.7`, 7-Zip `24.06`, Python `3.12.5` with Pillow `12.2.0`, Git, CMake, Node |
| Build local fixes | (1) `build\src\build\vs_toolchain.py` recognizes `D:\BuildTools2026` as the VS 2026 path (non-default drive). (2) A venv `python3.exe` at `D:\Scov\tools\pyvenv\Scripts` is placed before the Microsoft Store alias on `PATH` because Chromium's `.gn` uses `script_executable = "python3"`. |

### Pending restart notes

- The VS Build Tools installer exited `3010` (success, restart required) after MSI packages for the VC runtime redistributables found in-use DLLs.
- `PendingFileRenameOperations` contains deferred installer/temp cleanup entries only; there is no Component Based Servicing or Windows Update reboot flag.
- The toolchain compiles and links without a reboot. No restart was performed by the build automation.
- Chromium's build tooling requires `Debugging Tools for Windows` (`dbghelp.dll`); the standalone Windows SDK setup added only that feature to the existing SDK on `D:` (exit code `0`, verified `D:\WindowsKits\Debuggers\x64\dbghelp.dll` present).

## Source preparation checkpoints

- Chromium base + `win-x64` prepared archives unpacked into `D:\Scov\helium-windows\build\src`.
- Helium helper downloads unpacked: onboarding, bundled git, NSIS, search engine data, uBlock Origin, WinSparkle.
- Pruning list applied.
- All 466 Helium patches reported as applied (`461` shared + `5` Windows packaging). Spot checks confirmed Helium changes present (`kHeliumUIScheme`, install mode `imput`, WinSparkle glue sources).
- Domain/name substitution completed: `263` `.grd` files processed, `3190` `.xtb` files processed, `1308` files modified. Translations applied.
- `chrome\VERSION` stamped with `HELIUM_MAJOR=0`, `HELIUM_MINOR=23`, `HELIUM_PATCH=4`, `HELIUM_PLATFORM=1`.
- Platform and Helium resources generated and copied (icons, stubs).
- Upstream PGO profile for `159.0.8154.112` downloaded automatically by the unmodified upstream script (`sha256 6e8b88c168ad7badbfd3d18c9263db996ab25fcb850a2ce649b56e3fb50bbf48`).
- First GN attempt failed only because GN invoked the Microsoft Store `python3.exe` alias; resolved with the venv `python3.exe` shim. Second GN run succeeded: `Done. Made 36975 targets from 5092 files in 88610ms`.
- `out\Default\args.gn` includes upstream flags (`is_official_build=true`, `pgo_data_path="//chrome/build/pgo_profiles/helium.profdata"`, `use_siso=true`, `enable_widevine=true`, `proprietary_codecs=true`, `safe_browsing_mode=0`, `enable_swiftshader=false`).
- Compile started with `autoninja -C out\Default -j 12 chrome chromedriver setup mini_installer`.
- Upstream WinSparkle auto-update is not enabled for this build because `WINSPARKLE_ED_KEY` and `WINSPARKLE_AUTHENTICODE_ORG` are unset; to be confirmed on the produced binaries.

## Phase status

### P0 — must work before anything is called usable

| Item | Status |
| --- | --- |
| Verified unmodified Helium baseline build and smoke test | In progress — GN generation succeeded; local compile paused; no binary yet |
| Secure browsing defaults, sandboxing, site isolation, certificate checks | Not started |
| Core browsing: navigation, tabs, history, bookmarks, downloads, profiles, private browsing | Not started |
| Credentials workflow (native password management or documented extension workflow) | Not started |
| Video / DRM / protected playback verification | Not started |
| Session restore and crash recovery | Not started |
| Windows packaging (`Scov.exe`, `Scov-Setup-x64.exe`, portable distribution) | Not started |
| Performance baseline vs. unmodified Helium | Not started — reproducible benchmarks will be recorded after the baseline launches |

### P1 — Scov identity and daily-driver features

| Item | Status |
| --- | --- |
| Scov branding assets (icon, wordmark, vector icons) | Generated and committed; not applied to the baseline; deferred until baseline is verified |
| Scov source identity/rebrand overlay | Drafted only; not applied; deferred until baseline is verified |
| Midnight graphite theme and layout defaults | Patches written (`patches/scov/vertical-layout.patch`, `patches/scov/midnight-graphite-theme.patch`) and verified to apply/reverse cleanly on isolated copies of the pinned Helium source tree; not yet compiled or runtime-tested |
| Favorites, persistent pinned tabs, folders | Not started |
| Workspaces and workspace persistence | Not started |
| Customization (colors, density, radius, shortcuts, module toggles, import/export/reset) | Not started |
| Migration from other browsers | Not started |
| Blocking and privacy verification | Not started |
| Measured optimizations | Not started |

### P2 — optional polish

| Item | Status |
| --- | --- |
| Little Scov compact window | Not started |
| Glance link previews | Not started |
| Quick switch | Not started |
| One-time cinematic welcome | Not started |
| Drag-to-split, focus mode, adaptive density | Not started |

## Artifacts

| Artifact | Path | Verified |
| --- | --- | --- |
| Scov branding assets | `assets/branding/` | Generated by `tools/generate_branding.py` |
| Baseline browser / installer | `D:\Scov\helium-windows\build\src\out\Default` | None yet — local compile paused |

## Known blockers and risks

- Local compilation is paused; no compiler/linker result has been observed yet. Full Chromium build on 6 cores may take hours.
- Disk headroom must be watched during compilation (`D:` ~136 GiB, `C:` ~7.7 GiB).

## License and signing status

- Builds are unsigned unless stated otherwise once artifacts exist. Signing infrastructure is not set up.
- Upstream automatic updates must be disabled for any derivative build unless a separately signed Scov update channel exists. Scov must never be silently replaced by Helium updates.
