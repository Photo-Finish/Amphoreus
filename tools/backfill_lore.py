# -*- coding: utf-8 -*-
"""Write the lore for days the world spent at rest, beyond the 7-day catch-up.

    python tools/backfill_lore.py --dry-run
    python tools/backfill_lore.py --from 2026-09-17 --to 2026-10-21

`rest_catchup` caps a catch-up at seven days so a restart cannot replay months.
The world was designed to run unattended, so an operator may decide that the
earlier weeks should exist after all — this writes them, a day at a time, with the
engine that generates every other day.

Stop the running engine first: two writers share one chronicle and one clock.
"""
from __future__ import annotations

import argparse
import os
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)


def _chronicle_day_keys(path=None):
    """(year, month name, week, day) for every day the chronicle already holds.

    The previous dedupe called `WorldClock.civil_date()`, which does not exist, so the
    exception was swallowed and every day was rewritten — duplicates in the record.
    """
    import json
    import re
    from pathlib import Path as _Path
    target = _Path(path or "world_runtime/chronicle.jsonl")
    keys = set()
    if not target.is_file():
        return keys
    pat = re.compile(r"Year (\d+) · (.+?) · Week (\d+) · Day (\d+)")
    for line in target.read_text(encoding="utf-8").splitlines():
        try:
            row = json.loads(line)
        except Exception:
            continue
        m = pat.match(str(row.get("time") or ""))
        if m:
            keys.add((int(m.group(1)), m.group(2).strip(),
                      int(m.group(3)), int(m.group(4))))
    return keys


def _day_key_of(clock):
    return (int(clock.year), str(clock.month_name).strip(),
            int(clock.week), int(clock.day))



def _claim_pid() -> None:
    """Mark this process as the chronicle's writer for the duration of the run.

    Autostart consults `tools/world_guard.py` before starting an engine, so a backfill
    and an engine can never write the same day twice.
    """
    import atexit
    import os
    from pathlib import Path as _Path
    pidfile = _Path("world_runtime/backfill.pid")
    pidfile.parent.mkdir(parents=True, exist_ok=True)
    pidfile.write_text(str(os.getpid()), encoding="ascii")
    atexit.register(lambda: pidfile.unlink(missing_ok=True))


def main() -> int:
    _claim_pid()
    ap = argparse.ArgumentParser()
    ap.add_argument("--from", dest="start", default="")
    ap.add_argument("--to", dest="end", default="")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--model", default="qwen2.5:14b-instruct")
    args = ap.parse_args()

    from src.world import rest_catchup as rc
    from src.world.sanctuary_clock import GMT8
    from src.world.world_state import WorldState
    from src.world.world_engine import WorldEngine

    world = WorldState()
    missed = rc.missed_civil_dates(world)
    if not missed:
        print("no missed days recorded — the rest marker is current")
        # Fall back to an explicit range so a decision to backfill history is
        # still possible after a catch-up has already moved the marker.
        if not (args.start and args.end):
            return 0
    start = (datetime.fromisoformat(args.start).date() if args.start
             else (missed[0] if missed else None))
    end = (datetime.fromisoformat(args.end).date() if args.end
           else (missed[-1] if missed else None))
    if not start or not end:
        print("nothing to do")
        return 0

    dates = []
    d = start
    while d <= end:
        dates.append(d)
        d += timedelta(days=1)
    # days already in the chronicle must not be written twice
    present = _chronicle_day_keys()
    todo = [x for x in dates
            if _day_key_of(rc.WorldClock.from_civil_date(x)) not in present]

    print(f"range {start} -> {end}: {len(dates)} day(s), {len(todo)} to write")
    for x in todo[:5]:
        print("  ", x)
    if len(todo) > 5:
        print(f"   ... and {len(todo) - 5} more")
    if args.dry_run:
        return 0

    engine = WorldEngine(llm_model=args.model)
    clocks = rc.clocks_for_dates(todo)
    started = datetime.now(GMT8)
    print(f"writing {len(clocks)} day(s) with {args.model}; start {started:%H:%M:%S}", flush=True)
    rc.generate_missed_days(engine, clocks, skipped=0)
    print(f"done at {datetime.now(GMT8):%H:%M:%S}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
