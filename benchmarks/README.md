# Benchmarks

Reproducible measurements for Scov and the pinned unmodified Helium baseline. Nothing in this folder is a performance claim until raw output is committed under `benchmarks/results/` together with the exact machine and build metadata.

## Harness

`bench_baseline.py` is a Windows, stdlib-only Python 3.12 script. It drives a real browser binary with an isolated `--user-data-dir` and records:

| Metric | How it is measured |
| --- | --- |
| `window_seconds` | `CreateProcess` to the first visible top-level `Chrome_WidgetWin_1` window owned by the browser PID (`EnumWindows`). |
| `cdp_seconds` | `CreateProcess` to `DevToolsActivePort` becoming readable (IPC readiness proxy, **not** a paint timestamp). |
| `process_count`, `working_set_bytes`, `private_bytes`, `commit_bytes` | Sum over the browser process tree (`CreateToolhelp32Snapshot` + `GetProcessMemoryInfo`) after settling on the default blank window. |
| `idle_cpu_seconds_per_second` | Sum of process-tree kernel+user time delta divided by wall time over the sample window after settling. `0.01` = 1% of one logical core. |

### Modes

- **fresh** — a brand-new profile directory every run (first-run state, equivalent to first launch).
- **warm** — one init launch + clean close, then measure the next launch on the same profile.

### Fixed flags

All runs add `--no-first-run --no-default-browser-check --remote-debugging-port=0` plus `--user-data-dir=<isolated>`. Extra flags can be passed with `--extra-arg`. The `--no-first-run` flag avoids onboarding; report this whenever comparing to a normal double-click launch.

## Running

```powershell
python benchmarks\bench_baseline.py `
  --browser D:\Scov\helium-windows\build\src\out\Default\chrome.exe `
  --label unmodified-helium-0.23.4.1 `
  --work-dir D:\Scov\bench `
  --runs 5 --settle 8 --sample 5
```

The script opens `about:blank`, writes JSON under `<work-dir>\results\` (or `--out`) and prints a summary. It retries up to three additional CPU intervals if process membership changes or counters are incomplete. The launch time stays fixed. Check `sample_attempts` for the interval used. Failed runs remain in the JSON, are excluded from summary statistics and cause a nonzero exit.

## Rules

- Record machine, OS build, CPU/GPU/RAM, power plan, display refresh rate, browser version/hash, and flags with every result set.
- At least 5 runs per mode for anything quoted; report median and range. Never quote a single run as a result.
- Compare Scov only against the same-revision unmodified Helium baseline built on this machine, and against installed browsers only when their versions and settings are documented.
- Do not claim tab-switching, page-load, video-playback, or Speedometer numbers from this script; those need separate harnesses under `benchmarks/` and raw evidence.
- Close other heavy applications before measuring; note anything that could not be closed.
