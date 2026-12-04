# -*- coding: utf-8 -*-
"""Canonical Heir ids, and the aliases that must never become a second entity.

Dan Heng and "Dan Heng • Permansor Terrae" are one person at two stages (Permansor Terrae is
the SP form), not two Heirs. The engine's id for that person is
`dan-heng-permansor-terrae`. Any older or shorter spelling that reaches the world must be
normalised onto it, or the same man would walk Amphoreus twice.

`normalise()` is the single place that decides this. Callers that key dictionaries by
character id (social ties, agents, state) go through it.
"""
from __future__ import annotations

CANONICAL: dict[str, str] = {
    # one entity, several spellings — all of them point at the same id
    "dan-heng": "dan-heng-permansor-terrae",
    "dan heng": "dan-heng-permansor-terrae",
    "danheng": "dan-heng-permansor-terrae",
    "dan_heng": "dan-heng-permansor-terrae",
    "dan heng permansor terrae": "dan-heng-permansor-terrae",
    "dan-heng-permansor-terrae": "dan-heng-permansor-terrae",
    "dan heng • permansor terrae": "dan-heng-permansor-terrae",
    "dan heng · permansor terrae": "dan-heng-permansor-terrae",
    "permansor terrae": "dan-heng-permansor-terrae",
    "permansor": "dan-heng-permansor-terrae",
}

DAN_HENG = "dan-heng-permansor-terrae"


def normalise(cid: str) -> str:
    """The canonical id for any spelling of a Heir's name."""
    key = (cid or "").strip().lower()
    return CANONICAL.get(key, key)


def is_dan_heng(cid: str) -> bool:
    return normalise(cid) == DAN_HENG
