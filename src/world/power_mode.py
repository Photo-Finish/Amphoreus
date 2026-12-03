# -*- coding: utf-8 -*-
"""Low-power mode: the world keeps its calendar but stops calling the model.

Why this exists: the sanctuary is designed to run unattended, and a laptop on battery
should not spin up a 14B model for an hour to write a day nobody is reading. In low-power
mode the world still advances, still writes weather/hearths/streets, but skips the Keeper's
model call, night choices and encounters.

State lives in ``world_runtime/power_mode.json``:

    {"low_power": false, "auto_on_battery": true}

* ``low_power`` — the explicit switch (what the operator toggles).
* ``auto_on_battery`` — when on, the machine's battery state engages low power by itself.

CLI: ``tools/low_power.ps1 -On | -Off | -Status | -Auto On|Off``.
"""
from __future__ import annotations

import json
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / "world_runtime" / "power_mode.json"

_BATTERY_TTL = 30.0
_battery_cache: tuple[float, bool] = (0.0, False)


def _read() -> dict:
    try:
        d = json.loads(CONFIG.read_text(encoding="utf-8"))
        if isinstance(d, dict):
            return {
                "low_power": bool(d.get("low_power", False)),
                "auto_on_battery": bool(d.get("auto_on_battery", True)),
            }
    except Exception:
        pass
    return {"low_power": False, "auto_on_battery": True}


def _write(d: dict) -> None:
    CONFIG.parent.mkdir(parents=True, exist_ok=True)
    payload = dict(d)
    payload["updated"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    CONFIG.write_text(json.dumps(payload, indent=1), encoding="utf-8")


def on_battery() -> bool:
    """True when the machine is running on battery. Cached briefly; unknown means False.

    Windows only (this project's host). ``Win32_Battery.BatteryStatus``: 1 = discharging,
    2 = on AC. Any failure is treated as "on power", because guessing wrong in the other
    direction would silently mute the world.
    """
    global _battery_cache
    ts, val = _battery_cache
    if time.time() - ts < _BATTERY_TTL:
        return val
    val = False
    try:
        out = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "(Get-CimInstance -ClassName Win32_Battery | "
             "Select-Object -ExpandProperty BatteryStatus) -join ','"],
            capture_output=True, text=True, timeout=4,
        )
        codes = [c.strip() for c in (out.stdout or "").split(",") if c.strip()]
        if codes:
            val = all(c == "1" for c in codes)   # every battery discharging
    except Exception:
        val = False
    _battery_cache = (time.time(), val)
    return val


def is_low_power() -> bool:
    """Explicit switch, or auto-engaged because the machine is on battery."""
    d = _read()
    if d["low_power"]:
        return True
    return bool(d.get("auto_on_battery")) and on_battery()


def set_low_power(on: bool) -> dict:
    d = _read()
    d["low_power"] = bool(on)
    _write(d)
    return status()


def set_auto_on_battery(on: bool) -> dict:
    d = _read()
    d["auto_on_battery"] = bool(on)
    _write(d)
    return status()


def heavy_work_allowed() -> bool:
    """Whether a tick may call the model (Keeper, night choices, encounters)."""
    return not is_low_power()


def status() -> dict:
    d = _read()
    battery = on_battery()
    return {
        **d,
        "on_battery": battery,
        "effective": is_low_power(),
        "reason": ("explicit" if d["low_power"]
                   else ("battery" if battery and d["auto_on_battery"] else "full")),
    }


if __name__ == "__main__":
    print(json.dumps(status(), indent=1))
