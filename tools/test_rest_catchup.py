# -*- coding: utf-8 -*-
"""Catch-up must not lose days when the engine was killed rather than stopped.

    python tools/test_rest_catchup.py

Two defects are pinned here:
  * a killed process leaves no `rest_since`, and catch-up then reported "no missed days"
    after days offline — the fallback reads the last line the world actually wrote;
  * `tools/backfill_lore.py` deduped with `WorldClock.civil_date()`, which does not
    exist, so the swallowed exception let it rewrite days that were already recorded.
"""
from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.world import rest_catchup as rc  # noqa: E402
from src.world.sanctuary_clock import GMT8  # noqa: E402

PASSED: list[str] = []
FAILED: list[str] = []


def check(name: str, cond: bool, detail: str = "") -> None:
    (PASSED if cond else FAILED).append(name if cond else f"{name}  [{detail}]")


class FakeWorld:
    def __init__(self):
        self.vivid = {}

    def save(self):
        pass


def load_backfill():
    spec = importlib.util.spec_from_file_location(
        "backfill_lore", ROOT / "tools" / "backfill_lore.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main() -> int:
    now = datetime(2026, 12, 3, 12, 0, tzinfo=GMT8)

    # ---- 1. the marker path still works
    w = FakeWorld()
    rc._bucket(w)["rest_since"] = datetime(2026, 12, 1, 9, 0, tzinfo=GMT8).isoformat()
    got = rc.missed_civil_dates(w, now=now)
    check("with a rest marker: one missed day", len(got) == 1, str(got))
    check("the missed day is the 2nd", got and got[0].day == 2, str(got))

    # ---- 2. no marker (killed process): fall back to the last written line
    w2 = FakeWorld()
    saved = rc._last_chronicle_ts
    rc._last_chronicle_ts = lambda path=None: datetime(2026, 12, 1, 9, 0, tzinfo=GMT8)
    try:
        got2 = rc.missed_civil_dates(w2, now=now)
    finally:
        rc._last_chronicle_ts = saved
    check("without a marker: the fallback still finds the day", len(got2) == 1, str(got2))
    check("the fallback agrees with the marker path", got == got2, f"{got} vs {got2}")

    # ---- 3. nothing at all to go on
    w3 = FakeWorld()
    saved = rc._last_chronicle_ts
    rc._last_chronicle_ts = lambda path=None: None
    try:
        got3 = rc.missed_civil_dates(w3, now=now)
    finally:
        rc._last_chronicle_ts = saved
    check("no marker and no chronicle: nothing claimed", got3 == [], str(got3))

    # ---- 4. the seven-day cap is reported, not silently dropped
    w4 = FakeWorld()
    rc._bucket(w4)["rest_since"] = (now - timedelta(days=20)).isoformat()
    offer = rc.make_offer(w4, now=now)
    check("cap: total days counted", offer["days"] == 19, str(offer["days"]))
    check("cap: only seven generated", offer["generate"] == rc.MAX_CATCHUP_DAYS,
          str(offer["generate"]))
    check("cap: the skipped remainder is reported",
          offer["skipped"] == 19 - rc.MAX_CATCHUP_DAYS, str(offer["skipped"]))

    # ---- 5. the chronicle timestamp reader
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "chronicle.jsonl"
        p.write_text(
            json.dumps({"ts": "2026-12-01T09:00:00", "time": "x"}) + "\n" +
            json.dumps({"ts": "2026-12-02T07:30:00", "time": "y"}) + "\n",
            encoding="utf-8")
        ts = rc._last_chronicle_ts(str(p))
        check("reads the LAST line's timestamp", ts and ts.day == 2, str(ts))
        check("returns GMT+8 aware time", ts and ts.tzinfo is not None)

    # ---- 6. backfill dedupe now reads the record instead of a missing method
    bl = load_backfill()
    src = (ROOT / "tools" / "backfill_lore.py").read_text(encoding="utf-8")
    check("backfill no longer dedupes through the missing method",
          "from_dict(last_lived).civil_date()" not in src,
          "the old call is still there")
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "chronicle.jsonl"
        rows = [
            {"time": "Year 4933 · Month of Fortune · Week 4 · Day 7 · Entry Hour"},
            {"time": "Year 4933 · Month of Membrance · Week 1 · Day 1 · Parting Hour"},
        ]
        p.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
        keys = bl._chronicle_day_keys(str(p))
        check("parses the days already written", len(keys) == 2, str(keys))
        check("knows Fortune W4D7", (4933, "Month of Fortune", 4, 7) in keys, str(keys))

        # a date already recorded must be excluded from the work list
        present = bl._chronicle_day_keys(str(p))
        d = datetime(2026, 12, 2).date()          # = Fortune W4 D7
        clock = rc.WorldClock.from_civil_date(d)
        check("a recorded day is recognised as present",
              bl._day_key_of(clock) in present, str(bl._day_key_of(clock)))
        d2 = datetime(2026, 12, 3).date()         # = Membrance W1 D1
        check("another recorded day is present too",
              bl._day_key_of(rc.WorldClock.from_civil_date(d2)) in present)

    print(f"{len(PASSED)} passed, {len(FAILED)} failed")
    for f in FAILED:
        print("  FAIL", f)
    return 1 if FAILED else 0


if __name__ == "__main__":
    raise SystemExit(main())
