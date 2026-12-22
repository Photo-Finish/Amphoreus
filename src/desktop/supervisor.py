# -*- coding: utf-8 -*-
"""The supervisor: is the world down, and what should the pet do about it?

Decision logic is a pure function so it can be tested without a GUI, a model, or a running
engine. Actions shell out to the same scripts a human uses, so the pet can never start a
second writer beside a backfill (`world_guard` is consulted by the start script itself).
"""
from __future__ import annotations

import subprocess
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from src.desktop import status

ROOT = Path(__file__).resolve().parents[2]
LOG = ROOT / "world_runtime" / "pet.log"

CHECK_INTERVAL_S = 30          # how often the pet looks
COOLDOWN_S = 300               # between start attempts, so a broken start cannot loop
STALL_HOURS = 26               # an alive engine silent for longer than this is hung


@dataclass
class Decision:
    action: str                 # none | start | restart | start_ollama | wait
    reason: str

    @property
    def acts(self) -> bool:
        return self.action in {"start", "restart", "start_ollama"}


def decide(
    snap: status.Snapshot,
    *,
    auto_heal: bool,
    last_action_ts: float = 0.0,
    now: Optional[float] = None,
    cooldown_s: int = COOLDOWN_S,
    stall_hours: float = STALL_HOURS,
) -> Decision:
    """What to do about the current state, in priority order."""
    now = time.time() if now is None else now

    if snap.owner == "backfill":
        return Decision("none", "a lore backfill owns the chronicle")

    if snap.engine_alive:
        if snap.chronicle_mtime:
            silent_h = (now - snap.chronicle_mtime) / 3600
            if silent_h > stall_hours:
                if not auto_heal:
                    return Decision("wait", f"engine silent for {silent_h:.0f} h; auto-heal is off")
                if now - last_action_ts < cooldown_s:
                    return Decision("wait", "restart cooling down")
                return Decision("restart", f"engine alive but silent for {silent_h:.0f} h")
        return Decision("none", "the world is running")

    if not auto_heal:
        return Decision("wait", "the world is down; auto-heal is off")
    if now - last_action_ts < cooldown_s:
        return Decision("wait", "start attempt cooling down")
    if not snap.ollama_up:
        return Decision("start_ollama", "the world is down and Ollama is not answering")
    return Decision("start", "the world is down")


def log(message: str) -> None:
    try:
        LOG.parent.mkdir(parents=True, exist_ok=True)
        stamp = time.strftime("%Y-%m-%d %H:%M:%S")
        with LOG.open("a", encoding="utf-8") as fh:
            fh.write(f"{stamp} {message}\n")
    except Exception:
        pass


def _run(args: list[str], timeout: float = 90) -> tuple[bool, str]:
    """Run a helper script and return (ok, tail of its output).

    Output goes to a temporary file rather than a pipe: the scripts that start the engine
    detach a long-lived child which inherits the handles, and with a pipe `subprocess.run`
    would block until the engine exits (the 2026-12-23 test: a 97 s "start" that had already
    succeeded). A file handle lets the launcher exit and the engine keep running.
    """
    try:
        with tempfile.TemporaryFile() as out_f:
            proc = subprocess.run(
                args, cwd=str(ROOT), stdin=subprocess.DEVNULL, stdout=out_f,
                stderr=subprocess.STDOUT, timeout=timeout,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            out_f.seek(0)
            out = out_f.read().decode("utf-8", "replace")
        return proc.returncode == 0, out.strip()[-400:]
    except Exception as exc:                       # noqa: BLE001 - reported, not raised
        return False, f"{type(exc).__name__}: {exc}"


def start_ollama() -> tuple[bool, str]:
    ok, out = _run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass",
                    "-File", str(ROOT / "tools" / "start_ollama.ps1")], timeout=180)
    log(f"start_ollama -> {'ok' if ok else 'failed'}: {out[-200:]}")
    return ok, out


def guard_owner() -> str:
    """engine | backfill | free — from world_guard's stdout only.

    The guard writes a # pid … note to *stderr*; reading the combined streams could take
    that note as the answer and refuse to start a world that nobody owns.
    """
    try:
        proc = subprocess.run(
            ["python", str(ROOT / "tools" / "world_guard.py")], cwd=str(ROOT),
            capture_output=True, text=True, timeout=30,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        lines = [ln.strip() for ln in (proc.stdout or "").splitlines() if ln.strip()]
        return lines[-1] if lines else "free"
    except Exception:
        return "free"


def lore_gap() -> dict:
    """How many days behind the chronicle is (and the anecdotes)."""
    try:
        proc = subprocess.run(
            ["python", str(ROOT / "tools" / "lore_gap.py"), "--json"], cwd=str(ROOT),
            capture_output=True, text=True, timeout=60,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        import json as _json

        return _json.loads(proc.stdout or "{}")
    except Exception:
        return {}


def fill_lore_gap() -> None:
    """Fill a short gap before the world starts; a long one is left to --catch-up."""
    info = lore_gap()
    missing = int(info.get("missing_days") or 0)
    if missing <= 0:
        return
    if missing > 3:
        log(f"lore gap: {missing} days behind; the engine's --catch-up will walk them")
        return
    log(f"lore gap: filling {missing} missed day(s) before the world starts")
    ok, out = _run(["python", str(ROOT / "tools" / "lore_gap.py"), "--fill"], timeout=3600)
    log(f"lore fill -> {'ok' if ok else 'failed'}: {out[-200:]}")


def start_world() -> tuple[bool, str]:
    """Start the engine only if nobody else owns the chronicle.

    Goes through `tools/autostart_world.ps1`, which takes the start lock, re-checks the guard,
    brings Ollama up if needed, fills a short lore gap and launches the engine detached. The
    old foreground `start_world.ps1` blocked for the engine's whole lifetime — so the 120 s
    timeout killed a start that had succeeded and raced the Startup VBS for `engine_run.log`.
    """
    who = guard_owner()
    if who != "free":
        log(f"start_world skipped: {who} owns the chronicle")
        return False, f"{who} owns the chronicle"
    fill_lore_gap()
    ok, out = _run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass",
                    "-File", str(ROOT / "tools" / "autostart_world.ps1")], timeout=180)
    log(f"start_world -> {'ok' if ok else 'failed'}: {out[-200:]}")
    return ok, out


def stop_world() -> tuple[bool, str]:
    ok, out = _run(["python", "-m", "src.world.world_engine", "--stop"], timeout=60)
    log(f"stop_world -> {'ok' if ok else 'failed'}: {out[-200:]}")
    return ok, out


def act(decision: Decision) -> tuple[bool, str]:
    """Perform a decided action and return (ok, detail)."""
    if decision.action == "start":
        return start_world()
    if decision.action == "restart":
        stop_world()
        time.sleep(3)
        return start_world()
    if decision.action == "start_ollama":
        ok, out = start_ollama()
        if ok:
            time.sleep(4)
            ok2, out2 = start_world()
            return ok2, out2
        return ok, out
    return True, decision.reason
