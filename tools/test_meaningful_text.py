# -*- coding: utf-8 -*-
"""Tests: the text the Heirs produce is about something, and old template output is hidden."""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

from src.world import anecdotes, world_events as wev  # noqa: E402
from src.world.world_state import WorldState  # noqa: E402

PASSED = []
FAILS = []


def check(label: str, ok: bool, detail: str = "") -> None:
    if ok:
        PASSED.append(label)
        print(f"  ok   {label}")
    else:
        FAILS.append(label)
        print(f"  FAIL {label}  {detail}")


def test_legacy() -> None:
    old = ("Mydei writes: They say the distance between us is only a road. I would walk it, if "
           "the day allowed. Until then, this letter.")
    check("a template letter is recognised as legacy", wev.is_legacy_letter(old))
    check("a new letter is not", not wev.is_legacy_letter(
        "The wall drill ran long. I have made a little progress on my work."))
    app = (ROOT / "src" / "desktop" / "app.py").read_text(encoding="utf-8")
    check("the Monitor filters legacy letters", "is_legacy_letter" in app)
    check("the Monitor says how many it hid", "older template letter" in app)
    # the note must not be nested under `if letters:` — that made it unreachable
    block = app.split("older template letter", 1)[0].rsplit("if letters:", 1)
    check("the hidden-letter note is reachable", len(block) == 1 or "if not letters" not in block[-1])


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
        check(f"{a}->{b} names something concrete", touched,
              f"{anchors[:2]} vs {text[:80]}")
        check(f"{a}->{b} is not a template", " writes: " not in low)
        check(f"{a}->{b} has more than one sentence", text.count(".") >= 2, text[:80])
        check(f"{a}->{b} does not need the safety-net clause",
              "I keep coming back to" not in text, text[-90:])
    check("different pairs produce different letters", len(set(texts)) == len(texts))
    check("no letter is an aphorism only",
          all(len(t.split()) >= 20 for t in texts), str([len(t.split()) for t in texts]))
    check("no article-dropped project phrase",
          not any(re.search(r"What I am at is (?:thousand|spear|song|story|garden|unbroken|"
                            r"treatise|scale|healer|Archiver|world|door)\b", t) for t in texts))
    check("no double punctuation", not any(re.search(r"[!?]\s*,", t) for t in texts))


def test_letters_model_path() -> None:
    """A reply that names a core anchor is used; a reply that names nothing falls back."""
    world = WorldState()

    class Stub:
        def __init__(self, reply: str):
            self.reply = reply
            self.calls = 0

        def chat(self, messages, **kw):
            self.calls += 1
            return self.reply

    good = ("The wall drill ran long and I am still filthy. I keep returning to the spear that "
            "guards; it is not finished. I will not ask you to come.")
    stub = Stub(good)
    used = wev.letter_text(world, "mydei", "tribbie", llm=stub)
    check("a reply naming a core anchor is used", used.startswith("The wall drill ran long"),
          used[:80])
    check("the model was consulted once", stub.calls == 1, str(stub.calls))

    generic = "It has been a long day. I thought of you and wanted to write. I hope you are well."
    stub2 = Stub(generic)
    fell_back = wev.letter_text(world, "mydei", "tribbie", llm=stub2)
    check("a reply naming nothing falls back", not fell_back.startswith("It has been a long day"),
          fell_back[:80])
    check("the fallback is about the sender's own situation",
          "spear" in fell_back.lower() or "kremnos" in fell_back.lower(), fell_back[:120])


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
    test_letters_model_path()
    test_anecdote_fallback_answers()
    print(f"\n{len(PASSED)} passed, {len(FAILS)} failed")
    return 1 if FAILS else 0


if __name__ == "__main__":
    raise SystemExit(main())
