#!/usr/bin/env python3
"""Helpers for the free GitHub-hosted staged Scov build.

Subcommands:
  prepare  Clone the pinned upstream Helium checkout into a build root on D:
           and optionally restore a build tree artifact from a previous stage.
  run      Run one upstream build.py --ci stage with a bounded compile budget.
  check    Validate configuration and print local facts (no network, no build).

Only the Python standard library is used for prepare/check. The run subcommand
imports the pinned upstream build.py from the checked-out build root.
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import time
import traceback
from pathlib import Path

SEVEN_ZIP_CANDIDATES = (
    r"C:\ProgramData\chocolatey\bin\7z.exe",
    r"C:\Program Files\7-Zip\7z.exe",
)

# GitHub-hosted jobs are capped at 6 hours. Keep the compile budget below that
# to reserve time for archiving and uploading.
MIN_BUDGET_HOURS = 1.0
MAX_BUDGET_HOURS = 5.5
MAX_COMPILE_JOBS = 8


def find_7z() -> str:
    exe = shutil.which("7z") or shutil.which("7z.exe")
    if exe:
        return exe
    for candidate in SEVEN_ZIP_CANDIDATES:
        if Path(candidate).is_file():
            return candidate
    raise FileNotFoundError("7-Zip (7z.exe) was not found on PATH or in known locations")


def _print_cmd(cmd: list[str]) -> None:
    print("+ " + " ".join(cmd), flush=True)


def _run(cmd: list[str], cwd: Path | None = None, timeout: float | None = None,
         capture: bool = False) -> subprocess.CompletedProcess:
    _print_cmd([str(part) for part in cmd])
    return subprocess.run(
        cmd,
        cwd=str(cwd) if cwd else None,
        check=True,
        timeout=timeout,
        text=True,
        encoding="utf-8",
        errors="replace",
        stdout=subprocess.PIPE if capture else None,
    )


def _git(args: list[str], cwd: Path, timeout: float = 900, capture: bool = False) -> subprocess.CompletedProcess:
    return _run(["git", *args], cwd=cwd, timeout=timeout, capture=capture)


def _print_disk_facts(build_root: Path) -> None:
    for drive in ("C:\\", "D:\\"):
        try:
            usage = shutil.disk_usage(drive)
            print(
                f"disk {drive} free={usage.free / 1024 ** 3:.2f} GiB "
                f"total={usage.total / 1024 ** 3:.2f} GiB",
                flush=True,
            )
        except OSError:
            pass
    if not build_root.exists():
        print(f"build root {build_root} does not exist yet", flush=True)


def clone_upstream(build_root: Path, repo: str, commit: str, submodule_commit: str) -> None:
    # Refuse to replace existing checkouts, even on a mistaken local invocation.
    build_root.mkdir(parents=True, exist_ok=False)

    _git(["init", "-q"], build_root)
    _git(["remote", "add", "origin", f"https://github.com/{repo}.git"], build_root)
    _git(["fetch", "--depth", "1", "origin", commit], build_root)
    _git(["-c", "advice.detachedHead=false", "checkout", "-q", "FETCH_HEAD"], build_root)

    head = _git(["rev-parse", "HEAD"], build_root, capture=True).stdout.strip()
    if head != commit:
        raise RuntimeError(f"upstream HEAD mismatch: expected {commit}, got {head}")

    _git(["submodule", "update", "--init", "--recursive", "--depth", "1"], build_root, timeout=1800)

    submodule_dir = build_root / "helium-chromium"
    sub_head = _git(["rev-parse", "HEAD"], submodule_dir, capture=True).stdout.strip()
    if sub_head != submodule_commit:
        raise RuntimeError(
            f"helium-chromium HEAD mismatch: expected {submodule_commit}, got {sub_head}"
        )
    print(f"upstream pinned: {repo}@{head} helium-chromium@{sub_head}", flush=True)


# These test-only file symlinks point at directories. Windows 7-Zip
# cannot read them as files. Keep every regular file and all link targets.
TEST_LINKS = (
    Path("build/src/content/test/data/file_chooser/dir_with_dir_symlink/symlink"),
    *(Path("build/src/third_party/flatbuffers/src/java/src/test/java") / name
      for name in ("DictionaryLookup", "MyGame", "NamespaceA", "NamespaceC",
                   "optional_scalars", "union_vector")),
)


def archive_tree(root: Path, output: Path) -> int:
    if output.exists():
        raise FileExistsError(output)
    exclusions = [f"-x!{link}" for link in TEST_LINKS if (root / link).is_symlink()]
    print(f"Excluding {len(exclusions)} test links", flush=True)
    _run([find_7z(), "a", "-tzip", str(output.resolve()), str(Path("build/src")),
          "-mx=3", "-mtc=on", *exclusions], cwd=root)
    print(f"archived bytes={output.stat().st_size}", flush=True)
    return 0


def restore_artifact(build_root: Path, artifact_dir: Path) -> None:
    zips = sorted(artifact_dir.glob("*.zip"))
    if not zips:
        raise FileNotFoundError(f"no build tree .zip found in {artifact_dir}")
    if len(zips) > 1:
        raise RuntimeError(f"expected one build tree zip in {artifact_dir}, found {[z.name for z in zips]}")
    archive = zips[0]
    print(f"restoring build tree from {archive} ({archive.stat().st_size / 1024 ** 3:.2f} GiB)", flush=True)
    seven = find_7z()
    _run([seven, "x", str(archive), f"-o{build_root}", "-y"])
    archive.unlink()

    required = [
        build_root / "build" / "src" / "BUILD.gn",
        build_root / "build" / "src" / "out" / "Default" / "build.ninja",
    ]
    missing = [str(p) for p in required if not p.exists()]
    if missing:
        raise RuntimeError(f"restored build tree is missing expected paths: {missing}")


def cmd_prepare(args: argparse.Namespace) -> int:
    build_root = Path(args.build_root).resolve()
    print(f"prepare build_root={build_root} from_artifact={args.from_artifact}", flush=True)
    _print_disk_facts(build_root)
    clone_upstream(build_root, args.upstream_repo, args.upstream_commit, args.submodule_commit)
    if args.from_artifact:
        artifact_dir = Path(args.artifact_dir).resolve()
        restore_artifact(build_root, artifact_dir)
        print("build tree restored", flush=True)
    _print_disk_facts(build_root)
    return 0


SHARDS = {
    "graphics": ("skia", "angle_common"),
    "media": ("libvpx", "libyuv", "opus"),
    "engine": ("v8_base_without_compiler",),
    "core": ("base", "libxml", "libpng", "libjpeg", "libwebp"),
}


def load_scov_patches() -> list[Path]:
    patch_dir = Path(__file__).resolve().parents[2] / "patches" / "scov"
    series = patch_dir / "series"
    if series.is_file():
        names = [
            line.strip()
            for line in series.read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.strip().startswith("#")
        ]
    else:
        names = ["vertical-layout.patch"]
    patches = [patch_dir / name for name in names]
    missing = [str(p) for p in patches if not p.is_file()]
    if missing:
        raise FileNotFoundError(f"missing Scov patch file(s): {missing}")
    return patches


def apply_scov_patches(root: Path, *, restored: bool) -> None:
    """Only change a fresh prepared tree. Restores must already be patched."""
    patches = load_scov_patches()
    command = ["git", "apply", "--no-index", "--directory=build/src"]
    if not restored:
        for patch in patches:
            _run([*command, "--check", str(patch)], cwd=root)
            _run([*command, str(patch)], cwd=root)
    for patch in reversed(patches):
        _run([*command, "--check", "--reverse", str(patch)], cwd=root)


def apply_sidebar(root: Path, *, restored: bool) -> None:
    apply_scov_patches(root, restored=restored)


def cmd_run(args: argparse.Namespace) -> int:
    build_root = Path(args.build_root).resolve()
    for rel in ("build.py", "scripts/gn.py", "scripts/__init__.py"):
        if not (build_root / rel).is_file():
            print(f"missing upstream file: {build_root / rel}", file=sys.stderr)
            return 1

    jobs = int(args.jobs)
    if not 1 <= jobs <= MAX_COMPILE_JOBS:
        print(f"--jobs must be between 1 and {MAX_COMPILE_JOBS}", file=sys.stderr)
        return 1

    budget_hours = float(args.budget_hours)
    if not MIN_BUDGET_HOURS <= budget_hours <= MAX_BUDGET_HOURS:
        print(
            f"--budget-hours must be between {MIN_BUDGET_HOURS} and {MAX_BUDGET_HOURS}",
            file=sys.stderr,
        )
        return 1

    started_at = int(args.started_at)
    now = int(time.time())
    elapsed = now - started_at
    if elapsed < 0 or elapsed > 6 * 3600:
        print(f"implausible --started-at {started_at} (now={now}, elapsed={elapsed}s)", file=sys.stderr)
        return 1

    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, OSError):
        pass

    os.chdir(build_root)
    sys.path.insert(0, str(build_root))

    import build as upstream_build  # noqa: E402  (pinned upstream module)

    if args.scov_sidebar:
        if args.shard:
            raise ValueError("Only the full browser coordinator applies the UI patch")
        if (upstream_build.SOURCE_TREE / "BUILD.gn").exists():
            apply_scov_patches(build_root, restored=True)
        else:
            prepare = upstream_build.prepare_source

            def prepare_scov(options):
                prepare(options)
                apply_scov_patches(build_root, restored=False)

            upstream_build.prepare_source = prepare_scov

    # sccache 0.22.0 marks -fmodules-cache-path non-cacheable; disable Clang
    # modules whenever sccache is active, matching upstream's remoteexec guard.
    if not upstream_build.remoteexec.enabled() and shutil.which("sccache"):
        orig_gn_args = upstream_build.gn.args

        def sccache_gn_args(arm, dev):
            flags = orig_gn_args(arm, dev)
            if 'cc_wrapper = "sccache"' in flags and "use_clang_modules" not in flags:
                flags += "use_clang_modules = false\n"
            return flags

        upstream_build.gn.args = sccache_gn_args

    if args.shard:
        if not shutil.which("sccache") or upstream_build.remoteexec.enabled():
            raise RuntimeError("worker requires local sccache and no remote execution")
        # Siso owns the dependency graph on each worker. Only compiler cache
        # entries cross machines, never partial Ninja graphs or linked outputs.
        upstream_build.gn.RELEASE_TARGETS = SHARDS[args.shard]

    upstream_build._CI_STAGE_SECONDS = budget_hours * 3600

    argv = ["build.py", "--ci", str(started_at), "-j", str(jobs)]
    try:
        seven = find_7z()
    except FileNotFoundError:
        seven = None
    if seven:
        argv += ["--7z-path", seven]

    print(
        f"stage run: cwd={build_root} jobs={jobs} budget={budget_hours}h "
        f"elapsed_before_compile={elapsed}s",
        flush=True,
    )
    _print_disk_facts(build_root)

    old_argv = sys.argv
    sys.argv = argv
    rc = 1
    try:
        upstream_build.main()
        rc = 0
    except SystemExit as exc:
        code = exc.code
        if code is None:
            rc = 0
        elif isinstance(code, int):
            rc = code
        else:
            print(f"upstream build exited with message: {code}", file=sys.stderr)
            rc = 1
    except subprocess.CalledProcessError as exc:
        print(f"upstream build command failed with exit code {exc.returncode}", file=sys.stderr)
        rc = exc.returncode if isinstance(exc.returncode, int) and exc.returncode != 0 else 1
    except Exception:
        traceback.print_exc()
        rc = 1
    finally:
        sys.argv = old_argv

    elapsed = time.time() - started_at
    print(f"stage result: rc={rc} elapsed={elapsed:.1f}s budget_seconds={budget_hours * 3600:.0f}", flush=True)
    if rc == 42:
        print("stage timed out by design; build tree will be archived for the next stage", flush=True)
    elif rc == 0:
        print("upstream build reported completion", flush=True)
    return rc


def cmd_check(args: argparse.Namespace) -> int:
    jobs = int(args.jobs)
    if not 1 <= jobs <= MAX_COMPILE_JOBS:
        print(f"--jobs must be between 1 and {MAX_COMPILE_JOBS}", file=sys.stderr)
        return 1
    budget_hours = float(args.budget_hours)
    if not MIN_BUDGET_HOURS <= budget_hours <= MAX_BUDGET_HOURS:
        print(
            f"--budget-hours must be between {MIN_BUDGET_HOURS} and {MAX_BUDGET_HOURS}",
            file=sys.stderr,
        )
        return 1
    for label, value in (
        ("upstream_repo", args.upstream_repo),
        ("upstream_commit", args.upstream_commit),
        ("submodule_commit", args.submodule_commit),
    ):
        if not value or any(ch.isspace() for ch in value):
            print(f"invalid --{label.replace('_', '-')}: {value!r}", file=sys.stderr)
            return 1
    if len(args.upstream_commit) != 40 or len(args.submodule_commit) != 40:
        print("upstream and submodule commits must be full 40-character SHAs", file=sys.stderr)
        return 1
    try:
        seven = find_7z()
    except FileNotFoundError as exc:
        print(f"WARNING: {exc}", file=sys.stderr)
        seven = None
    print(
        f"ok: upstream={args.upstream_repo}@{args.upstream_commit} "
        f"submodule={args.submodule_commit} jobs={jobs} budget={budget_hours}h "
        f"python={sys.version.split()[0]} seven_zip={seven}",
        flush=True,
    )
    _print_disk_facts(Path(args.build_root))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)

    archive = sub.add_parser("archive", help="save an incremental build checkpoint")
    archive.add_argument("--build-root", required=True, type=Path)
    archive.add_argument("--output", required=True, type=Path)
    archive.set_defaults(func=lambda args: archive_tree(args.build_root, args.output))

    prepare = sub.add_parser("prepare", help="clone pinned upstream and optionally restore a build tree")
    prepare.add_argument("--build-root", required=True, type=Path)
    prepare.add_argument("--upstream-repo", required=True)
    prepare.add_argument("--upstream-commit", required=True)
    prepare.add_argument("--submodule-commit", required=True)
    prepare.add_argument("--from-artifact", action="store_true")
    prepare.add_argument("--artifact-dir", type=Path, default=Path(r"D:\scov-artifact"))
    prepare.set_defaults(func=cmd_prepare)

    run = sub.add_parser("run", help="run one bounded upstream build.py --ci stage")
    run.add_argument("--build-root", required=True, type=Path)
    run.add_argument("--started-at", required=True, type=int)
    run.add_argument("--jobs", required=True)
    run.add_argument("--budget-hours", required=True)
    run.add_argument("--scov-sidebar", action="store_true")
    run.add_argument("--shard", choices=SHARDS)
    run.set_defaults(func=cmd_run)

    check = sub.add_parser("check", help="validate stage configuration without building")
    check.add_argument("--build-root", type=Path, default=Path(r"D:\helium-windows"))
    check.add_argument("--upstream-repo", default="imputnet/helium-windows")
    check.add_argument("--upstream-commit", default="a2c0cdd211aee6263fe5c26de1af7702d48d2a2a")
    check.add_argument("--submodule-commit", default="e90dedf85ec38c4fdf6baf7374faedf627c8c736")
    check.add_argument("--jobs", default="4")
    check.add_argument("--budget-hours", default="5.0")
    check.set_defaults(func=cmd_check)

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
