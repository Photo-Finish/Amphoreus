# In-game event material — verified provenance, and what was missing

> Second pass, 2026-12-05. The first pass mixed a Simulated Universe event into the Amphoreus
> material and left two empty files behind. This records the correction and the verification
> method, and what the databank now holds.

## The verification method

`tools/verify_amphoreus_sources.py` reads each candidate page's **wikitext** (`action=raw`) and
prints the fields that decide provenance:

- `任务地区` — the region. Only `翁法罗斯` (Amphoreus) qualifies.
- `任务类型` / `活动信息` — event vs. main story vs. adventure vignette vs. game mode.
- `所属版本` — the version, so pre-4.0 (3.x) can be separated from 4.x.

`tools/build_amphoreus_catalogue.py` then writes the catalogue from those fields, with no
hand-typed version numbers. Pages examined and excluded are listed with the reason.

## What was wrong in the first pass

| item | mistake | correction |
|---|---|---|
| `奇美拉辩工作` (3.8) | filed as an Amphoreus event | **Simulated Universe**, no region field, not Amphoreus — moved to `non-amphoreus-simulated-universe.md` |
| `乐园漫记` (3.8) | included as Amphoreus event material | same — Simulated Universe game mode |
| chimera personality lines | attributed to no event | source is the **operator's screenshots**; the attribution to `嗷呜嗷呜事务所` (3.1) is **inference**, and is now labelled as such |
| `chimera-work-virtues.md`, `restaurant-pie-dialogue.md` | BBS pages saved as 400-byte shells (client-rendered, no content) | deleted |
| restaurant outline | version unstated | verified as a **3.5 版本活动**, requirement text names 翁法罗斯 |

## What the databank now holds

| file | contents |
|---|---|
| `amphoreus-events-pre-4.0.md` | **10 verified Amphoreus entries, all 3.x**: 3.0 地宫迷踪, 我曾在阿卡迪亚, 翁法罗斯纪事, 落木逐火英雄纪 (main story); 3.1 嗷呜嗷呜事务所, 常有别离时; 3.2 豹豹碰碰大作战; 3.5 「黄金迷境大饭店」; 3.7 《如我所书》; 3.8 余晖残卷. Each with region, type, version, description and source. |
| `amphoreus-messages.md` | **683 text messages from 11 Heirs** (万敌 69, 缇宝 102, 昔涟 54, 风堇 66, 白厄 113, 遐蝶 79, 赛飞儿 76, 那刻夏 58, 海瑟音 55, 刻律德菈 68, 阿格莱雅 88, 长夜月 14, 小昔涟 12), verbatim, with provenance. The register the world's letters should imitate. |
| `amphoreus-interactive-texts.md` | 101 lines of readable inscriptions, notices and place descriptions (Okhema's 启目集, the marriage tree, the Cloudstone palace…). |
| `chimera-and-restaurant-2026-12-05.md` | the screenshot lines (5 chimera personalities, 4 Cipher/Anaxa banter), with corrected attribution and the restaurant's five sub-stories. |
| `golden-realm-restaurant.md` | the restaurant's mission outline, annotated with its verified version. |
| `non-amphoreus-simulated-universe.md` | the Simulated Universe material, clearly labelled **NOT Amphoreus** and kept only as a register reference. |

## What was omitted before and is now present

- **The Heirs' actual text messages** — the single most relevant material for the world's letters,
  and it was absent. 683 messages, now logged.
- **The world's interactive text** — inscriptions and place descriptions, absent, now logged.
- **Four Amphoreus events** beyond the chimera event and the restaurant: 地宫迷踪 (3.0),
  豹豹碰碰大作战 (3.2), 余晖残卷 (3.8), and the 3.0/3.1 adventure vignettes (翁法罗斯纪事,
  我曾在阿卡迪亚, 常有别离时) plus 《如我所书》 (3.7).

## How it is wired

- **Letters**: `voice.letter_prompt()` now includes `MESSAGE_EXAMPLES` — three lines in the
  measured message register (short, unfinished, no greeting, sent at a bad hour), drawn from the
  logged corpus rather than invented.
- **Anecdotes**: the `tone: "light"` path keeps the comedy rules and the chimera/Cipher examples
  for light scenes only; ordinary scenes are unaffected by test.
- The event catalogue does not generate anything; it is reference and provenance.

## Limits

- The wiki publishes event **summaries**, not event dialogue, for the gameplay events (the pages
  are series templates). Verbatim event dialogue exists only in the operator's screenshots.
- Two message pages (万敌, 缇宝) and the interactive-text page needed retries because the wiki
  throttles bursts with HTTP 567; they were retrieved on the retry, so the corpus is complete for
  the thirteen listed Heirs.
- Post-4.0 events (银河信号漫游 4.2, 真「芯」为你 4.6) and Penacony's 旧瓶新友 (3.5) were examined
  and excluded by region, as instructed.

## Tests

`tools/test_event_material.py` (24 checks): the catalogue is Amphoreus-only and 3.x; the
Simulated Universe material is filed apart and labelled; the screenshots' source and the
inference are stated; the message and interactive-text corpora exist with provenance; letters are
taught the message register; light scenes carry the comedy rules and ordinary scenes do not.
