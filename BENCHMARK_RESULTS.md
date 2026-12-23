# Benchmark Results

No measurements have been taken yet. Nothing in this file should be treated as a performance claim until raw data and scripts are committed alongside it.

## Methodology (planned)

- Compare Scov against unmodified Helium at the same pinned revision, plus installed Zen / Chrome / Edge / Brave where available.
- Clean, isolated profiles; comparable settings; separate cold and warm runs.
- Record hardware, OS, browser versions, power mode, extensions, blocking configuration, cache state, and network conditions with every run.
- Local deterministic pages for core timing; real-site smoke tests for sanity only.
- At least 5 repetitions where practical; report median and p95.
- Raw data and scripts are committed under `benchmarks/` (not yet created).

## Metrics (planned)

- Startup to usable address bar (cold and warm)
- Process-tree private working set and commit
- Idle CPU / GPU after settling on a blank page
- Tabs: 1 / 5 / 10 / 20 / 50
- Tab and workspace switching latency
- Session restore time
- Page load timing on fixture pages
- Speedometer (where available)
- YouTube dropped frames / playback stability
- Blocking on vs. off (where relevant)

## Target summary

These are engineering goals from the spec, not promised results.

| Metric | Goal |
| --- | --- |
| Regression vs. unmodified Helium | Investigate > 5% median regression in startup, memory, or page benchmarks |
| Warm launch to usable address bar | ~500 ms or less on capable hardware |
| Cold launch | ~2 s or less where achievable |
| Resident tab switch / address-bar interaction | p95 under 100 ms |
| Interaction smoothness | 60 fps on 60 Hz displays, no recurring idle animation work |
| Idle CPU | Below 1% of total system capacity on a controlled blank-page workload after settling |

## Hardware under test

| Field | Value |
| --- | --- |
| Not yet recorded | — |

## Results

None yet.
