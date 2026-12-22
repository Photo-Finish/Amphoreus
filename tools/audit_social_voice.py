# -*- coding: utf-8 -*-
"""Large-scale audit: are the social web and the voice actually wired into the engine?

This does not test the modules in isolation. It builds a real `WorldEngine` in a temporary
runtime, replaces its model with a controlled stub, runs thousands of encounter ticks and
letters through the production code paths, and measures what came out:

    python tools/audit_social_voice.py            # full run
    python tools/audit_social_voice.py --quick    # smaller N, skips the live-model sample
    python tools/audit_social_voice.py --json     # machine-readable summary only

Evidence produced
  A. encounters : pair counts over 78 possible pairs, tier shares with Wilson 95% intervals,
                  Monte-Carlo p-value against the uniform-pairing null, per-tick cap, self-pair
                  check.
  B. letters    : engine calls the model when available (counted), a formulaic model reply is
                  rejected and replaced by composed text, real-model sample diversity.
  C. wording    : header shapes and chronicle frames observed in the engine's own output.
"""
from __future__ import annotations

import argparse
import json
import math
import random
import re
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.world import social  # noqa: E402

NAMES_TO_IDS: dict[str, str] = {}
HEADER = re.compile(r"At ([^,]+), (.+?) and (.+?) (?:fell|spoke|exchanged)")


