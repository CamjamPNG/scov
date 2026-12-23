# Contributing to Scov

Thanks for helping. Scov is early: the repository is bootstrapping and there is no browser code yet. Please open an issue or discussion before starting large changes so the work stays aligned with the spec.

## Ground rules

- Read [docs/Scov_Master_Prompt_v2.md](docs/Scov_Master_Prompt_v2.md) first. Performance, security, and user-state safety take priority over new features.
- Keep Scov changes small, isolated, and easy to rebase onto newer Helium revisions.
- Never claim a result (performance, test pass, compatibility) that was not measured or verified on this machine/build. Record hardware and commands.
- No telemetry, ads, AI integrations, or new background services.
- Do not trade sandboxing, site isolation, certificate checks, or safe-browsing protections for speed.
- Preserve upstream licenses and attribution; update [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) when adding code or assets.

## Workflow

1. Branch from `main` (for example `feat/sidebar-favorites` or `fix/session-restore`).
2. Make focused commits. Conventional commit prefixes (`feat:`, `fix:`, `docs:`, `perf:`, `chore:`) are preferred.
3. Update the relevant docs:
   - build/toolchain/artifact changes → [BUILD_STATUS.md](BUILD_STATUS.md)
   - verified feature coverage → [DAILY_DRIVER_CHECKLIST.md](DAILY_DRIVER_CHECKLIST.md)
   - performance data → [BENCHMARK_RESULTS.md](BENCHMARK_RESULTS.md) with raw data and scripts
4. Open a pull request using the template and describe exactly what was tested.

## Status language

Use these terms consistently in docs and PRs:

- **Verified** — reproduced on a packaged build with the steps recorded.
- **Blocked** — attempted, with the precise blocker documented.
- **Not started** — no work done yet.
- **Unverified** — code exists but was not run.

Nothing experimental should be described as production-ready.
