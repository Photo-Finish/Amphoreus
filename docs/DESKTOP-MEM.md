# The Mem window and the Monitor — a desktop presence for the world

Two windows, in the spirit of BOINC Manager's two views: a **Simple View** that lives on the
desktop as the creature **Mem**, and an **Advanced View** for everything else.

## Why Mem

Mem is the small pink creature who acts as a stage for Cyrene. She is the right thing to
have on the desktop: not an icon, not a graph, but somebody who is *there*. Her mood is the
world's mood — when the engine stops, she curls up and sleeps.

## What is on screen

```
        ┌──────────────┐   ┌────────────────────────────┐
        │              │   │ Membrance · W1 D1          │
        │      Mem     │   │ Curtain-Fall · in 142 min  │
        │   (pet)      │   │ CPU ▓▓▓░░░░░ 31%          │
        │              │   │ GPU ▓▓░░░░░░ 22%          │
        └──────────────┘   │ RAM ▓▓▓▓▓░░░ 54%          │
                           │ ● world running · gemma4   │
                           └────────────────────────────┘
```

The card is a separate always-on-top window that follows Mem. It carries the three usage
percentages, the in-world calendar and period, the next period countdown, and the world
state dot. That is the whole Simple View.

## Interactions

| where | action | result |
|---|---|---|
| Mem | left-drag | move her; the card follows and the position is remembered |
| Mem | left-click | a small reaction (she perks up) |
| Mem | right-click | menu: Advanced monitor, Start/Stop world, auto-heal, low power, hide to tray, quit |
| Mem | double-click | open the Advanced monitor |
| tray icon | left-click | show Mem again |
| tray icon | right-click | same menu, plus "Quit (stops the world)" |
| card | click the state dot | toggle the world (start when stopped, stop when running) |

**Closing**: Mem's card and window have no close button — she is a pet. The Advanced monitor
closes with its own × and the app keeps running in the tray. Only **Quit (stops the world)**
in either right-click menu or the tray ends the program, and it requests a graceful engine
stop first, so the world's rest marker is written.

## The advanced monitor

One window, five sections, refreshed every two seconds:

1. **World** — clock line, period, countdown to the next period, engine pid and liveness,
   chronicle rows, the last chronicle timestamp, engine uptime.
2. **Performance** — CPU %, RAM used/total, GPU utilisation and VRAM via `nvidia-smi`, and
   the Ollama-resident models with their total size, VRAM share and context length.
3. **Supervisor** — auto-heal on/off, check interval, the last verdict and when it will run
   again, plus *Check now*, *Start world*, *Stop world*, *Restart world*.
4. **Controls** — low power, senses mode, autostart state, and the folder buttons.
5. **Log** — the tail of `world_runtime/engine_run.log` and of the pet's own log.

## The supervisor

Every **30 s** the pet takes a snapshot and decides, in this order:

1. the engine is alive → **nothing** (but if it has not written a chronicle row for 26 h,
   the verdict is *restart*, because a hung engine is worse than a stopped one);
2. another writer owns the chronicle (a backfill) → **nothing**; never a second writer;
3. Ollama is down → **start Ollama**, then the world;
4. the engine is down → **start the world**.

A 5-minute cooldown between attempts stops a broken start from becoming a loop; every
attempt and its reason go to `world_runtime/pet.log`. Auto-heal is on by default and is one
toggle away in both menus.

## Files

```
src/desktop/art.py         Mem's frames, drawn procedurally (no external art needed)
src/desktop/status.py      one snapshot of everything (world, Ollama, CPU/GPU/RAM)
src/desktop/supervisor.py  the decision and the start/stop actions
src/desktop/tray.py        the tray icon and its menu (win32)
src/desktop/app.py         the two windows and the wiring
tools/start_pet.ps1        launch without a console window
```

State the pet remembers lives in `world_runtime/pet_state.json` (position, auto-heal).
Frames are cached in `world_runtime/mem_frames/` and rebuilt if missing.
