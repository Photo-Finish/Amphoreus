# -*- coding: utf-8 -*-
"""Amphorean astronomical wonders, and when they happen.

Every event here is traceable to the databank (the project's authoritative lore), and each
carries a **certainty**:

* `canon`     — the databank states the phenomenon and when it happens;
* `inferred`  — the phenomenon is canon, the *timing* is a reasoned reading of the calendar;
* `uncertain` — the databank mentions the phenomenon but not enough to schedule it confidently.

Nothing is invented to fill a gap: gaps are listed in `OMISSIONS` and in `docs/ASTRONOMY.md`.

The schedule is written in **world time**: the Light Calendar's five daily periods are equal
slices of the GMT+8 day (4.8 h each), and the in-world date equals the civil date one-to-one
(`WorldClock.from_civil_date`).
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).resolve().parents[2]
LOG = ROOT / "world_runtime" / "astronomy_log.jsonl"

try:
    from src.world import sanctuary_clock as _sc
except Exception:                                     # pragma: no cover - import guard
    _sc = None

PERIODS = 5
PERIOD_HOURS = 24.0 / PERIODS           # 4.8 h, the Light Calendar's slice
CURTAIN_FALL = 4                        # the resting period, when the Thief Star rises


def _period_start(day: date, period: int) -> datetime:
    """Local (GMT+8) moment the given period begins on that civil day."""
    minutes = int(round(period * PERIOD_HOURS * 60))
    return datetime.combine(day, time(0, 0)) + timedelta(minutes=minutes)


@dataclass(frozen=True)
class AstroEvent:
    key: str
    name: str
    kind: str                  # meteor | moon | dawn | stars
    source: str                # databank citation
    certainty: str             # canon | inferred | uncertain
    rule: str                  # daily | month | uncounted
    period: int                # the Light Calendar period it begins in (0-4)
    duration_min: int
    description: str

    @property
    def certainty_label(self) -> str:
        return {"canon": "canon", "inferred": "inferred timing",
                "uncertain": "uncertain"}[self.certainty]


# --------------------------------------------------------------------------- catalogue
EVENTS: tuple[AstroEvent, ...] = (
    AstroEvent(
        key="thief-star",
        name="The Thief Star",
        kind="meteor",
        source="databank/world/calendar.md:71-74 · databank/world/keeper-knowledge.md:48",
        certainty="canon",
        rule="daily",
        period=CURTAIN_FALL,
        duration_min=45,
        description=("Zagreus' erratic meteor. It keeps an unpredictable path — east one "
                     "moment, west the next — and stays visible even though the Dawn Device "
                     "dims the other stars. It signals the day's end."),
    ),
    AstroEvent(
        key="thief-star-crimson",
        name="The Crimson Thief Star",
        kind="meteor",
        source="databank/world/calendar.md:74 (crimson = ill omen)",
        certainty="inferred",
        rule="uncounted:scarlet",
        period=CURTAIN_FALL,
        duration_min=60,
        description=("The Thief Star burning crimson: the canon names this an ill omen — "
                     "failed plans, battle defeats. The calendar fixes no date for it, so "
                     "it is shown on Scarlet Day, the ghost day of Zagreus."),
    ),
    AstroEvent(
        key="red-moon",
        name="The Red Moon",
        kind="moon",
        source=("databank/world/calendar.md:54 · databank/world/history.md:218-220 "
                "(Talanton left the red and gold moons)"),
        certainty="inferred",
        rule="month:12:leap",
        period=CURTAIN_FALL,
        duration_min=240,
        description=("One of the two moons Talanton spared. The canon ties it to the Scarlet "
                     "Month, which the project's calendar gives an extra ghost day in leap "
                     "years; the moon is shown on those nights."),
    ),
    AstroEvent(
        key="gold-moon",
        name="The Gold Moon",
        kind="moon",
        source="databank/world/calendar.md:54 (gold moon, Golden Month)",
        certainty="inferred",
        rule="month:12:common",
        period=CURTAIN_FALL,
        duration_min=240,
        description=("The other surviving moon, tied to the Golden Month — Fortune in a year "
                     "without the ghost day."),
    ),
    AstroEvent(
        key="dies-astrorum",
        name="Dies Astrorum",
        kind="stars",
        source=("src/world/ambient.py:100-104 (ASTRORUM_LORE) · docs/CYRENE-CYCLE.md:23 · "
                "databank/world/sanctuary-calendar.md"),
        certainty="canon",
        rule="uncounted:astrorum",
        period=0,
        duration_min=600,
        description=("The Uncounted day after Membrance — 'a high, ticketed sky, as if "
                     "someone had punched a hole in the year': the hinge of the year, not a "
                     "Titan's month."),
    ),
    AstroEvent(
        key="dawn-blaze",
        name="The Dawn Device at its Brightest",
        kind="dawn",
        source="databank/world/calendar.md (Month of Everday: hottest; Device shines brightest)",
        certainty="canon",
        rule="month:6",
        period=0,
        duration_min=360,
        description=("In the Month of Everday the Dawn Device burns brightest: the light the "
                     "crops are timed by, and the warmest hours of the year."),
    ),
    AstroEvent(
        key="evernight-dim",
        name="The Weakening Sun",
        kind="dawn",
        source="databank/world/calendar.md (Month of Evernight: sunlight weakens)",
        certainty="canon",
        rule="month:3",
        period=0,
        duration_min=600,
        description=("In the Month of Evernight the sunlight thins and night leans into day. "
                     "The Device still burns, but the sky keeps a dusk in it."),
    ),
    AstroEvent(
        key="balance-dusk",
        name="The Balanced Dusk",
        kind="dawn",
        source="databank/world/calendar.md (Month of Balance: the only month where day = night)",
        certainty="canon",
        rule="month:2",
        period=3,
        duration_min=120,
        description=("In the Month of Balance day and night are held equal — the one month "
                     "where the Light Calendar keeps the scales level."),
    ),
    AstroEvent(
        key="meteoric-eagle",
        name="The Meteoric Eagle",
        kind="meteor",
        source="databank/world/fauna.md:127 (Meteoric Eagle, associated with Aquila)",
        certainty="uncertain",
        rule="month:6:once",
        period=2,
        duration_min=90,
        description=("A meteor associated with Aquila, Titan of Sky. The databank records the "
                     "creature and its link to Aquila but gives no schedule; it is shown once "
                     "in Aquila's month and marked uncertain."),
    ),
)


# --------------------------------------------------------------------------- omissions
OMISSIONS: tuple[dict, ...] = (
    {"item": "Twin Moon Spire", "where": "databank/wiki/lore/twin-moon-spire.md",
     "why": "a place in Styxia named for two moons; no phenomenon or timing is described, so "
            "nothing is scheduled from it."},
    {"item": "Moon Veil", "where": "databank/world/geography.md:248",
     "why": "named as a location, not a sky event."},
    {"item": "Voice of Constellation", "where": "databank/world/major-locations.md:77",
     "why": "an exploration mechanic; no sky event attached."},
    {"item": "Pale Moon", "where": "databank/wiki/lore/"
                                  "sun-repel-stars-and-pale-moon-domain-of-excursion.md",
     "why": "the name of a Domain of Excursion; no description of the moon itself."},
    {"item": "The six-moon myth", "where": "databank/world/calendar.md:51-54",
     "why": "a one-time mythic event (Oronyx's moons, four destroyed by Talanton), not a "
            "recurring phenomenon."},
    {"item": "Sunfolk and Rainfolk", "where": "databank/wiki/lore/"
                                            "hoyolab-articles-amphoreus-chapter-the-chronicles-of-sky.md",
     "why": "Skykin tribes who governed sun and rain; historical, no schedule."},
    {"item": "The Black Tide", "where": "databank/lore/black-tide.md",
     "why": "not astronomical — a corruption phenomenon, deliberately excluded."},
    {"item": "Aurora / eclipse", "where": "(no entry in the databank)",
     "why": "the databank does not describe either; they are NOT implemented rather than "
            "invented."},
)


# --------------------------------------------------------------------------- schedule
def _clock_for(day: date):
    if _sc is None:
        return None
    try:
        return _sc.WorldClock.from_civil_date(day)
    except Exception:
        return None


def _matches(event: AstroEvent, clock, day: date) -> bool:
    """Does this event fall on `day`, given the in-world clock for that day?"""
    if _sc is None or clock is None:
        return False
    month = int(getattr(clock, "month", 0))
    uncounted = str(getattr(clock, "uncounted", "") or "")
    leap = bool(_sc.is_light_leap(int(getattr(clock, "year", 0))))

    if event.rule == "daily":
        return True
    if event.rule == "month:12:leap":
        return month == 12 and leap
    if event.rule == "month:12:common":
        return month == 12 and not leap
    if event.rule == "month:6:once":
        # once per Month of Everday: its first day, at Action Hour
        return month == 6 and int(getattr(clock, "week", 0)) == 1 and \
            int(getattr(clock, "day", 0)) == 1
    if event.rule.startswith("month:"):
        return month == int(event.rule.split(":")[1])
    if event.rule.startswith("uncounted:"):
        return uncounted == event.rule.split(":", 1)[1]
    return False


def occurrences(start: datetime, days: int = 400) -> list:
    """Every scheduled occurrence in [start, start + days), sorted by time."""
    out = []
    for offset in range(days + 1):
        day = (start + timedelta(days=offset)).date()
        clock = _clock_for(day)
        if clock is None:
            continue
        for event in EVENTS:
            if not _matches(event, clock, day):
                continue
            begin = _period_start(day, event.period)
            if begin < start:
                continue
            out.append((begin, event))
    out.sort(key=lambda pair: (pair[0], pair[1].key))
    return out


def next_event(now: Optional[datetime] = None, days: int = 400):
    now = now or datetime.now()
    for begin, event in occurrences(now, days=days):
        return begin, event
    return None, None


def active_at(now: Optional[datetime] = None) -> list:
    """Events whose window contains `now`."""
    now = now or datetime.now()
    live = []
    for begin, event in occurrences(now - timedelta(days=1), days=2):
        end = begin + timedelta(minutes=event.duration_min)
        if begin <= now <= end:
            live.append((event, begin, end))
    return live


def catalogue_rows() -> list:
    """Rows for the monitor: name, rule, certainty, source."""
    return [{"key": e.key, "name": e.name, "certainty": e.certainty_label,
             "rule": e.rule, "source": e.source, "description": e.description}
            for e in EVENTS]


# --------------------------------------------------------------------------- log
def log_event(event: AstroEvent, begin: datetime, note: str = "") -> None:
    import json

    try:
        LOG.parent.mkdir(parents=True, exist_ok=True)
        with LOG.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps({
                "ts": datetime.now().isoformat(timespec="seconds"),
                "event": event.key, "name": event.name, "certainty": event.certainty,
                "began": begin.isoformat(timespec="minutes"), "note": note,
            }, ensure_ascii=False) + "\n")
    except Exception:
        pass


def read_log(limit: int = 40) -> list:
    import json

    try:
        lines = LOG.read_text(encoding="utf-8").splitlines()[-limit:]
        return [json.loads(line) for line in lines if line.strip()]
    except Exception:
        return []
