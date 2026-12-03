# -*- coding: utf-8 -*-
"""Who owns the world right now? `engine`, `backfill`, or `free`.

    python tools/world_guard.py        # prints one word, exits 0

Autostart asks this before starting anything, so it can never create a second writer on
the chronicle. It reads the pid files the writers leave (`engine.pid`, `backfill.pid`)
and probes liveness read-only — the same mechanism the engine already uses for its own
`--force` guard, because sniffing `Win32_Process` command lines from a PowerShell script
proved unreliable in practice.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENGINE_PID = ROOT / "world_runtime" / "engine.pid"
BACKFILL_PID = ROOT / "world_runtime" / "backfill.pid"


def pid_alive(pid: int) -> bool:
    """Read-only liveness probe (OpenProcess + GetExitCodeProcess)."""
    if pid <= 0:
        return False
    if os.name != "nt":
        try:
            os.kill(pid, 0)
            return True
        except Exception:
            return False
    import ctypes
    handle = ctypes.windll.kernel32.OpenProcess(0x1000 | 0x00100000, False, pid)
    if not handle:
        return False
    try:
        code = ctypes.c_ulong(0)
        ok = ctypes.windll.kernel32.GetExitCodeProcess(handle, ctypes.byref(code))
        return bool(ok) and code.value == 259      # STILL_ACTIVE
    finally:
        ctypes.windll.kernel32.CloseHandle(handle)


def _pid_of(path: Path) -> int:
    try:
        return int(path.read_text(encoding="ascii").strip() or 0)
    except Exception:
        return 0


def owner() -> tuple[str, int]:
    """(engine|backfill|free, pid) — backfill first: it is the stricter exclusion."""
    for label, path in (("backfill", BACKFILL_PID), ("engine", ENGINE_PID)):
        pid = _pid_of(path)
        if pid and pid != os.getpid() and pid_alive(pid):
            return label, pid
    return "free", 0


def main() -> int:
    label, pid = owner()
    print(label)
    if pid:
        print(f"# pid {pid}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
