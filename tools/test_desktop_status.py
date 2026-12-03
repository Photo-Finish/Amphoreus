# -*- coding: utf-8 -*-
"""Offline checks for the Mem window's brain: snapshots, the supervisor's verdicts, art.

    python tools/test_desktop_status.py

No GUI, no model, no running engine required — the windows themselves are exercised by
`python -m src.desktop.app --selftest`, which builds both and exits without touching the
world.
"""
from __future__ import annotations

import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.desktop import art, status, supervisor  # noqa: E402

PASSED: list[str] = []
FAILED: list[str] = []


def check(name: str, cond: bool, detail: str = "") -> None:
    (PASSED if cond else FAILED).append(name if cond else f"{name}  [{detail}]")


def snap(**kw) -> status.Snapshot:
    base = dict(
        ts=time.time(), world_line="Year 4933 · Month of Membrance · Week 1 · Day 1",
        period=4, next_period_s=600, owner="free", engine_pid=None, engine_alive=False,
        engine_uptime_s=None, chronicle_rows=10, chronicle_mtime=None, last_row=None,
        ollama_up=True, models=[], installed=["gemma4:e4b", "gemma3n:latest"],
        cpu_pct=10.0, ram_used_gb=8.0, ram_total_gb=32.0,
        gpu_util=5, gpu_mem_used_mb=1000, gpu_mem_total_mb=8000, gpu_temp=40,
    )
    base.update(kw)
    return status.Snapshot(**base)


def test_status() -> None:
    check("pid_alive(0) is False", status.pid_alive(0) is False)
    check("pid_alive(own pid) is True", status.pid_alive(os.getpid()) is True)
    check("read_pid of a missing file is None",
          status.read_pid(ROOT / "world_runtime" / "no_such.pid") is None)

    who = status.owner()
    check("owner is one of engine/backfill/free", who in {"engine", "backfill", "free"}, who)

    line, period, nxt = status.world_line()
    check("world_line is non-empty", isinstance(line, str) and len(line) > 3, line)
    check("period is an int", isinstance(period, int))
    check("next period is a non-negative int", isinstance(nxt, int) and nxt >= 0)

    rows, mtime = status.chronicle_stats()
    check("chronicle rows is an int >= 0", isinstance(rows, int) and rows >= 0)

    check("hhmmss short", status.hhmmss(5) == "5s")
    check("hhmmss minutes", status.hhmmss(90) == "1m 30s")
    check("hhmmss hours", status.hhmmss(3700) == "1h 01m")
    check("hhmmss none", status.hhmmss(None) == "—")
    check("bar full", status.bar(100, 4) == "▓▓▓▓")
    check("bar empty", status.bar(0, 4) == "░░░░")
    check("bar unknown", status.bar(None, 4) == "░░░░")
    check("bar half", status.bar(50, 4) == "▓▓░░")

    s = snap()
    check("ram_pct computes", s.ram_pct == 25.0)
    check("gpu_pct computes", s.gpu_pct == 12.5)
    check("resident_model is None with no models", s.resident_model is None)
    s2 = snap(models=[status.OllamaModel("gemma4:e4b", 6.6, 5.2, 8192)])
    check("resident_model picks the first", s2.resident_model.name == "gemma4:e4b")
    check("model cpu share", s2.resident_model.cpu_gb == 1.4,
          str(s2.resident_model.cpu_gb))

    check("stopped world has no stale-engine obstruction", snap().obstructions() == [])
    check("backfill shows as an obstruction",
          any("backfill" in o for o in snap(owner="backfill").obstructions()))
    check("ollama down shows as an obstruction",
          any("Ollama" in o for o in snap(ollama_up=False).obstructions()))
    check("missing voice model shows as an obstruction",
          any("gemma4" in o for o in snap(installed=["gemma3n:latest"]).obstructions()))
    stale = time.time() - 30 * 3600
    check("silent engine shows as an obstruction",
          any("silent" in o for o in snap(engine_alive=True, engine_pid=os.getpid(),
                                          chronicle_mtime=stale).obstructions()))


