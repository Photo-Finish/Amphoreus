# Session handoff — 2026-12-04

Written so the next session can pick up without re-deriving anything. The world was booted,
given a desktop presence, audited, and given a sky; this file records **what was asked, what
was done, and what is still open**.

## The dialogue, in order

| # | request (as asked) | what happened | commit |
|---|---|---|---|
| 1 | *"Boot the world, and align with calendar."* | engine started with `--catch-up`; clock equals the GMT+8 overlay; `--catch-up` was silently losing days, fixed against the chronicle timestamp. | `b7b6c94` |
| 2 | *"Set an autoboot … a switch to turn to low-power … generate the lores up to date."* | per-user Startup VBS (no admin), low-power switch with battery auto-on, `world_guard.py` so a second writer can never start; the 28-day gap filled with `AMP_BACKFILL_QUIET=1` (10 min/day → 1.4). | `cff10cc`, `2a44350` |
| 3 | *"Can the models be updated? What are suitable up-to-date models?"* | measured hardware and the live split (qwen2.5:14b loaded 10.03 GB, 6.25 in VRAM); recommended the newer families and the memory numbers before pulling anything. | — |
| 4 | *"What of the new techs can be applied here?"* | audit of quantisation, flash attention, KV quant, MoE, iGPU: the first three were already on; the rest were documented as inapplicable or unavailable. | — |
| 5 | *"Update Ollama … redo the model recommendation."* | release notes scanned 0.34 → 0.40; the iGPU/Vulkan fixes identified as the only ones that matter here. | — |
| 6 | *"Do as you recommend. You may need to uninstall models for space."* | the install was blocked by ~60 KB/s egress; the store was moved off a full D:; Gemma 4 client support (sampling profile + thought-channel stripping) landed anyway. | `1e73205` |
| 7 | *"Try Chinese mirrors (established universities)."* | checked USTC / NJU / TUNA / SJTU / GitHub proxies — no Ollama mirror exists, proxies were slower. The real fix was `OLLAMA_MAX_TRANSFER_STREAMS=1`, after which `qwen3:8b` pulled in 2.6 min and `gemma4:e4b` in 8.9. | `3cf93cd` |
| 8 | *"Where are the models stored currently?"* | answered: the user-profile store, after the move off the full disk. | — |
| 9 | *"Move the models back to D."* | removed unused models to make it fit, moved 32.5 GB back, launcher default restored, and every reference to a deleted model swept. | `5d152a8` |
| 10 | *"Delete unused models and only keep models that are needed … tell me where they are stored."* | only `gemma4:e4b` and `gemma3n` remain (13.16 GB); the voice chain, senses modes, `AMP_VISION_FALLBACK`, doctor and tool defaults were swept so nothing names a deleted model. | `2f5b722` |
| 11 | *"A desktop pet Mem … two interfaces … monitor, supervisor, tray."* | Mem (transparent, always-on top, draggable) + Monitor (World / Performance / Supervisor / Controls / Log), tray, single-instance lock, supervisor every 30 s with auto-heal and a 5-minute cooldown; autostart launches her too. | `7058fde` |
| 12 | *"Check the art against official art … GPU split … no bars … concise card … remove shades."* | Mem is 迷迷 — wing ears, star-glitter eyes, gem, bushy tail; official render (萌娘百科, kept local and git-ignored) replaces the stand-in; no shadow, no fringe, cropped; card is five number-only lines; `nGPU` and `iGPU` reported with VRAM. | `ef51cd9` |
| 13 | *"Confirm whether the performance readings are correct and validated. If not, fix."* | cross-checked every number: CPU/RAM/dGPU/uptime/chronicle matched independent tools; per-model memory lied (400 MB for a 6.58 GB model — Ollama counts only its own allocation), the period was a raw index, and the iGPU vanished from an uninitialised COM thread. All three fixed, plus `status.validate()`. | `4cb6cd1` |
| 14 | *"Wire Amphorean astronomical wonders … complete event list … omissions report … controls in Mem's menu … schedule in the monitor."* | nine canon-grounded events with citations and certainty, a click-through per-pixel-alpha overlay, generated effects, menu controls and a Sky tab; omissions report in `docs/ASTRONOMY.md`; nothing invented. | `d30071f` |
| 15 | *"Update the changelog and the agent dialogue log in this session."* | this file, and the session's changelog entries grouped under dated headings. | (this commit) |

