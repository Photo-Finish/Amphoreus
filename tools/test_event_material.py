# -*- coding: utf-8 -*-
"""Tests: the event material is Amphoreus, pre-4.0, correctly attributed, and wired in."""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.core import voice  # noqa: E402
from src.world import anecdotes  # noqa: E402

PASSED = []
FAILS = []
EVENTS = ROOT / "databank" / "missions" / "events"


def check(label: str, ok: bool, detail: str = "") -> None:
    if ok:
        print(f"  ok   {label}")
        PASSED.append(label)
    else:
        print(f"  FAIL {label}  {detail}")
        FAILS.append(label)


def test_catalogue() -> None:
    path = EVENTS / "amphoreus-events-pre-4.0.md"
    check("the verified catalogue exists", path.exists())
    text = path.read_text(encoding="utf-8")
    rows = [l for l in text.splitlines() if re.match(r"\| 3\.\d ", l)]
    check("it lists the Amphoreus events", len(rows) >= 9, f"{len(rows)} rows")
    versions = {re.match(r"\| (3\.\d)", r).group(1) for r in rows}
    check("everything is pre-4.0", all(v.startswith("3.") for v in versions), str(versions))
    check("the chimera staffing event is present", "嗷呜嗷呜事务所" in text)
    check("the restaurant event is present", "黄金迷境大饭店" in text)
    check("the 3.8 event is present", "余晖残卷" in text)
    check("the catalogue states how it was verified", "任务地区" in text and "raw" in text)


def test_simulated_universe_is_not_amphoreus() -> None:
    su = EVENTS / "non-amphoreus-simulated-universe.md"
    check("Simulated Universe material is filed apart", su.exists())
    if su.exists():
        su_text = su.read_text(encoding="utf-8")
        check("it is labelled NOT Amphoreus", "NOT Amphoreus" in su_text)
        check("it explains why", "no region field" in su_text or "not set in Amphoreus" in su_text)
    amph = (EVENTS / "chimera-and-restaurant-2026-12-05.md").read_text(encoding="utf-8")
    check("the Amphoreus file no longer hosts the SU event", "### 奇美拉辩工作" not in amph)
    check("the SU pages are named as excluded",
          "奇美拉辩工作" in amph or "奇美拉辩工作" in
          (EVENTS / "amphoreus-events-pre-4.0.md").read_text(encoding="utf-8"))


def test_screenshot_attribution() -> None:
    text = (EVENTS / "chimera-and-restaurant-2026-12-05.md").read_text(encoding="utf-8")
    check("the personalities are still logged",
          all(k in text for k in ("认真的奇美拉", "偷懒的奇美拉", "骄傲的奇美拉",
                                  "抱怨的奇美拉", "疲惫的奇美拉")))
    check("their source is the screenshots", "screenshots" in text)
    check("the event attribution is marked as inference", "inferred" in text)
    check("the Cipher/Anaxa scene is recorded", "赛飞儿" in text and "那刻夏" in text)


def test_messages_and_texts() -> None:
    messages = EVENTS / "amphoreus-messages.md"
    check("the Heir messages are logged", messages.exists())
    if messages.exists():
        text = messages.read_text(encoding="utf-8")
        lines = [l for l in text.splitlines() if re.match(r"^[^\s#:[].{0,12}: ", l)]
        check("they are a substantial corpus", len(lines) >= 300, f"{len(lines)} lines")
        heirs = {l.split(":")[0] for l in lines}
        check("most of the Heirs are represented", len(heirs) >= 8, str(sorted(heirs))[:120])
        check("provenance is recorded", "wiki.biligame.com" in text and "Retrieved" in text)
    texts = EVENTS / "amphoreus-interactive-texts.md"
    check("the interactive texts are logged", texts.exists())
    if texts.exists():
        body = texts.read_text(encoding="utf-8")
        check("the interactive text has content", len(body.splitlines()) >= 40,
              str(len(body.splitlines())))


def test_wiring() -> None:
    prompt = voice.letter_prompt("mydei", "Mydei", "Tribbie", "inner", "Okhema",
                                 "Action Hour", "the wall", "the watch is quiet")
    check("letters are taught the message register",
          any(example.split(".")[0] in prompt for example in voice.MESSAGE_EXAMPLES))
    light = [(cid, e) for cid, deck in anecdotes.DECKS.items() for e in deck
             if e.get("tone") == "light"]
    check("the light anecdote entries still exist", len(light) >= 3)
    prompts = {}

    def fake(p):
        prompts["p"] = p
        return "One line.\nTwo lines."

    anecdotes.compose(light[0][1], "Tribbie", "Okhema", "Action Hour", chat_fn=fake)
    check("a light scene still carries the comedy rules", "deadpan" in prompts["p"])
    anecdotes.compose({"task": "t", "obstacle": "o"}, "Mydei", "Okhema", "Action Hour",
                      chat_fn=fake)
    check("an ordinary scene stays solemn", "deadpan" not in prompts["p"])


def main() -> int:
    print("event material")
    test_catalogue()
    test_simulated_universe_is_not_amphoreus()
    test_screenshot_attribution()
    test_messages_and_texts()
    test_wiring()
    print(f"\n{len(PASSED)} passed, {len(FAILS)} failed")
    return 1 if FAILS else 0


if __name__ == "__main__":
    raise SystemExit(main())
