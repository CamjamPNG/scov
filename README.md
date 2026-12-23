# Scov

A free, open-source Chromium browser for Windows x64, built as a focused fork of [Helium](https://github.com/imputnet/helium). Scov aims to feel instantaneous on ordinary laptops: a minimal floating sidebar, a blank new tab that puts the cursor in the address bar, strong content blocking inherited from Helium, and no telemetry, AI features, or promotional clutter.

> **Status: bootstrapping.** This repository currently contains project documentation only. No browser source, patches, or build artifacts exist yet, and no baseline has been built or measured.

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
| Upstream baseline | Not started. Candidate: [`imputnet/helium` 0.23.4](https://github.com/imputnet/helium/releases/tag/0.23.4) (`e90dedf85ec38c4fdf6baf7374faedf627c8c736`), not yet fetched or verified. |
| Build environment | Not yet surveyed (CPU, RAM, free disk space, toolchain). |
| Patches / source changes | None. |
| Tests / benchmarks | None. |
| Builds / installers | None. |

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
