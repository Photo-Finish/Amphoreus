# -*- coding: utf-8 -*-
"""Is the lore behind the calendar? Check the Heirs' lives and the anecdotes; optionally fill.

    python tools/lore_gap.py            # human report
    python tools/lore_gap.py --json     # machine report
    python tools/lore_gap.py --fill     # fill the chronicle gap with backfill_lore (quiet)

The world engine's `--catch-up` also fills chronicle days, but it does so *after* it starts;
this tool answers the question first, so autostart can say what was missing and fill it before
the engine takes the chronicle. Anecdotes are recorded when a Heir is visited, so a missing
anecdote day is reported, not invented: `--fill` only writes days the world can generate.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHRONICLE = ROOT / "world_runtime" / "chronicle.jsonl"
ANECDOTES = ROOT / "world_runtime" / "anecdotes.jsonl"

sys.path.insert(0, str(ROOT))


def _last_ts(path: Path, key: str = "ts") -> str:
    try:
        with path.open("rb") as fh:
            fh.seek(max(0, path.stat().st_size - 8192))
            lines = fh.read().decode("utf-8", "replace").splitlines()
        for line in reversed(lines):
            if line.strip():
                try:
                    return str(json.loads(line).get(key) or "")
                except Exception:
                    continue
    except Exception:
        pass
    return ""


def _day_of(ts: str) -> date | None:
    ts = str(ts).strip()
    for cut in (19, 10):
        try:
            return datetime.strptime(ts[:cut], "%Y-%m-%dT%H:%M:%S" if cut == 19
                                     else "%Y-%m-%d").date()
        except Exception:
            continue
    return None


def _today() -> date:
    try:
        from src.world.sanctuary_clock import GMT8

        return datetime.now(GMT8).date()
    except Exception:
        return date.today()


def report(days: int = 14) -> dict:
    today = _today()
    chron_ts = _last_ts(CHRONICLE)
    anec_ts = _last_ts(ANECDOTES)
    chron_day = _day_of(chron_ts)
    anec_day = _day_of(anec_ts)
    missing = max(0, (today - chron_day).days - 1) if chron_day else None
    anec_missing = max(0, (today - anec_day).days - 1) if anec_day else None
    return {
        "today": today.isoformat(),
        "last_chronicle": chron_ts or None,
        "last_anecdote": anec_ts or None,
        "missing_days": missing,
        "missing_anecdote_days": anec_missing,
        "fill_from": (chron_day + timedelta(days=1)).isoformat() if chron_day else None,
        "fill_to": (today - timedelta(days=1)).isoformat(),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--fill", action="store_true",
                    help="fill the chronicle gap with backfill_lore (quiet mode)")
    ap.add_argument("--model", default="gemma4:e4b")
    args = ap.parse_args()

    info = report()
    if args.json:
        print(json.dumps(info, indent=2))
    else:
        print(f"today            {info['today']}")
        print(f"last chronicle   {info['last_chronicle'] or '—'}")
        print(f"last anecdote    {info['last_anecdote'] or '—'}")
        print(f"missing days     {info['missing_days'] if info['missing_days'] is not None else 'unknown'}")
        print(f"missing anecdotes{info['missing_anecdote_days'] if info['missing_anecdote_days'] is not None else 'unknown'}")

    if not args.fill:
        return 0
    missing = info["missing_days"] or 0
    if missing <= 0 or not info["fill_from"]:
        print("nothing to fill")
        return 0

    env = dict(**__import__("os").environ, AMP_BACKFILL_QUIET="1")
    cmd = [sys.executable, str(ROOT / "tools" / "backfill_lore.py"),
           "--from", info["fill_from"], "--to", info["fill_to"], "--model", args.model]
    print("filling:", " ".join(cmd))
    proc = subprocess.run(cmd, cwd=str(ROOT), env=env, capture_output=True, text=True,
                          timeout=60 * 60 * 6)
    tail = ((proc.stdout or "") + (proc.stderr or "")).strip().splitlines()[-3:]
    print("backfill exit:", proc.returncode)
    for line in tail:
        print(" ", line[:160])
    return 0 if proc.returncode == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
