# Build Status

Last updated: 2026-12-22

> This file must reflect verified facts only. Replace "Not started" entries only after the step has actually been run and its output checked.

## Summary

Repository bootstrapped with documentation only. No upstream checkout, patch, build, test, or benchmark has been performed.

## Upstream baseline

| Item | Value |
| --- | --- |
| Upstream project | [imputnet/helium](https://github.com/imputnet/helium) |
| Candidate revision | `0.23.4` / `e90dedf85ec38c4fdf6baf7374faedf627c8c736` (published 2026-12-18) — **not yet fetched or verified** |
| Chromium version | Unknown |
| Upstream license | GPL-3.0 |
| Baseline build | Not started |
| Baseline smoke test | Not started |

Exact revisions, toolchain versions, and Chromium version must be recorded here once fetched.

## Build environment

| Item | Value |
| --- | --- |
| OS | Not surveyed |
| CPU | Not surveyed |
| RAM | Not surveyed |
| Free disk space | Not surveyed |
| Visual Studio / SDK | Not surveyed |
| depot_tools / Python / Node | Not surveyed |
| GPU | Not surveyed |

## Phase status

### P0 — must work before anything is called usable

| Item | Status |
| --- | --- |
| Verified unmodified Helium baseline build and smoke test | Not started |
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
| None yet | — | — |

## Known blockers

- Full Chromium/Helium build requires a Windows toolchain and large download/cache; environment has not been checked yet.

## License and signing status

- Builds are unsigned unless stated otherwise once artifacts exist. Signing infrastructure is not set up.
- Upstream automatic updates must be disabled for any derivative build unless a separately signed Scov update channel exists. Scov must never be silently replaced by Helium updates.
