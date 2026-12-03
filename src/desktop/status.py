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
import threading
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


def period_name(world_line: str) -> str:
    """`Entry Hour` etc. — WorldClock.period is a 0-based index, not a display value."""
    try:
        sys.path.insert(0, str(ROOT))
        from src.world.sanctuary_clock import WorldClock

        return str(WorldClock.from_gmt8().period_name)
    except Exception:
        parts = str(world_line).split(" · ")
        return parts[-1] if parts else ""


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
_WMI_BUSY = False
_WMI_TTL = 60.0


GPU_CACHE = RUNTIME / "gpu_cache.json"


def _adapters_via_com() -> list:
    """Fast path: WMI through COM (~0.2 s). Must run on an initialised thread."""
    out = []
    import pythoncom
    import win32com.client

    pythoncom.CoInitialize()
    try:
        loc = win32com.client.Dispatch("WbemScripting.SWbemLocator")
        svc = loc.ConnectServer(".", "root" + chr(92) + "cimv2")
        for vc in svc.ExecQuery("SELECT Name, AdapterRAM FROM Win32_VideoController"):
            out.append((str(vc.Name), int(vc.AdapterRAM or 0)))
    finally:
        # No CoUninitialize: releasing the proxies during teardown raises Win32 exceptions
        # that would only pollute the log. The thread ends and Windows cleans up.
        pass
    return out


