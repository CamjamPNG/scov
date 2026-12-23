# Scov: Helium-first browser development specification

## Mission

Build and package Scov, a free, open-source Windows x64 Chromium browser, preferably by directly forking Helium. Deliver the maximum verified functionality in this session. The goal is a browser that feels instantaneous, stays out of the way, and can become a daily driver. Do not build a mock browser, Electron shell, or website. Limit branding to the application name, simple red icon and one-time cinematic welcome described below.

## 1. Start with Helium, not a blank slate

Use these primary references: - https://github.com/imputnet/helium/ - https://helium.computer/ - https://github.com/zen-browser/desktop/releases - https://docs.zen-browser.app/user-manual/glance

Inspect Helium's main repository and follow its official links to Windows packaging, prepared Chromium sources, component repositories and build documentation. Prefer a pinned, security-current release revision over an arbitrary development commit. Record exact revisions, licenses, toolchain and Chromium version. Check CPU, RAM, free disk space and build environment before fetching large dependencies. Reuse verified caches and compatible build artifacts. Establish an unmodified baseline build and smoke test before applying patches. Use upstream Windows build and packaging scripts wherever possible. Keep Scov changes small, isolated and easy to rebase. If Helium is blocked, document the precise reason and evaluate another maintained Chromium fork; do not silently change architecture.

Helium already advertises vertical tabs, frameless mode, four layouts, split view, tab groups, hibernation, customizable shortcuts, extension support, web apps, local bangs and content blocking. Verify each against the pinned revision and preserve working implementations rather than rewriting them. Retain privacy-first defaults and consent-based services. Inspect the upstream uBlock Origin fork and component update mechanism; do not create a new blocking engine. Remove upstream branding from appropriate application metadata without removing required attribution. Do not assume Helium services will support a derivative build: verify endpoints, consent, compatibility and update trust. Never let an upstream updater overwrite Scov with Helium.

## 2. Speed is the primary product feature

Make the browser feel immediate on ordinary Windows laptops, including integrated graphics and battery power. Prioritize time to first usable window, address-bar readiness, input latency, tab switching and stable video playback over adding features. No recurring splash screen, mandatory onboarding, AI, telemetry, promotional content, background dashboards or unnecessary services. The one-time cinematic welcome must not affect subsequent startup performance. Restore the last active tab promptly; lazily restore inactive tabs and workspaces. Start with upstream scheduling, memory saver and hibernation mechanisms. Avoid redundant renderer processes, hidden WebContents, eager preloading, polling, repeated disk reads and unbounded caches. Keep browser chrome native to the existing architecture; no additional heavyweight UI runtime. Keep blocking efficient and avoid duplicate filter engines.

Profile startup and hot paths using Chromium tracing/Perfetto and Windows ETW/WPR where available. Identify actual bottlenecks before optimizing. Preserve hardware acceleration, sandboxing, site isolation, certificate checks and safe browsing protections where supported. Never trade security for benchmark scores. Do not use unsafe launch flags or disable security software. Protect audio, calls, downloads, unsaved forms and important background activity from automatic discarding. Provide manual hibernation and configurable memory saving. Keep idle UI work near zero. Avoid continuous blur and animations; use native composition or opaque fallback. Do not preload Little Scov renderers just to make its launch appear fast.

### Performance acceptance targets (engineering goals, not promised results)

-   No meaningful regression against the same unmodified Helium revision. Investigate \>5% median regressions in startup, memory and page benchmarks, accounting for measurement noise.
-   Warm launch to usable address bar around 500 ms or less on capable hardware; cold launch around 2 seconds or less where achievable.
-   Resident tab switch and address-bar interaction aim for p95 under 100 ms; animation must not delay input.
-   Target 60 fps interaction on 60 Hz displays, with no recurring idle animation work.
-   Aim for idle CPU below 1% of total system capacity after settling on a controlled blank-page workload; report actual results and hardware.
-   Reduce memory where measurable without excessive reloads or loss of user state. Do not claim an arbitrary RAM saving.

### Benchmark harness

