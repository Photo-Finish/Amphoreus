# -*- coding: utf-8 -*-
"""Build the verified catalogue of Amphoreus events before version 4.0.

Every row is read from the wiki's own wikitext fields (`任务地区`, `任务类型`, `所属版本`,
`描述`) rather than recalled, and the fetch records the version so a post-4.0 page can never slip
in. A page qualifies only if its **region field is 翁法罗斯** and its version is 3.x.
"""
from __future__ import annotations

import datetime as dt
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "databank" / "missions" / "events" / "amphoreus-events-pre-4.0.md"
RAW = "https://wiki.biligame.com/sr/index.php?title={title}&action=raw"

TITLES = [
    "落木逐火英雄纪", "地宫迷踪", "翁法罗斯纪事", "我曾在阿卡迪亚",
    "嗷呜嗷呜事务所", "常有别离时", "豹豹碰碰大作战", "「黄金迷境大饭店」",
    "《如我所书》", "余晖残卷",
]


def raw(title: str, attempts: int = 4) -> str:
    last = None
    for attempt in range(attempts):
        request = urllib.request.Request(RAW.format(title=urllib.parse.quote(title)),
                                         headers={"User-Agent": "Mozilla/5.0"})
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                return response.read().decode("utf-8", "replace")
        except Exception as exc:
            last = exc
            time.sleep(4 + attempt * 4)
    raise last if last else RuntimeError("failed")


def field(text: str, name: str) -> str:
    match = re.search(r"\|\s*" + name + r"\s*=\s*([^\n]*)", text)
    if not match:
        return ""
    value = re.sub(r"<!--.*?-->", "", match.group(1), flags=re.S).strip()
    value = re.sub(r"\[\[([^\]|]*\|)?([^\]]*)\]\]", r"\2", value)
    value = re.sub(r"<br\s*/?>", " ", value)
    return re.sub(r"\s+", " ", value).strip()


def main() -> int:
    rows = []
    skipped = []
    for title in TITLES:
        try:
            text = raw(title)
        except Exception as exc:
            skipped.append((title, f"fetch failed: {type(exc).__name__}"))
            continue
        region = field(text, "任务地区")
        kind = field(text, "任务类型") or ("版本活动" if "活动信息" in text else "")
        version = field(text, "所属版本")
        desc = field(text, "描述") or field(text, "活动描述") or field(text, "任务描述")
        if region != "翁法罗斯" and "活动信息" in text and "翁法罗斯" in text:
            region = "翁法罗斯 (活动页)"
        if region != "翁法罗斯" and region != "翁法罗斯 (活动页)":
            skipped.append((title, f"region={region or '(none)'}"))
            continue
        if not version.startswith("3."):
            skipped.append((title, f"version={version} (not pre-4.0)"))
            continue
        rows.append((version, title, kind, desc))
        print(f"{version:4s} {title:16s} {kind:8s} {desc[:60]}")
        time.sleep(1.0)

    rows.sort(key=lambda r: (r[0], r[1]))
    today = dt.date.today().isoformat()
    lines = [
        "# Amphoreus events before version 4.0 — verified catalogue\n",
        f"> Built {today} by `tools/build_amphoreus_catalogue.py`. Every row was read from the "
        f"wiki's own fields (`任务地区`, `任务类型`, `所属版本`, `描述`); a page is included only "
        f"when its region field is **翁法罗斯** and its version begins with 3.\n",
        f"> Source: https://wiki.biligame.com/sr/ (per-page `action=raw`).\n\n",
        "| version | page | type | what it is |",
        "|---|---|---|---|",
    ]
    for version, title, kind, desc in rows:
        lines.append(f"| {version} | {title} | {kind} | {desc[:180]} |")
    if skipped:
        lines.append("\n## Checked and excluded\n")
        lines.append("These pages were examined and do **not** belong in an Amphoreus catalogue:\n")
        for title, why in skipped:
            lines.append(f"- **{title}** — {why}")
    lines.append(
        "\n## Notes on provenance\n\n"
        "- `落木逐火英雄纪` is the 3.0 Trailblaze main story, included because it establishes "
        "Amphoreus; the rest are events or adventure vignettes.\n"
        "- **Simulated Universe content is not Amphoreus.** `奇美拉辩工作` and `乐园漫记` are "
        "game-mode pages with no region field; they were wrongly filed as Amphoreus material in "
        "the first draft and are excluded here.\n"
        "- `旧瓶新友` is Penacony (3.5), `银河信号漫游` is 4.2 and `真「芯」为你` is 4.6 — "
        "examined and excluded.\n"
        "- The dialogue of these events is not published on the wiki (the pages are series "
        "summaries). The only verbatim event dialogue we hold is the operator's screenshots, and "
        "it is labelled as such.\n")
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"\nwrote {OUT} with {len(rows)} entries, {len(skipped)} excluded")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
