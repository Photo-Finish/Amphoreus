# -*- coding: utf-8 -*-
"""Tests: the text the Heirs produce is about something, and old template output is hidden."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.world import anecdotes, world_events as wev  # noqa: E402
from src.world.world_state import WorldState  # noqa: E402

FAILS = []


def check(label: str, ok: bool, detail: str = "") -> None:
    if ok:
        print(f"  ok   {label}")
    else:
        print(f"  FAIL {label}  {detail}")
        FAILS.append(label)


def test_legacy() -> None:
    old = ("Mydei writes: They say the distance between us is only a road. I would walk it, if "
           "the day allowed. Until then, this letter.")
    check("a template letter is recognised as legacy", wev.is_legacy_letter(old))
    check("a new letter is not", not wev.is_legacy_letter(
        "The wall drill ran long. I have made a little progress on my work."))
    app = (ROOT / "src" / "desktop" / "app.py").read_text(encoding="utf-8")
    check("the Monitor filters legacy letters", "is_legacy_letter" in app)
    check("the Monitor says how many it hid", "older template letter" in app)


def test_letters_say_something() -> None:
    world = WorldState()
    pairs = [("mydei", "tribbie"), ("cipher", "castorice"), ("hyacine", "phainon"),
             ("aglaea", "cerydra"), ("anaxa", "hyacine")]
    texts = []
    for a, b in pairs:
        anchors = wev.letter_anchors(world, a, b)
        text = wev.letter_text(world, a, b)
        texts.append(text)
        low = text.lower()
        touched = any(anchor.lower() in low for anchor in anchors if len(anchor) > 3)
        check(f"{a}→{b} names something concrete", touched,
              f"{anchors[:2]} vs {text[:80]}")
        check(f"{a}→{b} is not a template", " writes: " not in low)
        check(f"{a}→{b} has more than one sentence", text.count(".") >= 2, text[:80])
    check("different pairs produce different letters", len(set(texts)) == len(texts))
    check("no letter is an aphorism only",
          all(len(t.split()) >= 20 for t in texts), str([len(t.split()) for t in texts]))


def test_anecdote_fallback_answers() -> None:
    entry = {"task": "re-sealing a petition",
             "obstacle": "the gold leaf on the seal is flaking, and the petition is due at noon"}
    lines = anecdotes._fallback_lines(entry, "Aglaea")
    check("the fallback names the obstacle", "gold leaf" in lines[0].lower(), str(lines))
    check("the fallback says what will be done",
          any(word in lines[-1].lower() for word in ("will", "deal", "see to")), str(lines))
    light = anecdotes._fallback_lines({"task": "t", "obstacle": "the wool has been counted twice",
                                       "tone": "light"}, "Aglaea")
    check("the light fallback keeps its deadpan", "method" in light[-1].lower(), str(light))


def main() -> int:
    print("meaningful text")
    test_legacy()
    test_letters_say_something()
    test_anecdote_fallback_answers()
    print(f"\n{len(FAILS)} failure(s)")
    return 1 if FAILS else 0


if __name__ == "__main__":
    raise SystemExit(main())
