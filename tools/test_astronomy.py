# -*- coding: utf-8 -*-
"""Offline checks for the astronomical catalogue, its schedule and its honesty.

    python tools/test_astronomy.py

The point of these checks is not only that the code runs: it is that **nothing is invented**.
Every event must cite a real databank file, carry a certainty, and use a rule the scheduler
understands; gaps must appear in the omissions report rather than as made-up phenomena.
"""
from __future__ import annotations

import sys
from datetime import date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.desktop import astronomy  # noqa: E402

PASSED: list[str] = []
FAILED: list[str] = []


def check(name: str, cond: bool, detail: str = "") -> None:
    (PASSED if cond else FAILED).append(name if cond else f"{name}  [{detail}]")


def main() -> int:
    events = astronomy.EVENTS
    check("there is a catalogue", len(events) >= 6, str(len(events)))
    check("keys are unique", len({e.key for e in events}) == len(events))

    kinds = {e.kind for e in events}
    check("kinds are known", kinds <= {"meteor", "moon", "dawn", "stars"}, str(kinds))
    check("certainties are the three declared values",
          {e.certainty for e in events} <= {"canon", "inferred", "uncertain"},
          str({e.certainty for e in events}))
    check("every event carries a source", all(e.source for e in events))
    check("every event carries a description", all(len(e.description) > 20 for e in events))
    check("the Thief Star is canon and daily",
          any(e.key == "thief-star" and e.certainty == "canon" and e.rule == "daily"
              for e in events))
    check("the Thief Star is a meteor", next(e for e in events if e.key == "thief-star").kind
          == "meteor")

    # every cited databank path must exist
    missing = []
    for e in events:
        for token in e.source.split("·"):
            token = token.strip().split(" ")[0]
            if token.startswith("databank/") or token.startswith("docs/"):
                path = ROOT / token.split(":")[0]
                if not path.is_file():
                    missing.append(token)
    check("every cited databank file exists", not missing, str(missing))

    # schedule sanity
    now = datetime(2026, 12, 4, 3, 0)
    occ = astronomy.occurrences(now, days=30)      # days=30 covers 31 dates, inclusive
    check("a month has occurrences", len(occ) >= 30, str(len(occ)))
    check("occurrences are sorted", occ == sorted(occ, key=lambda p: (p[0], p[1].key)))
    check("the Thief Star rises every night",
          sum(1 for _, e in occ if e.key == "thief-star") == 31,
          str(sum(1 for _, e in occ if e.key == "thief-star")))
    check("it rises at Curtain-Fall (19:12)",
          all(b.hour == 19 and b.minute == 12 for b, e in occ if e.key == "thief-star"))

    begin, event = astronomy.next_event(now)
    check("next_event returns the soonest", begin is not None and event is not None)
    check("the soonest is the Thief Star tonight",
          event is not None and event.key == "thief-star", getattr(event, "key", ""))

    live = astronomy.active_at(datetime(2026, 12, 4, 19, 30))
    check("the overlay is active during the window",
          any(e.key == "thief-star" for e, _, _ in live))
    check("the overlay is clear outside it", astronomy.active_at(datetime(2026, 12, 4, 12, 0))
          == [])

    # calendar-specific events
    dec31 = astronomy.occurrences(datetime(2026, 12, 31, 0, 0), days=0)
    check("Dies Astrorum falls on the Uncounted day",
          any(e.key == "dies-astrorum" for _, e in dec31), str([e.key for _, e in dec31]))

    leap = astronomy.occurrences(datetime(2028, 12, 1, 0, 0), days=30)
    check("a leap year shows the red moon",
          any(e.key == "red-moon" for _, e in leap))
    check("a leap year shows no gold moon",
          not any(e.key == "gold-moon" for _, e in leap))
    common = astronomy.occurrences(datetime(2027, 12, 1, 0, 0), days=30)
    check("a common year shows the gold moon",
          any(e.key == "gold-moon" for _, e in common))

    # honesty
    check("the omissions report is populated", len(astronomy.OMISSIONS) >= 5)
    check("omissions say where and why",
          all(o.get("where") and o.get("why") for o in astronomy.OMISSIONS))
    check("aurora/eclipse are listed as absent rather than invented",
          any("Aurora" in o["item"] or "aurora" in o["item"] for o in astronomy.OMISSIONS))
    check("no event is scheduled for aurora or eclipse",
          not any("aurora" in e.key or "eclipse" in e.key for e in events))

    rows = astronomy.catalogue_rows()
    check("the catalogue exposes the certainty label",
          all("certainty" in r for r in rows))

    # the log round-trips — on a temporary file, never the production Sky log
    import tempfile
    from pathlib import Path as _Path

    old_log = astronomy.LOG
    with tempfile.TemporaryDirectory(prefix="amp-astro-") as td:
        astronomy.LOG = _Path(td) / "astronomy_log.jsonl"
        try:
            before = len(astronomy.read_log(200))
            astronomy.log_event(events[0], datetime(2026, 12, 4, 19, 12), "test")
            after = astronomy.read_log(200)
            check("the log records an event", len(after) == before + 1)
            check("the log entry names the event", after[-1]["name"] == events[0].name)
            check("the test wrote only the temporary log", before == 0)
        finally:
            astronomy.LOG = old_log
    check("the production log path is restored",
          astronomy.LOG == old_log and "world_runtime" in str(astronomy.LOG))

    print(f"{len(PASSED)} passed, {len(FAILED)} failed")
    for f in FAILED:
        print("  FAIL", f)
    return 1 if FAILED else 0


if __name__ == "__main__":
    raise SystemExit(main())
