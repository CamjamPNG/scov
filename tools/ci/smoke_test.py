#!/usr/bin/env python3
"""Stdlib-only smoke test for a built Scov / Helium Windows browser.

Checks:
  - core build outputs exist and look like valid Windows binaries
  - chrome.exe carries version metadata
  - headless Chrome renders a data: page and dumps the expected DOM
  - a normal launch exposes DevTools over HTTP and a visible main window
  - the browser closes cleanly via WM_CLOSE
  - installer, mini installer and portable zip exist, are intact, and record
    their Authenticode status (expected NotSigned for unsigned builds)

Nothing here modifies the build tree. Profiles are created under --work-dir
and removed afterwards.
"""
from __future__ import annotations

import argparse
import ctypes
import ctypes.wintypes as wintypes
import glob
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid
import zipfile
from pathlib import Path

WM_CLOSE = 0x0010
CHROME_WINDOW_CLASS = "Chrome_WidgetWin_1"

if sys.platform == "win32":
    user32 = ctypes.WinDLL("user32", use_last_error=True)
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
else:  # pragma: no cover - smoke tests target Windows only
    user32 = None


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def pe_is_valid(path: Path) -> bool:
    try:
        with path.open("rb") as handle:
            head = handle.read(64)
            if len(head) < 64 or head[:2] != b"MZ":
                return False
            pe_offset = int.from_bytes(head[0x3C:0x40], "little")
            handle.seek(pe_offset)
            signature = handle.read(4)
            return signature == b"PE\0\0"
    except OSError:
        return False


def _powershell_json(script: str, timeout: float = 45.0) -> dict | list | None:
    try:
        result = subprocess.run(
            ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if result.returncode != 0 or not result.stdout.strip():
        return None
    try:
        return json.loads(result.stdout.strip())
    except ValueError:
        return None


def file_version_info(path: Path) -> dict:
    escaped = str(path).replace("'", "''")
    script = (
        f"$v = (Get-Item -LiteralPath '{escaped}').VersionInfo; "
        "[pscustomobject]@{FileVersion=[string]$v.FileVersion; "
        "ProductVersion=[string]$v.ProductVersion; "
        "ProductName=[string]$v.ProductName; "
        "FileDescription=[string]$v.FileDescription} | ConvertTo-Json -Compress"
    )
    data = _powershell_json(script)
    return data if isinstance(data, dict) else {}


def authenticode_status(path: Path) -> dict:
    escaped = str(path).replace("'", "''")
    script = (
        f"$s = Get-AuthenticodeSignature -LiteralPath '{escaped}'; "
        "[pscustomobject]@{Status=[string]$s.Status; "
        "StatusMessage=[string]$s.StatusMessage} | ConvertTo-Json -Compress"
    )
    data = _powershell_json(script)
    return data if isinstance(data, dict) else {"Status": "Unknown", "StatusMessage": "query failed"}


def run_capture(cmd: list[str], timeout: float) -> dict:
    start = time.perf_counter()
    proc = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    timed_out = False
    try:
        stdout, stderr = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        timed_out = True
        subprocess.run(
            ["taskkill", "/PID", str(proc.pid), "/T", "/F"],
            capture_output=True,
            text=True,
            check=False,
        )
        try:
            stdout, stderr = proc.communicate(timeout=15)
        except subprocess.TimeoutExpired:
            proc.kill()
            stdout, stderr = "", ""
    return {
        "returncode": proc.returncode,
        "timed_out": timed_out,
        "seconds": round(time.perf_counter() - start, 3),
        "stdout": stdout or "",
        "stderr": stderr or "",
    }


def find_main_window(pid: int) -> dict | None:
    if user32 is None:
        return None
    found: list[dict] = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def callback(hwnd, _lparam):
        window_pid = wintypes.DWORD(0)
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(window_pid))
        if window_pid.value != pid or not user32.IsWindowVisible(hwnd):
            return True
        class_buf = ctypes.create_unicode_buffer(256)
        user32.GetClassNameW(hwnd, class_buf, len(class_buf))
        if class_buf.value != CHROME_WINDOW_CLASS:
            return True
        length = user32.GetWindowTextLengthW(hwnd)
        title_buf = ctypes.create_unicode_buffer(max(length + 1, 2))
        user32.GetWindowTextW(hwnd, title_buf, len(title_buf))
        found.append({"hwnd": int(hwnd), "class": class_buf.value, "title": title_buf.value})
        return False

    user32.EnumWindows(callback, 0)
    return found[0] if found else None


