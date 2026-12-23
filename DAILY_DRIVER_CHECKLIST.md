# Daily Driver Checklist

Verification checklist for Scov on Windows x64. Everything is unchecked until tested on a packaged build. Check items off only with evidence (test name, date, artifact hash) in the pull request or commit that changes this file.

## Build and packaging

- [ ] `Scov.exe` launches on a clean Windows x64 machine without admin rights
- [ ] `Scov-Setup-x64.exe` installs and uninstalls cleanly
- [ ] Portable distribution runs from a folder
- [ ] User profiles are stored separately from binaries and from upstream Helium profiles
- [ ] Windows application and default-browser capabilities register without forcing default selection
- [ ] Unsigned-build status is documented in release notes
- [ ] Upstream Helium updater is disabled or redirected so it cannot overwrite Scov

## Core browsing

- [ ] Address bar navigation, search, and local bangs
- [ ] Tabs: create, close, reorder, pin, restore, hibernation
- [ ] Vertical sidebar and layout presets
- [ ] Split view and drag-to-split
- [ ] Tab groups, workspaces and persistence across restart
- [ ] Favorites, pinned tabs, folders, quick switch
- [ ] History, bookmarks import/export, downloads, uploads
- [ ] Profiles and profile isolation
- [ ] Private browsing
- [ ] Permissions (camera, mic, location, notifications) with clear indicators
- [ ] Cookies and site data controls
- [ ] PDF viewer and printing
- [ ] Developer tools
- [ ] Picture-in-picture
- [ ] Extensions and web apps
- [ ] Session restore and crash recovery
- [ ] Default browser registration flow

## Sites and media

- [ ] Google search and sign-in pages load
- [ ] Gmail
- [ ] YouTube playback (codecs, dropped frames)
- [ ] Discord
- [ ] GitHub
- [ ] Reddit
- [ ] ChatGPT
- [ ] Microsoft services
- [ ] DRM / protected playback verified and limitations documented
- [ ] Unsupported services documented (no proprietary components redistributed without rights)

## Credentials

- [ ] Native password management decision recorded (restored Chromium components or documented extension workflow)
- [ ] No plaintext password storage; OS-backed secure storage only
- [ ] Autofill and supported imports verified
- [ ] Passkey support verified where available
- [ ] Password manager extension workflow documented and tested if native management is incomplete

## Migration

- [ ] Synthetic-profile import from Firefox, Chrome, Edge, Brave, Opera, Vivaldi, and Zen (where supported)
- [ ] Bookmark, history, autofill, search engine, extension and settings import tested
- [ ] Import report lists imported and skipped items
- [ ] Original browser profiles untouched
- [ ] Login re-entry requirement explained
- [ ] Migration is optional and skippable

## Privacy and blocking

- [ ] Content blocking enabled by default and filters update correctly
- [ ] Per-site exceptions work
- [ ] Cookie controls, HTTPS upgrades, fingerprinting protection verified
- [ ] Background network destinations documented
- [ ] No telemetry, ads, or AI-service requests
- [ ] Consent-based services remain opt-in and explain what they do

## Interface

- [ ] Midnight graphite palette and red accent applied per spec
- [ ] Blank new tab focused on the address bar
- [ ] Light / dark / system themes
- [ ] Reduced motion, high contrast, and transparency fallbacks
- [ ] Windows snapping, resizing, multi-monitor, and high-DPI behavior
- [ ] One-time welcome: plays once, skippable with Escape, static under reduced motion, resources released, does not replay on restart or update
- [ ] Little Scov: shortcut registration/conflicts, close, promote to main window, bounds remembered, resources released
- [ ] Glance: preview in isolated content, Escape dismiss, open as tab or split view

## Reliability

- [ ] Offline startup and offline use
- [ ] Slow / flaky network behavior
- [ ] Unexpected shutdown recovery
- [ ] Long-session stability and leak check
- [ ] Stress test with many tabs
- [ ] Installer / uninstaller verification
- [ ] Update integrity checks (or documented manual verified-update process if no signing infrastructure)
