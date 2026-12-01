# External corpora — what is here, where it came from, how to treat it

Research material for two studies. **None of it is loaded into the model or the knowledge
base automatically**; the operator decides what is ingested. The texts belong to HoYoverse
and their localisation teams; this directory is a local reference copy for study, not for
redistribution, and it is not served to visitors.

## `hsr-messages/` — A: the in-game phone

- **Source:** `starrailbuilds.com/messages/<id>` (a fan archive that preserves the message
  rows in source order: `System` / `NPC` / `Player`).
- **Fetched:** 2026-12-01 by `tools/fetch_hsr_messages.py --band 2018000 45`.
- **Contents:** Amphoreus-era conversations, one `.md` per thread, plus `index.json`.
  Rows are stored verbatim with the speaker and the row form (`Text`, `Sticker`, …).
- **Caveats:** English localisation only; `{NICKNAME}` and `{M#Mr.}{F#Miss}` gender
  placeholders are left as they appear; this is a **sample** of the band, not the complete
  phone.

## `genshin-anecdotes/` — B: the Anecdote Chronicle

- **Source:** `kamigame.jp` guide for のんびり旅行記 (the Japanese name of the Anecdote
  Chronicle / Travelers' Tales).
- **Contents:** `titles.json` (143 anecdotes across 68 characters: character, title,
  region), `rules.md` (the guide's system sections), `README.md` (what was saved and the
  sources that refused).
- **Caveats:** titles are Japanese; region attribution from that page is **not reliable**
  (the parser's region heuristic collapses to the first two headings). The anecdote
  **scripts are not present** — the sites carrying them (Fandom, Game8, Dot Esports, Baidu,
  HoYoLAB) all refused or were unreachable this session.

## Reproduce

```
python tools/fetch_hsr_messages.py --band 2018000 45      # A
python tools/fetch_genshin_anecdotes.py                    # B
python tools/analyse_message_style.py                      # A vs our chronicle
python tools/analyse_anecdotes.py                          # B taxonomy
```

The analyses are written up in `docs/STYLE-IN-GAME-MESSAGES.md` (A) and
`docs/ANECDOTE-DESIGN.md` (B).