Run repeatable comparisons against unmodified Helium and installed Zen, Chrome, Edge or Brave when available. Use clean isolated profiles, comparable settings and separate cold/warm tests. Record hardware, OS, browser versions, power mode, extensions, blocking configuration, cache state and network conditions. Use local deterministic pages for core timing plus real-site smoke tests. Run at least five repetitions when practical; report median and p95 where sample size supports it. Measure startup to input readiness, process-tree private working set and commit, idle CPU/GPU, 1/5/10/20/50 tabs, tab/workspace switching, session restore, page load, Speedometer where available, YouTube dropped frames and long-session stability. Measure blocking on/off separately if needed. Record raw data and scripts. Do not fabricate measurements or claim faster than competitors without evidence.

## 3. Interface: Helium simplicity with subtle Scov improvements

Use Helium's existing layouts and controls as the starting point. Default to a floating vertical sidebar, minimal borderless content, integrated address bar, rounded tab cards, large favorites grid and bottom workspace icons. Preserve accessible site identity/security indicators, navigation, permissions and Windows controls. No logo or wordmark in normal browsing. Default new tab is completely blank and theme-matched; focus the address bar. No greeting, wallpaper, clock or search widget. After the one-time welcome, start directly into browsing or session restore on every subsequent launch.

Midnight graphite palette: canvas #101012, sidebar #1B1B1E, elevated #252529, primary text #F1F1F3, secondary #A1A1AA, hot red accent #FF493D, pressed #D92D3A, optional warm accent #FF6035. Use red selectively for focus and selection, not everywhere; distinguish error states with text/icons. Modern geometric typography with native fallback. Subtle frosted glass only where inexpensive; opaque fallback. Consistent spacing, rounded cards, responsive hover/press states and short interruptible transitions. Respect reduced motion, transparency and high contrast. Preserve Windows snapping, resizing, multi-monitor and DPI behavior. Provide light/dark/system themes.

Reuse existing sidebar visibility and layout options. Add only missing capabilities: favorites, persistent pinned tabs, folders, workspaces, quick switch, drag-to-split, optional adaptive density and focus mode. Keep features discoverable, not mandatory. Use native split view rather than iframe embedding. Preserve independent tab state and session recovery. Customization should be extensive but settings should remain simple: live preview where practical, colors, sidebar position/width, density, transparency, radius, shortcuts, module toggles, import/export and reset. Disabled modules should not perform unnecessary background work. Avoid rebuilding Chromium settings.

### One-time cinematic welcome

Create a beautiful, restrained 3.5-second first-launch sequence using midnight graphite, hot red fire, subtle embers and a small original Scov flame logo. This is the only prominent branding inside the browser. Use the exact welcome copy: **Welcome to your new browser experience.**

- 0–0.5 seconds: fade from midnight black into a subtle red glow.
- 0.5–1.5 seconds: controlled ember motion and abstract flames form the small red Scov logo.
- 1.5–2.5 seconds: reveal the lowercase scov wordmark and welcome message with geometric typography.
- 2.5–3.5 seconds: dissipate the embers and transition seamlessly into the real browser, with the address bar ready for input.

Use lightweight locally bundled vector assets and compositor-friendly animation, not a video download, additional UI runtime or continuous particle engine. Initialize the browser concurrently where safe; never block browsing on the animation. Provide an immediately accessible Skip action and Escape shortcut. Respect reduced motion with a static or instant transition. Persist completion so the introduction never replays on ordinary startup or updates. Release animation resources when finished. Optional migration remains skippable. No logo, fire, slogan or welcome message in normal browsing or new tabs.

Test first launch, skip, reduced motion, offline launch, interrupted onboarding, resource cleanup and subsequent startup. Measure normal startup separately from first-run initialization. Do not sacrifice Helium's performance or core release stability for this effect.

## 4. Small Zen-inspired additions

Little Scov: implement a compact real browser window inspired by Little Zen. Provide a configurable global Windows shortcut and optional external-link routing, disabled by default. Use the current authorized profile and normal browser security controls. Include address bar, close and promote-to-main-window actions; allow resize and remember bounds. Promote the existing browsing context without unnecessary reload where feasible. Release resources on close; no permanently running helper solely for this feature unless justified. Handle shortcut conflicts and unregister on disable. Keep it small and optional.

Glance: if practical, add a temporary link preview over the current tab, dismissible with Escape, with actions to open as a normal tab or split view. Use real isolated browser content, not an iframe workaround. Reuse upstream primitives and keep it optional. Neither feature should block the core release.

