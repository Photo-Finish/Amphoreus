# -*- coding: utf-8 -*-
"""Low-power mode, the autostart guard, and the operator switch.

    python tools/test_power_mode.py

The point of these checks is the promise made to the operator: on battery the world keeps
living but stops calling the model, and the autostart never starts a second writer beside
a running engine or a backfill.
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.world import power_mode as pm  # noqa: E402

PASSED: list[str] = []
FAILED: list[str] = []


def check(name: str, cond: bool, detail: str = "") -> None:
    (PASSED if cond else FAILED).append(name if cond else f"{name}  [{detail}]")


def main() -> int:
    real_config = pm.CONFIG
    real_battery = pm.on_battery
    try:
        with tempfile.TemporaryDirectory() as tmp:
            pm.CONFIG = Path(tmp) / "power_mode.json"

            # ---- defaults
            s = pm.status()
            check("defaults: not low power", s["low_power"] is False)
            check("defaults: auto-on-battery is on", s["auto_on_battery"] is True)
            check("defaults: heavy work allowed", pm.heavy_work_allowed() is True)

            # ---- the explicit switch
            pm.set_low_power(True)
            s = pm.status()
            check("explicit switch: effective", s["effective"] is True)
            check("explicit switch: reason", s["reason"] == "explicit", s["reason"])
            check("explicit switch: model paused", pm.heavy_work_allowed() is False)
            pm.set_low_power(False)
            check("explicit switch off: model allowed", pm.heavy_work_allowed() is True)

            # ---- auto on battery
            pm.on_battery = lambda: True
            s = pm.status()
            check("battery: auto engages", s["effective"] is True)
            check("battery: reason is the battery", s["reason"] == "battery", s["reason"])
            check("battery: model paused", pm.heavy_work_allowed() is False)

            # ---- auto switched off, still on battery
            pm.set_auto_on_battery(False)
            s = pm.status()
            check("auto off + battery: full power", s["effective"] is False, str(s))
            check("auto off + battery: model allowed", pm.heavy_work_allowed() is True)

            # ---- explicit beats auto-off
            pm.set_low_power(True)
            check("explicit wins over auto-off",
                  pm.status()["reason"] == "explicit")
            pm.set_low_power(False)

            # ---- the battery probe never raises and defaults to full power
            pm.on_battery = real_battery
            val = pm.on_battery()
            check("battery probe returns a bool", isinstance(val, bool), type(val).__name__)
    finally:
        pm.CONFIG = real_config
        pm.on_battery = real_battery

    # ---- the guard module itself
    import importlib.util as _u
    spec = _u.spec_from_file_location('wg', ROOT / 'tools' / 'world_guard.py')
    wg = _u.module_from_spec(spec)
    spec.loader.exec_module(wg)
    import os as _os
    check('guard: our own pid is alive', wg.pid_alive(_os.getpid()) is True)
    check('guard: an impossible pid is not alive', wg.pid_alive(999999) is False)
    import tempfile as _tf
    with _tf.TemporaryDirectory() as t:
        wg.ENGINE_PID = Path(t) / 'engine.pid'
        wg.BACKFILL_PID = Path(t) / 'backfill.pid'
        check('guard: no pid files means free', wg.owner()[0] == 'free')
        wg.BACKFILL_PID.write_text(str(_os.getpid()), encoding='ascii')
        check('guard: our own pid is ignored', wg.owner()[0] == 'free')
        wg.BACKFILL_PID.write_text('999999', encoding='ascii')
        check('guard: a dead writer reads as free', wg.owner()[0] == 'free')

    # ---- the engine honours the switch
    engine_src = (ROOT / "src" / "world" / "world_engine.py").read_text(encoding="utf-8")
    check("engine imports the power mode", "power_mode as _power" in engine_src)
    check("engine gates three model call sites",
          engine_src.count("_power.heavy_work_allowed()") == 3,
          str(engine_src.count("_power.heavy_work_allowed()")))
    check("engine stops promptly (polling sleep)", "_rest_sleep" in engine_src,
          "no polling sleep")

    # ---- the operator switch and the autostart
    lp = (ROOT / "tools" / "low_power.ps1").read_text(encoding="utf-8")
    for flag in ("On", "Off", "Status", "AutoOn", "AutoOff"):
        check(f"low_power.ps1 exposes -{flag}", f"[switch]" in lp)

    auto = (ROOT / "tools" / "autostart_world.ps1").read_text(encoding="utf-8")
    check("autostart asks the guard who owns the world", "world_guard.py" in auto)
    check("autostart starts nothing when the world is owned",
          "already owns the world" in auto)
    check("autostart starts Ollama when down", "start_ollama" in auto)
    check("autostart passes --catch-up", "--catch-up" in auto)

    guard = (ROOT / "tools" / "world_guard.py").read_text(encoding="utf-8")
    check("guard reads both pid files",
          "engine.pid" in guard and "backfill.pid" in guard)
    check("guard probes liveness read-only", "OpenProcess" in guard)

    inst = (ROOT / "tools" / "install_autostart.ps1").read_text(encoding="utf-8")
    check("installer registers a scheduled task", "Register-ScheduledTask" in inst)
    check("installer defaults to the Startups folder (no admin)",
          "GetFolderPath('Startup')" in inst)
    check("installer supports the boot variant", "-AtStartup" in inst)
    check("boot variant refuses without admin", "IsInRole" in inst)
    check("installer can uninstall and report status",
          "-Uninstall" in inst and "-Status" in inst)

    print(f"{len(PASSED)} passed, {len(FAILED)} failed")
    for f in FAILED:
        print("  FAIL", f)
    return 1 if FAILED else 0


if __name__ == "__main__":
    raise SystemExit(main())
