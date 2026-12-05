# -*- coding: utf-8 -*-
"""Fetch an in-game event page and log its dialogue into the databank.

    python tools/fetch_event_text.py URL [URL ...] --slug golden-realm-restaurant

Pages on `wiki.biligame.com` and `bbs.mihoyo.com` are MediaWiki/BBS articles whose dialogue sits
in the article body. This strips the navigation and scripts, keeps the prose lines, and writes a
markdown file under `databank/missions/events/` with the source URL and retrieval date — so the
provenance travels with the text (the project's rule: official text first, and always attributed).
"""
from __future__ import annotations

import argparse
import datetime as dt
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "databank" / "missions" / "events"

NOISE = (
    "刷新页面", "javascript", "编辑", "WIKI功能", "收藏", "推荐给朋友", "Ctrl+D",
    "window.RLQ", "$(function", "mw.loader", "ResourceLoader", "加载模块",
    "关于本站", "系统相关", "角色图鉴", "光锥图鉴", "遗器图鉴", "敌人一览", "成就图鉴",
    "模拟宇宙", "差分宇宙", "货币战争", "任务", "道具", "材料一览", "地图", "常用链接",
)


def fetch(url: str) -> str:
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0)"})
    with urllib.request.urlopen(request, timeout=90) as response:
        return response.read().decode("utf-8", "replace")


def body_lines(html: str) -> list[str]:
    match = re.search(r'<div class="mw-parser-output">(.*?)<div class="printfooter', html, re.S)
    body = match.group(1) if match else html
    body = re.sub(r"<script.*?</script>|<style.*?</style>", " ", body, flags=re.S)
    body = re.sub(r"<br\s*/?>", "\n", body)
    body = re.sub(r"</(p|div|li|h\d|tr|td)>", "\n", body)
    body = re.sub(r"<[^>]+>", "", body)
    body = body.replace("&nbsp;", " ").replace("&amp;", "&").replace("&quot;", '"')
    body = re.sub(r"&#(\d+);", lambda m: chr(int(m.group(1))), body)
    lines = []
    for raw in body.splitlines():
        line = re.sub(r"\s+", " ", raw).strip()
        if not line or len(line) < 3:
            continue
        if any(noise in line for noise in NOISE):
            continue
        lines.append(line)
    return lines


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("urls", nargs="+")
    parser.add_argument("--slug", required=True)
    parser.add_argument("--title", default="")
    args = parser.parse_args()

    OUT.mkdir(parents=True, exist_ok=True)
    chunks = [f"# {args.title or args.slug}\n",
              f"> Retrieved {dt.date.today().isoformat()} from:\n"]
    for url in args.urls:
        chunks.append(f"> - {url}\n")
    chunks.append("\n> Verbatim in-game text as published by the source; navigation and scripts "
                  "removed. Used as a voice and event reference for anecdotes.\n\n---\n")
    for url in args.urls:
        try:
            html = fetch(url)
        except Exception as exc:
            chunks.append(f"\n## {url}\n\n*Could not fetch: {type(exc).__name__}: {exc}*\n")
            continue
        lines = body_lines(html)
        chunks.append(f"\n## Source: {url}\n\n")
        chunks.extend(line + "\n" for line in lines)
        print(f"{url}: {len(lines)} lines")
    path = OUT / f"{args.slug}.md"
    path.write_text("".join(chunks), encoding="utf-8")
    print("wrote", path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