def close_browser(proc: subprocess.Popen, hwnd: int | None) -> dict:
    start = time.perf_counter()
    if hwnd:
        user32.PostMessageW(hwnd, WM_CLOSE, 0, 0)
    deadline = start + 15.0
    while time.perf_counter() < deadline:
        if proc.poll() is not None:
            return {"clean": True, "method": "WM_CLOSE", "seconds": round(time.perf_counter() - start, 3)}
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
    return {
        "clean": False,
        "method": "taskkill",
        "seconds": round(time.perf_counter() - start, 3),
    }


def http_json(url: str, timeout: float = 10.0) -> tuple[int | None, object | None, str | None]:
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(url, timeout=timeout) as response:
            body = response.read().decode("utf-8", errors="replace")
            return response.status, json.loads(body), None
    except (urllib.error.URLError, TimeoutError, ValueError, OSError) as exc:
        return None, None, str(exc)


def read_devtools_port(profile_dir: Path) -> int | None:
    port_file = profile_dir / "DevToolsActivePort"
    try:
        lines = port_file.read_text(encoding="utf-8", errors="ignore").splitlines()
        return int(lines[0]) if lines else None
    except (OSError, ValueError):
        return None


def remove_dir(path: Path) -> None:
    for _ in range(5):
        try:
            shutil.rmtree(path)
            return
        except FileNotFoundError:
            return
        except OSError:
            time.sleep(0.5)
    shutil.rmtree(path, ignore_errors=True)


def check_core_files(chrome: Path) -> dict:
    out_dir = chrome.parent
    required = [
        "chrome.exe",
        "chrome.dll",
        "chrome_elf.dll",
        "icudtl.dat",
        "resources.pak",
        "chrome_100_percent.pak",
        "chrome_200_percent.pak",
        "v8_context_snapshot.bin",
        "locales/en-US.pak",
        "setup.exe",
        "mini_installer.exe",
        "chromedriver.exe",
    ]
    missing = [name for name in required if not (out_dir / name).is_file()]
    pe_bad = [
        name for name in ("chrome.exe", "chrome.dll", "chrome_elf.dll", "chromedriver.exe", "setup.exe", "mini_installer.exe")
        if (out_dir / name).is_file() and not pe_is_valid(out_dir / name)
    ]
    ok = not missing and not pe_bad
    return {
        "name": "core_build_outputs",
        "required": True,
        "ok": ok,
        "detail": {"directory": str(out_dir), "missing": missing, "invalid_pe": pe_bad},
    }


def check_version(chrome: Path) -> dict:
    info = file_version_info(chrome)
    ok = bool(info.get("FileVersion")) and bool(info.get("ProductVersion"))
    return {
        "name": "chrome_exe_version_info",
        "required": True,
        "ok": ok,
        "detail": info,
    }


def check_headless(chrome: Path, work_dir: Path, timeout: float) -> dict:
    profile = work_dir / f"headless-{uuid.uuid4().hex[:8]}"
    cmd = [
        str(chrome),
        "--headless=new",
        "--disable-gpu",
        "--no-first-run",
        "--no-default-browser-check",
        f"--user-data-dir={profile}",
        "--dump-dom",
        'data:text/html,<html><head><title>scov-smoke</title></head><body><h1 id="smoke">ok</h1></body></html>',
    ]
    try:
        result = run_capture(cmd, timeout)
    finally:
        remove_dir(profile)
    stdout = result["stdout"]
    ok = (
        not result["timed_out"]
        and result["returncode"] == 0
        and "scov-smoke" in stdout
        and 'id="smoke"' in stdout
        and ">ok<" in stdout
    )
    return {
        "name": "headless_render_dump_dom",
        "required": True,
        "ok": ok,
        "detail": {
            "returncode": result["returncode"],
            "timed_out": result["timed_out"],
            "seconds": result["seconds"],
            "stdout_excerpt": stdout[:400],
            "stderr_excerpt": result["stderr"][:400],
        },
    }


