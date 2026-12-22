# -*- coding: utf-8 -*-
"""Checks for Mem's mood machine and the DPI helpers.

    python tools/test_pet_mood.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.desktop import ambience, dpi, layout, mood  # noqa: E402

PASSED: list[str] = []
FAILED: list[str] = []


def check(name: str, cond: bool, detail: str = "") -> None:
    (PASSED if cond else FAILED).append(name if cond else f"{name}  [{detail}]")




def test_layout() -> None:
    SW, SH = 2560, 1600
    pet = (147, 205)
    card = (210, 100)
    (px_, py_), (cx_, cy_), side = layout.place((1200, 700), pet, card, (SW, SH))
    check("a middle pet keeps the card on the right",
          side == "right" and cx_ >= px_ + pet[0], f"{side} {cx_}")
    check("the card is fully on screen in the middle", cx_ + card[0] <= SW - 6)

    (px_, py_), (cx_, cy_), side = layout.place((2540, 700), pet, card, (SW, SH))
    check("a pet at the right edge pulls the card to the left", side == "left", str(side))
    check("the flipped card is on screen", cx_ >= 6 and cx_ + card[0] <= SW,
          f"{cx_}+{card[0]}")
    check("the pet itself is clamped inside", px_ + pet[0] <= SW - 6, str(px_))

    (px_, py_), (cx_, cy_), side = layout.place((1200, 1590), pet, card, (SW, SH))
    check("a pet at the bottom is clamped up", py_ + pet[1] <= SH - 6, str(py_))
    check("the card is clamped above the bottom", cy_ + card[1] <= SH - 6, f"{cy_}")

    (px_, py_), (cx_, cy_), side = layout.place((-50, -40), pet, card, (SW, SH))
    check("a pet dragged off the top-left comes back", px_ >= 6 and py_ >= 6,
          f"{px_},{py_}")

    (px_, py_), (cx_, cy_), side = layout.place((1260, 700), pet, card, (320, 240))
    check("on a tiny screen both stay visible",
          cx_ >= 0 and cy_ >= 0 and cx_ + card[0] <= 320 and cy_ + card[1] <= 240,
          f"{cx_},{cy_}")




def test_period_behaviour() -> None:
    check("every period has a rule or is the sleeping one",
          all(p in mood.PERIOD_BEHAVIOUR for p in mood.PERIODS))

    # The window is jittered and the offset depends on the process's hash seed, so testing at
    # epoch 1 is a coin flip. Search the cycle for a time where the pose is due instead.
    def first(period: str, want) -> int | None:
        for t in range(0, 4000):
            got = mood.routine_pose(t, period)
            if (want(got) if callable(want) else got == want):
                return t
        return None

    check("Entry opens with a stretch in its cycle",
          first("Entry Hour", "dangle") is not None)
    check("Lucid glances toward you in its cycle",
          first("Lucid Hour", lambda p: p in {"look_left", "look_right"}) is not None)
    check("Action hops in its cycle", first("Action Hour", "happy") is not None)
    check("Parting watches the road in its cycle",
          first("Parting Hour", "look_left") is not None)
    check("Curtain-Fall does not pose: she sleeps",
          mood.routine_pose(1, "Curtain-Fall Hour") == "")
    check("the window is not always open",
          any(mood.routine_pose(t, "Entry Hour") == "" for t in range(0, 200)))
    check("Lucid alternates sides",
          {"look_left", "look_right"}
          <= {mood.routine_pose(t, "Lucid Hour") for t in range(0, 4000)})



def test_ambience() -> None:
    check("white is luminous", abs(ambience.luminance_of((255, 255, 255)) - 1.0) < 0.01)
    check("black is not", ambience.luminance_of((0, 0, 0)) < 0.01)
    check("a bright backdrop gets a light card", ambience.palette(0.9)["dark"] is False)
    check("a dark backdrop gets a dark card", ambience.palette(0.1)["dark"] is True)
    light = ambience.palette(0.9)
    check("the light card uses dark text", sum(light["text"]) < 300, str(light["text"]))
    check("the dark card uses light text", sum(ambience.palette(0.1)["text"]) > 500)
    check("a fullscreen window covers the monitor",
          ambience.covered_by_fullscreen((0, 0, 2560, 1600), (0, 0, 2560, 1600)))
    check("a windowed app does not",
          not ambience.covered_by_fullscreen((100, 100, 800, 600), (0, 0, 2560, 1600)))
    check("no foreground window means no cover",
          not ambience.covered_by_fullscreen(None, (0, 0, 2560, 1600)))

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

    test_layout()
    test_ambience()
    test_period_behaviour()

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
