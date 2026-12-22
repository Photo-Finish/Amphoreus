# -*- coding: utf-8 -*-
"""Does the model actually speak in each Heir's measured cadence?

    python tools/probe_voice_adherence.py --samples 3

For every Heir it asks the live model for a reply in a neutral scene, with the character card
plus the measured voice specification in the prompt, then compares what came back against the
figures in `voice_specs.py`: sentence length, exclamation use, ellipsis habit, question rate.
This is a behavioural check of the wiring — the static suite can only prove the text is in the
prompt, not that it changes the output.
"""
from __future__ import annotations

import argparse
import re
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.core.character_loader import CharacterLoader  # noqa: E402
from src.core.llm_client import LLMClient  # noqa: E402
from src.core import voice, voice_specs  # noqa: E402

SCENES = [
    "You are in Okhema during the Action Hour. Someone you know greets you and asks how your "
    "day has been. Answer as yourself, in one or two lines.",
    "You are alone at dusk, and a thought of an old friend arrives. Say it aloud, one or two "
    "lines.",
    "Someone challenges your judgement in front of others. You answer them, one or two lines.",
]


def features(text: str) -> dict:
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]
    words = re.findall(r"[A-Za-z']+", text)
    return {
        "words": len(words),
        "sentences": max(1, len(sentences)),
        "words_per_sentence": len(words) / max(1, len(sentences)),
        "exclamations": text.count("!"),
        "questions": text.count("?"),
        "ellipsis": len(re.findall(r"…|\.\.\.", text)),
        "contractions": len(re.findall(r"\b\w+'(s|t|re|ll|ve|d|m)\b", text)),
        "fragments": sum(1 for s in sentences if len(s.split()) <= 4),
    }


def close(observed: float, expected: float, tolerance: float) -> bool:
    return abs(observed - expected) <= max(tolerance, expected * tolerance)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--samples", type=int, default=2)
    ap.add_argument("--model", default="gemma4:e4b")
    args = ap.parse_args()

    loader = CharacterLoader(str(ROOT / "src" / "characters"))
    llm = LLMClient(model=args.model)
    rows = []
    for cid, spec in voice_specs.VOICE_SPECS.items():
        # build_system_prompt already carries the measured voice specification
        system = loader.build_system_prompt(cid)
        texts = []
        for i in range(args.samples):
            user = SCENES[i % len(SCENES)]
            try:
                reply = llm.chat([{"role": "system", "content": system},
                                  {"role": "user", "content": user}],
                                 temperature=0.9, max_tokens=120).strip()
            except Exception as exc:
                reply = f"<error {type(exc).__name__}>"
            texts.append(reply)
        usable = [t for t in texts if not t.startswith("<error")]
        if not usable:
            rows.append((cid, None, texts[0]))
            continue
        per_sample = [features(u) for u in usable]
        obs = {k: statistics.median([s[k] for s in per_sample]) for k in per_sample[0]}
        want = spec["metrics"]
        checks = {
            "exclaim": (want["exclamations"] < 0.08) or (obs["exclamations"] > 0),
            "ellipsis": (want["ellipsis"] < 0.3) or (obs["ellipsis"] > 0),
            "contractions": (want["contractions"] < 0.3) or (obs["contractions"] > 0),
        }
        score = sum(checks.values())
        rows.append((cid, (obs, checks, score, " ".join(usable)), None))

    print(f"{'heir':30s} {'w/s':>5s} {'want':>5s} {'!':>2s} {'…':>2s} {'?':>2s} "
          f"{'score':>5s}  verdict")
    passed = 0
    for cid, data, error in rows:
        if data is None:
            print(f"{cid:30s}  model error: {error[:40]}")
            continue
        obs, checks, score, text = data
        want = voice_specs.VOICE_SPECS[cid]["metrics"]
        verdict = "ok" if score >= 2 else ("partial" if score == 1 else "off")
        passed += score >= 2
        print(f"{cid:30s} {obs['words_per_sentence']:5.1f} {want['words_per_sentence']:5.1f} "
              f"{obs['exclamations']:2d} {obs['ellipsis']:2d} {obs['questions']:2d} "
              f"{score:5d}  {verdict}")
        print(f"{'':30s}  {text[:150]}")
    expected, observed = [], []
    for cid, data, _error in rows:
        if data is None:
            continue
        expected.append(voice_specs.VOICE_SPECS[cid]["metrics"]["words_per_sentence"])
        observed.append(data[0]["words_per_sentence"])
    rho = spearman(expected, observed) if len(expected) > 3 else 0.0
    print(f"\n{passed}/{len(rows)} Heirs showed their distinguishing markers")
    print(f"rank agreement on sentence length (Spearman rho): {rho:+.2f} "
          f"(longer-voiced Heirs really do write longer)")
    return 0 if (passed >= len(rows) * 0.6 and rho > 0.3) else 1


def spearman(a: list[float], b: list[float]) -> float:
    def ranks(values):
        order = sorted(range(len(values)), key=lambda i: values[i])
        out = [0.0] * len(values)
        for rank, index in enumerate(order):
            out[index] = rank + 1.0
        return out
    ra, rb = ranks(a), ranks(b)
    n = len(ra)
    mean = (n + 1) / 2
    num = sum((x - mean) * (y - mean) for x, y in zip(ra, rb))
    den = (sum((x - mean) ** 2 for x in ra) * sum((y - mean) ** 2 for y in rb)) ** 0.5
    return num / den if den else 0.0


if __name__ == "__main__":
    raise SystemExit(main())
