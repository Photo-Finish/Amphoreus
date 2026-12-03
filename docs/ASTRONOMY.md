# Amphorean astronomical wonders on the desktop

The Light Calendar's sky, shown on this computer: a transparent, click-through overlay that
plays the wonders the databank describes, on the days the databank puts them on.

**The authoritative source is the project's `databank/`** (the lore compiled from the wiki and
HoYoLAB, cited per event below). Every event is tied to a period of the Light Calendar, and
the in-world date equals the civil date one-to-one (`WorldClock.from_civil_date`), so an
in-world night is a real night here.

## Event list

| # | wonder | kind | when | certainty | source |
|---|---|---|---|---|---|
| 1 | **The Thief Star** | meteor | every night, Curtain-Fall Hour (19:12) | **canon** | `databank/world/calendar.md:71-74`, `keeper-knowledge.md:48` |
| 2 | **The Crimson Thief Star** | meteor | Scarlet Day (the ghost day of Zagreus, leap years) | inferred timing | `calendar.md:74` (crimson = ill omen; no date given) |
| 3 | **The Red Moon** | moon | nights of the Month of Fortune in a leap year | inferred timing | `calendar.md:54`, `history.md:218-220` |
| 4 | **The Gold Moon** | moon | nights of the Month of Fortune in a common year | inferred timing | `calendar.md:54` |
| 5 | **Dies Astrorum** | stars | the Uncounted day after Membrance | **canon** | `src/world/ambient.py:100-104`, `docs/CYRENE-CYCLE.md:23` |
| 6 | **The Dawn Device at its Brightest** | dawn | Month of Everday (6) | **canon** | `calendar.md` (Everday: Device shines brightest) |
| 7 | **The Weakening Sun** | dawn | Month of Evernight (3) | **canon** | `calendar.md` (Evernight: sunlight weakens) |
| 8 | **The Balanced Dusk** | dawn | Month of Balance (2), Parting Hour | **canon** | `calendar.md` (the only month where day = night) |
| 9 | **The Meteoric Eagle** | meteor | once, in Aquila's month (Everday), week 1 day 1 | **uncertain** | `databank/world/fauna.md:127` — the creature is named, no schedule is given |

**Certainty key.** `canon` — the databank states the phenomenon *and* its time.
`inferred` — the phenomenon is canon but the databank gives no date; the timing here is a
reasoned reading of the calendar and is labelled as such in the UI.
`uncertain` — the databank names the phenomenon but not enough to schedule it; shown once,
marked, and called out in the monitor.

## Omissions report (found, deliberately not scheduled)

| item | where it is named | why it is not an event |
|---|---|---|
| Twin Moon Spire | `databank/wiki/lore/twin-moon-spire.md` | a place in Styxia named for two moons; no phenomenon or timing described |
| Moon Veil | `databank/world/geography.md:248` | a location, not a sky event |
| Voice of Constellation | `databank/world/major-locations.md:77` | an exploration mechanic |
| Pale Moon | `databank/wiki/lore/sun-repel-stars-and-pale-moon-domain-of-excursion.md` | the name of a Domain; the moon itself is not described |
| The six-moon myth | `databank/world/calendar.md:51-54` | a one-time myth (Oronyx's moons, four destroyed by Talanton), not recurring |
| Sunfolk / Rainfolk | `databank/wiki/lore/…the-chronicles-of-sky.md` | Skykin tribes, historical — no schedule |
| The Black Tide | `databank/lore/black-tide.md` | not astronomical (a corruption), excluded on purpose |
| Aurora, eclipse | **no entry in the databank** | **not implemented** — the databank does not describe them, so inventing them would break the "no fabrication" rule |

## How it looks

The effects are generated, not assembled from shapes:

* **meteors** — gaussian falloff accumulated along an erratic path (Zagreus' star wanders
  east and west), with a harder core at the head and a bloom pass;
* **moons** — a lit sphere with limb darkening, low-frequency maria noise mapped onto the
  disc, and an outer glow; red for the Scarlet Month, gold for the Golden Month;
* **Dies Astrorum** — a layered value-noise nebula under a twinkling star field;
* **dawn** — a low sun with dust-modulated haze, cooler and dimmer in the Month of Evernight.

The window is a Win32 layered window with **per-pixel alpha** (`UpdateLayeredWindow`), styled
`WS_EX_TRANSPARENT | WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW`: every click passes through it, it
never takes focus, and it does not appear in Alt-Tab. It is **desktop only** — it does not
draw on the Windows secure lock screen (that is not possible, and is not attempted), and it
has no effect on the web page: the sky is over the desktop.

## Controls

All of them are in **Mem's right-click menu**:

| item | what it does |
|---|---|
| **Astronomy: on / off** | enable or disable the overlay (the choice is remembered) |
| **Preview next wonder** | play the current or next wonder immediately, for 15 s |
| **Next wonder…** | a dialog with the next wonder's time, description, certainty and source |
| **Astronomy log…** | open `world_runtime/astronomy_log.jsonl` |

The **Monitor → Sky** tab shows the current and next wonder, the schedule for the next 120
days, the full catalogue with sources, the omissions report, and the last eight log entries.

The overlay is silent when nothing is scheduled: `active_at(now)` is empty and the layer is
cleared, so it costs nothing between events.
