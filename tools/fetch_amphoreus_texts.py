# -*- coding: utf-8 -*-
"""Log Amphoreus text material: interactive texts and the Heirs' in-game messages.

The wiki throttles bursts (HTTP 567), so this fetches a fixed list with a pause between pages
and retries with backoff, rather than enumerating through the API.

    python tools/fetch_amphoreus_texts.py
"""
from __future__ import annotations

import datetime as dt
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "databank" / "missions" / "events"
RAW = "https://wiki.biligame.com/sr/index.php?title={title}&action=raw"

MESSAGE_PAGES = [
    "短信/翁法罗斯/万敌", "短信/翁法罗斯/缇宝", "短信/翁法罗斯/昔涟",
    "短信/翁法罗斯/风堇", "短信/翁法罗斯/白厄", "短信/翁法罗斯/遐蝶",
    "短信/翁法罗斯/赛飞儿", "短信/翁法罗斯/那刻夏", "短信/翁法罗斯/海瑟音",
    "短信/翁法罗斯/刻律德菈", "短信/翁法罗斯/阿格莱雅", "短信/翁法罗斯/长夜月",
    "短信/翁法罗斯/小昔涟",
]


def fetch_raw(title: str, attempts: int = 5) -> str:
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
    raise last if last else RuntimeError("fetch failed")


def clean_inline(text: str) -> str:
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    text = re.sub(r"\{\{注音\|([^|}]*)\|[^}]*\}\}", r"\1", text)
    text = re.sub(r"\{\{颜色\|[^|]*\|([^}]*)\}\}", r"\1", text)
    text = re.sub(r"\{\{图标\|[^}]*\}\}", "", text)
    text = re.sub(r"\[\[([^\]|]*\|)?([^\]]*)\]\]", r"\2", text)
    text = re.sub(r"'{2,}", "", text)
    text = re.sub(r"<br\s*/?>", " / ", text)
    return re.sub(r"\s+", " ", text).strip()


def parse_interactive(raw: str) -> list[str]:
    lines: list[str] = []
    for line in raw.splitlines():
        stripped = line.strip()
        if stripped.startswith("=="):
            heading = clean_inline(stripped.strip("= ")).strip()
            if heading:
                lines.append(f"\n### {heading}")
            continue
        if stripped.startswith(":*") or stripped.startswith(": "):
            text = clean_inline(stripped.lstrip(":* "))
            if len(text) > 3:
                lines.append(text)
    return lines


def parse_messages(raw: str) -> list[str]:
    lines = []
    for match in re.finditer(r"\{\{角色对话\|[^|]*\|([^|]*)\|文本\|([^}]*)\}\}", raw):
        speaker = clean_inline(match.group(1))
        text = clean_inline(match.group(2))
        if text:
            lines.append(f"{speaker}: {text}")
    return lines


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    today = dt.date.today().isoformat()
    written = []

    try:
        raw = fetch_raw("互动文本/翁法罗斯")
        lines = parse_interactive(raw)
        if lines:
            path = OUT / "amphoreus-interactive-texts.md"
            path.write_text(
                "# Amphoreus interactive text — inscriptions, notices and place descriptions\n\n"
                f"> Retrieved {today} from https://wiki.biligame.com/sr/"
                f"{urllib.parse.quote('互动文本/翁法罗斯')}\n"
                "> Verbatim in-game readable text, wiki markup stripped. The world's own flavour "
                "prose: what a visitor can read in Okhema and the other city-states.\n\n---\n\n"
                + "\n".join(lines) + "\n", encoding="utf-8")
            print(f"interactive text: {len(lines)} lines")
            written.append(path)
        time.sleep(2)
    except Exception as exc:
        print(f"interactive text failed: {type(exc).__name__}")

    chunks = [f"# Amphoreus messages — the Heirs' texts to the Trailblazer\n\n"
              f"> Retrieved {today} from the in-game message archive reproduced at "
              f"https://wiki.biligame.com/sr/短信/翁法罗斯\n"
              f"> Verbatim text messages. This is the register the world's letters should "
              f"imitate: short, unfinished, sent at a bad hour.\n\n---\n"]
    total = 0
    for title in MESSAGE_PAGES:
        name = title.split("/")[-1]
        try:
            time.sleep(1.5)
            raw = fetch_raw(title)
            messages = parse_messages(raw)
        except Exception as exc:
            chunks.append(f"\n## {name}\n\n*fetch failed: {type(exc).__name__}*\n")
            print(f"  {name}: failed ({type(exc).__name__})")
            continue
        total += len(messages)
        chunks.append(f"\n## {name}\n\n")
        chunks.extend(line + "\n" for line in messages)
        print(f"  {name}: {len(messages)} messages")
    path = OUT / "amphoreus-messages.md"
    if total:
        path.write_text("".join(chunks), encoding="utf-8")
        print(f"messages: {total} lines -> {path.name}")
        written.append(path)
    else:
        print("no messages fetched")
    return 0 if written else 1


if __name__ == "__main__":
    raise SystemExit(main())
