# -*- coding: utf-8 -*-
"""Tests: the Heirs' social web is not uniform, and encounters follow it."""
from __future__ import annotations

import collections
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.world import social  # noqa: E402

PASSED = []
FAILS = []


def check(label: str, ok: bool, detail: str = "") -> None:
    if ok:
        print(f"  ok   {label}")
        PASSED.append(label)
    else:
        print(f"  FAIL {label}  {detail}")
        FAILS.append(label)


EVERYONE = ["aglaea", "anaxa", "castorice", "cerydra", "cipher", "cyrene", "dan-heng-permansor-terrae",
            "evernight", "hyacine", "hysilens", "mydei", "phainon", "tribbie"]


def test_tiers() -> None:
    t = social.ties()
    check("Aglaea and Tribbie are close", t.tier("aglaea", "tribbie") == "inner")
    check("the order of a pair does not matter", t.tier("tribbie", "aglaea") == "inner")
    check("Phainon and Mydei: rivalry that became friendship",
          t.tier("phainon", "mydei") == "inner")
    check("Hysilens and Cerydra: Imperator and blade",
          t.tier("cerydra", "hysilens") == "inner")
    check("Aglaea and Mydei are colleagues, not friends",
          t.tier("aglaea", "mydei") == "known")
    check("Cerydra and Mydei have no recorded exchange",
          t.tier("cerydra", "mydei") == "passing")
    check("Evernight is close to nobody",
          all(t.tier("evernight", other) != "inner" for other in EVERYONE if other != "evernight"))
    check("every inner and known tie carries its evidence",
          all(t.evidence(a, b) for a, b in [("aglaea", "tribbie"), ("aglaea", "mydei")]))


def test_circles() -> None:
    t = social.ties()
    circle = t.inner_circle("tribbie")
    check("Tribbie is the hub of the web", len(circle) >= 7, str(circle))
    check("hers are the ones the profiles nickname", "phainon" in circle and "mydei" in circle)
    check("Cerydra has a narrow circle", t.inner_circle("cerydra") == ["hysilens"],
          str(t.inner_circle("cerydra")))
    check("Evernight has an empty inner circle", t.inner_circle("evernight") == [])


def test_distribution() -> None:
    t = social.ties()
    rng = random.Random(11)
    counts: collections.Counter = collections.Counter()
    pairs: collections.Counter = collections.Counter()
    for _ in range(4000):
        chosen = t.pick_pairs(EVERYONE, rng)
        check_distinct = len({c for pair in chosen for c in pair}) == sum(len(p) for p in chosen)
        if not check_distinct:
            check("a pair never uses the same Heir twice", False)
            return
        for a, b in chosen:
            counts[t.tier(a, b)] += 1
            pairs[tuple(sorted((a, b)))] += 1
    total = sum(counts.values()) or 1
    inner_share = counts["inner"] / total
    passing_share = counts["passing"] / total
    check("close friends dominate the conversations", inner_share > 0.55,
          f"{inner_share:.0%}")
    check("near-strangers almost never talk", passing_share < 0.15, f"{passing_share:.0%}")
    top20 = sum(n for _, n in pairs.most_common(20))
    check("a fifth of the pairs carry most of the talk", top20 / total > 0.6,
          f"{top20 / total:.0%}")
    spread = pairs.most_common(1)[0][1] / max(1, pairs.most_common()[-1][1])
    check("the commonest pair is far commoner than the rarest", spread > 5,
          f"{spread:.1f}x")
    check("the most frequent pair is a close one",
          t.tier(*pairs.most_common(1)[0][0]) == "inner", str(pairs.most_common(1)))


def main() -> int:
    print("social ties")
    test_tiers()
    test_circles()
    test_distribution()
    print(f"\n{len(PASSED)} passed, {len(FAILS)} failed")
    return 1 if FAILS else 0


if __name__ == "__main__":
    raise SystemExit(main())
