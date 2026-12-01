# -*- coding: utf-8 -*-
"""Save what can be saved about Genshin's anecdote system (B).

    python tools/fetch_genshin_anecdotes.py

Reachable source: kamigame's のんびり旅行記 guide (the Japanese name for the Anecdote
Chronicle / Travelers' Tales). It carries the thing we actually need for design study —
**who has which anecdote, and where they stand** — plus the system rules. It does NOT
carry the anecdote scripts themselves; those live behind sources that refuse us (Fandom
times out, Game8 returns 403), so this file records titles and rules and says so.

Writes:
    corpus/external/genshin-anecdotes/titles.json   [{character, region, title}]
    corpus/external/genshin-anecdotes/README.md     what this is, and its limits
    corpus/external/genshin-anecdotes/rules.md      the system summary sections
"""
from __future__ import annotations

import json
import re
import time
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "corpus" / "external" / "genshin-anecdotes"
URL = "https://kamigame.jp/genshin/page/353475432332413413.html"
UA = {"User-Agent": "Mozilla/5.0 (research; local sanctuary corpus)"}

# Region headings the guide uses, in page order.
REGIONS = ("モンド", "リーユエ", "イナズマ", "スメール", "フォンテーヌ", "ナタ",
           "スネージナヤ", "ナド・クライ")

NAME_THEN_TITLE = re.compile(r"([\u3040-\u30ff\u4e00-\u9fffA-Za-z・ー]{2,14})\s*【([^】]{1,40})】")


def get(url: str) -> str:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=45) as r:
        return r.read().decode("utf-8", "replace")


def flatten(html: str) -> str:
    text = re.sub(r"<script.*?</script>", " ", html, flags=re.S)
    text = re.sub(r"<style.*?</style>", " ", text, flags=re.S)
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text)


def section(text: str, heading: str, length: int = 2600) -> str:
    i = text.find(heading)
    if i < 0:
        return ""
    return text[i:i + length]


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    html = get(URL)
    text = flatten(html)
    print("page chars:", len(text))

    # region of each character entry: last region heading seen before it
    positions = []
    for m in NAME_THEN_TITLE.finditer(text):
        positions.append((m.start(), m.group(1).strip(), m.group(2).strip()))
    regions_at = []
    for name in REGIONS:
        for m in re.finditer(re.escape(name), text):
            regions_at.append((m.start(), name))
    regions_at.sort()

    rows = []
    for pos, char, title in positions:
        if char in ("原神",) or title in ("原神",):
            continue
        region = ""
        for rpos, rname in regions_at:
            if rpos < pos:
                region = rname
            else:
                break
        rows.append({"character": char, "title": title, "region": region})

    # dedupe, preserving order
    seen, uniq = set(), []
    for r in rows:
        key = (r["character"], r["title"])
        if key in seen:
            continue
        seen.add(key)
        uniq.append(r)

    (OUT / "titles.json").write_text(
        json.dumps(uniq, indent=1, ensure_ascii=False), encoding="utf-8")

    by_char = defaultdict(list)
    for r in uniq:
        by_char[r["character"]].append(r["title"])
    print(f"characters: {len(by_char)}, entries: {len(uniq)}")
    for char, titles in list(by_char.items())[:8]:
        print(f"  {char}: {len(titles)} -> {titles[:3]}")

    rules = []
    for head in ("## のんびり旅行記の仕様", "## のんびり旅行記の小ネタ",
                 "## のんびり旅行記のイベント内容", "のんびり旅行記の仕様まとめ"):
        seg = section(text, head.strip("# ").strip(), 1800)
        if seg:
            rules.append(f"### {head.strip('# ').strip()}\n\n{seg}\n")
    (OUT / "rules.md").write_text(
        "# Anecdote system — rules and miscellany (source: kamigame)\n\n"
        f"- source: {URL}\n- fetched: {time.strftime('%Y-%m-%d')}\n\n"
        + "\n".join(rules), encoding="utf-8")

    (OUT / "README.md").write_text(
        "# Genshin anecdotes (B) — what is saved here\n\n"
        f"- source: {URL}\n"
        f"- fetched: {time.strftime('%Y-%m-%d')}\n\n"
        f"`titles.json` holds **{len(uniq)} anecdote entries across {len(by_char)} "
        "characters**: character, anecdote title (Japanese), and the region heading the "
        "guide places them under. That is the design-relevant shape: who gets anecdotes, "
        "how many each, and which region they appear in.\n\n"
        "`rules.md` holds the guide's system sections (specs, miscellany, event content).\n\n"
        "**Not saved: the anecdote scripts.** The full dialogue of each anecdote is not "
        "on this page, and the sources that carry it refused this session (Fandom timed "
        "out, Game8 and Dot Esports returned 403, Baidu blocked). So B is studied here at "
        "the level of *title + character + place + count*, which is what the design "
        "questions need — not line-by-line prose.\n",
        encoding="utf-8")

    print("rules chars:", sum(len(r) for r in rules))
    print("written to", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
