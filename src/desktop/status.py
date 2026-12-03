# -*- coding: utf-8 -*-
"""One snapshot of everything the Mem window and the Monitor show.

The point of this module is that it has **no GUI imports at all**: the pet, the monitor,
the supervisor and the tests all read the same `Snapshot`. Collectors are defensive — a
missing file, a dead Ollama or a broken `nvidia-smi` must degrade a field, never raise.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).resolve().parents[2]
RUNTIME = ROOT / "world_runtime"
ENGINE_PID = RUNTIME / "engine.pid"
BACKFILL_PID = RUNTIME / "backfill.pid"
STATE_PATH = RUNTIME / "world_state.json"
CHRONICLE = RUNTIME / "chronicle.jsonl"
OLLAMA = "http://127.0.0.1:11434"


# ---------------------------------------------------------------- processes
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


def read_pid(path: Path) -> Optional[int]:
    try:
        return int(path.read_text(encoding="utf-8").strip().splitlines()[0])
    except Exception:
        return None


def owner() -> str:
    """`engine`, `backfill` or `free` — the same answer world_guard gives."""
    eng = read_pid(ENGINE_PID)
    if eng and pid_alive(eng):
        return "engine"
    bf = read_pid(BACKFILL_PID)
    if bf and pid_alive(bf):
        return "backfill"
    return "free"


def uptime_seconds(pid: Optional[int]) -> Optional[int]:
    if not pid or not pid_alive(pid):
        return None
    try:
        import psutil

        return max(0, int(time.time() - psutil.Process(pid).create_time()))
    except Exception:
        try:
            return max(0, int(time.time() - ENGINE_PID.stat().st_mtime))
        except Exception:
            return None


# ---------------------------------------------------------------- world
def world_line(state_path: Path = STATE_PATH) -> tuple[str, int, int]:
    """(human clock line, period, seconds to the next period)."""
    try:
        sys.path.insert(0, str(ROOT))
        from src.world.sanctuary_clock import WorldClock, seconds_until_next_period

        clock = WorldClock.from_gmt8()
        line = clock.format_short() if hasattr(clock, "format_short") else str(clock)
        period = getattr(clock, "period", 0)
        return line, int(period), int(seconds_until_next_period())
    except Exception:
        pass
    try:
        d = json.loads(Path(state_path).read_text(encoding="utf-8")).get("clock") or {}
        line = (f"Year {d.get('year')} · month {d.get('month')} · "
                f"week {d.get('week')} · day {d.get('day')}")
        return line, int(d.get("period") or 0), 0
    except Exception:
        return "—", 0, 0


def chronicle_stats(path: Path = CHRONICLE) -> tuple[int, Optional[float]]:
    """(rows, mtime) — cheap, and enough to say whether the world is still writing."""
    try:
        p = Path(path)
        return sum(1 for _ in p.open("rb")), p.stat().st_mtime
    except Exception:
        return 0, None


def last_row_time(path: Path = CHRONICLE) -> Optional[str]:
    try:
        p = Path(path)
        with p.open("rb") as fh:
            fh.seek(max(0, p.stat().st_size - 4096))
            tail = fh.read().decode("utf-8", "replace").splitlines()
        for line in reversed(tail):
            if line.strip():
                return str(json.loads(line).get("ts") or "")[:19]
    except Exception:
        pass
    return None


# ---------------------------------------------------------------- system
_CPU_PRIMED = False


def cpu_ram() -> tuple[float, float, float]:
    """(cpu %, ram used GB, ram total GB)."""
    try:
        import psutil

        # a short blocking sample: a 100 ms pause every 2 s is invisible in the UI and
        # avoids the 0.0 that a non-blocking first call always reports
        cpu = psutil.cpu_percent(interval=0.1)
        vm = psutil.virtual_memory()
        return (
            float(cpu),
            round(vm.used / 2**30, 1),
            round(vm.total / 2**30, 1),
        )
    except Exception:
        return 0.0, 0.0, 0.0


def gpu_stats() -> tuple[Optional[int], Optional[int], Optional[int], Optional[int]]:
    """(util %, vram used MB, vram total MB, temp C) via nvidia-smi; None if absent."""
    try:
        out = subprocess.run(
            ["nvidia-smi",
             "--query-gpu=utilization.gpu,memory.used,memory.total,temperature.gpu",
             "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=4,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        ).stdout.strip().splitlines()
        if not out:
            return None, None, None, None
        util, used, total, temp = [p.strip() for p in out[0].split(",")]
        return int(float(util)), int(float(used)), int(float(total)), int(float(temp))
    except Exception:
        return None, None, None, None


@dataclass
class GpuDevice:
    """One graphics device, as Windows lists it."""
    name: str
    kind: str                       # "dgpu" | "igpu"
    util: Optional[int] = None
    mem_used_mb: Optional[int] = None
    mem_total_mb: Optional[int] = None
    shared: bool = False

    @property
    def short(self) -> str:
        return "nGPU" if self.kind == "dgpu" else "iGPU"

    @property
    def vram_gb(self) -> Optional[float]:
        return round(self.mem_total_mb / 1024, 1) if self.mem_total_mb else None

    @property
    def used_gb(self) -> Optional[float]:
        return round(self.mem_used_mb / 1024, 1) if self.mem_used_mb is not None else None


_WMI_CACHE: tuple = (0.0, [])
_WMI_TTL = 60.0


def _video_controllers() -> list:
    """(name, adapter MB) for every display adapter, cached (WMI is slow)."""
    global _WMI_CACHE
    ts, cached = _WMI_CACHE
    if time.time() - ts < _WMI_TTL and cached:
        return cached
    out = []
    try:
        import win32com.client

        loc = win32com.client.Dispatch("WbemScripting.SWbemLocator")
        svc = loc.ConnectServer(".", "root\\cimv2")
        for vc in svc.ExecQuery("SELECT Name, AdapterRAM FROM Win32_VideoController"):
            mb = int((vc.AdapterRAM or 0) / (1024 * 1024))   # WMI reports bytes
            out.append((str(vc.Name), min(mb, 32768)))
    except Exception:
        pass
    _WMI_CACHE = (time.time(), out)
    return out


def gpus() -> list:
    """The discrete card (nvidia-smi: utilisation + VRAM) and the integrated one (WMI)."""
    devices = []
    util, used, total, _temp = gpu_stats()
    controllers = _video_controllers()
    nvidia_names = [n for n, _ in controllers if "nvidia" in n.lower()]
    if total:
        name = nvidia_names[0] if nvidia_names else "NVIDIA GPU"
        devices.append(GpuDevice(name=name, kind="dgpu", util=util,
                                 mem_used_mb=used, mem_total_mb=total, shared=False))
    for name, mb in controllers:
        low = name.lower()
        if "nvidia" in low:
            continue
        if any(k in low for k in ("intel", "amd", "radeon", "basic render", "microsoft")):
            devices.append(GpuDevice(name=name, kind="igpu", mem_total_mb=mb or None,
                                     shared=True))
    return devices


# ---------------------------------------------------------------- ollama
@dataclass
class OllamaModel:
    name: str
    total_gb: float
    vram_gb: float
    ctx: Optional[int] = None

    @property
    def cpu_gb(self) -> float:
        return max(0.0, round(self.total_gb - self.vram_gb, 2))


def ollama_models(timeout: float = 2.5) -> tuple[bool, list[OllamaModel]]:
    try:
        raw = urllib.request.urlopen(f"{OLLAMA}/api/ps", timeout=timeout).read()
        data = json.loads(raw)
    except Exception:
        return False, []
    models = []
    for m in data.get("models", []):
        models.append(OllamaModel(
            name=str(m.get("name") or "?"),
            total_gb=round((m.get("size") or 0) / 1e9, 2),
            vram_gb=round((m.get("size_vram") or 0) / 1e9, 2),
            ctx=m.get("context_length"),
        ))
    return True, models


def ollama_installed(timeout: float = 2.5) -> list[str]:
    try:
        raw = urllib.request.urlopen(f"{OLLAMA}/api/tags", timeout=timeout).read()
        return [str(m.get("name")) for m in json.loads(raw).get("models", [])]
    except Exception:
        return []


# ---------------------------------------------------------------- snapshot
@dataclass
class Snapshot:
    ts: float = 0.0
    world_line: str = "—"
    period: int = 0
    next_period_s: int = 0
    owner: str = "free"
    engine_pid: Optional[int] = None
    engine_alive: bool = False
    engine_uptime_s: Optional[int] = None
    chronicle_rows: int = 0
    chronicle_mtime: Optional[float] = None
    last_row: Optional[str] = None
    gpus: list[GpuDevice] = field(default_factory=list)
    ollama_up: bool = False
    models: list[OllamaModel] = field(default_factory=list)
    installed: list[str] = field(default_factory=list)
    cpu_pct: float = 0.0
    ram_used_gb: float = 0.0
    ram_total_gb: float = 0.0
    gpu_util: Optional[int] = None
    gpu_mem_used_mb: Optional[int] = None
    gpu_mem_total_mb: Optional[int] = None
    gpu_temp: Optional[int] = None

    @property
    def gpu_pct(self) -> Optional[float]:
        if self.gpu_mem_total_mb and self.gpu_mem_used_mb is not None:
            return round(100.0 * self.gpu_mem_used_mb / self.gpu_mem_total_mb, 1)
        return None

    @property
    def ram_pct(self) -> float:
        if not self.ram_total_gb:
            return 0.0
        return round(100.0 * self.ram_used_gb / self.ram_total_gb, 1)

    @property
    def resident_model(self) -> Optional[OllamaModel]:
        return self.models[0] if self.models else None

    def obstructions(self) -> list[str]:
        """Everything that would stop the world from living right now."""
        out: list[str] = []
        if self.owner == "backfill":
            out.append("a lore backfill owns the chronicle")
        if not self.ollama_up:
            out.append("Ollama is not answering")
        else:
            if not any(m.startswith("gemma4") for m in self.installed):
                out.append("gemma4:e4b is not installed")
            if not any(m.startswith("gemma3n") for m in self.installed):
                out.append("gemma3n (the ear) is not installed")
        try:
            free_gb = __import__("shutil").disk_usage(str(ROOT)).free / 2**30
            if free_gb < 2:
                out.append(f"only {free_gb:.1f} GB free on the drive")
        except Exception:
            pass
        if self.engine_alive and self.chronicle_mtime:
            stale_h = (time.time() - self.chronicle_mtime) / 3600
            if stale_h > 26:
                out.append(f"the engine is alive but silent for {stale_h:.0f} h")
        return out


def collect(*, with_gpu: bool = True, with_ollama: bool = True) -> Snapshot:
    snap = Snapshot(ts=time.time())
    snap.world_line, snap.period, snap.next_period_s = world_line()
    snap.owner = owner()
    snap.engine_pid = read_pid(ENGINE_PID)
    snap.engine_alive = bool(snap.engine_pid and pid_alive(snap.engine_pid))
    snap.engine_uptime_s = uptime_seconds(snap.engine_pid)
    snap.chronicle_rows, snap.chronicle_mtime = chronicle_stats()
    snap.last_row = last_row_time()
    snap.cpu_pct, snap.ram_used_gb, snap.ram_total_gb = cpu_ram()
    if with_ollama:
        snap.ollama_up, snap.models = ollama_models()
        snap.installed = ollama_installed()
    if with_gpu:
        snap.gpu_util, snap.gpu_mem_used_mb, snap.gpu_mem_total_mb, snap.gpu_temp = gpu_stats()
        snap.gpus = gpus()
    return snap


# ---------------------------------------------------------------- formatting
def hhmmss(seconds: Optional[int]) -> str:
    if seconds is None:
        return "—"
    seconds = int(seconds)
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    if h:
        return f"{h}h {m:02d}m"
    if m:
        return f"{m}m {s:02d}s"
    return f"{s}s"


def bar(pct: Optional[float], width: int = 8) -> str:
    """A text bar for the card and the console, empty when the value is unknown."""
    if pct is None:
        return "░" * width
    filled = max(0, min(width, round(width * pct / 100.0)))
    return "▓" * filled + "░" * (width - filled)
