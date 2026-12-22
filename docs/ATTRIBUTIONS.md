# Attributions

Project Amphoreus is an **unofficial, non-commercial fan project** based on
*Honkai: Star Rail* (© HoYoverse / COGNOSPHERE Pte. Ltd.). It is not affiliated
with or endorsed by HoYoverse. This page credits every third-party source used.

## Game content

| Content | Source | License |
|---|---|---|
| Canon dialogue, story, lore (`databank/`, per-Heir `personal-memories.md`, the persona cards derived from it) | *Honkai: Star Rail* in-game text | © HoYoverse / COGNOSPHERE Pte. Ltd. — fan use, non-commercial |
| Official character art (`assets/heirs/`, `assets/avatars/`) | HSR wiki (wiki.biligame.com/sr), official in-game icons | © HoYoverse — fan use, non-commercial |
| Amphoreus area artwork (`assets/galgame/`) | honkai-star-rail.fandom.com — the *Honkai: Star Rail* wiki (Fandom) | © HoYoverse artwork; wiki page content CC BY-SA 3.0 |
| Amphoreus wiki lore dump (`databank/wiki/`) | honkai-star-rail.fandom.com — the *Honkai: Star Rail* wiki (Fandom), MediaWiki API | CC BY-SA 3.0 — attribution: *Honkai: Star Rail Wiki* (Fandom) |

## Open-source models (not distributed in this repo — see `docs/DOWNLOADS.md`)

| Model | Owner / upstream |
|---|---|
| `gemma4:e4b` | Google (Gemma, `ollama pull`) — voice, Keeper, eyes |
| `gemma3n` | Google (Gemma 3n, `ollama pull`) — ears |
| `faster-whisper-base` | Systran (Whisper, OpenAI) |

The earlier models (`gemma3:27b`, `deepseek-r1-distill:32b/:14b`, `qwen2.5:14b-instruct`,
`qwen2.5-omni`, `qwen2.5vl:7b`, `qwen3-vl:8b`) were removed on 2026-12-04 to fit the 8 GB VRAM and
the disk; they are recorded in `docs/DOWNLOADS.md` and `CHANGELOG.md`.

## Original work

The sanctuary design, the character prompt engineering, the world engine, the
UI, `docs/IMPLEMENTATION.md`, `docs/TEACHING.md`, `PHILOSOPHY.md` and the
written documentation are original works of the Project Amphoreus contributors
(MITNC-1.0 — the MIT + NO CLAUDE License — for the code; see `LICENSE`).

---

*The Heirs, the Titans, Amphoreus and all related characters and locations are
© HoYoverse. This project exists as a loving tribute and is not affiliated with
or endorsed by HoYoverse.*