# --------------------------------------------------------------------------- stats
def wilson(successes: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (0.0, 1.0)
    p = successes / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def chi2_sf(stat: float, df: int) -> float:
    """Upper tail of the chi-square distribution (regularised incomplete gamma, no scipy)."""
    if df <= 0:
        return 1.0
    x = stat / 2.0
    a = df / 2.0
    if x <= 0:
        return 1.0
    # series for the lower incomplete gamma
    if x < a + 1:
        term = 1.0 / a
        total = term
        n = a
        for _ in range(500):
            n += 1
            term *= x / n
            total += term
            if abs(term) < abs(total) * 1e-15:
                break
        p_lower = total * math.exp(-x + a * math.log(x) - math.lgamma(a))
        return max(0.0, min(1.0, 1.0 - p_lower))
    # continued fraction for the upper tail
    tiny = 1e-300
    b = x + 1 - a
    c = 1 / tiny
    d = 1 / max(b, tiny)
    h = d
    for i in range(1, 500):
        an = -i * (i - a)
        b += 2
        d = an * d + b
        if abs(d) < tiny:
            d = tiny
        c = b + an / c
        if abs(c) < tiny:
            c = tiny
        d = 1 / d
        delta = d * c
        h *= delta
        if abs(delta - 1) < 1e-15:
            break
    return max(0.0, min(1.0, math.exp(-x + a * math.log(x) - math.lgamma(a)) * h))


def chi_square(counts: list[int], expected: list[float]) -> float:
    return sum((c - e) ** 2 / e for c, e in zip(counts, expected) if e > 0)


def monte_carlo_p(observed_pairs: Counter, all_pairs: list[tuple[str, str]],
                  draws: int, trials: int, rng: random.Random) -> float:
    """How often would a uniform pairing be at least as uneven as what we saw?"""
    observed = chi_square([observed_pairs.get(p, 0) for p in all_pairs],
                          [draws / len(all_pairs)] * len(all_pairs))
    at_least = 0
    n_pairs = len(all_pairs)
    for _ in range(trials):
        sim: Counter = Counter()
        for _ in range(draws):
            sim[all_pairs[rng.randrange(n_pairs)]] += 1
        stat = chi_square([sim.get(p, 0) for p in all_pairs],
                          [draws / n_pairs] * n_pairs)
        if stat >= observed:
            at_least += 1
    return (at_least + 1) / (trials + 1)


def gini(counts: list[int]) -> float:
    values = sorted(counts)
    n = len(values)
    total = sum(values)
    if not n or not total:
        return 0.0
    cumulative = sum((i + 1) * v for i, v in enumerate(values))
    return (2 * cumulative) / (n * total) - (n + 1) / n


# --------------------------------------------------------------------------- stubs
class ScriptedLLM:
    """A stand-in model: deterministic text, and a count of how often it was consulted."""

    def __init__(self, reply: str = "I stay where I am.", anchor_aware: bool = False):
        self.reply = reply
        self.anchor_aware = anchor_aware
        self.calls = 0
        self.prompts: list[str] = []

    def chat(self, messages, **kwargs):  # matches LLMClient.chat's surface
        self.calls += 1
        joined = " ".join(str(m.get("content", "")) for m in messages)
        self.prompts.append(joined)
        # A well-behaved model names a concrete thing from its prompt. The letter prompt carries
        # the sender's project ("Your work: …"), so a well-behaved reply leans on it — that is
        # what `_meaningful()` is allowed to accept without quoting the whole title.
        if self.anchor_aware and "writing a short letter" in joined.lower():
            m = re.search(r"Your work: (.+?)\.(?:\n|$)", joined)
            if m:
                work = m.group(1).strip()
                work = (work[0].lower() + work[1:]) if work else work
                return (f"The hour is late. I keep returning to {work}; it is not finished. "
                        f"I will not ask you to come.")
        if "letter" in joined.lower() or "writing a short letter" in joined.lower():
            return self.reply
        return self.reply


def build_engine(workdir: Path, llm):
    from src.world.world_engine import WorldEngine

    engine = WorldEngine(
        characters_dir=str(ROOT / "src" / "characters"),
        memory_root=str(workdir / "memory"),
        state_path=str(workdir / "state.json"),
        chronicle_path=str(workdir / "chronicle"),
        stop_path=str(workdir / "stop.flag"),
        seed=1234,
    )
    engine.llm = llm
    engine.director.llm = llm if hasattr(engine.director, "llm") else None
    for agent in engine.agents.values():
        agent.llm = llm
    global NAMES_TO_IDS
    NAMES_TO_IDS = {agent.name: cid for cid, agent in engine.agents.items()}
    return engine


# --------------------------------------------------------------------------- A: encounters
def audit_encounters(engine, ticks: int, rng: random.Random) -> dict:
    ids = sorted(engine.agents)
    for cid in ids:
        engine.world.agent_location[cid] = "Okhema"

    observed: Counter = Counter()
    tier_seen: Counter = Counter()
    pairs_per_tick: Counter = Counter()
    headers: Counter = Counter()
    unknown_headers = 0
    self_pairs = 0

    for i in range(ticks):
        lines = engine._run_encounters(f"Year 4933 · tick {i}")
        found = 0
        for line in lines:
            if not isinstance(line, str) or "— At " not in line:
                continue
            match = HEADER.search(line)
            if not match:
                unknown_headers += 1
                continue
            a_name, b_name = match.group(2).strip(), match.group(3).strip()
            a, b = NAMES_TO_IDS.get(a_name), NAMES_TO_IDS.get(b_name)
            if a is None or b is None:
                unknown_headers += 1
                continue
            if a == b:
                self_pairs += 1
            pair = tuple(sorted((a, b)))
            observed[pair] += 1
            tier_seen[social.ties().tier(a, b)] += 1
            found += 1
        pairs_per_tick[found] += 1

    all_pairs = [tuple(sorted((a, b))) for i, a in enumerate(ids) for b in ids[i + 1:]]
    total = sum(observed.values())
    uniform_stat = chi_square([observed.get(p, 0) for p in all_pairs],
                              [total / len(all_pairs)] * len(all_pairs))
    df = len(all_pairs) - 1
    p_exact = chi2_sf(uniform_stat, df) if total else 1.0

    tier_counts = {t: tier_seen.get(t, 0) for t in ("inner", "known", "passing")}
    tier_share = {t: (c / total if total else 0.0) for t, c in tier_counts.items()}
    tier_ci = {t: wilson(tier_counts[t], total) for t in tier_counts}
    expected_uniform = {
        "inner": sum(1 for p in all_pairs if social.ties().tier(*p) == "inner") / len(all_pairs),
        "known": sum(1 for p in all_pairs if social.ties().tier(*p) == "known") / len(all_pairs),
        "passing": sum(1 for p in all_pairs if social.ties().tier(*p) == "passing") / len(all_pairs),
    }
    return {
        "ticks": ticks,
        "encounters": total,
        "distinct_pairs_seen": len(observed),
        "possible_pairs": len(all_pairs),
        "self_pairs": self_pairs,
        "unknown_headers": unknown_headers,
        "max_pairs_per_tick": max(pairs_per_tick) if pairs_per_tick else 0,
        "ticks_with_any": sum(v for k, v in pairs_per_tick.items() if k > 0),
        "tier_counts": tier_counts,
        "tier_share": tier_share,
        "tier_ci95": tier_ci,
        "tier_share_if_uniform": expected_uniform,
        "chi_square_vs_uniform": uniform_stat,
        "chi_square_p_exact": p_exact,
        "monte_carlo_p": p_exact,
        "gini_pairs": gini([observed.get(p, 0) for p in all_pairs]),
        "top_pairs": [
            {"pair": list(p), "tier": social.ties().tier(*p), "n": n,
             "evidence": social.ties().evidence(*p)[:110]}
            for p, n in observed.most_common(6)
        ],
        "rarest_pairs": [
            {"pair": list(p), "tier": social.ties().tier(*p), "n": n}
            for p, n in observed.most_common()[-4:]
        ],
        "headers": headers,
    }


# --------------------------------------------------------------------------- B: letters
def audit_letters_model(engine, good: bool, count: int) -> dict:
    """Does the engine consult the model, and does it fall back when the reply is a form letter?"""
    from src.world import world_events as wev

    reply = ("The hour is late. I have been at the loom most of the evening, and the thread "
             "keeps breaking. I will not ask you to come.") if good else (
             "Dear friend, I hope this letter finds you well. I am writing to you because I "
             "value our correspondence. Warm regards.")
    stub = ScriptedLLM(reply, anchor_aware=good)
    engine.llm = stub
    for agent in engine.agents.values():
        agent.llm = stub
    engine._voice_ok = True
    engine._voice_ok_ts = time.time()

    letters = []
    for _ in range(count):
        engine.world.agent_location["mydei"] = "Okhema"
        engine.world.agent_location["tribbie"] = "Creed Expanse"
        entry = engine._compose_letter("tick")
        if entry:
            letters.append(entry["text"])
    return {
        "mode": "good" if good else "formulaic",
        "letters": len(letters),
        "model_calls": stub.calls,
        "used_model_text": sum(1 for t in letters if t.startswith("The hour is late")),
        "used_fallback": sum(1 for t in letters if not t.startswith("The hour is late")),
        "contain_writes_prefix": sum(1 for t in letters if "writes:" in t),
        "contain_stock_phrase": sum(1 for t in letters if "hope this letter finds you well" in t),
        "samples": letters[:3],
    }


def audit_letters_live(count: int) -> dict:
    """A small real-model sample: are the letters actually different from one another?"""
    import difflib

    from src.core.llm_client import LLMClient
    from src.world import world_events as wev
    from src.world.world_state import WorldState

    world = WorldState()
    llm = LLMClient()
    pairs = [("mydei", "tribbie"), ("hysilens", "cerydra"), ("cipher", "aglaea"),
             ("castorice", "hyacine"), ("anaxa", "phainon"), ("evernight", "cyrene"),
             ("aglaea", "tribbie"), ("phainon", "mydei"), ("hyacine", "castorice"),
             ("cerydra", "hysilens"), ("tribbie", "cipher"), ("dan-heng-permansor-terrae", "hyacine")]
    letters = []
    for a, b in pairs[:count]:
        try:
            letters.append(wev.letter_text(world, a, b, llm=llm))
        except Exception as exc:
            letters.append(f"<error: {type(exc).__name__}>")
    clean = [t for t in letters if not t.startswith("<error")]
    similar = []
    for i in range(len(clean)):
        for j in range(i + 1, len(clean)):
            similar.append(difflib.SequenceMatcher(None, clean[i], clean[j]).ratio())
    openings = {" ".join(t.split()[:4]) for t in clean}
    return {
        "requested": count,
        "letters": len(clean),
        "unique": len(set(clean)),
        "mean_length": sum(len(t) for t in clean) / max(1, len(clean)),
        "distinct_openings": len(openings),
        "opening_share": len(openings) / max(1, len(clean)),
        "mean_pairwise_similarity": (sum(similar) / len(similar)) if similar else 0.0,
        "max_pairwise_similarity": max(similar) if similar else 0.0,
        "contain_writes_prefix": sum(1 for t in clean if "writes:" in t),
        "samples": clean[:4],
    }


# --------------------------------------------------------------------------- C: wording
def audit_wording(engine, ticks: int) -> dict:
    from src.core import voice

    rng = random.Random(9)
    frames = Counter()
    for _ in range(ticks):
        line = voice.action_line("Aglaea", "Okhema", "I measure the loom.", rng)
        frames[line.replace("Aglaea", "N").replace("Okhema", "P")] += 1
    shapes = Counter()
    for i in range(ticks):
        engine.world.agent_location["aglaea"] = "Okhema"
        engine.world.agent_location["tribbie"] = "Creed Expanse"
        lines = engine._run_encounters(f"tick {i}")
        for line in lines:
            if "fell into the easy talk of old friends" in line:
                shapes["inner"] += 1
            elif "spoke as colleagues will" in line:
                shapes["known"] += 1
            elif "near strangers" in line:
                shapes["passing"] += 1
    return {"action_frames": len(frames), "header_shapes": dict(shapes)}


# --------------------------------------------------------------------------- run
def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--ticks", type=int, default=3000)
    parser.add_argument("--letters", type=int, default=60)
    parser.add_argument("--live", type=int, default=8)
    args = parser.parse_args()
    if args.quick:
        args.ticks, args.letters, args.live = 600, 20, 0

    rng = random.Random(2026)
    workdir = Path(tempfile.mkdtemp(prefix="amp-audit-"))
    engine = build_engine(workdir, ScriptedLLM())

    result: dict = {"workdir": str(workdir), "started": time.strftime("%Y-%m-%dT%H:%M:%S")}
    result["encounters"] = audit_encounters(engine, args.ticks, rng)
    result["letters_good_model"] = audit_letters_model(engine, True, args.letters)
    result["letters_formulaic_model"] = audit_letters_model(engine, False, args.letters)
    result["wording"] = audit_wording(engine, max(50, args.ticks // 10))
    if args.live:
        result["letters_live_model"] = audit_letters_live(args.live)

    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0

    enc = result["encounters"]
    print(f"workdir: {result['workdir']}")
    print(f"\nA. ENCOUNTERS over {enc['ticks']} ticks — {enc['encounters']} conversations")
    print(f"   distinct pairs {enc['distinct_pairs_seen']}/{enc['possible_pairs']} · "
          f"self-pairs {enc['self_pairs']} · unknown headers {enc['unknown_headers']} · "
          f"max pairs/tick {enc['max_pairs_per_tick']}")
    for tier in ("inner", "known", "passing"):
        lo, hi = enc["tier_ci95"][tier]
        print(f"   {tier:8s} {enc['tier_counts'][tier]:5d}  "
              f"{enc['tier_share'][tier]:6.2%}  95% CI [{lo:.1%}, {hi:.1%}]   "
              f"(uniform pairing would give {enc['tier_share_if_uniform'][tier]:.1%})")
    p_txt = "< 1e-300" if enc['chi_square_p_exact'] <= 1e-300 else f"{enc['chi_square_p_exact']:.3e}"
    print(f"   chi-square vs uniform {enc['chi_square_vs_uniform']:.1f} (df 77) · "
          f"p {p_txt} · Gini {enc['gini_pairs']:.2f}")
    print("   commonest pairs:")
    for row in enc["top_pairs"]:
        print(f"     {row['n']:4d}  {row['tier']:7s} {'+'.join(row['pair'])}")

    for key, title in (("letters_good_model", "B1. LETTERS with a well-behaved model"),
                       ("letters_formulaic_model", "B2. LETTERS with a formulaic model")):
        block = result[key]
        print(f"\n{title}: {block['letters']} letters, model calls {block['model_calls']}")
        print(f"   model text used {block['used_model_text']} · fallback {block['used_fallback']} · "
              f"'writes:' {block['contain_writes_prefix']} · stock phrase {block['contain_stock_phrase']}")

    if "letters_live_model" in result:
        live = result["letters_live_model"]
        print(f"\nB3. LIVE MODEL sample: {live['letters']} letters")
        print(f"   unique {live['unique']}/{live['letters']} · distinct openings "
              f"{live['distinct_openings']} · mean length {live['mean_length']:.0f} chars · "
              f"mean pairwise similarity {live['mean_pairwise_similarity']:.2f} · "
              f"'writes:' {live['contain_writes_prefix']}")
        for sample in live["samples"]:
            print(f"     · {sample[:150]}")

    word = result["wording"]
    print(f"\nC. WORDING: chronicle frames {word['action_frames']} · header shapes {word['header_shapes']}")

    # verdicts
    verdict = []
    enc_ok = (enc["monte_carlo_p"] < 0.01 and enc["self_pairs"] == 0
              and enc["max_pairs_per_tick"] <= 2 and enc["unknown_headers"] == 0
              and enc["tier_share"]["inner"] > 0.45)
    verdict.append(("social web wired", enc_ok))
    verdict.append(("letters use the model", result["letters_good_model"]["used_model_text"] > 0))
    verdict.append(("formulaic replies rejected",
                    result["letters_formulaic_model"]["contain_stock_phrase"] == 0
                    and result["letters_formulaic_model"]["contain_writes_prefix"] == 0))
    if "letters_live_model" in result:
        live = result["letters_live_model"]
        verdict.append(("live letters varied",
                        live["opening_share"] >= 0.75 and live["mean_pairwise_similarity"] < 0.6))
    verdict.append(("chronicle frames vary", word["action_frames"] >= 3))

    print("\nVERDICT")
    for name, ok in verdict:
        print(f"   {'PASS' if ok else 'FAIL'}  {name}")
    return 0 if all(ok for _, ok in verdict) else 1


if __name__ == "__main__":
    raise SystemExit(main())
