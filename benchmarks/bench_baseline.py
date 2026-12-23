#!/usr/bin/env python3
"""Reproducible baseline benchmark harness for Scov / unmodified Helium.

Stdlib-only (Windows). Measures, per run:
  - time until the main browser window is visible
  - time until the DevTools port file appears (browser IPC ready)
  - process-tree count, private working set and commit after settling on a blank window
  - idle CPU seconds per wall second over a short sampling window

Nothing here is a claim until raw JSON is committed under benchmarks/results/.

Usage:
  python benchmarks/bench_baseline.py --browser <path>\\chrome.exe \
      --label unmodified-helium-0.23.4.1 --work-dir D:\\Scov\\bench \
      --runs 5 --settle 8 --sample 5
"""
from __future__ import annotations

import argparse
import ctypes
import ctypes.wintypes as wintypes
import json
import os
import platform
import shutil
import statistics
import subprocess
import sys
import time
import uuid
from pathlib import Path

PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
PROCESS_QUERY_INFORMATION = 0x0400
TH32CS_SNAPPROCESS = 0x00000002
WM_CLOSE = 0x0010
INVALID_HANDLE_VALUE = ctypes.c_void_p(-1).value

kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
user32 = ctypes.WinDLL("user32", use_last_error=True)
psapi = ctypes.WinDLL("psapi", use_last_error=True)


class PROCESSENTRY32W(ctypes.Structure):
    _fields_ = [
        ("dwSize", wintypes.DWORD),
        ("cntUsage", wintypes.DWORD),
        ("th32ProcessID", wintypes.DWORD),
        ("th32DefaultHeapID", ctypes.c_void_p),
        ("th32ModuleID", wintypes.DWORD),
        ("cntThreads", wintypes.DWORD),
        ("th32ParentProcessID", wintypes.DWORD),
        ("pcPriClassBase", ctypes.c_long),
        ("dwFlags", wintypes.DWORD),
        ("szExeFile", wintypes.WCHAR * 260),
    ]


class PROCESS_MEMORY_COUNTERS_EX(ctypes.Structure):
    _fields_ = [
        ("cb", wintypes.DWORD),
        ("PageFaultCount", wintypes.DWORD),
        ("PeakWorkingSetSize", ctypes.c_size_t),
        ("WorkingSetSize", ctypes.c_size_t),
        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
        ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
        ("PagefileUsage", ctypes.c_size_t),
        ("PeakPagefileUsage", ctypes.c_size_t),
        ("PrivateUsage", ctypes.c_size_t),
    ]


class FILETIME(ctypes.Structure):
    _fields_ = [("dwLowDateTime", wintypes.DWORD), ("dwHighDateTime", wintypes.DWORD)]


kernel32.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
kernel32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
kernel32.Process32FirstW.argtypes = [wintypes.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
kernel32.Process32FirstW.restype = wintypes.BOOL
kernel32.Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
kernel32.Process32NextW.restype = wintypes.BOOL
kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
kernel32.OpenProcess.restype = wintypes.HANDLE
kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
kernel32.CloseHandle.restype = wintypes.BOOL
kernel32.GetProcessTimes.argtypes = [
    wintypes.HANDLE,
    ctypes.POINTER(FILETIME),
    ctypes.POINTER(FILETIME),
    ctypes.POINTER(FILETIME),
    ctypes.POINTER(FILETIME),
]
kernel32.GetProcessTimes.restype = wintypes.BOOL
psapi.GetProcessMemoryInfo.argtypes = [
    wintypes.HANDLE,
    ctypes.POINTER(PROCESS_MEMORY_COUNTERS_EX),
    wintypes.DWORD,
]
psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
user32.EnumWindows.argtypes = [ctypes.c_void_p, wintypes.LPARAM]
user32.EnumWindows.restype = wintypes.BOOL
user32.IsWindowVisible.argtypes = [wintypes.HWND]
user32.IsWindowVisible.restype = wintypes.BOOL
user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
user32.GetWindowThreadProcessId.restype = wintypes.DWORD
user32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
user32.GetWindowTextLengthW.restype = ctypes.c_int
user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
user32.GetWindowTextW.restype = ctypes.c_int
user32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
user32.GetClassNameW.restype = ctypes.c_int
user32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
user32.PostMessageW.restype = wintypes.BOOL
user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
user32.GetWindowRect.restype = wintypes.BOOL


def _filetime_to_100ns(ft: FILETIME) -> int:
    return (ft.dwHighDateTime << 32) | ft.dwLowDateTime


def snapshot_processes() -> dict[int, dict]:
    """Return pid -> {ppid, exe}."""
    snap = kernel32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    if snap == INVALID_HANDLE_VALUE:
        return {}
    procs: dict[int, dict] = {}
    try:
        entry = PROCESSENTRY32W()
        entry.dwSize = ctypes.sizeof(PROCESSENTRY32W)
        ok = kernel32.Process32FirstW(snap, ctypes.byref(entry))
        while ok:
            procs[int(entry.th32ProcessID)] = {
                "ppid": int(entry.th32ParentProcessID),
                "exe": entry.szExeFile,
            }
            ok = kernel32.Process32NextW(snap, ctypes.byref(entry))
    finally:
        kernel32.CloseHandle(snap)
    return procs


def descendants(root_pid: int, procs: dict[int, dict]) -> list[int]:
    children: dict[int, list[int]] = {}
    for pid, info in procs.items():
        children.setdefault(info["ppid"], []).append(pid)
    result = []
    stack = [root_pid]
    while stack:
        pid = stack.pop()
        result.append(pid)
        stack.extend(children.get(pid, []))
    return result


def process_mem_cpu(pid: int) -> dict | None:
    handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION | PROCESS_QUERY_INFORMATION, False, pid)
    if not handle:
        handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not handle:
        return None
    try:
        counters = PROCESS_MEMORY_COUNTERS_EX()
        counters.cb = ctypes.sizeof(PROCESS_MEMORY_COUNTERS_EX)
        ok = psapi.GetProcessMemoryInfo(handle, ctypes.byref(counters), counters.cb)
        if not ok:
            return None
        creation, exit_t, kernel_t, user_t = FILETIME(), FILETIME(), FILETIME(), FILETIME()
        cpu_100ns = None
        if kernel32.GetProcessTimes(
            handle, ctypes.byref(creation), ctypes.byref(exit_t), ctypes.byref(kernel_t), ctypes.byref(user_t)
        ):
            cpu_100ns = _filetime_to_100ns(kernel_t) + _filetime_to_100ns(user_t)
        return {
            "working_set": int(counters.WorkingSetSize),
            "private_bytes": int(counters.PrivateUsage),
            "commit": int(counters.PagefileUsage),
            "cpu_100ns": cpu_100ns,
        }
    finally:
        kernel32.CloseHandle(handle)


