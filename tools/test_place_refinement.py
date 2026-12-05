# -*- coding: utf-8 -*-
"""Tests: the environment detail and the refined contact/personality wiring."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.core import voice, voice_specs  # noqa: E402
from src.world import place_lore  # noqa: E402

FAILS = []
CIDS = ["aglaea", "anaxa", "castorice", "cerydra", "cipher", "cyrene",
        "dan-heng-permansor-terrae", "evernight", "hyacine", "hysilens", "mydei",
        "phainon", "tribbie"]


def check(label: str, ok: bool, detail: str = "") -> None:
    if ok:
        print(f"  ok   {label}")
    else:
        print(f"  FAIL {label}  {detail}")
        FAILS.append(label)


def test_place_lore() -> None:
    lore = place_lore.PLACE_LORE
    check("at least eight locations carry concrete detail", len(lore) >= 8, str(len(lore)))
    check("every entry has at least one line", all(len(v) >= 1 for v in lore.values()))
    check("the richest places carry several lines",
          sum(1 for v in lore.values() if len(v) >= 2) >= 5,
          str(sum(1 for v in lore.values() if len(v) >= 2)))
    check("Okhema's detail names its market", "Cloudstone Market" in " ".join(lore["Okhema"]))
    check("the detail cites its source in the module", "amphoreus-interactive-texts" in
          Path(place_lore.__file__).read_text(encoding="utf-8"))
    check("places named only in events are recorded",
          len(place_lore.MENTIONED_PLACES) >= 5, str(len(place_lore.MENTIONED_PLACES)))
    check("the Garden of Life is among them", "Life Garden" in place_lore.MENTIONED_PLACES)
    check("the Lost Realm is among them", "Lost Realm" in place_lore.MENTIONED_PLACES)
    check("unknown locations degrade to nothing", place_lore.detail_for("Nowhere") == [])


def test_perception() -> None:
    from src.world.world_engine import WorldEngine

    engine = WorldEngine(state_path=str(ROOT / ".cache" / "t_state.json"),
                         chronicle_path=str(ROOT / ".cache" / "t_chronicle"),
                         memory_root=str(ROOT / ".cache" / "t_mem"),
                         stop_path=str(ROOT / ".cache" / "t_stop.flag"))
    agent = engine.agents["hyacine"]
    engine.world.agent_location["hyacine"] = "Okhema"
    text = agent._perceive()
    check("a Heir perceives the concrete place", "Cloudstone Market" in text)
    engine.world.agent_location["hyacine"] = "Aedes Elysiae"
    text = agent._perceive()
    check("a different place perceives differently", "wheat" in text or "swing" in text)


def test_contact() -> None:
    check("every Heir has an address form", all(c in voice_specs.ADDRESS for c in CIDS),
          str([c for c in CIDS if c not in voice_specs.ADDRESS]))
    check("every Heir has message habits", all(c in voice_specs.MESSAGE_TELLS for c in CIDS),
          str([c for c in CIDS if c not in voice_specs.MESSAGE_TELLS]))
    check("Hyacine's address is recorded in Chinese and English",
          voice_specs.ADDRESS["hyacine"]["form_zh"] == "灰宝"
          and voice_specs.ADDRESS["hyacine"]["form_en"] == "Greybaby")
    check("Cerydra's archaic address is recorded",
          voice_specs.ADDRESS["cerydra"]["form_zh"] == "救世主"
          and voice_specs.ADDRESS["cerydra"]["form_en"] == "Savior")
    check("an unverified English rendering is marked",
          voice_specs.ADDRESS["hyacine"]["verified"] is False)
    check("a verified one is marked",
          voice_specs.ADDRESS["mydei"]["verified"] is True
          and voice_specs.ADDRESS["mydei"]["form_en"] == "Trailblazer")
    for cid in CIDS:
        block = voice.contact_block(cid)
        check(f"contact block for {cid}", bool(block) and "Trailblazer" in block)

    from src.core.character_loader import CharacterLoader

    loader = CharacterLoader(str(ROOT / "src" / "characters"))
    prompt = loader.build_system_prompt("hyacine")
    check("the chat prompt carries the address", "Trailblazer as Greybaby" in prompt)
    check("the chat prompt marks the rendering as approximate",
          "approximate English rendering" in prompt)
    check("the chat prompt carries the message habits", "questions" in prompt)


def test_letters_do_not_leak_the_address() -> None:
    g = voice.style_guidance("hyacine", "letter")
    check("an Heir-to-Heir letter does not address the Trailblazer", "Greybaby" not in g)
    g_msg = voice.style_guidance("hyacine", "message")
    check("a message to the Trailblazer does", "Greybaby" in g_msg)


def test_official_english() -> None:
    events = ROOT / "databank" / "missions" / "events"
    catalogue = (events / "amphoreus-events-pre-4.0.md").read_text(encoding="utf-8")
    check("the Awooo Firm is the official name", "The Awooo Firm" in catalogue)
    check("the restaurant's official name is used",
          "The Chrysos Maze Grand Restaurant" in catalogue)
    check("Dromas is the official name for the beast", "Dromas" in catalogue)
    check("the old guesses are gone from the catalogue",
          "Awoo Awoo Agency" not in catalogue and "Golden Realm" not in catalogue)

    lore = (ROOT / "src" / "world" / "place_lore.py").read_text(encoding="utf-8")
    check("place lore uses Dromas, not Earth-beast",
          "Dromas" in lore and "Earth-beast" not in lore)
    check("unverified English names are marked in the lore", "unverified" in lore)


def main() -> int:
    print("place details and contact refinement")
    test_place_lore()
    test_perception()
    test_contact()
    test_official_english()
    test_letters_do_not_leak_the_address()
    print(f"\n{len(FAILS)} failure(s)")
    return 1 if FAILS else 0


if __name__ == "__main__":
    raise SystemExit(main())
