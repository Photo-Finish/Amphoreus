# The Mem window and the Monitor — a desktop presence for the world

Two windows: a **simple view** that lives on the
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

## Are the numbers real? (validated 2026-12-04)

Every reading was cross-checked against an independent source, and three were wrong:

| reading | our value | independent source | verdict |
|---|---|---|---|
| CPU | 8.7 % | `psutil.cpu_percent(0.5s)` 8.0 %, `\Processor(_Total)` (two-sample) | **ok** |
| RAM | 14.1 / 31.4 GB | WMI `TotalVisibleMemorySize` − `FreePhysicalMemory` = 14.2 / 31.4 | **ok** |
| nGPU util / VRAM | 0 % / 349 MB | `nvidia-smi` = 0 % / 349 MB | **ok** |
| nGPU temperature | 50 °C | `nvidia-smi` 50.81 °C | **ok (truncated to int)** |
| iGPU memory | 2.0 GB | `Win32_VideoController.AdapterRAM` = 2047 MB | **ok, but it is *dedicated*, not a total** |
| per-model memory | 0.4 GB | weights are 6.58 GB on disk; `nvidia-smi` shows ~5 GB in VRAM | **wrong — fixed** |
| world period | `0` | `WorldClock.period_name` = "Entry Hour" (the index is 0-based) | **misleading — fixed** |
| engine uptime | 361 s | `psutil.Process(pid).create_time()` 361 s | **ok** |
| chronicle rows | 5608 | line count of `chronicle.jsonl` | **ok** |

**Why per-model memory was wrong.** Ollama's `/api/ps` `size` counts only its own allocation
(KV cache + buffers). The weights are memory-mapped, so a 6.58 GB model reports 400 MB. The
monitor now shows both halves — `6.58 GB weights + 0.40 GB runtime — 100 % on GPU` — with
the weight size from `/api/tags` and the GPU share from `size_vram / size`.

**Why the iGPU kept disappearing.** Adapter enumeration ran through in-process COM on a
worker thread without per-thread initialisation; it failed silently and cached an empty list.
It now tries in-process COM first, falls back to a bounded PowerShell query, runs on a
background thread (never the Tk thread), and persists the last good answer to
`world_runtime/gpu_cache.json` — so a slow probe can never empty the card again.

**Self-check.** `status.validate()` checks every snapshot (cpu 0–100, ram used ≤ total,
vram used ≤ total, util 0–100, a model with weights known, gpu fraction 0–1) and the Monitor
prints `readings ok` or the list of problems. The pet also draws its windows **before** the
first probe, so a slow WMI or `nvidia-smi` can no longer delay it.

## Mem's interactions (2026-12-04)

| gesture | what happens | state |
|---|---|---|
| left-click | a pat: she perks up; the reaction mark is a spark | `happy` for 1.4 s |
| pointer passed slowly across her | a stroke: she leans in; the mark is hearts | `happy` for 2.2 s |
| four fast pats | she is annoyed; the mark is a puff | `annoyed` for 1.6 s |
| nothing, world down | she curls up | `sleep` |
| nothing, Curtain-Fall Hour | she is drowsy | `sleep` |
| nothing, other periods | routine: waking / curious / lively / calm | `idle` |

Expressions come from **whole-sprite transforms** (tilt, hop, dim) plus generated reaction
marks — not from cutting her into parts. A decomposition trial was run before deciding:
splitting the render at the neck and rotating the head produced a visible seam, a detached
head, and a sliding pivot (see `docs/art/decomposition-trial.png`), so that path was
**abandoned** as instructed. The transforms cost nothing, never occlude, and cannot slide.

## The blur: measured, not guessed

Measured on this machine (2560×1600 panel, 150 % scale):

| fact | value |
|---|---|
| process DPI awareness (before) | **UNAWARE** — Windows virtualised the screen to 1707×1067 |
| physical / virtualised screen | 2560×1600 vs 1707×1067 (= *÷1.5*) |
| `LOGPIXELSX` in a system-aware process | 96 while the monitor reports **144** |
| Tk `tk scaling` | 2.0 (i.e. 144 dpi) |
| geometry conversion measured | request × 0.667 = physical (`147 → 98`) |
| font before | `Segoe UI 7 pt` → drawn small, then composited at 150 % |
| image before | 147×205 → shown at 98×137 (resampled down) |

The fix attempted was the right one: per-monitor DPI awareness (`SetProcessDpiAwarenessContext
PMv2`) plus **pixel fonts** and image size matched to physical pixels. In isolation
`tk scaling = 1.0` gives exactly 1:1 (`147×205` request → `147×205` physical, measured), and
the font path now uses negative (pixel) sizes, so glyphs are laid out at 11–14 physical px and
are visibly crisper (before/after captures in `.cache/before_card_x3.png` vs
`.cache/card_v2_x2.png`).

**Fallback decision.** The pet's own Toplevels still receive Tk's 0.667 conversion, so the
window is 173×80 where 260×120 was asked, and the card clips slightly. That is a Tk/DPI-context
limitation inside `pythonw.exe` (which ships a system-DPI manifest that cannot be overridden
from Python), not a font problem. The documented fallback is: pixel fonts stay (crisp), the
card is given a fixed size, and the complete fix needs a launcher with a per-monitor-aware
manifest. `src/desktop/dpi.py` measures and exposes the scale so that change is contained.

## Update — 2026-12-04, later the same session

**The card is real frosted glass.** It is a layered window with per-pixel alpha
(`UpdateLayeredWindow`): each render captures the desktop behind it (`BitBlt`), blurs it
(Gaussian, radius 10), blends it 55/45 with an ambient palette, then draws the text and a rim
at full opacity. The palette is chosen from the sampled backdrop's luminance, so it is a light
card with dark text over a white page and a dark card with pale text over the IDE. Acrylic was
tried first and abandoned: Tk paints an opaque widget background, so DWM could never show
through it, and the tint turned the card invisible on white.

**What the card shows** — five lines, 16/15 px, no bars:

```
Membrance · Week 1 Day 2
Curtain-Fall Hour · next 3h 21m
CPU   7%   RAM 15.5/31.4G
GPU   0%  0.4/8.0G  52°C
● running · gemma4
```

The iGPU is deliberately absent; the Monitor still lists both adapters.

**Refresh policy.** Animation and card drawing are event-driven: a gesture or a second of
hardware sampling is what causes a render. The hardware sample (`nvidia-smi` + Ollama's
`/api/ps`) runs on a worker thread every 1000 ms and is skipped while a drag is in progress,
because sampling on the UI thread was what made dragging stutter.

**Dragging.** A grab hides the card; motion moves only Mem with `SetWindowPos`; on release she
is clamped to the screen and the card is placed, repainted and shown at her new position. The
card is never carried, which is why it can no longer be left behind.

**Placement.** `layout.place()` clamps Mem inside the screen (6 px margin), puts the card on her
right when it fits, flips it to her left at the right border, and clamps it vertically.

**Priority.** A fullscreen app (per `SHQueryUserNotificationState`) hides Mem *and* the card
together; both return when it ends. Hiding to tray does the same.

**Interactions** are intentionally minimal: drag, right-click menu, hide to tray, the Monitor.
The period routine remains (she sleeps at Curtain-Fall), because the calendar says so rather
than the visitor.

**Known open items.** The generated-expression pipeline is blocked: cu126 PyTorch has no
SlerAllweiss kernels for Blackwell (sm_120), so `tools/gen_mem_states.py` cannot run until the
cu128 wheel is installed; `art.py` already prefers `assets/pet/mem_states/*.png` when present.
