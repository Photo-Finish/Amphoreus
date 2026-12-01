# -*- coding: utf-8 -*-
"""Compare our Heir lines with the in-game phone register (A).

    python tools/analyse_message_style.py

Two corpora:
  * A — `corpus/external/hsr-messages/*.md`, the in-game phone threads.
  * ours — speech lines sampled from `world_runtime/chronicle.jsonl`.

It measures the things that make phone text feel alive and that our lines lack: how long
a line is, how often it asks rather than states, whether it trails off, whether it opens
with a formula. The point is to replace adjectives ("monotonous") with numbers.
"""
from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORPUS = ROOT / "corpus" / "external" / "hsr-messages"
CHRONICLE = ROOT / "world_runtime" / "chronicle.jsonl"

PHONE_ROW = re.compile(r"^\*\*(System|NPC|Player)\*\*\s*\([A-Za-z ]+\):\s*(.+)$")
EMOJI = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF]")
FORMULA = re.compile(
    r"^(I think|I feel|I find|It seems|Seems like|Perhaps|Maybe|I believe|"
    r"There is|There are|Something is)\b", re.I)


def phone_lines() -> list[str]:
    out = []
    for path in sorted(CORPUS.glob("*.md")):
        for line in path.read_text(encoding="utf-8").splitlines():
            m = PHONE_ROW.match(line.strip())
            if m and m.group(1) == "NPC":
                out.append(m.group(2).strip())
    return out


def our_lines(limit: int = 4000) -> list[str]:
    """Speech from the chronicle: rows look like '<clock> — <Name>: <line>'."""
    out = []
    if not CHRONICLE.is_file():
        return out
    pat = re.compile(r"—\s*[^:]{1,40}:\s*(.+)$")
    for line in CHRONICLE.read_text(encoding="utf-8").splitlines():
        try:
            row = json.loads(line)
        except Exception:
            continue
        text = str(row.get("text") or "").strip()
        m = pat.search(text)
        if m:
            out.append(m.group(1).strip())
        if len(out) >= limit:
            break
    return out


def stats(lines: list[str], label: str) -> dict:
    n = len(lines)
    if not n:
        return {"label": label, "lines": 0}
    words = [len(l.split()) for l in lines]
    q = sum(1 for l in lines if l.rstrip().endswith("?"))
    ell = sum(1 for l in lines if "..." in l or "…" in l)
    excl = sum(1 for l in lines if l.rstrip().endswith("!"))
    emoji = sum(1 for l in lines if EMOJI.search(l))
    formula = sum(1 for l in lines if FORMULA.match(l))
    short = sum(1 for w in words if w <= 6)
    opens = Counter(" ".join(l.split()[:2]).lower() for l in lines)
    return {
        "label": label,
        "lines": n,
        "mean_words": round(sum(words) / n, 1),
        "median_words": sorted(words)[n // 2],
        "pct_short(<=6w)": round(100 * short / n, 1),
        "pct_question": round(100 * q / n, 1),
        "pct_exclaim": round(100 * excl / n, 1),
        "pct_ellipsis": round(100 * ell / n, 1),
        "pct_emoji": round(100 * emoji / n, 1),
        "pct_formula_opener": round(100 * formula / n, 1),
        "top_openers": opens.most_common(8),
    }


def main() -> int:
    a = phone_lines()
    ours = our_lines()
    print("A lines:", len(a), "| our lines:", len(ours))
    for label, lines in (("A: in-game phone", a), ("ours: chronicle speech", ours)):
        s = stats(lines, label)
        print(f"\n== {label} ==")
        for k, v in s.items():
            if k in ("label",):
                continue
            if k == "top_openers":
                print("  top_openers:", v)
            else:
                print(f"  {k:20s} {v}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
