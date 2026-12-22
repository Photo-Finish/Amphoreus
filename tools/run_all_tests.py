# -*- coding: utf-8 -*-
"""Run every offline suite and report one total.

    python tools/run_all_tests.py            # everything that needs no LLM
    python tools/run_all_tests.py -v         # show each suite's own output

Suites that need a live model or GPU are listed in NEEDS_BACKEND and skipped by
default — they are measurements, not regression tests, and running them costs
minutes of GPU time.
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# The suites print UTF-8 (arrows, dashes, emoji); a cp1252 console must not crash the run or
# the children. Reconfigure ourselves and hand every child a UTF-8 pipe.
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass
CHILD_ENV = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"}

NEEDS_BACKEND = {
    "test_dialogue_style",       # gemma4:e4b + a judge, ~40 minutes
    "test_dialogue_resemblance", # same
    "test_llm_client",           # talks to Ollama
    "test_activity_spontaneity", # asks the Heirs and a judge — a measurement, not a regression
}

SUM_RE = re.compile(r"(\d+) passed, (\d+) failed")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("-v", "--verbose", action="store_true")
    args = ap.parse_args()

    suites = sorted(p for p in (ROOT / "tools").glob("test_*.py")
                    if p.stem not in NEEDS_BACKEND)
    total_pass = total_fail = 0
    slow_or_missing: list[str] = []

    for path in suites:
        # 2026-12-04: test_sanctuary_live needs ~22 min with gemma4:e4b (model loads are
        # slower than with the old qwen2.5), so a 15-minute cap killed a passing suite.
        proc = subprocess.run([sys.executable, str(path)], cwd=ROOT, env=CHILD_ENV,
                              capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=1800)
        out = proc.stdout + proc.stderr
        m = SUM_RE.search(out)
        if args.verbose or not m:
            print(f"--- {path.name} ---")
            print(out.strip()[-1500:])
        if m:
            passed, failed = int(m.group(1)), int(m.group(2))
            if proc.returncode != 0 and failed == 0:
                # a suite that crashed after printing a clean summary still failed
                failed = 1
            total_pass += passed
            total_fail += failed
            flag = "ok  " if failed == 0 and proc.returncode == 0 else "FAIL"
            print(f"{flag} {path.stem:28s} {passed:4d} passed {failed:3d} failed")
            if failed:
                for line in out.splitlines():
                    if "FAIL" in line:
                        print(f"       {line.strip()[:170]}")
        else:
            slow_or_missing.append(path.stem)
            if proc.returncode != 0:
                # a suite that exits non-zero without a summary (e.g. a crash) is a failure,
                # not missing coverage; previously it was silently left out of the total.
                total_fail += 1
                print(f"FAIL {path.stem:28s} no summary (exit {proc.returncode})")
            else:
                print(f"???  {path.stem:28s} no summary (exit 0)")

    print()
    print(f"TOTAL: {total_pass} passed, {total_fail} failed "
          f"across {len(suites) - len(slow_or_missing)} suites")
    if slow_or_missing:
        print("no summary from: " + ", ".join(slow_or_missing))
    print(f"skipped (need a live model): {', '.join(sorted(NEEDS_BACKEND))}")
    return 1 if total_fail else 0


if __name__ == "__main__":
    raise SystemExit(main())
