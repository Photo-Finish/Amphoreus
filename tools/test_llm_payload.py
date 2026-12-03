# -*- coding: utf-8 -*-
"""Offline checks for the model profiles and reply cleaning (no network).

    python tools/test_llm_payload.py

Gemma 4 asks for its own sampling and, with thinking disabled, still emits an empty
`<|channel>thought\\n<channel|>` block. Both are handled in `LLMClient`; these checks make
sure a future edit cannot quietly put that block back into a Heir's spoken line.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.core.llm_client import LLMClient  # noqa: E402

PASSED: list[str] = []
FAILED: list[str] = []


def check(name: str, cond: bool, detail: str = "") -> None:
    (PASSED if cond else FAILED).append(name if cond else f"{name}  [{detail}]")


def main() -> int:
    g4 = LLMClient(model="gemma4:e4b")
    check("gemma4 has a sampling profile", g4._profile().get("temperature") == 1.0)
    check("gemma4 profile asks for top_p", g4._profile().get("top_p") == 0.95)
    check("gemma4 profile asks for top_k", g4._profile().get("top_k") == 64)

    check("models without a profile keep the house defaults",
          LLMClient(model="gemma3n")._profile() == {})
    check("a different family has no override",
          LLMClient(model="qwen3.5:9b")._profile() == {})

    clean = LLMClient._clean_reply
    check("empty thought block is removed",
          clean("<|channel>thought\n\n<channel|>Hello there.") == "Hello there.")
    check("filled thought block is removed",
          clean("<|channel>thought\nlong reasoning<channel|>A line.") == "A line.")
    check("legacy think tags are removed",
          clean("<think>hidden</think>Kept text.") == "Kept text.")
    check("stray markers are removed",
          clean("<|channel>thought<channel|>Kept.") == "Kept.")
    check("plain text is untouched", clean("No markers at all.") == "No markers at all.")
    check("empty input is safe", clean("") == "" and clean(None) == "")
    check("whitespace is trimmed", clean("  spaced  ") == "spaced")

    print(f"{len(PASSED)} passed, {len(FAILED)} failed")
    for f in FAILED:
        print("  FAIL", f)
    return 1 if FAILED else 0


if __name__ == "__main__":
    raise SystemExit(main())
