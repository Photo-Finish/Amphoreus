# -*- coding: utf-8 -*-
"""Tests: the in-game event material is logged, and its comedy register reaches the anecdotes."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.world import anecdotes  # noqa: E402

FAILS = []


def check(label: str, ok: bool, detail: str = "") -> None:
    if ok:
        print(f"  ok   {label}")
    else:
        print(f"  FAIL {label}  {detail}")
        FAILS.append(label)


EVENTS = ROOT / "databank" / "missions" / "events"


def test_logged_text() -> None:
    files = sorted(EVENTS.glob("*.md"))
    check("the event folder has logged material", len(files) >= 1, str(files))
    blob = "\n".join(p.read_text(encoding="utf-8") for p in files)
    check("the chimera personalities are logged",
          all(k in blob for k in ("认真的奇美拉", "偷懒的奇美拉", "骄傲的奇美拉",
                                  "抱怨的奇美拉", "疲惫的奇美拉")))
    check("the Cipher / Anaxa banter is logged", "赛飞儿" in blob and "那刻夏" in blob)
    check("the restaurant event is recorded", "黄金迷境大饭店" in blob)
    check("the awoo agency event is recorded", "嗷呜嗷呜事务所" in blob)
    check("provenance is stated", "Retrieved" in blob or "Operator-provided" in blob
          or "screenshots" in blob)
    check("no invented lines are marked as canon",
          "not invented" in blob.lower() or "No invented lines" in blob)


def test_register_wiring() -> None:
    light = [(cid, e) for cid, deck in anecdotes.DECKS.items() for e in deck
             if e.get("tone") == "light"]
    check("author-authored light entries exist", len(light) >= 3, str(light))
    check("light entries span more than one Heir",
          len({cid for cid, _ in light}) >= 3)

    prompts = {}

    def fake(prompt: str) -> str:
        prompts["last"] = prompt
        return "A line.\nAnother line."

    entry = light[0][1]
    anecdotes.compose(entry, "Tribbie", "Okhema", "Action Hour", chat_fn=fake)
    check("a light scene's prompt carries the comedy rules",
          "deadpan" in prompts["last"])
    check("a light scene's prompt carries the examples",
          "brave chimeras" in prompts["last"] or "slack off every single day" in prompts["last"])
    anecdotes.compose({"task": "t", "obstacle": "o"}, "Mydei", "Okhema", "Action Hour",
                      chat_fn=fake)
    check("an ordinary scene is not turned comic", "deadpan" not in prompts["last"])

    lines = anecdotes._fallback_lines(entry, "Aglaea")
    check("the light fallback stays deadpan", len(lines) == 2 and "That is method" in lines[1],
          str(lines))
    ordinary = anecdotes._fallback_lines({"task": "t", "obstacle": "the seal is flaking"},
                                         "Aglaea")
    check("the ordinary fallback is unchanged", "method" not in ordinary[1], str(ordinary))


def test_examples_quoted_correctly() -> None:
    text = anecdotes.COMEDY_EXAMPLES
    check("the examples are attributed", "databank/missions/events" in text)
    check("the examples are translations, and say so", "translated" in text)
    check("the examples are not presented as our own writing",
          "game's own event text" in text)


def main() -> int:
    print("event material")
    test_logged_text()
    test_register_wiring()
    test_examples_quoted_correctly()
    print(f"\n{len(FAILS)} failure(s)")
    return 1 if FAILS else 0


if __name__ == "__main__":
    raise SystemExit(main())