def tree_stats(root_pid: int, procs: dict[int, dict]) -> dict:
    pids = descendants(root_pid, procs)
    total_ws = total_priv = total_commit = 0
    total_cpu = 0
    counted = 0
    missing_cpu = 0
    for pid in pids:
        info = process_mem_cpu(pid)
        if not info:
            continue
        counted += 1
        total_ws += info["working_set"]
        total_priv += info["private_bytes"]
        total_commit += info["commit"]
        if info["cpu_100ns"] is None:
            missing_cpu += 1
        else:
            total_cpu += info["cpu_100ns"]
    return {
        "process_count": len(pids),
        "measured_processes": counted,
        "working_set_bytes": total_ws,
        "private_bytes": total_priv,
        "commit_bytes": total_commit,
        "cpu_100ns": total_cpu if not missing_cpu else None,
    }


def find_main_window(browser_pid: int) -> tuple[int, str, str] | None:
    found: list[tuple[int, str, str]] = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def callback(hwnd, _lparam):
        pid = wintypes.DWORD(0)
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if pid.value != browser_pid or not user32.IsWindowVisible(hwnd):
            return True
        rect = wintypes.RECT()
        if not user32.GetWindowRect(hwnd, ctypes.byref(rect)):
            return True
        if rect.right - rect.left < 200 or rect.bottom - rect.top < 100:
            return True
        length = user32.GetWindowTextLengthW(hwnd)
        title_buf = ctypes.create_unicode_buffer(max(length + 1, 2))
        user32.GetWindowTextW(hwnd, title_buf, len(title_buf))
        class_buf = ctypes.create_unicode_buffer(256)
        user32.GetClassNameW(hwnd, class_buf, len(class_buf))
        if class_buf.value == "Chrome_WidgetWin_1":
            found.append((int(hwnd), title_buf.value, class_buf.value))
            return False
        return True

    user32.EnumWindows(callback, 0)
    if not found:
        return None
    return found[0]


def devtools_ready(profile_dir: Path) -> tuple[bool, int | None]:
    port_file = profile_dir / "DevToolsActivePort"
    if not port_file.exists():
        return False, None
    try:
        lines = port_file.read_text(encoding="utf-8", errors="ignore").splitlines()
        port = int(lines[0]) if lines else 0
        return (True, port) if 0 < port <= 65535 else (False, None)
    except (OSError, ValueError):
        return False, None


def close_browser(proc: subprocess.Popen, hwnd: int | None) -> float | None:
    """Try a graceful window close; return seconds until exit or None if force-killed."""
    t0 = time.perf_counter()
    if hwnd:
        user32.PostMessageW(hwnd, WM_CLOSE, 0, 0)
    deadline = t0 + 15
    while time.perf_counter() < deadline:
        if proc.poll() is not None:
            return time.perf_counter() - t0
        time.sleep(0.05)
    subprocess.run(
        ["taskkill", "/PID", str(proc.pid), "/T", "/F"],
        capture_output=True,
        text=True,
        check=False,
    )
    try:
        proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
        pass
    return None


