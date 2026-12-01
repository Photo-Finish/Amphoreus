# -*- coding: utf-8 -*-
"""Save the in-game phone messages (HSR) that speak in the register we need.

    python tools/fetch_hsr_messages.py --pages 6 --limit 30

Source: starrailbuilds.com message archive, which preserves the rows in source order
(System / NPC / Player). The index carries a JSON-LD ItemList of conversation ids, which
is far more stable than the rendered markup.

Threads are kept when their TRANSCRIPT mentions Amphoreus or its people/creatures, so the
corpus is the register we care about (short, casual, hedged, fond of the Trailblazer)
rather than the whole phone. Texts are stored verbatim under
`corpus/external/hsr-messages/`, each file carrying its own provenance line. Nothing here
is loaded into the model automatically: it is research material for style study.
"""
from __future__ import annotations

import argparse
import html as html_lib
import json
import re
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "corpus" / "external" / "hsr-messages"
BASE = "https://www.starrailbuilds.com"
UA = {"User-Agent": "Mozilla/5.0 (research; local sanctuary corpus)"}

# Generic words (trailblaze, dan heng, friend) appear in almost every thread, so a
# thread is kept only for an AMPHOREUS-SPECIFIC term. The first pass scored those
# generic words and kept thirty unrelated threads.
KEYS = (
    "amphoreus", "okhema", "chrysos", "chimera", "dromas", "kremnos",
    "castrum", "styxia", "aedes", "vortex", "flame-chase", "flame chase",
    "gold thread", "golden thread", "aglaea", "mydei", "castorice", "phainon",
    "tribbie", "cipher", "hyacine", "cerydra", "cyrene", "hysilens", "evernight",
    "anaxa", "nip haze", "flame chase", "heir of",
)

# Speaker markers come in several shapes: (Text), (Voice), (Sticker), (Image).
# Handling only Text/Voice made a sticker row swallow the following line.
ROW = re.compile(
    r"(System|NPC|Player)\s*\(([A-Za-z ]+)\)\s*:\s*(.*?)"
    r"(?=(?:System|NPC|Player)\s*\([A-Za-z ]+\)\s*:|$)",
    re.S,
)


def get(url: str) -> str:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=35) as r:
        return r.read().decode("utf-8", "replace")


def index_ids(pages: int) -> list[str]:
    ids: set[str] = set()
    for page in range(1, pages + 1):
        url = f"{BASE}/messages" if page == 1 else f"{BASE}/messages?page={page}"
        try:
            html = get(url)
        except Exception as exc:
            print(f"  index page {page}: {type(exc).__name__}")
            continue
        found = re.findall(r"/messages/(\d+)", html)
        ids.update(found)
        print(f"  index page {page}: +{len(set(found))} ({len(ids)} total)")
        time.sleep(0.6)
    return sorted(ids)


def parse_rows(html: str) -> list[dict]:
    """Rows are plain paragraphs: <p>NPC (Text): the line</p>.

    The first attempt matched speaker markers anywhere in the document and picked up a
    stray label, so 30 saved threads contained the literal word "Text" instead of their
    dialogue. Anchor on the paragraph.
    """
    rows = []
    for m in re.finditer(
        r"<p>\s*(System|NPC|Player)\s*\(([A-Za-z ]+)\):\s*(.*?)</p>", html, re.S):
        text = html_lib.unescape(re.sub(r"<[^>]+>", " ", m.group(3)))
        text = re.sub(r"\s+", " ", text).strip()
        if text:
            rows.append({"speaker": m.group(1),
                         "form": m.group(2).strip(),
                         "text": text})
    return rows


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pages", type=int, default=6)
    ap.add_argument("--limit", type=int, default=30)
    ap.add_argument("--all", action="store_true", help="keep every thread scanned")
    ap.add_argument("--band", nargs=2, type=int, metavar=("START", "COUNT"),
                    help="probe ids START, START+100, ... and keep every thread that has rows")
    args = ap.parse_args()

    OUT.mkdir(parents=True, exist_ok=True)
    if args.band:
        start, count = args.band
        ids = [str(start + i * 100) for i in range(count)]
        print(f"probing {len(ids)} ids from {start}")
    else:
        ids = index_ids(args.pages)
        print(f"{len(ids)} conversation ids")

    index, kept, scanned = [], 0, 0
    for cid in ids:
        if kept >= args.limit:
            break
        url = f"{BASE}/messages/{cid}"
        try:
            html = get(url)
        except Exception as exc:
            print(f"  {cid}: {type(exc).__name__}")
            continue
        scanned += 1
        rows = parse_rows(html)
        if not rows:
            time.sleep(0.8)
            continue
        blob = " ".join(r["text"] for r in rows).lower()
        score = sum(1 for k in KEYS if k in blob)
        if not (args.all or args.band or score > 0):
            if scanned % 20 == 0:
                print(f"  scanned {scanned}, kept {kept}")
            time.sleep(0.8)
            continue

        head = [
            f"# HSR message conversation {cid}",
            "",
            f"- source: {url}",
            f"- fetched: {time.strftime('%Y-%m-%d')}",
            f"- rows: {len(rows)}",
            f"- amphoreus_score: {score}",
            "",
            "## Transcript",
            "",
        ]
        lines = [f"**{r['speaker']}** ({r.get('form','Text')}): {r['text']}"
                 for r in rows]
        (OUT / f"{cid}.md").write_text("\n".join(head + lines) + "\n", encoding="utf-8")
        index.append({"id": cid, "rows": len(rows), "score": score,
                      "file": f"{cid}.md"})
        kept += 1
        print(f"  kept {cid} ({len(rows)} rows, score {score})")
        time.sleep(0.8)

    (OUT / "index.json").write_text(
        json.dumps(index, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"\nscanned {scanned}, kept {kept} -> {OUT}")
    return 0 if kept else 1


if __name__ == "__main__":
    raise SystemExit(main())