def check_launch(chrome: Path, work_dir: Path, timeout: float, require_window: bool) -> list[dict]:
    profile = work_dir / f"launch-{uuid.uuid4().hex[:8]}"
    cmd = [
        str(chrome),
        f"--user-data-dir={profile}",
        "--no-first-run",
        "--no-default-browser-check",
        "--remote-debugging-port=0",
        "about:blank",
    ]
    start = time.perf_counter()
    proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    window = None
    window_seconds = None
    port = None
    cdp_seconds = None
    version_status = None
    version_doc = None
    version_error = None
    list_status = None
    list_doc = None
    list_error = None
    deadline = start + timeout
    try:
        while time.perf_counter() < deadline:
            if proc.poll() is not None:
                break
            if window is None:
                window = find_main_window(proc.pid)
                if window is not None:
                    window_seconds = round(time.perf_counter() - start, 3)
            if port is None:
                port = read_devtools_port(profile)
                if port is not None:
                    cdp_seconds = round(time.perf_counter() - start, 3)
            if port is not None and version_status is None:
                status, doc, error = http_json(f"http://127.0.0.1:{port}/json/version")
                if status == 200 and isinstance(doc, dict):
                    version_status, version_doc, version_error = status, doc, None
                else:
                    version_error = error
            if port is not None and list_status is None:
                status, doc, error = http_json(f"http://127.0.0.1:{port}/json/list")
                if status == 200 and isinstance(doc, list) and doc:
                    list_status, list_doc, list_error = status, doc, None
                else:
                    list_error = error
            if window is not None and version_status == 200 and list_status == 200:
                break
            time.sleep(0.05)

        browser_running = proc.poll() is None
        if not browser_running:
            version_error = version_error or f"browser exited early with code {proc.returncode}"
        close = close_browser(proc, window["hwnd"] if window else None)
    finally:
        if proc.poll() is None:
            subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True, check=False)
        remove_dir(profile)

    launch_ok = (
        browser_running
        and version_status == 200
        and isinstance(version_doc, dict)
        and bool(version_doc.get("Browser"))
        and list_status == 200
        and isinstance(list_doc, list)
        and len(list_doc) >= 1
    )
    checks = [
        {
            "name": "launch_devtools_http",
            "required": True,
            "ok": launch_ok,
            "detail": {
                "cdp_seconds": cdp_seconds,
                "version_status": version_status,
                "browser": (version_doc or {}).get("Browser") if isinstance(version_doc, dict) else None,
                "protocol_version": (version_doc or {}).get("Protocol-Version") if isinstance(version_doc, dict) else None,
                "version_error": version_error,
                "list_status": list_status,
                "page_count": len(list_doc) if isinstance(list_doc, list) else None,
                "first_page_type": (list_doc[0].get("type") if isinstance(list_doc, list) and list_doc and isinstance(list_doc[0], dict) else None),
                "list_error": list_error,
            },
        },
        {
            "name": "visible_main_window",
            "required": bool(require_window),
            "ok": window is not None,
            "detail": {
                "found": window is not None,
                "window_seconds": window_seconds,
                "title": window.get("title") if window else None,
                "class": window.get("class") if window else None,
                "required": bool(require_window),
            },
        },
        {
            "name": "clean_close_via_wm_close",
            "required": True,
            "ok": bool(close.get("clean")),
            "detail": close,
        },
    ]
    return checks