def test_decide() -> None:
    now = 10_000.0
    alive = snap(engine_alive=True, chronicle_mtime=now - 60)
    check("running world -> none",
          supervisor.decide(alive, auto_heal=True, now=now).action == "none")
    check("running world ignores cooldown",
          supervisor.decide(alive, auto_heal=True, last_action_ts=now, now=now).action
          == "none")

    down = snap(engine_alive=False)
    check("down + auto + ollama -> start",
          supervisor.decide(down, auto_heal=True, now=now).action == "start")
    check("down + auto + no ollama -> start_ollama",
          supervisor.decide(snap(engine_alive=False, ollama_up=False),
                            auto_heal=True, now=now).action == "start_ollama")
    check("down + auto + cooling -> wait",
          supervisor.decide(down, auto_heal=True, last_action_ts=now - 10,
                            now=now).action == "wait")
    check("down + no auto -> wait",
          supervisor.decide(down, auto_heal=False, now=now).action == "wait")
    check("backfill ownership -> none",
          supervisor.decide(snap(owner="backfill", engine_alive=False),
                            auto_heal=True, now=now).action == "none")

    hung = snap(engine_alive=True, chronicle_mtime=now - 40 * 3600)
    check("alive but silent -> restart",
          supervisor.decide(hung, auto_heal=True, now=now).action == "restart")
    check("alive but silent + cooling -> wait",
          supervisor.decide(hung, auto_heal=True, last_action_ts=now - 5,
                            now=now).action == "wait")
    check("alive but silent + no auto -> wait",
          supervisor.decide(hung, auto_heal=False, now=now).action == "wait")

    check("decision.acts is true for start", supervisor.Decision("start", "x").acts)
    check("decision.acts is false for wait", not supervisor.Decision("wait", "x").acts)
    check("act(none) is a no-op",
          supervisor.act(supervisor.Decision("none", "because")) == (True, "because"))


def test_art() -> None:
    frames = art.frames(64)
    check("every state has frames", set(frames) == set(art.STATES), str(set(frames)))
    check("idle animates", len(frames["idle"]) >= 2)
    check("happy hops", len(frames["happy"]) >= 2)
    check("frames are RGBA", all(im.mode == "RGBA" for v in frames.values() for im in v))
    check("frames differ across states",
          frames["idle"][0].tobytes() != frames["sleep"][0].tobytes())
    # the desktop rule: hard alpha only, so nothing blends into the colour key
    alphas = {im.getchannel("A").getextrema()[1] for v in frames.values() for im in v}
    check("alpha is binary at the top end", alphas <= {0, 255}, str(alphas))
    w, h = art.canvas_size(64)
    check("canvas is cropped (no empty margin)",
          all(im.width <= w and im.height <= h for v in frames.values() for im in v))
    check("canvas is at least the pet size", h >= 60 and w >= 40, f"{w}x{h}")
    icon = art.tray_icon(32)
    check("tray icon is 32x32", icon.size == (32, 32))
    check("tray icon has opaque pixels", icon.convert("RGBA").getextrema()[3][1] > 0)


def test_gpus() -> None:
    devices = status.gpus()
    check("gpus() returns a list", isinstance(devices, list))
    kinds = {d.kind for d in devices}
    check("kinds are dgpu/igpu only", kinds <= {"dgpu", "igpu"}, str(kinds))
    for d in devices:
        check(f"{d.kind} has a name", bool(d.name))
        check(f"{d.kind} short label", d.short in {"nGPU", "iGPU"})
    dgpu = [d for d in devices if d.kind == "dgpu"]
    if dgpu:
        g = dgpu[0]
        check("dgpu reports VRAM total", g.vram_gb is not None and g.vram_gb > 0, str(g.vram_gb))
        check("dgpu reports utilisation", g.util is None or 0 <= g.util <= 100, str(g.util))
    igpu = [d for d in devices if d.kind == "igpu"]
    for g in igpu:
        check("igpu is marked shared", g.shared is True)
        check("igpu VRAM is sane (<= 64 GB)", g.vram_gb is None or g.vram_gb <= 64,
              str(g.vram_gb))




