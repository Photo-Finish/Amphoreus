# -*- coding: utf-8 -*-
"""Verify which wiki pages are Amphoreus content, and which version they belong to.

    python tools/verify_amphoreus_sources.py "嗷呜嗷呜事务所" "「黄金迷境大饭店」" ...

Reads each page's wikitext (`action=raw`) and pulls the fields that decide provenance:

  * `任务地区` / `活动信息` region — is this Amphoreus (翁法罗斯) or somewhere else?
  * `所属版本` — the game version, so pre-4.0 material can be separated from later.
  * `描述` / `活动描述` — one line of what the event is.

The point is to stop attributing a Simulated Universe event, or a later-version event, to
Amphoreus by guesswork.
"""
from __future__ import annotations

import argparse
import re
import urllib.parse
import urllib.request

BASE = "https://wiki.biligame.com/sr/index.php?title={title}&action=raw"


def raw(title: str) -> str:
    url = BASE.format(title=urllib.parse.quote(title))
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read().decode("utf-8", "replace")


def field(text: str, name: str) -> str:
    match = re.search(r"\|\s*" + name + r"\s*=\s*(.*)", text)
    if not match:
        return ""
    value = match.group(1).strip()
    value = re.sub(r"<!--.*?-->", "", value).strip()
    value = re.sub(r"<br\s*/?>", " / ", value)
    value = re.sub(r"\[\[([^\]|]*\|)?([^\]]*)\]\]", r"\2", value)
    return value[:160]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("titles", nargs="+")
    args = parser.parse_args()
    print(f"{'page':34s} {'region':10s} {'type':10s} {'version':7s} amphoreus?")
    for title in args.titles:
        try:
            text = raw(title)
        except Exception as exc:
            print(f"{title:34s} FETCH FAILED {type(exc).__name__}")
            continue
        region = field(text, "任务地区") or field(text, "地区")
        kind = field(text, "任务类型") or ("版本活动" if "活动信息" in text else "")
        version = field(text, "所属版本")
        amph = "YES" if "翁法罗斯" in (region + text[:2000]) and "翁法罗斯" in text else "no"
        # a page that merely *mentions* Amphoreus in its requirements is not Amphoreus content
        if "翁法罗斯" in region:
            amph = "YES"
        elif kind == "活动任务" and "翁法罗斯" in text:
            amph = "YES"
        print(f"{title:34s} {region[:10]:10s} {kind[:10]:10s} {version[:7]:7s} {amph}")
        desc = field(text, "描述") or field(text, "活动描述")
        if desc:
            print(f"{'':34s} {desc[:120]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
