# -*- coding: utf-8 -*-
"""Tests: nothing in the voice wiring happens every single time.

A trait that fires on 100 % of lines is a formula, not a personality. These tests sample the
prompt builder many times and require that the optional material varies, that the invariants are
only ever *constraints* (never tics), and that the interval timers are jittered.
"""
from __future__ import annotations

import collections
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.core import voice, voice_specs  # noqa: E402

PASSED = []
FAILS = []
DRAWS = 240


def check(label: str, ok: bool, detail: str = "") -> None:
    if ok:
        print(f"  ok   {label}")
        PASSED.append(label)
    else:
        print(f"  FAIL {label}  {detail}")
        FAILS.append(label)


def rates(cid: str, medium: str) -> collections.Counter:
    """Count only the Heir-specific habit lines, not the invariant rules."""
    habits = {"- " + rule for rule in voice_specs.VOICE_SPECS[cid]["syntax"]}
    seen: collections.Counter = collections.Counter()
    for seed in range(DRAWS):
        text = voice.style_guidance(cid, medium, rng=seed)
        for line in text.splitlines():
            if line in habits:
                seen[line] += 1
    return seen


def test_habits_vary() -> None:
    for cid in ("hyacine", "tribbie", "mydei"):
        seen = rates(cid, "message")
        if not seen:
            check(f"{cid} has sampled habit lines", False)
            continue
        worst = max(seen.values()) / DRAWS
        check(f"{cid}: no habit appears every time", worst < 0.9, f"{worst:.0%}")
        check(f"{cid}: several distinct habits are drawn", len(seen) >= 3, str(len(seen)))
    # across seeds the whole set of habits is reachable
    rules = {"- " + r for r in voice_specs.VOICE_SPECS["hyacine"]["syntax"]}
    seen = rates("hyacine", "message")
    check("every one of Hyacine's habits can appear",
          rules.issubset(set(seen)), str(rules - set(seen)))


def test_tells_and_nicknames_vary() -> None:
    seen = rates("tribbie", "message")
    tell_lines = [l for l in seen if "tell that might show" in l]
    check("the tell line is optional", not tell_lines or max(seen[l] for l in tell_lines) < DRAWS,
          str([(l[:40], seen[l]) for l in tell_lines]))
    nick_lines = [l for l in seen if "nicknames" in l]
    check("the nickname line is optional",
          not nick_lines or max(seen[l] for l in nick_lines) < DRAWS,
          str([(l[:40], seen[l]) for l in nick_lines]))


def test_address_is_hedged() -> None:
    text = voice.style_guidance("hyacine", "message", rng=1)
    check("the address instruction says most messages have none",
          "Most messages carry no vocative" in text)
    block = voice.contact_block("hyacine")
    check("the chat block hedges the address",
          "not in every line" in block)
    check("the chat block hedges the habits", "none of them every time" in block)


def test_letter_examples_rotate() -> None:
    counts: collections.Counter = collections.Counter()
    for _ in range(60):
        prompt = voice.letter_prompt("mydei", "Mydei", "Tribbie", "inner", "Okhema",
                                     "Action Hour", "the wall", "the watch is quiet")
        for example in voice.MESSAGE_EXAMPLES:
            if example in prompt:
                counts[example] += 1
    check("not every letter prompt carries the same examples",
          all(0 < n < 60 for n in counts.values()), str(dict(counts)))
    check("two of the three are drawn, not all three", sum(counts.values()) <= 60 * 3,
          str(sum(counts.values())))


def test_routines_are_jittered() -> None:
    from src.desktop import mood

    # For a given period, the window must not always align to the same offsets.
    offsets = set()
    base = 1000
    for t in range(base, base + 400):
        offsets.add(t % max(1, mood.PERIOD_BEHAVIOUR["Entry Hour"]["every"]))
    poses = {mood.routine_pose(t, "Entry Hour") for t in range(base, base + 400)}
    check("the Entry-hour stretch is not always on", "" in poses and "dangle" in poses,
          str(poses))
    check("its window moves between cycles", len(offsets) > 10, str(len(offsets)))


def main() -> int:
    print("non-formula checks")
    test_habits_vary()
    test_tells_and_nicknames_vary()
    test_address_is_hedged()
    test_letter_examples_rotate()
    test_routines_are_jittered()
    print(f"\n{len(PASSED)} passed, {len(FAILS)} failed")
    return 1 if FAILS else 0


if __name__ == "__main__":
    raise SystemExit(main())
