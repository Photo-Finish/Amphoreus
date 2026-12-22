# -*- coding: utf-8 -*-
"""Tests: the Heirs' writing is varied, in-register, and never a form letter."""
from __future__ import annotations

import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.core import voice, voice_specs  # noqa: E402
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


CIDS = ["aglaea", "anaxa", "castorice", "cerydra", "cipher", "cyrene",
        "dan-heng-permansor-terrae", "evernight", "hyacine", "hysilens", "mydei",
        "phainon", "tribbie"]


def test_registers() -> None:
    check("every Heir has a register", all(c in voice.REGISTER for c in CIDS),
          str([c for c in CIDS if c not in voice.REGISTER]))
    check("registers are distinct", len({voice.register_of(c)["voice"] for c in CIDS}) == len(CIDS))
    check("an unknown Heir falls back to plain speech",
          "plain" in voice.register_of("nobody")["voice"])
    g = voice.style_guidance("mydei", "letter")
    check("the guidance names the register", "martial" in g or "clipped" in g, g[:80])
    check("the guidance forbids the stock openings", "never open with 'I think'" in g)
    check("the guidance forbids lists", "no lists" in g)


def test_formula_filter() -> None:
    check("a form letter is rejected",
          voice.looks_formulaic("Dear friend, I hope this letter finds you well. Warm regards."))
    check("'I am writing to you' is rejected",
          voice.looks_formulaic("I am writing to you because the harvest failed."))
    check("a signature is rejected", voice.looks_formulaic("Come if you can. Yours truly"))
    check("a fragment is rejected", voice.looks_formulaic("Hello."))
    check("a real letter is accepted",
          voice.accept_letter("The hour is late. I have been at the loom most of the evening, "
                              "and the thread keeps breaking."))
    check("an overlong letter is rejected", not voice.accept_letter("word " * 200))
    check("a letter that describes itself is rejected",
          not voice.accept_letter("Here is a letter for you, in my own voice, as requested."))


def test_fallback() -> None:
    w = WorldState()
    rng_pairs = [("mydei", "tribbie"), ("cipher", "aglaea"), ("anaxa", "phainon"),
                 ("castorice", "hyacine"), ("evernight", "cyrene"), ("aglaea", "cipher")]
    texts = [voice.letter_fallback(w, a, b, "inner") for a, b in rng_pairs]
    check("the fallback never says 'writes:'", all("writes:" not in t for t in texts))
    check("the fallback is not one repeated sentence", len(set(texts)) == len(texts),
          f"{len(set(texts))} distinct of {len(texts)}")
    check("letters are long enough to read", all(len(t) > 40 for t in texts))
    check("no 'The the' from a titled project",
          all(" the the " not in t.lower() for t in texts))
    markers = ("Kremnos", "fish here", "reading something", "hand that was already cold",
               "loom", "light go out", "letter I will ever sing", "wheat seeds")
    own = [t for t in texts if any(m in t for m in markers)]
    check("a Heir's own detail appears sometimes", bool(own), f"{len(own)} of {len(texts)}")


def test_action_lines() -> None:
    rng = random.Random(5)
    lines = [voice.action_line("Aglaea", "Okhema", "I measure the loom.", rng) for _ in range(40)]
    shapes = {l.replace("Aglaea", "N").replace("Okhema", "P").replace("I measure the loom.", "A")
              for l in lines}
    check("the chronicle frame varies", len(shapes) >= 4, f"{len(shapes)} shapes")
    check("every line still names the Heir", all("Aglaea" in l for l in lines))
    check("every line still names the place", all("Okhema" in l for l in lines))




def test_specs() -> None:
    specs = voice_specs.VOICE_SPECS
    check("every Heir has a measured spec", all(c in specs for c in CIDS),
          str([c for c in CIDS if c not in specs]))
    check("every spec cites its source", all(sp.get("source") for sp in specs.values()))
    check("every spec carries cadence numbers",
          all(sp["metrics"]["words_per_sentence"] > 0 for sp in specs.values()))
    check("every spec names syntax habits",
          all(len(sp["syntax"]) >= 3 for sp in specs.values()))
    check("every spec says what would break the voice",
          all(sp["anti"] for sp in specs.values()))
    check("the specs are not copies of one another",
          len({sp["stance"] for sp in specs.values()}) == len(specs))
    # different Heirs must produce visibly different guidance
    g_trib = voice.style_guidance("tribbie", "encounter")
    g_mydei = voice.style_guidance("mydei", "encounter")
    check("guidance is per-Heir", g_trib != g_mydei)
    trib_spec = voice_specs.VOICE_SPECS["tribbie"]["syntax"]
    seen_stutter = any(
        "stutter" in voice.style_guidance("tribbie", "encounter", rng=seed).lower()
        for seed in range(40)
    )
    check("Tribbie's stutter rule is reachable in her guidance",
          seen_stutter and any("stutter" in rule.lower() for rule in trib_spec))
    check("Mydei's guidance forbids diplomatic clauses", "diplomatic" in g_mydei)
    check("guidance gives a numeric sentence target",
          "words per sentence" in g_mydei.lower())
    check("guidance warns against over-imitation",
          any(word in g_mydei.lower() for word in ("parody", "caricature")))

def main() -> int:
    print("voice")
    test_registers()
    test_specs()
    test_formula_filter()
    test_fallback()
    test_action_lines()
    print(f"\n{len(PASSED)} passed, {len(FAILS)} failed")
    return 1 if FAILS else 0


if __name__ == "__main__":
    raise SystemExit(main())