## 5. Daily-driver essentials and migration

Preserve navigation, search, history, bookmarks, downloads/uploads, profiles, private browsing, permissions, cookies, PDF, printing, developer tools, notifications, picture-in-picture, extensions, web apps, crash recovery and default browser registration. Test Google, Gmail, YouTube, Discord, GitHub, Reddit, ChatGPT and Microsoft services without using personal credentials in automation. Verify codecs, DRM and protected playback; document unsupported services and do not redistribute proprietary components without rights.

Important: Helium's official FAQ says it has no built-in password manager. Do not overlook this. Evaluate restoring maintained Chromium password-management components with secure OS-backed storage, autofill and supported imports, without restoring unnecessary Google services. If not safely achievable in this session, offer a tested dedicated password-manager extension workflow (e.g. Bitwarden) and mark native password management incomplete. Never build a custom credential vault from scratch or store plaintext passwords. Preserve passkey support where available. Native password management remains a desired daily-driver criterion.

Provide optional migration from Zen, Firefox, Chrome, Edge, Brave, Opera, Vivaldi and other supported browsers: bookmarks, history, passwords, autofill, search engines, open tabs, compatible extensions and settings where supported. Prefer official import/export mechanisms; respect OS encryption and user consent. Never bypass protected credential stores or extract authentication tokens. Explain that some logins require signing in again. Test synthetic profiles, never modify the original browser profile, and report imported/skipped items. No forced onboarding.

## 6. Privacy and maintenance

Preserve Helium's blocking and privacy architecture. Verify filter updates, per-site exceptions, cookie controls, HTTPS upgrades, fingerprinting protections and compatibility. No AI integration or AI-service background requests; users can visit AI websites normally. No proprietary telemetry or ads. Document all background network destinations and consent settings. Keep upstream security patch tracking and a repeatable rebase/build/test workflow. Use signed update manifests and verified artifacts only if proper infrastructure exists; otherwise disable derivative automatic updates and document manual verified updates. Never ship stale vulnerable Chromium as a daily driver. Preserve licenses and attribution; check name conflicts before public distribution.

## 7. Tests and execution

P0: verified Helium baseline, secure browsing, core functionality, credentials workflow, video, sessions, packaging and performance baseline. P1: Scov layout/theme, favorites, workspaces, customization, migration, blocking and measured optimizations. P2: Little Scov, Glance, quick switch, one-time cinematic welcome and other optional polish. Attempt all within available resources, but keep a runnable checkpoint and never sacrifice P0 for optional features. Use parallel agents for independent tasks where available. Avoid unnecessary full rebuilds; use incremental builds. Do not stop at a plan.

Automate navigation, tabs, sidebar, split, workspace persistence, migration, downloads/uploads, extension operation, blocking, profile isolation, private browsing, session restore, crash recovery, permissions, certificate rejection, customization, shortcut behavior, Little Scov promotion/cleanup, installer/uninstaller and update integrity. Use local test fixtures and synthetic credentials. Test offline, slow network, unexpected shutdown, high DPI, multiple window sizes and reduced motion. Capture real screenshots and fix visual defects. Run stress tests and inspect leaks. Test the actual packaged executable on Windows; if unavailable, mark runtime verification blocked rather than claiming success.

## 8. Deliverables and release gate

Produce Scov.exe with required runtime files, Scov-Setup-x64.exe and portable distribution if practical. Keep user profiles separate from binaries and upstream Helium profiles. Register Windows application/default-browser capabilities without forcing default selection. No admin required for normal browsing. Document unsigned status if signing unavailable. Never disable Windows protections.

Deliver source, reproducible build scripts, patch series, tests, raw benchmark data, screenshots, README.md, BUILD_STATUS.md, DAILY_DRIVER_CHECKLIST.md, BENCHMARK_RESULTS.md, SECURITY.md and third-party notices. Report exact artifact paths, upstream revision, passed/failed/skipped/unverified tests, performance regressions, credential/DRM limitations and security-update status. Do not label experimental builds production-ready. If a full build cannot finish tonight, provide the latest genuinely modified verified artifact if available and exact remaining build commands/blockers. Never pass off unmodified Helium as Scov.

Scov should feel like Helium with the few things that make everyday browsing better, not Helium weighed down by another product. Build now.
