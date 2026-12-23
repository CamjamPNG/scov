# Windows x64 build feasibility

## Decision

Try a public, standard GitHub Actions runner first. The [Scov probe](https://github.com/CamjamPNG/scov/actions/runs/51253433215) measured four logical processors, 15.99 GiB RAM (13.36 available), 27.83 GiB free on C and 147.01 GiB free on D. VS 2026 was present. SDK 10.0.28000.0 installed successfully and a 700 MB test upload succeeded. This is a snapshot of one VM. It does not establish a minimum disk allocation, sustained throughput or permission to store an arbitrarily large checkpoint.

[Chromium's Windows instructions](https://chromium.googlesource.com/chromium/src/+/HEAD/docs/windows_build_instructions.md) require 100 GB free on NTFS and 8 GB RAM and recommend more than 16 GB. Our two compressed Chromium downloads alone total 4.54 GB. Extraction, the object tree, PGO, linker working space, installer and a simultaneous ZIP can exhaust the remaining disk. Four compile jobs limit memory pressure. Linking may still fail. The trial checks for 100 GiB free on D before setup.

## Upstream evidence

- [Helium's pinned workflow](https://github.com/imputnet/helium-windows/tree/a2c0cdd211aee6263fe5c26de1af7702d48d2a2a/.github/workflows) chains resumable jobs, packages on completion and supports separate signing credentials. [Its December 18 release run](https://github.com/imputnet/helium-windows/actions/runs/50260957577) used `depot-windows-2025-64`. Its runtime cannot predict standard runner performance.
- [ungoogled-chromium's Windows workflow](https://github.com/ungoogled-software/ungoogled-chromium-windows/blob/master/.github/workflows/reusable-build.yml) also passes artifacts between jobs. [A successful x64 run](https://github.com/ungoogled-software/ungoogled-chromium-windows/actions/runs/50365783134) used `windows-2022` and took about 32 hours including orchestration. Its compiler flags, dependencies and image differ.

- [Cromite](https://github.com/uazo/cromite/blob/master/.github/workflows/build_cromite.yaml) cross-compiles Windows x64 in a Linux environment with a mounted Windows SDK and persistent output volume. A fresh GitHub VM does not provide those mounts.

## Distributed compilation and persistent compiler cache

Run [Distributed Windows compilation](https://github.com/CamjamPNG/scov/actions/workflows/windows-accelerated.yml) manually on public main. Its concurrency group is independent of the baseline. An existing run always uses the workflow revision it started with.

- **probe** (default) uses four Windows runners to compile one C++ file each. A fifth VM restores the four caches, requests all four compilations, links the objects and checks the executable's exit status. The check requires four compiler hits. Dispatch again on the same revision to test persistent reuse. The worker compilation steps should be skipped on exact hits.
- **build** uses four parallel target groups on cold caches. Graphics builds Skia and ANGLE common code. Media builds libvpx, libyuv and Opus. Engine builds V8 base without the compiler. Core builds base and XML and image libraries. Each worker prepares the pinned upstream source independently, runs Siso for its own targets with four jobs and saves compiler objects on completion or the planned cutoff. Even partial caches can be useful. A worker with a matching cache skips its compilation.

The coordinator restores the four content-addressed sccache directories into one local cache before each full stage. It still builds the complete upstream graph, including the installer. Missing objects compile normally. Workers never merge Ninja state, generated trees or linked binaries. Only the coordinator checkpoints the full tree and runs browser validation. The accelerations are target-level parallelism and object reuse. There is no external worker service or network compiler endpoint.

Workers use the pinned Windows sccache binary after verifying its SHA-256. Helium detects it during GN generation. Cache keys separate the probe from browser builds and include both upstream revisions and hashes of the stage workflow and helper scripts. Only exact keys are restored. Build workers have a 960 MiB local cache target and reject saves over 1 GiB. The coordinator uses 8 GiB of temporary disk cache and never uploads that cache. The budget job checks reported repository usage with 4.7 GB of headroom for a build or 100 MB for a probe under a 9.9 GB ceiling. This check does not reserve storage against unrelated writers. No additional storage is purchased.

[Actions caches](https://docs.github.com/en/actions/reference/workflows-and-actions/dependency-caching) are immutable and subject to eviction. A partially populated worker cache remains fixed until eviction, deletion or a key change. Never cache credentials. Use the Actions cache page to inspect entries beginning with `scov-v1-build-`. A capacity check can block a build even if the caches are warm. The one-day Siso checkpoint serves a separate purpose and is scoped to its workflow run.

Measure total elapsed time including worker setup and transfers. Worker graphs overlap, tools and flags may change, and some compilations cannot be cached. Cold builds may take longer. Use the compiler statistics in each job summary and compare against the same pinned baseline before attributing a speedup. The small probe verifies transport and reuse only.

## Baseline limits and operation

GitHub documents [free standard public runners](https://docs.github.com/en/billing/concepts/product-billing/github-actions) and a [six-hour job ceiling](https://docs.github.com/en/actions/reference/limits). The default 10 GB repository cache cannot be assumed to hold a full Chromium tree. We use no paid runners, external build service, expanded cache or signing service. Keep the repository public. Check storage policy before moving to a private repository.

Run **Windows x64 baseline trial** on main from Actions. It uses read-only repository permissions, pinned actions and pinned Helium revisions. No pull request triggers or personal runner are involved. The machine running the separate local compile must stay on for that compile. The hosted trial runs independently.

Each of up to twelve jobs reserves approximately one hour for saving state or validation. Upstream exit 42 requests a checkpoint. The ZIP includes source, generated files and incremental Siso output at a stable path. A later VM downloads the same run's artifact, restores timestamps and resumes. There is no persistent cross-run compiler cache. A changed VM image or file metadata can invalidate work. Setup, download, extraction and archive transfer all consume job time. Failed uploads, premature termination, one-day checkpoint expiry or exhaustion of all stages can require a fresh trial. Check the failed step before retrying. Do not use a new dispatch to resume a previous run.

The checkpoint omits seven test-only symbolic links listed in [cloud_stage.py](../tools/ci/cloud_stage.py). Windows 7-Zip reported access denied when reading these links to directories. Exclusions apply only when the named paths are symbolic links. An ordinary file at the same path stays in the archive. Other 7-Zip warnings still fail the step. Restored trees lack those links and should not be used to run the affected file chooser or FlatBuffers Java tests.

On successful compilation the workflow checks build outputs, version metadata, headless DOM rendering, a visible window, DevTools and shutdown. It requires five fresh and five warm measurements and saves an unsigned mini installer, SHA-256 and JSON reports for four days. VM measurements must be compared separately from local results. No install/uninstall, protected video, credential storage, sandbox audit, extensions or crash recovery is certified by this workflow. The upstream baseline is not a Scov release. No release token or publishing step is enabled.

If full checkpoints or linking fail consistently, keep the existing local source and output together. Use a separately administered private runner repository for any persistent fallback. [GitHub cautions against exposing self-hosted machines to public repositories](https://docs.github.com/en/actions/how-tos/manage-runners/self-hosted-runners/add-runners). A fallback requires an online machine, exclusive access to the output, a restricted account, trusted changes only and a separate release job after installer verification.
