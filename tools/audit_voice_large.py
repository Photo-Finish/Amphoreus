# -*- coding: utf-8 -*-
"""Large-scale A/B of the voice specifications.

Two conditions, same Heirs, same scenes:

  A  "baseline"  — the character card alone (the old "be in character" prompt)
  B  "spec"      — the card plus `voice.style_guidance()` with the measured cadence

Then three questions, with statistics rather than impressions:

  1. Profile error — how far is each Heir's produced profile from the one measured from their
     own dialogue (words/sentence, fragments, exclamations, ellipses, questions, contractions)?
     Paired bootstrap on the A→B difference.
  2. Discriminability — can a nearest-centroid classifier tell which of the thirteen wrote a
     line, using only those features? Leave-one-out accuracy, 13-way (chance 7.7 %). This is the
     real test of "intricate": if the voices are distinct, the classifier can separate them.
  3. Markers — the one trait that identifies each Heir (Tribbie's exclamation, Castorice's
     trailing off, Evernight's brevity, Cipher's contractions) appears in what share of lines,
     in each condition.

Usage
    python tools/audit_voice_large.py --samples 12 --workers 2
    python tools/audit_voice_large.py --analyse-only      # re-run stats from the saved JSON

Raw samples are saved to `.cache/voice_large.json` after every call, so a long run can resume.
"""
from __future__ import annotations

import argparse
import json
import math
import random
import re
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.core import voice, voice_specs  # noqa: E402

OUT = ROOT / ".cache" / "voice_large.json"

SCENES = [
    "You are in Okhema during the Action Hour. Someone you know greets you and asks how your "
    "day has been. Answer as yourself, in one or two lines.",
    "You are alone at dusk and a thought of an old friend arrives. Say it aloud, in one or two "
    "lines.",
    "Someone challenges your judgement in front of others. Answer them, in one or two lines.",
    "A traveller asks what you have been working on lately. Answer, in one or two lines.",
    "You are tired and someone offers you rest. Answer, in one or two lines.",
]

FEATURES = ("words_per_sentence", "fragments", "exclamations", "ellipses", "questions",
            "contractions", "mean_words")

MARKERS = {
    "tribbie": ("exclamations", 0.5),
    "mydei": ("short", 0.5),
    "aglaea": ("long", 0.5),
    "anaxa": ("questions", 0.4),
    "castorice": ("ellipses", 0.6),
    "cerydra": ("short", 0.4),
    "cipher": ("contractions", 0.5),
    "cyrene": ("ellipses", 0.4),
    "dan-heng-permansor-terrae": ("short", 0.5),
    "evernight": ("short", 0.7),
    "hyacine": ("exclamations", 0.3),
    "hysilens": ("ellipses", 0.4),
    "phainon": ("ellipses", 0.4),
}


def features(text: str) -> dict:
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]
    if not sentences:
        sentences = [text.strip()] if text.strip() else [""]
    words = re.findall(r"[A-Za-z']+", text)
    n = max(1, len(sentences))
    return {
        "words_per_sentence": len(words) / n,
        "mean_words": len(words),
        "fragments": sum(1 for s in sentences if len(s.split()) <= 4) / n,
        "exclamations": text.count("!") / n,
        "ellipses": len(re.findall(r"…|\.\.\.", text)) / n,
        "questions": text.count("?") / n,
        "contractions": len(re.findall(r"\b\w+'(s|t|re|ll|ve|d|m)\b", text)) / n,
        "text": text,
    }


# --------------------------------------------------------------------- sampling
def sample_one(llm, cid: str, condition: str, scene: str, loader) -> str:
    # the baseline is the card without the measured spec (build_system_prompt now includes it
    # for production, so ask for the baseline explicitly)
    system = loader.build_system_prompt(cid, include_style=False)
    if condition == "spec":
        system += voice.style_guidance(cid, "encounter")
    try:
        return llm.chat([{"role": "system", "content": system},
                         {"role": "user", "content": scene}],
                        temperature=0.9, max_tokens=150).strip()
    except Exception as exc:
        return f"<error {type(exc).__name__}>"


