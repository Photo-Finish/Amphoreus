# The Mem window and the Monitor — a desktop presence for the world

Two windows, in the spirit of BOINC Manager's two views: a **Simple View** that lives on the
desktop as the creature **Mem**, and an **Advanced View** for everything else.

## Mem's look

Mem is **迷迷** in the game: a pink, furry creature with **wing-shaped ears**, **star-glitter
blue eyes**, a gem held in her paws and a big bushy tail — the game's own text calls her
"粉色小狗", a pink little dog, and "会飞的粉色奇兽", a flying pink beast.

The desktop pet therefore uses **official art**: `assets/pet/mem_official/mem.png`, the
render kept locally (the source is cited in `CHANGELOG.md`; it is **not committed**, so the
repository does not redistribute game art). Everything else is a transform of that one image
— a bob, a hop, a tilt, a dimming — so she moves without pretending to have frames nobody
has drawn. If the file is missing, a clearly-marked stand-in is drawn instead and the pet
still runs.

Two desktop rules are enforced in the art: **no drop shadow**, and **no semi-transparent
fringe** — the window is drawn with a colour key, so alpha is thresholded to 0/255 and the
image is cropped to her silhouette (no empty margin).

## What is on screen

```
      ┌─────┐  ┌─────────────────────────┐
      │     │  │ Membrance · Week 1 Day 2│
      │ Mem │  │ next period 2h 07m      │
      │     │  │ CPU 2%   RAM 43%        │
      └─────┘  │ nGPU 0% 0.4/8.0G · iGPU 2.0G │
               │ ● running · gemma4      │
               └─────────────────────────┘
```

The card is deliberately **concise and number-only**: no bars, five short lines, 7 pt. It
carries the in-world calendar, the countdown to the next period, CPU and RAM, **both GPUs
with their VRAM** (the discrete card with utilisation and used/total, the integrated one as
shared memory), and the world state with the resident model. Mem herself is 97×137 px.

## Interactions

| where | action | result |
|---|---|---|
| Mem | left-drag | move her; the card follows and the position is remembered |
| Mem | left-click | a small reaction (she perks up) |
| Mem | right-click | menu: Advanced monitor, Start/Stop world, auto-heal, low power, hide to tray, quit |
| Mem | double-click | open the Advanced monitor |
| tray icon | left-click | show Mem again |
| tray icon | right-click | same menu, plus "Quit (stops the world)" |
| card | click the state line | toggle the world (start when stopped, stop when running) |

**Closing**: Mem has no close button. The Advanced monitor closes with its own × and the app
keeps running in the tray. Only **Quit (stops the world)** in either right-click menu or the
tray ends the program, and it requests a graceful engine stop first.

## The advanced monitor

One window, five sections, refreshed every two seconds:

1. **World** — clock line, period, countdown, engine pid and liveness, chronicle rows, last
   chronicle timestamp, engine uptime, obstructions.
2. **Performance** — CPU, RAM, and a block per graphics device: the discrete card with
   utilisation, VRAM used/total and temperature, the integrated card with its shared memory;
   then the Ollama-resident models with total size and VRAM/CPU split.
3. **Supervisor** — auto-heal on/off, check interval, the last verdict, and *Check now*,
   *Start world*, *Stop world*, *Restart*.
4. **Controls** — low power, senses mode, autostart state, open the world folder.
5. **Log** — the tail of the engine log and the pet's own log.

## The supervisor

Every **30 s** the pet takes a snapshot and decides, in this order:

1. the engine is alive → **nothing** (but if it has not written a chronicle row for 26 h,
   the verdict is *restart*, because a hung engine is worse than a stopped one);
2. another writer owns the chronicle (a backfill) → **nothing**; never a second writer;
3. Ollama is down → **start Ollama**, then the world;
4. the engine is down → **start the world**.

A 5-minute cooldown between attempts stops a broken start from becoming a loop; every
attempt and its reason go to `world_runtime/pet.log`. Auto-heal is on by default.

## Files

```
src/desktop/art.py         Mem's frames from the official render (or a stand-in)
src/desktop/status.py      one snapshot: world, Ollama, CPU/RAM, dGPU + iGPU
src/desktop/supervisor.py  the decision and the start/stop actions
src/desktop/tray.py        the tray icon and its menu
src/desktop/app.py         the two windows and the wiring
tools/start_pet.ps1        launch without a console window
```

State the pet remembers lives in `world_runtime/pet_state.json` (position, auto-heal).
Frames are cached in `world_runtime/mem_frames/` and rebuilt if missing.