def check_packages(packages_dir: Path, require_authenticode_unsigned: bool = True) -> list[dict]:
    checks: list[dict] = []
    installer = sorted(
        p for p in packages_dir.glob("*-installer.exe") if not p.name.endswith("-mini-installer.exe")
    )
    mini = sorted(packages_dir.glob("*-mini-installer.exe"))
    portable = sorted(packages_dir.glob("*.zip"))

    def classify(found: list[Path], name: str, min_bytes: int) -> dict:
        ok = len(found) == 1
        detail: dict = {"found": [p.name for p in found], "min_bytes": min_bytes}
        if ok:
            path = found[0]
            detail.update(
                {
                    "name": path.name,
                    "size_bytes": path.stat().st_size,
                    "pe_valid": pe_is_valid(path) if path.suffix.lower() == ".exe" else None,
                    "sha256": sha256_file(path),
                }
            )
            if path.suffix.lower() == ".exe":
                detail["authenticode"] = authenticode_status(path)
            else:
                try:
                    with zipfile.ZipFile(path) as archive:
                        names = archive.namelist()
                        bad = archive.testzip()
                    detail["zip_test"] = "ok" if bad is None else f"bad member: {bad}"
                    detail["has_chrome_exe"] = any(n.replace("\\", "/").endswith("chrome.exe") for n in names)
                    detail["has_chrome_dll"] = any(n.replace("\\", "/").endswith("chrome.dll") for n in names)
                    detail["has_locales_en_us"] = any(n.replace("\\", "/").endswith("locales/en-US.pak") for n in names)
                    detail["member_count"] = len(names)
                except (OSError, zipfile.BadZipFile) as exc:
                    detail["zip_test"] = f"error: {exc}"
                    detail["has_chrome_exe"] = False
                    detail["has_chrome_dll"] = False
                    detail["has_locales_en_us"] = False
            size_ok = path.stat().st_size >= min_bytes
            pe_ok = detail["pe_valid"] is not False
            content_ok = True
            if path.suffix.lower() == ".zip":
                content_ok = (
                    detail.get("zip_test") == "ok"
                    and bool(detail.get("has_chrome_exe"))
                    and bool(detail.get("has_chrome_dll"))
                    and bool(detail.get("has_locales_en_us"))
                )
            detail["size_ok"] = size_ok
            detail["ok"] = bool(size_ok and pe_ok and content_ok)
            ok = detail["ok"]
        checks.append(
            {
                "name": name,
                "required": True,
                "ok": ok,
                "detail": detail,
            }
        )
        return detail

    installer_detail = classify(installer, "packaged_installer", 10 * 1024 * 1024)
    mini_detail = classify(mini, "packaged_mini_installer", 100 * 1024)
    classify(portable, "packaged_portable_zip", 10 * 1024 * 1024)

    exe_signatures = {
        d.get("name"): (d.get("authenticode") or {}).get("Status")
        for d in (installer_detail, mini_detail)
        if d.get("name")
    }
    all_not_signed = bool(exe_signatures) and all(status == "NotSigned" for status in exe_signatures.values())
    checks.append(
        {
            "name": "unsigned_build_expectation",
            "required": bool(require_authenticode_unsigned),
            "ok": all_not_signed if require_authenticode_unsigned else True,
            "detail": {"signature_statuses": exe_signatures, "expected": "NotSigned"},
        }
    )
    return checks


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--chrome", required=True, type=Path, help="Path to built chrome.exe")
    parser.add_argument("--packages-dir", type=Path, help="Directory containing packaged installers")
    parser.add_argument("--output", required=True, type=Path, help="JSON report output path")
    parser.add_argument("--work-dir", type=Path, help="Scratch dir for isolated profiles")
    parser.add_argument("--timeout", type=float, default=90.0)
    parser.add_argument(
        "--require-window",
        action="store_true",
        default=False,
        help="Treat a missing visible main window as a required failure",
    )
    parser.add_argument(
        "--allow-signed",
        action="store_true",
        default=False,
        help="Do not require Authenticode NotSigned on packaged executables",
    )
    args = parser.parse_args()

    chrome = args.chrome.resolve()
    if not chrome.is_file():
        print(f"chrome.exe not found: {chrome}", file=sys.stderr)
        return 2
    if sys.platform != "win32":
        print("smoke_test.py targets Windows only", file=sys.stderr)
        return 2

    work_dir = (args.work_dir or Path(r"D:\Scov\smoke-work")).resolve()
    work_dir.mkdir(parents=True, exist_ok=True)

    checks: list[dict] = []
    checks.append(check_core_files(chrome))
    checks.append(check_version(chrome))
    checks.append(check_headless(chrome, work_dir, args.timeout))
    checks.extend(check_launch(chrome, work_dir, args.timeout, args.require_window))
    if args.packages_dir:
        checks.extend(check_packages(args.packages_dir.resolve(), not args.allow_signed))

    required_failed = [c["name"] for c in checks if c["required"] and not c["ok"]]
    report = {
        "schema": 1,
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "chrome": str(chrome),
        "chrome_sha256": sha256_file(chrome),
        "packages_dir": str(args.packages_dir.resolve()) if args.packages_dir else None,
        "require_window": bool(args.require_window),
        "passed": not required_failed,
        "required_failed": required_failed,
        "checks": checks,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")

    for check in checks:
        flag = "PASS" if check["ok"] else ("FAIL" if check["required"] else "WARN")
        print(f"[{flag}] {check['name']}", flush=True)
    print(f"smoke passed={report['passed']} report={args.output}", flush=True)
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
