# -*- coding: utf-8 -*-
"""Second-level analysis of the large voice A/B (reads .cache/voice_large.json).

Adds three things the main report does not:
  * per-feature error, so it is clear *which* parts of the profile the spec fixes;
  * a bootstrap confidence interval on the classification gain;
  * the confusion pairs, so the confusions can be read as characters rather than numbers.
"""
from __future__ import annotations

import json
import math
import random
import statistics
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import audit_voice_large as A  # noqa: E402
from src.core import voice_specs  # noqa: E402

SCALES = {"words_per_sentence": 4.0, "fragments": 0.25, "exclamations": 0.12,
          "ellipses": 0.2, "questions": 0.12, "contractions": 0.25}


def load():
    return json.loads((ROOT / ".cache" / "voice_large.json").read_text(encoding="utf-8"))


def per_condition(data):
    out = {}
    for key, texts in data["samples"].items():
        cid, condition = key.split("|")
        feats = [A.features(t) for t in texts if t and not t.startswith("<error")]
        out.setdefault(cid, {})[condition] = feats
    return out


def feature_error(feats, target):
    return {name: statistics.mean(abs(f[name] - target.get(name, 0.0)) for f in feats)
            for name in SCALES}


def classify_with_confusion(vectors, labels):
    correct = 0
    confusion = Counter()
    predictions = []
    for i, (vector, label) in enumerate(zip(vectors, labels)):
        centroids = {}
        for j, (other, other_label) in enumerate(zip(vectors, labels)):
            if i == j:
                continue
            centroids.setdefault(other_label, []).append([other.get(k, 0.0) for k in A.FEATURES[:6]])
        query = [vector.get(k, 0.0) for k in A.FEATURES[:6]]
        best, best_d = None, None
        for cid, rows in centroids.items():
            mean = [sum(col) / len(rows) for col in zip(*rows)]
            dist = math.sqrt(sum((a - b) ** 2 for a, b in zip(query, mean)))
            if best_d is None or dist < best_d:
                best, best_d = cid, dist
        predictions.append(best)
        if best == label:
            correct += 1
        else:
            confusion[(label, best)] += 1
    return correct / len(vectors), confusion, predictions


def main() -> int:
    data = load()
    per = per_condition(data)
    cids = [c for c in voice_specs.VOICE_SPECS if c in per]

    print("per-feature mean absolute error (scaled by the same units as the profile error)")
    header = f"{'feature':22s} {'baseline':>9s} {'spec':>9s} {'delta':>8s}"
    print(header)
    for name, scale in SCALES.items():
        base, spec = [], []
        for cid in cids:
            target = voice_specs.VOICE_SPECS[cid]["metrics"]
            if per[cid].get("baseline"):
                base.append(statistics.mean(abs(f[name] - target.get(name, 0.0))
                                            for f in per[cid]["baseline"]) / scale)
            if per[cid].get("spec"):
                spec.append(statistics.mean(abs(f[name] - target.get(name, 0.0))
                                            for f in per[cid]["spec"]) / scale)
        mb, ms = statistics.mean(base), statistics.mean(spec)
        print(f"{name:22s} {mb:9.2f} {ms:9.2f} {ms - mb:+8.2f}")

    vectors = {"baseline": [], "spec": []}
    labels = {"baseline": [], "spec": []}
    for cid in cids:
        for condition in ("baseline", "spec"):
            for f in per[cid].get(condition, []):
                vectors[condition].append(f)
                labels[condition].append(cid)

    results = {}
    confusions = {}
    all_predictions = {}
    for condition in ("baseline", "spec"):
        accuracy, confusion, predictions = classify_with_confusion(vectors[condition],
                                                                   labels[condition])
        results[condition] = accuracy
        all_predictions[condition] = predictions
        confusions[condition] = confusion
        print(f"\n{condition}: accuracy {accuracy:.1%} over {len(labels[condition])} lines")
        if confusion:
            print("  most confused (true -> predicted):")
            for (true, predicted), count in confusion.most_common(5):
                print(f"    {true:28s} -> {predicted:28s} {count}")

    # paired test (McNemar): the same line, judged under both conditions
    base_correct = [p == l for p, l in zip(all_predictions["baseline"], labels["baseline"])]
    spec_correct = [p == l for p, l in zip(all_predictions["spec"], labels["spec"])]
    b = sum(1 for x, y in zip(base_correct, spec_correct) if y and not x)
    c = sum(1 for x, y in zip(base_correct, spec_correct) if x and not y)
    if b + c:
        # exact binomial two-sided p for McNemar
        n = b + c
        k = min(b, c)
        p_val = 2 * sum(math.comb(n, i) for i in range(0, k + 1)) / (2 ** n)
        p_val = min(1.0, p_val)
    else:
        p_val = 1.0
    print(f"\npaired gain: spec right / baseline wrong {b}, baseline right / spec wrong {c} "
          f"(McNemar exact p = {p_val:.4f})")

    # bootstrap the accuracy difference over lines
    rng = random.Random(11)
    diffs = []
    base_vec, base_lab = vectors["baseline"], labels["baseline"]
    spec_vec, spec_lab = vectors["spec"], labels["spec"]
    for _ in range(2000):
        idx_b = [rng.randrange(len(base_vec)) for _ in base_vec]
        idx_s = [rng.randrange(len(spec_vec)) for _ in spec_vec]
        ab, _, _ = classify_with_confusion([base_vec[i] for i in idx_b],
                                           [base_lab[i] for i in idx_b])
        as_, _, _ = classify_with_confusion([spec_vec[i] for i in idx_s],
                                            [spec_lab[i] for i in idx_s])
        diffs.append(as_ - ab)
    diffs.sort()
    low = diffs[int(0.025 * len(diffs))]
    high = diffs[int(0.975 * len(diffs)) - 1]
    print(f"\naccuracy gain: {results['spec'] - results['baseline']:+.1%} "
          f"(95% CI [{low:+.1%}, {high:+.1%}], bootstrap over lines)")

    # length calibration: the known miss
    print("\nlength calibration (mean words/sentence)")
    for cid in cids:
        target = voice_specs.VOICE_SPECS[cid]["metrics"]["words_per_sentence"]
        b = statistics.mean(f["words_per_sentence"] for f in per[cid]["baseline"])
        s = statistics.mean(f["words_per_sentence"] for f in per[cid]["spec"])
        print(f"  {cid:30s} target {target:5.1f}  base {b:5.1f}  spec {s:5.1f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
