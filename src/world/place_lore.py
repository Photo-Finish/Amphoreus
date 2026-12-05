# -*- coding: utf-8 -*-
"""Concrete place detail, taken from the game's own readable text.

`LOCATIONS` in `world_state.py` describes each place in one abstract clause ("the holy city
beneath Kephale's gaze"). A Heir standing there should perceive something *specific* — the bath
library where people read in the hot water, the Dromas bus line that stops when you ring the
bell, the shop whose signboard brags it can borrow a Titan's authority.

Every entry below is drawn from `databank/missions/events/amphoreus-interactive-texts.md` (the
in-game readable text of Okhema's districts) or from a verified event description in
`amphoreus-events-pre-4.0.md`. Where the corpus says nothing about a location, the entry says so
instead of inventing detail.
"""
from __future__ import annotations

PLACE_LORE: dict[str, list[str]] = {
    "Okhema": [
        "Cloudstone Market is always loud: a fruit stall, a tailor's shop, a bookseller with a "
        "reading service, and a signboard for a shop that claims it can borrow a Titan's power "
        "if you have enough coins.",
        "The Dromas bus line runs on a bell — ring it and the beast stops to carry you "
        "along the sightseeing route.",
        "In the baths, the high pool is almost too hot and the low pool keeps you fresh; the "
        "library beside them is full of people reading in the water.",
        "The private bath palace opens only for honoured guests; its door carries both Fagina's "
        "cup and Janus's gateway, and the bathrobes are embroidered with her emblem.",
    ],
    "Dawncloud": [
        "The sacred path climbs to the Titan Cliff, where Kephale's sleeping form can be seen "
        "from the Worldbearing Altar.",
        "The citizens' assembly meets in a circular hall, and the elders answer for what the "
        "assembly decided.",
    ],
    "Janusopolis": [
        "The city of gates: the Gate of All Paths, the scales of Talanton, and the shrine of "
        "Oronyx, whose cult keeps the Veil.",
        "In its ruin the prophecy library still stands behind the Gates of Destiny.",
    ],
    "Castrum Kremnos": [
        "The fortress of the spear: the arena under night, the broken campaign road, the "
        "quarry where stone is cut and the smithies where it is forged.",
        "Nikador's greatsword stands where the God of Strife left it.",
    ],
    "Grove of Epiphany": [
        "The Grove of Reason under its sacred tree: the Hall of Friendship, the Court of "
        "Compassion, and the votive arch where students dedicate themselves.",
        "Its scholars argue in the open air; the Murmuring Woods grew dark around them.",
    ],
    "Styxia": [
        "The pale city of the afterlife: still water, quiet streets, and the dead kept as "
        "neighbours rather than as memories.",
    ],
    "Aidonia": [
        "The city where Thanatos is honoured and the dawn is mourned; its graves are tended, "
        "its flowers are late, and nobody hurries.",
    ],
    "Aedes Elysiae": [
        "The ruined village of the Deliverer's childhood: wheat, a swing under the big tree, "
        "and the gap where houses used to be.",
    ],
    "Vortex of Genesis": [
        "The sacred nexus where the Coreflames were gathered to remake the world; the air here "
        "is not weather but intention.",
    ],
    "Great Tomb": [
        "The resting place beneath the earth, solemn and still; whatever is buried here is not "
        "meant to be visited twice.",
    ],
    "Eternal Holy City": [
        "Okhema as it stood in the era of Dawn: the Cloudstone Palace shining, the Dawn Device "
        "above it, the market full.",
    ],
    "Demigod Council": [
        "Dawncloud's council seat before the Veil fell: the circular hall, the altar, and the "
        "priests gazing at the Titan.",
    ],
    "Sanctum of Prophecy": [
        "Janusopolis before the ruin: the sanctum behind the Gates of Destiny, where prophecy "
        "was read as law.",
    ],
    "Radiant Scarwood": [
        "The Grove in sunlight, before the Murmuring Woods grew dark: the sacred tree green, "
        "the students loud.",
    ],
}

# Places named in the events and messages that are not travel nodes in the world graph. They are
# still true, and a Heir may speak of them, so they are recorded here rather than added to the map.
MENTIONED_PLACES: dict[str, str] = {
    "Life Garden": "生命花园 — where chimeras are bred and given work; a 3.1 and 3.8 "
                   "event site. Official English name unverified; the events are The Awooo Firm (3.1) and The Chrysos Maze Grand Restaurant (3.5)",
    "Lost Realm": "迷路迷境 — the dream-place of the restaurant event (3.5), reached through the "
                  "fairy hollow",
    "Three-Season Sea Court": "三季海庭 — the low-temperature baths where the seal "
                              "festival of 3.2 is held; English name unverified",
    "Dolos Entertainment City": "多洛斯娱乐城 — the city Cipher advertises in a scam message",
    "Dromas Workshop": "大地兽工坊 — the Dromas workshop near the market; Aglaea asks "
                       "after a commotion there",
    "Pearl Star Building": "珠星大厦 — a meeting place Castorice names in a message",
}


def detail_for(location: str) -> list[str]:
    """Concrete lines a Heir would perceive at this place (empty when nothing is recorded)."""
    return PLACE_LORE.get(location, [])


def mentioned(name: str) -> str:
    return MENTIONED_PLACES.get(name, "")