def test_readings_validate() -> None:
    good = snap()
    check("a plain snapshot validates", status.validate(good) == [], str(status.validate(good)))
    bad_cpu = snap(cpu_pct=140.0)
    check("cpu above 100 is flagged", any("cpu" in i for i in status.validate(bad_cpu)))
    bad_ram = snap(ram_used_gb=40.0, ram_total_gb=32.0)
    check("ram above total is flagged", any("ram" in i for i in status.validate(bad_ram)))
    bad_gpu = snap(gpus=[status.GpuDevice("RTX", "dgpu", 0, 9000, 8000)])
    check("vram above total is flagged", any("vram" in i for i in status.validate(bad_gpu)))
    bad_util = snap(gpus=[status.GpuDevice("RTX", "dgpu", 150, 1, 8000)])
    check("gpu util outside 0-100 is flagged", any("util" in i for i in status.validate(bad_util)))
    no_weights = snap(models=[status.OllamaModel("gemma4:e4b", 0.4, 0.4, 8192, None)])
    check("a model without weights is flagged",
          any("weight" in i for i in status.validate(no_weights)))
    with_weights = snap(models=[status.OllamaModel("gemma4:e4b", 0.4, 0.4, 8192, 6.58)])
    check("a fully described model validates", status.validate(with_weights) == [],
          str(status.validate(with_weights)))


def test_model_memory_semantics() -> None:
    m = status.OllamaModel("gemma4:e4b", runtime_gb=0.4, vram_gb=0.4, ctx=8192, weights_gb=6.58)
    check("total counts weights plus runtime", m.total_gb == 6.98, str(m.total_gb))
    check("gpu fraction is 100% when fully on GPU", m.gpu_fraction == 1.0, str(m.gpu_fraction))
    check("cpu share of the runtime is zero", m.cpu_gb == 0.0, str(m.cpu_gb))
    half = status.OllamaModel("m", runtime_gb=2.0, vram_gb=1.0, weights_gb=4.0)
    check("half offloaded reports 50%", half.gpu_fraction == 0.5, str(half.gpu_fraction))
    check("half offloaded leaves 1 GB on cpu", half.cpu_gb == 1.0, str(half.cpu_gb))
    check("period name is a word, not an index",
          status.period_name("Year 4933 · Month of Membrance · Week 1 · Day 2 · Entry Hour")
          in {"", "Entry Hour"}, status.period_name("x · Entry Hour"))


def test_tray_menu() -> None:
    try:
        from src.desktop.tray import TrayIcon

        called: list[str] = []
        tray = TrayIcon(art.tray_icon(32),
                        callbacks={k: (lambda k=k: called.append(k))
                                   for k in ("show", "monitor", "start", "stop", "quit")})
        menu = tray._menu()
        labels = [str(item.text) for item in menu.items if getattr(item, "text", None)]
        check("tray menu offers Show Mem", any("Show Mem" in t for t in labels), str(labels))
        check("tray menu offers the monitor", any("monitor" in t.lower() for t in labels))
        check("tray menu can quit and stop the world",
              any("Quit" in t and "stops the world" in t for t in labels))
        check("tray menu can start and stop",
              any("Start world" in t for t in labels) and any("Stop world" in t for t in labels))
    except Exception as exc:                        # pystray missing is a real failure here
        check(f"tray module usable ({type(exc).__name__})", False, str(exc)[:120])


def main() -> int:
    test_status()
    test_decide()
    test_art()
    test_gpus()
    test_readings_validate()
    test_model_memory_semantics()
    test_tray_menu()
    print(f"{len(PASSED)} passed, {len(FAILED)} failed")
    for f in FAILED:
        print("  FAIL", f)
    return 1 if FAILED else 0


if __name__ == "__main__":
    raise SystemExit(main())
