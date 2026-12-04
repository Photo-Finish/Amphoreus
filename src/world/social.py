# -*- coding: utf-8 -*-
"""Who among the Heirs would actually fall into conversation with whom.

The engine used to pair everyone who shared a place, so all pairs were equally likely — the
social web came out even. It is not even: Tribbie has eight close ties and nicknames for half
the council; Cerydra's court is Hysilens and protocol for the rest; Evernight joins nobody.

`SocialTies` reads `databank/world/social_ties.json` (built from the Heirs' own relationship
tables) and answers three questions:

    tier(a, b)        -> "inner" | "known" | "passing"
    closeness(a, b)   -> float weight
    pick_pairs(group) -> the pairs of that group who would actually talk
"""
from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Dict, Iterable, List, Sequence, Tuple

from src.core.ids import normalise

ROOT = Path(__file__).resolve().parents[2]
TIES = ROOT / "databank" / "world" / "social_ties.json"

DEFAULT_WEIGHTS = {"inner": 1.0, "known": 0.45, "passing": 0.05}


def _key(a: str, b: str) -> Tuple[str, str]:
    return (a, b) if a <= b else (b, a)


class SocialTies:
    def __init__(self, path: Path = TIES):
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        self.weights: Dict[str, float] = dict(DEFAULT_WEIGHTS)
        self.weights.update(data.get("weights") or {})
        self._tier: Dict[Tuple[str, str], str] = {}
        self._evidence: Dict[Tuple[str, str], str] = {}
        for entry in data.get("inner", []):
            key = _key(normalise(entry["a"]), normalise(entry["b"]))
            self._tier[key] = "inner"
            self._evidence[key] = entry.get("evidence", "")
        for entry in data.get("known", []):
            key = _key(normalise(entry["a"]), normalise(entry["b"]))
            self._tier.setdefault(key, "known")
            self._evidence.setdefault(key, entry.get("evidence", ""))

    # -- questions ---------------------------------------------------------------
    def tier(self, a: str, b: str) -> str:
        a, b = normalise(a), normalise(b)
        if a == b:
            return "self"
        return self._tier.get(_key(a, b), "passing")

    def evidence(self, a: str, b: str) -> str:
        return self._evidence.get(_key(normalise(a), normalise(b)), "")

    def closeness(self, a: str, b: str) -> float:
        return float(self.weights.get(self.tier(a, b), 0.12))

    def inner_circle(self, a: str) -> List[str]:
        return sorted(b for (x, y), t in self._tier.items()
                      if t == "inner" for b in ([y] if x == a else [x] if y == a else []))

    # -- choice ------------------------------------------------------------------
    def pick_pairs(self, group: Sequence[str], rng: random.Random,
                   limit: int = 2) -> List[Tuple[str, str]]:
        """Pick conversation partners from `group`, weighted by closeness.

        A pair is drawn without replacement, weighted by its tier; a `passing` pair can still
        happen, but rarely, and the caller can frame it differently.
        """
        pool = [a for a in group if a]
        pairs: List[Tuple[str, str]] = []
        used = set()
        candidates: List[Tuple[str, str, float]] = []
        for i, a in enumerate(pool):
            for b in pool[i + 1:]:
                candidates.append((a, b, self.closeness(a, b)))
        while candidates and len(pairs) < limit:
            total = sum(w for a, b, w in candidates if a not in used and b not in used)
            if total <= 0:
                break
            roll = rng.uniform(0, total)
            picked = None
            for cand in candidates:
                a, b, w = cand
                if a in used or b in used:
                    continue
                roll -= w
                if roll <= 0:
                    picked = (a, b)
                    break
            if picked is None:
                break
            pairs.append(picked)
            used.update(picked)
        return pairs


_DEFAULT: SocialTies | None = None


def ties() -> SocialTies:
    global _DEFAULT
    if _DEFAULT is None:
        _DEFAULT = SocialTies()
    return _DEFAULT