def launch_browser(browser: Path, profile_dir: Path, extra_args: list[str], wait_timeout: float) -> dict:
    cmd = [
        str(browser),
        f"--user-data-dir={profile_dir}",
        "--no-first-run",
        "--no-default-browser-check",
        "--remote-debugging-port=0",
        *extra_args,
        "about:blank",
    ]
    (profile_dir / "DevToolsActivePort").unlink(missing_ok=True)
    t0 = time.perf_counter()
    proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    window_seconds = None
    window_title = None
    hwnd = None
    cdp_seconds = None
    cdp_port = None
    deadline = t0 + wait_timeout
    while time.perf_counter() < deadline:
        if proc.poll() is not None:
            break
        if hwnd is None:
            win = find_main_window(proc.pid)
            if win:
                hwnd, window_title, _cls = win
                window_seconds = time.perf_counter() - t0
        if cdp_seconds is None:
            ok, port = devtools_ready(profile_dir)
            if ok:
                cdp_seconds = time.perf_counter() - t0
                cdp_port = port
        if window_seconds is not None and cdp_seconds is not None:
            break
        time.sleep(0.02)
    return {
        "proc": proc,
        "hwnd": hwnd,
        "window_title": window_title,
        "window_seconds": window_seconds,
        "cdp_seconds": cdp_seconds,
        "cdp_port": cdp_port,
    }


def measure_run(browser: Path, profile_dir: Path, settle: float, sample: float, wait_timeout: float,
                extra_args: list[str], close_after: bool) -> dict:
    result: dict = {"profile": str(profile_dir)}
    launched = launch_browser(browser, profile_dir, extra_args, wait_timeout)
    proc = launched.pop("proc")
    hwnd = launched.pop("hwnd")
    result.update(launched, browser_pid=proc.pid)
    try:
        if proc.poll() is not None or not hwnd or not launched["cdp_port"]:
            result["error"] = "browser exited or launch timed out"
        elif not close_after:
            time.sleep(settle)
            # Child processes can exit during startup. Discard unstable CPU
            # intervals without relaunching or changing the startup timing.
            for attempt in range(1, 5):
                result["sample_attempts"] = attempt
                before = snapshot_processes()
                stats = tree_stats(proc.pid, before)
                cpu_a = stats.pop("cpu_100ns")
                result.update(stats)
                start = time.perf_counter()
                time.sleep(sample)
                after = snapshot_processes()
                end_stats = tree_stats(proc.pid, after)
                cpu_b = end_stats["cpu_100ns"]
                wall = time.perf_counter() - start
                if (proc.poll() is not None or not stats["working_set_bytes"]
                        or any(m["measured_processes"] != m["process_count"] for m in (stats, end_stats))
                        or set(descendants(proc.pid, before)) != set(descendants(proc.pid, after))
                        or cpu_a is None or cpu_b is None or cpu_b < cpu_a):
                    if proc.poll() is not None:
                        result["error"] = "browser exited during sampling"
                        break
                    continue
                rate = (cpu_b - cpu_a) / 1e7 / wall
                result["idle_cpu_seconds_per_second"] = rate
                result["idle_cpu_percent_of_one_core"] = 100 * rate
                break
            else:
                result["error"] = "no complete CPU interval with stable process membership"
    finally:
        result["close_seconds"] = close_browser(proc, hwnd)
        if result["close_seconds"] is None or proc.returncode != 0:
            result.setdefault("error", "unclean shutdown")
    return result


