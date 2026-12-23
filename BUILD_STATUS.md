# Build Status

Last updated: 2026-12-22 23:33 (local machine time)

> Verified facts only. A step is marked done only after its output was checked. No baseline compile, installer, smoke test, or benchmark has completed yet.

## Summary

Unmodified Helium baseline preparation is underway on `D:`. Source archives are fully unpacked, all 466 Helium patches applied, and domain/name substitution is running. Compilation has **not started**. Scov branding is intentionally not applied to this baseline build.

## Upstream baseline

| Item | Value |
| --- | --- |
| Upstream project | [imputnet/helium](https://github.com/imputnet/helium) |
| Windows packaging | [`imputnet/helium-windows`](https://github.com/imputnet/helium-windows) tag `0.23.4.1`, commit `a2c0cdd` |
| `helium-chromium` submodule | `e90dedf85ec38c4fdf6baf7374faedf627c8c736` (Helium `0.23.4`, published 2026-12-18) |
| Chromium version | `159.0.8154.112` |
| Upstream license | GPL-3.0 |
| Baseline build | In progress — source preparation; compile not started |
| Baseline smoke test | Not started |

## Build environment

| Item | Value |
| --- | --- |
| OS | Windows x64 |
| CPU | AMD Ryzen 5 3600, 6 cores / 12 threads |
| RAM | 32 GB |
| Free disk space | `D:` ~142 GB free; `C:` ~8.3 GB free |
| Visual Studio / SDK | VS 2026 Build Tools `18.13.12514.329` at `D:\BuildTools2026`; MSVC `14.52.37025`; ATL/ATLMFC installed; Windows SDK `10.0.28000.0` at `D:\WindowsKits` |
| Toolchain check | Compiled and ran a C++20 test using SDK 28000 headers and ATL from a `vcvars64.bat` shell — passed |
| Other tools | `zstd` `1.5.7`, 7-Zip `24.06`, Python `3.12.5` with Pillow `12.2.0`, Git, CMake, Node |

### Pending restart notes

- The VS Build Tools installer exited `3010` (success, restart required) after MSI packages for the VC runtime redistributables found in-use DLLs.
- `PendingFileRenameOperations` contains only deferred installer/temp cleanup entries; there is no Component Based Servicing or Windows Update reboot flag.
- The toolchain compiles and links without a reboot. No system restart has been performed.
- Chromium's build tooling requires `Debugging Tools for Windows` (`dbghelp.dll`); the standalone Windows SDK setup was used to add only that feature to the existing SDK on `D:`. Verified: `D:\WindowsKits\Debuggers\x64\dbghelp.dll` exists (SDK setup exit code `0`).
- Chromium's `build/vs_toolchain.py` was locally patched to recognize `D:\BuildTools2026` as the VS 2026 installation path (non-default drive).

## Source preparation checkpoints

- Chromium base + `win-x64` prepared archives unpacked into `D:\Scov\helium-windows\build\src`.
- Helium helper downloads unpacked: onboarding, bundled git, NSIS, search engine data, uBlock Origin, WinSparkle.
- Pruning list applied.
- All 466 Helium patches reported as applied (`461` shared + `5` Windows packaging). Spot checks in the tree confirm Helium changes present (`kHeliumUIScheme`, install mode `imput`, WinSparkle glue sources).
- Currently running: domain substitution, then Chromium→Helium name substitution, translation application, version stamping, resource copying, GN generation, then compile.
- Upstream WinSparkle auto-update is not enabled for this build because `WINSPARKLE_ED_KEY` and `WINSPARKLE_AUTHENTICODE_ORG` are unset; to be confirmed on the produced binaries.

## Phase status

### P0 — must work before anything is called usable

| Item | Status |
| --- | --- |
| Verified unmodified Helium baseline build and smoke test | In progress — patching/substitution; compile not started |
| Secure browsing defaults, sandboxing, site isolation, certificate checks | Not started |
| Core browsing: navigation, tabs, history, bookmarks, downloads, profiles, private browsing | Not started |
| Credentials workflow (native password management or documented extension workflow) | Not started |
| Video / DRM / protected playback verification | Not started |
| Session restore and crash recovery | Not started |
| Windows packaging (`Scov.exe`, `Scov-Setup-x64.exe`, portable distribution) | Not started |
| Performance baseline vs. unmodified Helium | Not started |

### P1 — Scov identity and daily-driver features

| Item | Status |
| --- | --- |
| Scov branding assets (icon, wordmark, vector icons) | Generated and committed; not applied to the baseline |
| Scov source identity/rebrand overlay | Drafted only; deliberately deferred until baseline is verified |
| Midnight graphite theme and layout defaults | Not started |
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
| Baseline browser / installer | — | None yet |

## Known blockers and risks

- No compile has been attempted; the next risks are GN generation issues and full Chromium build time on 6 cores.
- Disk headroom must be watched during compilation (`D:` ~142 GB, `C:` ~8.3 GB).
- Helium's PGO profile download is part of the unmodified upstream build script for this baseline; it has not yet run.

## License and signing status

- Builds are unsigned unless stated otherwise once artifacts exist. Signing infrastructure is not set up.
- Upstream automatic updates must be disabled for any derivative build unless a separately signed Scov update channel exists. Scov must never be silently replaced by Helium updates.