def collect(samples: int, workers: int, model: str) -> dict:
    from concurrent.futures import ThreadPoolExecutor

    from src.core.character_loader import CharacterLoader
    from src.core.llm_client import LLMClient

    loader = CharacterLoader(str(ROOT / "src" / "characters"))
    llm = LLMClient(model=model)
    data = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    data.setdefault("samples", {})
    todo = []
    for cid in voice_specs.VOICE_SPECS:
        for condition in ("baseline", "spec"):
            key = f"{cid}|{condition}"
            rows = data["samples"].setdefault(key, [])
            for index in range(len(rows), samples):
                scene = SCENES[index % len(SCENES)]
                todo.append((key, cid, condition, scene))

    print(f"{len(todo)} samples to collect ({samples} per Heir per condition)")
    done = 0
    started = time.time()
    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        futures = {pool.submit(sample_one, llm, cid, cond, scene, loader): key
                   for key, cid, cond, scene in todo}
        for future in futures:
            key = futures[future]
            text = future.result()
            data["samples"][key].append(text)
            done += 1
            if done % 10 == 0 or done == len(todo):
                OUT.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
                rate = done / max(1e-9, time.time() - started)
                print(f"  {done}/{len(todo)}  ({rate:.2f}/s, {len(todo) - done} left)")
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    return data


# --------------------------------------------------------------------- statistics
def profile_error(obs: dict, target: dict) -> float:
    """Mean absolute z-like deviation from the Heir's measured profile."""
    total, n = 0.0, 0
    scales = {"words_per_sentence": 4.0, "fragments": 0.25, "exclamations": 0.12,
              "ellipses": 0.2, "questions": 0.12, "contractions": 0.25}
    for key, scale in scales.items():
        total += abs(obs.get(key, 0.0) - target.get(key, 0.0)) / scale
        n += 1
    return total / n


def nearest_centroid(vectors: list[dict], labels: list[str]) -> float:
    """Leave-one-out 13-way accuracy with a nearest-centroid classifier."""
    correct = 0
    for i, (vector, label) in enumerate(zip(vectors, labels)):
        centroids: dict[str, list[float]] = {}
        for j, (other, other_label) in enumerate(zip(vectors, labels)):
            if i == j:
                continue
            centroids.setdefault(other_label, []).append(
                [other.get(k, 0.0) for k in FEATURES[:6]])
        best, best_d = None, None
        query = [vector.get(k, 0.0) for k in FEATURES[:6]]
        for cid, rows in centroids.items():
            mean = [sum(col) / len(rows) for col in zip(*rows)]
            dist = math.sqrt(sum((a - b) ** 2 for a, b in zip(query, mean)))
            if best_d is None or dist < best_d:
                best, best_d = cid, dist
        correct += best == label
    return correct / len(vectors) if vectors else 0.0


def bootstrap_diff(a: list[float], b: list[float], trials: int = 2000,
                   rng: random.Random | None = None) -> tuple[float, float, float]:
    rng = rng or random.Random(3)
    diffs = []
    for _ in range(trials):
        sa = [a[rng.randrange(len(a))] for _ in a]
        sb = [b[rng.randrange(len(b))] for _ in b]
        diffs.append(statistics.mean(sb) - statistics.mean(sa))
    diffs.sort()
    low = diffs[int(0.025 * trials)]
    high = diffs[int(0.975 * trials) - 1]
    return statistics.mean(b) - statistics.mean(a), low, high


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


