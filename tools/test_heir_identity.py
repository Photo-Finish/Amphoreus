# -*- coding: utf-8 -*-
"""One person, one Heir: Dan Heng must never be wired twice.

Dan Heng and "Dan Heng • Permansor Terrae" are the same man at two stages — Permansor Terrae is
the SP form. The engine has one id for him, `dan-heng-permansor-terrae`. This suite fails if a
future change gives him a second card, a second agent, or a second set of ties.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.core import ids  # noqa: E402
from src.world.world_state import WorldState  # noqa: E402

PASSED = []
FAILS = []


def check(label: str, ok: bool, detail: str = "") -> None:
    if ok:
        print(f"  ok   {label}")
        PASSED.append(label)
    else:
        print(f"  FAIL {label}  {detail}")
        FAILS.append(label)


SPELLINGS = ["dan-heng", "Dan Heng", "dan heng", "danheng", "dan_heng",
             "Dan Heng • Permansor Terrae", "Dan Heng · Permansor Terrae",
             "Dan Heng Permansor Terrae", "Permansor Terrae", "Permansor",
             "dan-heng-permansor-terrae"]


def test_aliases() -> None:
    check("every spelling maps to the one id",
          all(ids.normalise(s) == ids.DAN_HENG for s in SPELLINGS),
          str([s for s in SPELLINGS if ids.normalise(s) != ids.DAN_HENG]))
    check("the canonical id is a no-op", ids.normalise(ids.DAN_HENG) == ids.DAN_HENG)
    check("other Heirs are untouched", ids.normalise("aglaea") == "aglaea")
    check("is_dan_heng recognises both names",
          ids.is_dan_heng("Dan Heng") and ids.is_dan_heng("dan-heng-permansor-terrae"))


def test_cards() -> None:
    cards = sorted(p.stem for p in (ROOT / "src" / "characters").glob("*.json"))
    check("there is exactly one card for him",
          sum(1 for c in cards if "dan" in c and "heng" in c) == 1,
          str([c for c in cards if "dan" in c]))
    check("there are thirteen Heirs", len(cards) == 13, str(len(cards)))
    normalised = [ids.normalise(c) for c in cards]
    check("no two cards normalise to the same person", len(set(normalised)) == len(normalised),
          str([c for c in set(normalised) if normalised.count(c) > 1]))


def test_world_state() -> None:
    world = WorldState()
    locations = list(world.agent_location)
    check("the state holds thirteen Heirs", len(locations) == 13, str(len(locations)))
    check("the state holds him once",
          sum(1 for c in locations if ids.is_dan_heng(c)) == 1,
          str([c for c in locations if "dan" in c]))
    check("no short-id key slipped into the state", "dan-heng" not in world.agent_location)
    names = [world.name_of(c) for c in locations]
    check("his display name is the card's", "Permansor Terrae" in world.name_of(ids.DAN_HENG)
          or world.name_of(ids.DAN_HENG) == "Dan Heng", world.name_of(ids.DAN_HENG))
    check("no other Heir shares his display name",
          sum(1 for n in names if "dan heng" in n.lower()) == 1, str(names))


def test_social() -> None:
    from src.world import social

    ties = social.ties()
    check("the tie table has no separate 'dan-heng' entry",
          all(a != "dan-heng" and b != "dan-heng" for a, b in ties._tier),
          str([k for k in ties._tier if "dan-heng" in k]))
    check("short and long spellings agree",
          ties.tier("dan-heng", "hyacine") == ties.tier(ids.DAN_HENG, "hyacine"))
    circle = ties.inner_circle(ids.DAN_HENG)
    check("he keeps his two close ties", len(circle) == 2, str(circle))


def main() -> int:
    print("heir identity")
    test_aliases()
    test_cards()
    test_world_state()
    test_social()
    print(f"\n{len(PASSED)} passed, {len(FAILS)} failed")
    return 1 if FAILS else 0


if __name__ == "__main__":
    raise SystemExit(main())
