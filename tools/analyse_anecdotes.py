# -*- coding: utf-8 -*-
"""What kinds of events does Genshin's anecdote set actually contain?

    python tools/analyse_anecdotes.py

Reads corpus/external/genshin-anecdotes/titles.json (character, title, region) and groups
the titles by theme with Japanese keyword sets, so the design question "what events can
there be?" is answered by the corpus rather than by memory. Prints counts and examples.
"""
from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TITLES = ROOT / "corpus" / "external" / "genshin-anecdotes" / "titles.json"

# Theme -> keywords that appear in the anecdote titles.
THEMES = {
    "greeting / first meeting": ("こんにちは", "はじめまして", "再会", "ようこそ", "挨拶"),
    "work & duty": ("執務", "仕事", "任務", "見回り", "巡回", "警備", "稽古", "訓練",
                    "打ち合わせ", "会議", "書類", "依頼", "報告"),
    "food & drink": ("料理", "酒", "食事", "茶", "菓子", "パン", "スープ", "味", "食べ"),
    "animals & creatures": ("猫", "犬", "鳥", "スライム", "獣", "虫", "魚", "ペット",
                            "イネファ", "ドラゴン"),
    "combat / training": ("剣", "狩", "戦", "訓練", "修行", "技", "鍛", "弓", "勝負"),
    "mishap / comedy": ("失敗", "困", "大変", "うっかり", "びっくり", "驚", "怒", "悪かった",
                        "遅刻", "寝坊", "忘れ"),
    "memory / past": ("思い出", "昔", "記憶", "過去", "面影", "なつかし"),
    "place & scenery": ("町", "城", "港", "森", "山", "海", "空", "庭", "祭", "夜"),
    "people & relations": ("仲間", "友", "家族", "師", "弟子", "恋", "手紙", "約束"),
    "rest & leisure": ("休み", "休日", "暇", "散歩", "昼寝", "遊", "音楽", "歌", "本"),
    "trade & money": ("値段", "定価", "商", "売", "買", "報酬", "給料", "金"),
}

JP = re.compile(r"[\u3040-\u30ff\u4e00-\u9fff]")


def theme_of(title: str) -> str:
    for theme, keys in THEMES.items():
        if any(k in title for k in keys):
            return theme
    return "other"


def main() -> int:
    rows = json.loads(TITLES.read_text(encoding="utf-8"))
    print(f"entries: {len(rows)}  characters: {len({r['character'] for r in rows})}")

    per_char = Counter(r["character"] for r in rows)
    dist = Counter(per_char.values())
    print("\nentries per character (count of characters):")
    for n in sorted(dist):
        print(f"  {n} anecdote(s): {dist[n]} characters")
    print("\ntop characters:", ", ".join(f"{c}({n})" for c, n in per_char.most_common(8)))

    themes = Counter(theme_of(r["title"]) for r in rows)
    print("\nthemes across titles:")
    for t, n in themes.most_common():
        print(f"  {n:3d}  {t}")

    by_theme = defaultdict(list)
    for r in rows:
        by_theme[theme_of(r["title"])].append(r["title"])
    print("\nexamples per theme:")
    for t, _ in themes.most_common():
        print(f"  {t:26s} {by_theme[t][:5]}")

    regions = Counter(r.get("region") or "?" for r in rows)
    print("\nregions:", dict(regions.most_common()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
