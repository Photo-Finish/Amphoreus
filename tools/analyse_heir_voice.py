# -*- coding: utf-8 -*-
"""Mine every Heir's actual dialogue and measure how they speak.

    python tools/analyse_heir_voice.py            # metrics table + samples written to .cache
    python tools/analyse_heir_voice.py --samples 20 --heir mydei

The transcripts in `databank/missions/chapter-*.md` mark speakers as `**(Name):** text`, so the
corpus is every line each Heir actually says, across all chapters. This measures cadence and
habit rather than describing a personality from memory:

  words/sentence, fragment share, question and exclamation rates, ellipsis and dash habits,
  first-person density, imperative openings, address habits (does the Heir say the other's
  name?), contractions, and log-odds of characteristic words against the rest of the cast.
"""
from __future__ import annotations

import argparse
import json
import math
import random
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / ".cache" / "heir_voice.json"

SPEAKER = re.compile(r"^\*\*\(?([A-Z][^*:()]{1,40}?)\)?:\*\*\s*(.*)$")
NARRATIVE = re.compile(r"^\*\(narrative\)\*|^\*\([^)]*\)\*")

ALIASES = {
    "dan heng": "dan-heng-permansor-terrae",
    "dan heng • permansor terrae": "dan-heng-permansor-terrae",
    "dan heng · permansor terrae": "dan-heng-permansor-terrae",
    "permansor terrae": "dan-heng-permansor-terrae",
    "tribbie": "tribbie", "trianne": "tribbie", "trinnon": "tribbie",
    "aglaea": "aglaea", "anaxa": "anaxa", "castorice": "castorice", "cerydra": "cerydra",
    "cipher": "cipher", "cyrene": "cyrene", "evernight": "evernight", "hyacine": "hyacine",
    "hysilens": "hysilens", "mydei": "mydei", "phainon": "phainon", "khaslana": "phainon",
    "mem": "mem",
}

HEIRS = ["aglaea", "anaxa", "castorice", "cerydra", "cipher", "cyrene",
         "dan-heng-permansor-terrae", "evernight", "hyacine", "hysilens", "mydei",
         "phainon", "tribbie"]

STOP = set("""a an the and or but if of to in on at for with from by as is are was were be been
being it its this that these those i you he she they we me my your his her their our not no do
does did have has had will would can could should shall may might must so then than there here
what who whom which when where why how all any some one two more most very just now only also
about into over after before again still even like get got make made say said says""".split())


def clean(text: str) -> str:
    text = re.sub(r"\{[A-Z_0-9]+\}", " ", text)          # UI placeholders
    text = re.sub(r"\[[^\]]*\]", " ", text)               # stage directions
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def parse_corpus() -> dict[str, list[str]]:
    corpus: dict[str, list[str]] = {h: [] for h in HEIRS}
    for path in sorted((ROOT / "databank" / "missions").glob("chapter-*.md")):
        for line in path.read_text(encoding="utf-8").splitlines():
            if NARRATIVE.match(line.strip()):
                continue
            match = SPEAKER.match(line.strip())
            if not match:
                continue
            who = re.sub(r"\s+", " ", match.group(1)).strip().lower()
            cid = ALIASES.get(who)
            if not cid or cid not in corpus:
                continue
            body = clean(match.group(2) or "")
            if len(body) > 2:
                corpus[cid].append(body)
    return corpus


