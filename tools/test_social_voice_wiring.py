# -*- coding: utf-8 -*-
"""Regression guard: the social web and the voice must be wired into the *engine*.

Runs the audit in its quick mode (a real WorldEngine in a temporary runtime, a scripted model,
600 encounter ticks) and asserts its verdicts. This is the test that would have caught the
`_voice` import break, where every encounter raised and the chronicle silently stayed empty.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT / "tools" / "audit_social_voice.py"


def main() -> int:
    proc = subprocess.run([sys.executable, str(AUDIT), "--quick", "--live", "0"],
                          cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=900)
    out = proc.stdout + proc.stderr
    checks = []
    for label in ("social web wired", "letters use the model",
                  "formulaic replies rejected", "chronicle frames vary"):
        ok = f"PASS  {label}" in out
        checks.append(ok)
        print(f"  {'ok  ' if ok else 'FAIL'} {label}")
    import re

    match = re.search(r"(\d+) conversations", out)
    n_conv = int(match.group(1)) if match else 0
    conversations = n_conv > 100
    checks.append(conversations)
    print(f"  {'ok  ' if conversations else 'FAIL'} encounters actually happened ({n_conv})")
    passed = sum(1 for c in checks if c)
    failed = len(checks) - passed
    if failed:
        print(out[-1800:])
    print(f"\n{passed} passed, {failed} failed")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