## Where the code is

- `HEAD` at handoff: `d30071f` (plus this documentation commit) on `main`.
- Working tree clean apart from the official art, which is deliberately untracked
  (`assets/pet/mem_official/`, listed in `.gitignore`) because it is game art.

## What is running

| Process | What | Note |
|---|---|---|
| world engine | `python -m src.world.world_engine --interval 900 --model gemma4:e4b --catch-up` | starts at logon via the Startup VBS; sleeps to each period boundary |
| Mem | `pythonw -m src.desktop.app` | tray icon; closing hides, only *Quit (stops the world)* ends it |
| Ollama | **0.40.19**, store at `D:\Workspace\Amphoreus\models\ollama` | `OLLAMA_MAX_TRANSFER_STREAMS=1`, flash attention, `q8_0` KV, ctx 8192 |

Models (13.16 GB): `gemma4:e4b` (voice, engine, eyes) and `gemma3n` (ears).

## State of the suites

`python tools/run_all_tests.py` → **2438 passed, 0 failed across 40 suites**
(`test_sanctuary_live` needs ~22 min; the per-suite cap is now 30 min).

## Open items

1. **The full voice gate is still owed.** `gemma4:e4b` passed a five-case subset (style 88);
   the thirteen-Heir run is the decisive one. `tools/test_dialogue_style.py --report`.
2. **Ollama's installer is downloaded and installed (0.40.19)**; no further action.
3. **The moons and the crimson omen carry inferred timing** — canon phenomena, no canon date.
   They are labelled as such everywhere and can be re-timed if the databank later says more.
4. **Disk**: D: is the model store; C: holds the user profile. Watch D: before pulls.
5. **Mem's tray menu** is the only way to stop everything; the Startup VBS restores both at
   logon.

## Later in the same session (dialogue log, part two)

| # | request | outcome | commit |
|---|---|---|---|
| 16 | *"More interactive features of Mem … not only love hearts"* | hold-to-pet, double-click hop, greeting, glances, waking, persistent bond — later trimmed again per request 24. | `e27fb69` |
| 17 | *"Automatically examine the position of Mem … shift the text when near the border"* | `layout.place()`: clamp Mem, card right, **flip left at the right border**, clamp vertically; nine checks. | `82b6430` |
| 18 | *"Mem should be as the calendar suggests (sleeping at 幕匿时)"* | `PERIOD_BEHAVIOUR`: Entry stretches, Lucid watches, Action hops, Parting watches the road, Curtain-Fall sleeps. | `7f55ea8` |
| 19 | *"Generate different pictures for different status"* | no local generator existed; SD-Turbo installed (cu126) and **generation failed** on sm_120; CPU fallback hung. Open. | `ed42317` |
| 20 | *"Textbox backdrop should follow ambient colour"* | `ambience.py`: sample the desktop, pick a light/dark palette, then acrylic → **invisible on white**, so acrylic dropped and a rim added. | `e3a8e31`, `6d37f3e` |
| 21 | *"Fullscreen browser … Mem still pops up"* | priority via `SHQueryUserNotificationState`, not a foreground-rect compare (which also matched maximised windows). | `e3a8e31` |
| 22 | *"I need it to be just like frosted glass"* | `frost.py`: layered window, real backdrop blur and tint; this is the version that reads as glass. | `6167c63` |
| 23 | *"Textbox should be with Mem … stutter, displacement, abrupt absence"* | card re-renders only on change, glass capture throttled, placement against the real window rect. | `556df88` |
| 24 | *"Delete all user-interactive Mem movements other than dragging, right-click, tray"* | pat, stroke, hold, hop, greeting, glances removed; drag stutter traced to the 1 s sampler on the UI thread. | `62ba5b1` |
| 25 | *"Stutter still occurs for the chatbox"* | the glass render is skipped while dragging: 0 renders in a 40-step drag, 1 on release. | `b6ed0a8` |
| 26 | *"Still no good" (card drifted away)* | the card is no longer carried: it hides on grab and is re-attached where Mem lands (verified pet 2407,1235 / card 2180,1249). | `b3fa775` |

**Open items at handoff.** Generated expressions need the cu128 PyTorch wheel (cu126 has no
sm_120 kernels); the card's line-height and glass quality are accepted; the iGPU is shown only
in the Monitor.