def metrics(lines: list[str], everyone: Counter) -> dict:
    sentences: list[str] = []
    for line in lines:
        for piece in re.split(r"(?<=[.!?…])\s+", line):
            if piece.strip():
                sentences.append(piece.strip())
    words: list[str] = []
    for line in lines:
        words.extend(re.findall(r"[A-Za-z']+", line.lower()))
    n_sent = max(1, len(sentences))
    lengths = [len(s.split()) for s in sentences]
    fragments = sum(1 for s in sentences if len(s.split()) <= 4)
    questions = sum(1 for s in sentences if s.endswith("?"))
    exclaims = sum(1 for s in sentences if s.endswith("!"))
    ellipses = sum(1 for s in sentences if "…" in s or "..." in s)
    dashes = sum(1 for s in sentences if "—" in s)
    first_person = sum(1 for s in sentences if re.match(r"^(i|my|me|we|our)\b", s, re.I))
    imperatives = sum(1 for s in sentences
                      if re.match(r"^(come|go|look|listen|tell|take|give|stop|wait|let|do not|"
                                  r"don't|bring|hold|stay|leave|remember|forget|follow|answer)\b",
                                  s, re.I))
    addresses = sum(1 for s in sentences
                    if re.search(r"\b(Tribbie|Phainon|Aglaea|Mydei|Castorice|Cerydra|Hyacine|"
                                 r"Anaxa|Cipher|Hysilens|Evernight|Cyrene|Dan Heng)\b", s))
    contractions = sum(1 for s in sentences if re.search(r"\b\w+'(s|t|re|ll|ve|d|m)\b", s))
    tokens = [w for w in words if w not in STOP and len(w) > 2]
    own = Counter(tokens)
    total_own = sum(own.values()) or 1
    total_all = sum(everyone.values()) or 1
    distinctive = []
    for word, count in own.most_common(400):
        if count < 4:
            break
        p_own = count / total_own
        p_all = (everyone[word] + 1) / total_all
        score = math.log(p_own / p_all)
        if score > 0:
            distinctive.append((word, count, round(score, 2)))
    distinctive.sort(key=lambda t: -t[2])
    return {
        "lines": len(lines),
        "sentences": len(sentences),
        "words": len(words),
        "mean_words_per_sentence": round(sum(lengths) / n_sent, 2),
        "median_words_per_sentence": sorted(lengths)[n_sent // 2] if lengths else 0,
        "max_words_per_sentence": max(lengths) if lengths else 0,
        "fragment_share": round(fragments / n_sent, 3),
        "question_share": round(questions / n_sent, 3),
        "exclamation_share": round(exclaims / n_sent, 3),
        "ellipsis_share": round(ellipses / n_sent, 3),
        "dash_share": round(dashes / n_sent, 3),
        "first_person_share": round(first_person / n_sent, 3),
        "imperative_share": round(imperatives / n_sent, 3),
        "address_share": round(addresses / n_sent, 3),
        "contraction_share": round(contractions / n_sent, 3),
        "distinctive_words": distinctive[:25],
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--samples", type=int, default=18)
    ap.add_argument("--heir")
    ap.add_argument("--seed", type=int, default=7)
    args = ap.parse_args()

    corpus = parse_corpus()
    everyone: Counter = Counter()
    for lines in corpus.values():
        for line in lines:
            everyone.update(w for w in re.findall(r"[A-Za-z']+", line.lower())
                            if w not in STOP and len(w) > 2)

    rng = random.Random(args.seed)
    report = {}
    for cid in HEIRS:
        lines = corpus[cid]
        if not lines:
            print(f"{cid:32s} no lines found")
            continue
        m = metrics(lines, everyone)
        samples = rng.sample(lines, min(args.samples, len(lines)))
        report[cid] = {"metrics": m, "samples": samples,
                       "longest": sorted(lines, key=len, reverse=True)[:3]}
        if args.heir and args.heir != cid:
            continue
        print(f"\n=== {cid} — {m['lines']} lines, {m['words']} words")
        print(f"  words/sentence {m['mean_words_per_sentence']:.1f} "
              f"(median {m['median_words_per_sentence']}, max {m['max_words_per_sentence']}) · "
              f"fragments {m['fragment_share']:.0%} · questions {m['question_share']:.0%} · "
              f"exclaims {m['exclamation_share']:.0%} · ellipsis {m['ellipsis_share']:.0%} · "
              f"dash {m['dash_share']:.0%}")
        print(f"  first-person {m['first_person_share']:.0%} · imperatives "
              f"{m['imperative_share']:.0%} · addresses {m['address_share']:.0%} · "
              f"contractions {m['contraction_share']:.0%}")
        print("  tells: " + ", ".join(f"{w}×{c}({s:+.1f})" for w, c, s in m["distinctive_words"][:12]))
        for s in samples:
            print(f"    · {s[:170]}")

    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nwritten {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
