# -*- coding: utf-8 -*-
"""Checks for Mem's mood machine and the DPI helpers.

    python tools/test_pet_mood.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.desktop import dpi, mood  # noqa: E402

PASSED: list[str] = []
FAILED: list[str] = []


def check(name: str, cond: bool, detail: str = "") -> None:
    (PASSED if cond else FAILED).append(name if cond else f"{name}  [{detail}]")


def main() -> int:
    m = mood.Mood()
    check("starts idle", m.state(100.0, "Lucid Hour", True) == "idle")
    check("a pat makes her happy", m.pat(100.0) == "patted")
    check("happy shows at once", m.state(100.2, "Lucid Hour", True) == "happy")
    check("happy fades", m.state(103.0, "Lucid Hour", True) == "idle")
    check("a stroke purrs", m.stroke(200.0) == "stroked")
    check("stroke reacts with hearts", m.overlay(200.1) == "hearts", str(m.overlay(200.1)))
    m2 = mood.Mood()
    m2.pat(300.0)
    check("pat reacts with a spark", m2.overlay(300.1) == "spark", str(m2.overlay(300.1)))

    m3 = mood.Mood()
    for i in range(4):
        m3.pat(400.0 + i * 0.1)
    check("too many fast pats annoy her", m3.state(400.4, "Lucid Hour", True) == "annoyed",
          m3.state(400.4, "Lucid Hour", True))
    check("annoyance reacts with a puff", m3.overlay(400.4) == "puff")
    check("annoyance fades", m3.state(402.5, "Lucid Hour", True) == "idle")

    check("she sleeps when the world is down",
          mood.Mood().state(0.0, "Lucid Hour", False) == "sleep")
    check("she sleeps at Curtain-Fall",
          mood.Mood().state(0.0, "Curtain-Fall Hour", True) == "sleep")
    check("she is awake at Entry",
          mood.Mood().state(0.0, "Entry Hour", True) == "idle")

    check("routine names each period",
          all(mood.routine_for(p) for p in mood.PERIODS))
    check("Curtain-Fall routine is sleepy", mood.routine_for("Curtain-Fall Hour") == "sleepy")
    check("unknown period has a default", mood.routine_for("nonsense") == "calm")

    # DPI helpers
    dpi.enable()
    check("scale is sane", 0.5 <= dpi.scale() <= 4.0, str(dpi.scale()))
    check("px scales and never returns zero", dpi.px(0) == 1 and dpi.px(100) >= 100)
    f = dpi.font(7)
    check("fonts use pixel sizes (negative)", f[1] < 0, str(f))
    check("pixel size grows with the scale",
          abs(f[1]) >= 9, str(f))

    print(f"{len(PASSED)} passed, {len(FAILED)} failed")
    for fail in FAILED:
        print("  FAIL", fail)
    return 1 if FAILED else 0


if __name__ == "__main__":
    raise SystemExit(main())