def summarize(metric: str, values: list[float]) -> dict:
    clean = sorted(v for v in values if v is not None)
    if not clean:
        return {"n": 0}
    out = {
        "n": len(clean),
        "median": statistics.median(clean),
        "min": clean[0],
        "max": clean[-1],
    }
    if len(clean) > 1:
        out["stdev"] = statistics.stdev(clean)
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--browser", required=True, type=Path, help="Path to chrome.exe")
    parser.add_argument("--label", required=True, help="Label recorded in the JSON result")
    parser.add_argument("--work-dir", type=Path, default=Path("D:/Scov/bench"))
    parser.add_argument("--runs", type=int, default=5)
    parser.add_argument("--settle", type=float, default=8.0, help="Seconds to settle before memory/CPU sample")
    parser.add_argument("--sample", type=float, default=5.0, help="Seconds to sample idle CPU")
    parser.add_argument("--wait-timeout", type=float, default=60.0)
    parser.add_argument("--extra-arg", action="append", default=[], help="Extra browser argument (repeatable)")
    parser.add_argument("--out", type=Path, help="JSON output path (default under work-dir)")
    args = parser.parse_args()
    if args.runs < 1 or args.sample <= 0 or args.wait_timeout <= 0 or args.settle < 0:
        parser.error("invalid run count or measurement duration")

    browser = args.browser.resolve()
    if not browser.is_file():
        print(f"browser not found: {browser}", file=sys.stderr)
        return 2
    args.work_dir.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    out_path = args.out or args.work_dir / "results" / f"{args.label}-{stamp}.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)

    doc: dict = {
        "label": args.label,
        "browser": str(browser),
        "browser_size_bytes": browser.stat().st_size,
        "browser_mtime": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(browser.stat().st_mtime)),
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "machine": {
            "platform": platform.platform(),
            "processor": platform.processor(),
            "logical_cpus": os.cpu_count(),
            "hostname": platform.node(),
        },
        "method": {
            "flags": [
                "--no-first-run",
                "--no-default-browser-check",
                "--remote-debugging-port=0",
                *args.extra_arg,
                "about:blank",
            ],
            "settle_seconds": args.settle,
            "sample_seconds": args.sample,
            "runs": args.runs,
            "notes": [
                "window_seconds is time from CreateProcess to a visible top-level Chrome_WidgetWin_1 window for the browser PID",
                "cdp_seconds is time until DevToolsActivePort is readable; an IPC readiness proxy, not a paint timestamp",
                "fresh = new profile dir per run; warm = same profile after one clean init launch and close",
                "memory is the sum over the process tree of WorkingSetSize, PrivateUsage and PagefileUsage",
                "idle_cpu is CPU seconds / wall seconds across the process tree after settle_seconds on about:blank",
            ],
        },
        "runs": {"fresh": [], "warm": []},
    }

    for i in range(args.runs):
        fresh_dir = args.work_dir / "profiles" / f"{args.label}-fresh-{uuid.uuid4().hex[:8]}"
        r = measure_run(browser, fresh_dir, args.settle, args.sample, args.wait_timeout, args.extra_arg, close_after=False)
        r["run"] = i + 1
        doc["runs"]["fresh"].append(r)
        print(f"[fresh {i + 1}/{args.runs}] window={r.get('window_seconds')} cdp={r.get('cdp_seconds')} "
              f"ws={r.get('working_set_bytes')} err={r.get('error')}", flush=True)
        shutil.rmtree(fresh_dir, ignore_errors=True)

        warm_dir = args.work_dir / "profiles" / f"{args.label}-warm-{uuid.uuid4().hex[:8]}"
        init = measure_run(browser, warm_dir, 0.0, 0.0, args.wait_timeout, args.extra_arg, close_after=True)
        if init.get("error"):
            print(f"[warm {i + 1}/{args.runs}] init launch failed: {init}", flush=True)
            doc["runs"]["warm"].append({"run": i + 1, "error": "init launch failed", "init": init})
        else:
            rw = measure_run(browser, warm_dir, args.settle, args.sample, args.wait_timeout, args.extra_arg, close_after=False)
            rw["run"] = i + 1
            rw["init_window_seconds"] = init.get("window_seconds")
            doc["runs"]["warm"].append(rw)
            print(f"[warm {i + 1}/{args.runs}] window={rw.get('window_seconds')} cdp={rw.get('cdp_seconds')} "
                  f"ws={rw.get('working_set_bytes')} err={rw.get('error')}", flush=True)
        shutil.rmtree(warm_dir, ignore_errors=True)

    summary: dict = {}
    for mode in ("fresh", "warm"):
        runs = [r for r in doc["runs"][mode] if not r.get("error")]
        summary[mode] = {
            "window_seconds": summarize("window_seconds", [r.get("window_seconds") for r in runs]),
            "cdp_seconds": summarize("cdp_seconds", [r.get("cdp_seconds") for r in runs]),
            "process_count": summarize("process_count", [r.get("process_count") for r in runs]),
            "working_set_bytes": summarize("working_set_bytes", [r.get("working_set_bytes") for r in runs]),
            "private_bytes": summarize("private_bytes", [r.get("private_bytes") for r in runs]),
            "commit_bytes": summarize("commit_bytes", [r.get("commit_bytes") for r in runs]),
            "idle_cpu_seconds_per_second": summarize(
                "idle_cpu_seconds_per_second", [r.get("idle_cpu_seconds_per_second") for r in runs]
            ),
        }
    doc["summary"] = summary
    out_path.write_text(json.dumps(doc, indent=2), encoding="utf-8")
    print(f"wrote {out_path}")
    print(json.dumps(summary, indent=2))
    return int(any(r.get("error") for group in doc["runs"].values() for r in group))


if __name__ == "__main__":
    raise SystemExit(main())
