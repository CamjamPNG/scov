# Scov

A free, open-source Chromium browser for Windows x64, built as a focused fork of [Helium](https://github.com/imputnet/helium). Scov aims to feel instantaneous on ordinary laptops: a minimal floating sidebar, a blank new tab that puts the cursor in the address bar, strong content blocking inherited from Helium, and no telemetry, AI features, or promotional clutter.

> **Hosted baseline build in progress (2026-12-23).** Local compilation is paused for shutdown. A [standard Windows runner trial](https://github.com/CamjamPNG/scov/actions/runs/51406759403) restarted after the checkpoint fix passed a hosted restore test. No Helium installer or baseline benchmark has been verified. See [build status](BUILD_STATUS.md) and [Windows CI limits](docs/windows-ci.md).

## What makes Scov different

- **Speed first.** Startup, input latency, tab switching, and video playback outrank new features. Performance is measured against unmodified Helium on the same machine.
- **Quiet interface.** Midnight graphite palette, selective red accent, native browser chrome, no heavy UI runtime. Vertical sidebar by default, with favorites, pinned tabs, folders, workspaces, quick switch, and drag-to-split.
- **One restrained flourish.** A single ~3.5-second first-launch welcome animation, skippable, honoring reduced motion, and never shown again.
- **Optional extras from Zen.** *Little Scov* (a small always-available browser window) and *Glance* (link previews in isolated browser content), both off by default and never blocking the core release.
- **Honest privacy.** Preserves Helium's blocking and privacy defaults; no new tracking, no proprietary services. Password management is an open problem upstream (Helium ships no built-in password manager) and is tracked as a P0 item.
- **Real daily-driver scope.** Profiles, migration from other browsers, extensions, video/DRM checks, Windows packaging, installer, and documented security-update process.

The full specification is in [docs/Scov_Master_Prompt_v2.md](docs/Scov_Master_Prompt_v2.md).

## Project status

| Area | State |
| --- | --- |
| Upstream baseline | Pinned to Helium `0.23.4` / Windows packaging `0.23.4.1` (`a2c0cdd`), Chromium `159.0.8154.112`. Source unpacked, all 466 patches applied, substitution completed (1,308 files modified), GN generation succeeded (36,975 targets). |
| Build environment | VS 2026 Build Tools `18.13.12514.329` (MSVC `14.52.37025`, ATL/ATLMFC) and Windows SDK `10.0.28000.0` with Debugging Tools are installed on `D:`; toolchain compile test passed. |
| Patches / source changes | Unmodified Helium baseline only. Scov branding assets are in-repo but deferred until the baseline is verified. |
| Tests / benchmarks | Hosted harness checked with stock Chrome. Helium validation pending. |
| Builds / installers | None yet. Local baseline compile is paused (`autoninja -j 12` for `chrome`, `chromedriver`, `setup`, `mini_installer`). |

Live status is tracked in [BUILD_STATUS.md](BUILD_STATUS.md).

## Documentation

- [docs/Scov_Master_Prompt_v2.md](docs/Scov_Master_Prompt_v2.md) — full product and engineering specification
- [BUILD_STATUS.md](BUILD_STATUS.md) — upstream revision, toolchain, artifacts, and phase status
- [DAILY_DRIVER_CHECKLIST.md](DAILY_DRIVER_CHECKLIST.md) — daily-driver verification checklist
- [BENCHMARK_RESULTS.md](BENCHMARK_RESULTS.md) — benchmark methodology, hardware, and raw results
- [SECURITY.md](SECURITY.md) — security policy and update-tracking commitments
- [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) — licenses and attribution
- [CONTRIBUTING.md](CONTRIBUTING.md) — how to contribute

## Upstream and references

- Helium — https://github.com/imputnet/helium/ and https://helium.computer/
- Zen Browser — https://github.com/zen-browser/desktop/releases and https://docs.zen-browser.app/user-manual/glance
- Chromium — https://www.chromium.org/

Scov is an independent derivative and is not affiliated with or endorsed by the Helium or Zen projects. Required attribution and license terms are recorded in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## License

Scov is licensed under the GNU General Public License v3.0. See [LICENSE](LICENSE). Because Helium is GPL-3.0, derivative builds must remain GPL-3.0-compatible and preserve upstream notices.