def analyse(data: dict) -> int:
    samples = data.get("samples", {})
    cids = list(voice_specs.VOICE_SPECS)
    print(f"\n{'heir':30s} {'err A':>6s} {'err B':>6s} {'Δ':>6s}  95% CI          "
          f"{'w/s A':>6s} {'w/s B':>6s} {'target':>6s}")
    errors = {"baseline": [], "spec": []}
    per_heir = {}
    for cid in cids:
        target = voice_specs.VOICE_SPECS[cid]["metrics"]
        row = {}
        for condition in ("baseline", "spec"):
            texts = [t for t in samples.get(f"{cid}|{condition}", [])
                     if t and not t.startswith("<error")]
            feats = [features(t) for t in texts]
            err = statistics.mean([profile_error(f, target) for f in feats]) if feats else float("nan")
            row[condition] = {"err": err, "feats": feats, "texts": texts}
            errors[condition].append(err)
        diff, low, high = bootstrap_diff(
            [profile_error(f, target) for f in row["baseline"]["feats"]],
            [profile_error(f, target) for f in row["spec"]["feats"]])
        per_heir[cid] = row
        ws_a = statistics.mean([f["words_per_sentence"] for f in row["baseline"]["feats"]])
        ws_b = statistics.mean([f["words_per_sentence"] for f in row["spec"]["feats"]])
        print(f"{cid:30s} {row['baseline']['err']:6.2f} {row['spec']['err']:6.2f} "
              f"{diff:+6.2f}  [{low:+.2f}, {high:+.2f}]  {ws_a:6.1f} {ws_b:6.1f} "
              f"{target['words_per_sentence']:6.1f}")

    overall, low, high = bootstrap_diff(errors["baseline"], errors["spec"])
    print(f"\nprofile error: baseline {statistics.mean(errors['baseline']):.2f} → "
          f"spec {statistics.mean(errors['spec']):.2f}  (Δ {overall:+.2f}, "
          f"95 % CI [{low:+.2f}, {high:+.2f}])")

    print("\ndiscriminability (13-way nearest centroid, chance 7.7 %)")
    for condition in ("baseline", "spec"):
        vectors, labels = [], []
        for cid in cids:
            for f in per_heir[cid][condition]["feats"]:
                vectors.append(f)
                labels.append(cid)
        accuracy = nearest_centroid(vectors, labels)
        print(f"  {condition:9s} n={len(vectors):4d}  accuracy {accuracy:.1%}")

    print("\nmarkers (share of lines showing the Heir's identifying trait)")
    print(f"  {'heir':30s} {'marker':>13s} {'baseline':>9s} {'spec':>9s}")
    wins = 0
    for cid in cids:
        name, threshold = MARKERS[cid]
        shares = {}
        for condition in ("baseline", "spec"):
            feats = per_heir[cid][condition]["feats"]
            if not feats:
                shares[condition] = 0.0
                continue
            if name == "short":
                shares[condition] = sum(1 for f in feats if f["mean_words"] <= 8) / len(feats)
            elif name == "long":
                shares[condition] = sum(1 for f in feats if f["mean_words"] >= 12) / len(feats)
            else:
                key = {"exclamations": "exclamations", "ellipses": "ellipses",
                       "questions": "questions", "contractions": "contractions"}[name]
                shares[condition] = sum(1 for f in feats if f[key] > 0) / len(feats)
        better = shares["spec"] >= shares["baseline"]
        wins += better
        print(f"  {cid:30s} {name:>13s} {shares['baseline']:9.0%} {shares['spec']:9.0%}"
              f"  {'+' if better else '-'}")

    targets = [voice_specs.VOICE_SPECS[c]["metrics"]["words_per_sentence"] for c in cids]
    for condition in ("baseline", "spec"):
        observed = [statistics.mean([f["words_per_sentence"] for f in per_heir[c][condition]["feats"]])
                    for c in cids]
        print(f"  rank agreement on sentence length ({condition}): rho "
              f"{spearman(targets, observed):+.2f}")

    print(f"\nmarkers improved for {wins}/{len(cids)} Heirs")
    good = overall < 0 and wins >= 8
    print("VERDICT:", "the specifications measurably tighten the voices" if good
          else "the specifications do not beat the baseline on this sample")
    return 0 if good else 1


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--samples", type=int, default=12)
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--model", default="gemma4:e4b")
    ap.add_argument("--analyse-only", action="store_true")
    args = ap.parse_args()

    if args.analyse_only:
        data = json.loads(OUT.read_text(encoding="utf-8"))
    else:
        data = collect(args.samples, args.workers, args.model)
    return analyse(data)


if __name__ == "__main__":
    raise SystemExit(main())
