# -*- coding: utf-8 -*-
"""Anecdotes: decks, the register of the text, stamps, traces and memory integration.

    python tools/test_anecdotes.py
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.world import anecdotes as an  # noqa: E402
from src.world.world_state import WorldState  # noqa: E402

PASSED: list[str] = []
FAILED: list[str] = []


def check(name: str, cond: bool, detail: str = "") -> None:
    (PASSED if cond else FAILED).append(name if cond else f"{name}  [{detail}]")


class FakeMemory:
    def __init__(self):
        self.calls = []

    def add_memory(self, cid, mtype, content, importance=2):
        self.calls.append({"cid": cid, "mtype": mtype, "content": content,
                           "importance": importance})


class FakeManager:
    def __init__(self):
        self.memory = FakeMemory()

    def get_character_info(self, cid):
        return {"name": cid.title()}


def main() -> int:
    # ---- the UI module must at least import (a stale syntax error there once made the
    # whole Visit page render nothing, and py_compile had never been run on it)
    try:
        from src import ui_anecdotes  # noqa: F401
        check("the anecdote UI module imports", True)
        check("it exposes the three surfaces",
              all(hasattr(ui_anecdotes, n)
                  for n in ("render_moment", "render_stamp_board", "render_archive")))
    except Exception as exc:
        check("the anecdote UI module imports", False, f"{type(exc).__name__}: {exc}")

    # ---- decks
    check("thirteen Heirs have decks", len(an.DECKS) == 13, str(len(an.DECKS)))
    for heir, entries in an.DECKS.items():
        check(f"{heir}: at least five anecdotes", len(entries) >= 5, str(len(entries)))
        titles = [e["title"] for e in entries]
        check(f"{heir}: titles are unique", len(set(titles)) == len(titles))
        for e in entries:
            missing = [k for k in ("title", "task", "obstacle", "trace", "weight")
                       if k not in e]
            check(f"{heir}/{e.get('title')}: complete", not missing, str(missing))
            check(f"{heir}/{e.get('title')}: weight in 1..10",
                  1 <= int(e.get("weight", 0)) <= 10, str(e.get("weight")))

    # ---- register of the deterministic text
    entry = an.DECKS["aglaea"][0]
    lines = an._fallback_lines(entry, "Aglaea")
    joined = " ".join(lines).lower()
    check("fallback text exists", bool(lines))
    check("fallback does not narrate travel",
          "head to" not in joined and "walk to" not in joined and "go to" not in joined,
          joined)
    check("fallback stays short", len(lines) <= 3, str(len(lines)))
    check("fallback has no stage directions", "(" not in joined and "*" not in joined)

    # ---- day key and trace lifetimes
    clock = WorldState().clock
    key = an.day_key(clock)
    check("day key has four parts", len(key.split("-")) == 4, key)
    lives = [an.trace_lifetime_days(w) for w in range(1, 9)]
    check("lifetimes grow with weight",
          all(lives[i] < lives[i + 1] for i in range(len(lives) - 1)), str(lives))
    check("weight 9 is permanent", an.trace_lifetime_days(9) is None)
    check("weight 10 is permanent", an.trace_lifetime_days(10) is None)

    # ---- record / pick / stamps, in a temp runtime
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        an.ANECDOTES_FILE = tmp / "anecdotes.jsonl"
        an.TRACES_FILE = tmp / "traces.json"
        heir = "aglaea"
        picked = an.pick(heir)
        check("pick returns an entry", bool(picked))
        row = an.record(heir, picked, ["line one", "line two?"], clock, "Okhema")
        check("record writes an id", row["id"].startswith(heir + ":"))
        check("record writes the file", an.ANECDOTES_FILE.is_file())
        check("the same anecdote is not offered again",
              picked["title"] not in [e["title"] for e in
                                      [an.pick(heir)] if e])
        board = an.stamp_board()
        check("stamp board counts the meeting", board[heir]["met"] == 1,
              str(board[heir]))
        check("stamp board knows the deck size",
              board[heir]["total"] == len(an.DECKS[heir]))

        # exhaust the deck: pick must return None, never repeat
        for _ in range(len(an.DECKS[heir]) + 3):
            nxt = an.pick(heir)
            if nxt is None:
                break
            an.record(heir, nxt, ["x"], clock, "Okhema")
        check("an exhausted deck offers nothing", an.pick(heir) is None)

        # ---- traces fade, weighted
        an.TRACES_FILE.write_text("[]", encoding="utf-8")
        an.add_trace({"id": "h:a", "heir": "h", "place": "p", "trace": "light thing",
                      "weight": 2, "day": "4900-1-1-1"})
        an.add_trace({"id": "h:b", "heir": "h", "place": "p", "trace": "heavy thing",
                      "weight": 9, "day": "4900-1-1-1"})
        live = an.live_traces(clock)
        ids = {t["id"] for t in live}
        check("a trivial trace has faded by now", "h:a" not in ids, str(ids))
        check("a heavy trace still stands", "h:b" in ids, str(ids))
        check("traces come heaviest first",
              live and live[0]["weight"] >= live[-1]["weight"])

        # ---- bond/memory integration
        mgr = FakeManager()
        an.remember(mgr, row, "Aglaea")
        calls = mgr.memory.calls
        check("the anecdote is written as a memory", len(calls) == 1, str(len(calls)))
        if calls:
            check("memory type is anecdote", calls[0]["mtype"] == "anecdote")
            check("memory importance follows weight",
                  calls[0]["importance"] == int(row["weight"]))
            check("memory mentions the title", row["title"] in calls[0]["content"])

    print(f"{len(PASSED)} passed, {len(FAILED)} failed")
    for f in FAILED:
        print("  FAIL", f)
    return 1 if FAILED else 0


if __name__ == "__main__":
    raise SystemExit(main())