def _adapters_via_powershell() -> list:
    """Slow fallback (~5 s): a bounded subprocess, so a wedged WMI cannot trap the pet."""
    out = []
    script = ("Get-CimInstance Win32_VideoController | ForEach-Object { "
              "\"$($_.Name)|$([int64]$_.AdapterRAM)\" }")
    proc = subprocess.run(
        ["powershell", "-NoProfile", "-Command", script],
        capture_output=True, text=True, timeout=25,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    for line in (proc.stdout or "").splitlines():
        line = line.strip()
        if "|" in line:
            name, ram = line.rsplit("|", 1)
            out.append((name.strip(), int(ram or 0)))
    return out


def _query_video_controllers() -> list:
    """(name, bytes) per adapter, by the fastest route that answers."""
    for route in (_adapters_via_com, _adapters_via_powershell):
        try:
            rows = route()
            if rows:
                return [(name, max(0, min(int(ram / (1024 * 1024)), 32768)))
                        for name, ram in rows]
        except Exception:
            continue
    return []


def _load_gpu_cache() -> tuple:
    try:
        data = json.loads(GPU_CACHE.read_text(encoding="utf-8"))
        rows = [(str(n), int(mb)) for n, mb in data.get("adapters", [])]
        return (float(data.get("ts", 0.0)), rows)
    except Exception:
        return (0.0, [])


def _save_gpu_cache(rows: list) -> None:
    try:
        GPU_CACHE.parent.mkdir(parents=True, exist_ok=True)
        GPU_CACHE.write_text(json.dumps({"ts": time.time(), "adapters": rows}), encoding="utf-8")
    except Exception:
        pass


_WMI_CACHE = _load_gpu_cache()   # start from the last good answer on disk


def _refresh_adapters() -> None:
    global _WMI_CACHE, _WMI_BUSY
    try:
        out = _query_video_controllers()
    finally:
        _WMI_BUSY = False
    # an empty answer is a failure, not a fact: retry soon instead of trusting it for a minute
    _WMI_CACHE = (time.time() if out else 0.0, out)
    if out:
        _save_gpu_cache(out)


def _video_controllers() -> list:
    """Cached adapters; a stale cache triggers a background refresh and returns at once.

    WMI takes seconds here, so it must never run on the Tk thread — a frozen pet is worse
    than a GPU line that fills in a moment later.
    """
    global _WMI_BUSY
    ts, cached = _WMI_CACHE
    fresh = time.time() - ts < _WMI_TTL and cached
    if not fresh and not _WMI_BUSY:
        _WMI_BUSY = True
        threading.Thread(target=_refresh_adapters, daemon=True,
                         name="adapter-refresh").start()
    return cached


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
    """A resident model.

    `runtime_gb` is what Ollama reports as its own allocation (KV cache + buffers) — the
    weights are memory-mapped and do **not** appear there, which is why a 6.58 GB model can
    read "400 MB". `weights_gb` comes from /api/tags (the GGUF file), and `gpu_fraction` is
    size_vram / size: 1.0 means every layer is on the GPU.
    """
    name: str
    runtime_gb: float
    vram_gb: float
    ctx: Optional[int] = None
    weights_gb: Optional[float] = None

    @property
    def gpu_fraction(self) -> float:
        if not self.runtime_gb:
            return 1.0
        return max(0.0, min(1.0, self.vram_gb / self.runtime_gb))

    @property
    def total_gb(self) -> float:
        """Weights + runtime, i.e. what the model costs in memory overall."""
        if self.weights_gb is None:
            return self.runtime_gb
        return round(self.weights_gb + self.runtime_gb, 2)

    @property
    def cpu_gb(self) -> float:
        """The part of the *runtime* that is not on the GPU."""
        return max(0.0, round(self.runtime_gb - self.vram_gb, 2))


def ollama_models(timeout: float = 2.5,
                  weights: Optional[dict] = None) -> tuple[bool, list[OllamaModel]]:
    """Resident models. `weights` maps model name -> GGUF size in GB (from /api/tags)."""
    try:
        raw = urllib.request.urlopen(f"{OLLAMA}/api/ps", timeout=timeout).read()
        data = json.loads(raw)
    except Exception:
        return False, []
    weights = weights or {}
    models = []
    for m in data.get("models", []):
        name = str(m.get("name") or "?")
        models.append(OllamaModel(
            name=name,
            runtime_gb=round((m.get("size") or 0) / 1e9, 2),
            vram_gb=round((m.get("size_vram") or 0) / 1e9, 2),
            ctx=m.get("context_length"),
            weights_gb=weights.get(name),
        ))
    return True, models


def ollama_sizes(timeout: float = 2.5) -> dict:
    """model name -> size in GB, from /api/tags (the weights on disk)."""
    out = {}
    try:
        raw = urllib.request.urlopen(f"{OLLAMA}/api/tags", timeout=timeout).read()
        for m in json.loads(raw).get("models", []):
            out[str(m.get("name"))] = round((m.get("size") or 0) / 1e9, 2)
    except Exception:
        pass
    return out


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
    period_name: str = ""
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
    snap.period_name = period_name(snap.world_line)
    snap.owner = owner()
    snap.engine_pid = read_pid(ENGINE_PID)
    snap.engine_alive = bool(snap.engine_pid and pid_alive(snap.engine_pid))
    snap.engine_uptime_s = uptime_seconds(snap.engine_pid)
    snap.chronicle_rows, snap.chronicle_mtime = chronicle_stats()
    snap.last_row = last_row_time()
    snap.cpu_pct, snap.ram_used_gb, snap.ram_total_gb = cpu_ram()
    if with_ollama:
        snap.ollama_up, snap.models = ollama_models(weights=ollama_sizes())
        snap.installed = ollama_installed()
    if with_gpu:
        snap.gpu_util, snap.gpu_mem_used_mb, snap.gpu_mem_total_mb, snap.gpu_temp = gpu_stats()
        snap.gpus = gpus()
    return snap


def validate(s: "Snapshot") -> list:
    """Numeric sanity checks on a snapshot — the difference between a reading and a claim.

    Every rule here exists because the underlying source can silently disagree with reality:
    Ollama counts only its own allocation (weights are memory-mapped), WMI reports adapter
    memory in bytes, and a dead pid can leave a stale pid file behind.
    """
    issues = []
    if "—" in s.world_line:
        issues.append("the in-world clock could not be read")
    if not (0.0 <= s.cpu_pct <= 100.0):
        issues.append(f"cpu {s.cpu_pct} outside 0-100")
    if s.ram_total_gb <= 0:
        issues.append("ram total unknown")
    elif s.ram_used_gb > s.ram_total_gb * 1.05:
        issues.append(f"ram used {s.ram_used_gb} exceeds total {s.ram_total_gb}")
    for g in s.gpus:
        if g.kind == "dgpu" and g.mem_used_mb and g.mem_total_mb:
            if g.mem_used_mb > g.mem_total_mb * 1.05:
                issues.append(f"nGPU vram {g.mem_used_mb} MB exceeds {g.mem_total_mb} MB")
        if g.util is not None and not (0 <= g.util <= 100):
            issues.append(f"nGPU util {g.util} outside 0-100")
    for m in s.models:
        if m.weights_gb is None:
            issues.append(f"{m.name}: weight size unknown (only the runtime is reported)")
        if not (0.0 <= m.gpu_fraction <= 1.0):
            issues.append(f"{m.name}: gpu fraction {m.gpu_fraction} outside 0-1")
        if m.runtime_gb < 0:
            issues.append(f"{m.name}: negative runtime")
    if s.engine_alive and not s.engine_pid:
        issues.append("engine reported alive without a pid")
    if s.owner == "engine" and not s.engine_alive:
        issues.append("owner says engine but the pid is dead")
    return issues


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
