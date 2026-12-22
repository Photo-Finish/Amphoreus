# -*- coding: utf-8 -*-
"""Mem's mood: a tiny state machine for strokes, pats, sleep and the daily routine.

Pure logic (no Tk) so it can be tested: the app asks `mood.state(now, snapshot)` for a
frame state and calls `mood.touch(...)` for interactions.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

# the Light Calendar's five periods, in the order the world lives them
PERIODS = ("Entry Hour", "Lucid Hour", "Action Hour", "Parting Hour", "Curtain-Fall Hour")

# What the Light Calendar says happens in each period, and what Mem does about it.
# Source: databank/world/calendar.md (Entry: waking, washing, prayers · Lucid: conversation and
# scholarship · Action: labour, exercise, bathing, revelry · Parting: work ends, farewells,
# departures · Curtain-Fall: rest and sleep, the Thief Star marking the day's end).
PERIOD_BEHAVIOUR = {
    "Entry Hour":        {"pose": "dangle",     "every": 90,  "hold": 7,  "why": "waking: a stretch and a yawn"},
    "Lucid Hour":        {"pose": "glance",     "every": 60,  "hold": 8,  "why": "the mind's peak: she watches you"},
    "Action Hour":       {"pose": "happy",      "every": 75,  "hold": 4,  "why": "labour and revelry: a hop"},
    "Parting Hour":      {"pose": "look_left",  "every": 120, "hold": 10, "why": "departures: she watches the road"},
    "Curtain-Fall Hour": {"pose": "sleep",      "every": 0,   "hold": 0,  "why": "rest: the day is over"},
}


def routine_pose(now: float, period_name: str) -> str:
    """The pose the period itself calls for at this moment, or "" when nothing is due.

    Deterministic from the clock within one process, so two runs agree; a window opens every
    `every` seconds (jittered by a few seconds per cycle) and holds the pose for `hold` seconds.
    """
    rule = PERIOD_BEHAVIOUR.get(period_name)
    if not rule or not rule["every"]:
        return ""
    # jitter the window so the same gesture does not land on the same second every cycle
    offset = (hash((period_name, int(now) // max(1, rule["every"]))) % 17) - 8
    slot = (int(now) + offset) % rule["every"]
    if slot >= rule["hold"]:
        return ""
    pose = rule["pose"]
    if pose == "glance":                       # alternate sides while attending
        return "look_left" if (int(now) // rule["every"]) % 2 else "look_right"
    return pose


# what she feels during each period, absent any interaction
ROUTINE = {
    "Entry Hour": "waking",       # stretching, slow blinks
    "Lucid Hour": "curious",      # alert, listening
    "Action Hour": "lively",      # playful, quick
    "Parting Hour": "calm",       # settled, watching the road
    "Curtain-Fall Hour": "sleepy",  # drowsy, then asleep
}


@dataclass
class Mood:
    pats: int = 0
    strokes: int = 0
    last_touch: float = 0.0
    happy_until: float = 0.0
    annoyed_until: float = 0.0
    asleep: bool = False
    awake_until: float = 0.0
    hold_since: float = 0.0
    purring_until: float = 0.0
    bond: int = 0
    bond_today: int = 0
    bond_day: str = ""
    glance: str = ""

    def pat(self, now: float) -> str:
        """A tap on her: she perks up. Too many too fast and she is annoyed."""
        if now - self.last_touch < 0.35 and self.pats >= 3:
            self.annoyed_until = now + 1.6
            return "annoyed"
        self.pats += 1
        self.last_touch = now
        self.happy_until = now + 1.4
        return "patted"

    def hold_start(self, now: float) -> None:
        self.hold_since = now

    def hold_release(self, now: float) -> str:
        """Holding still on her is a longer pet: a purr, and bond credit."""
        held = now - self.hold_since if self.hold_since else 0.0
        self.hold_since = 0.0
        if held >= 1.2:
            self.purring_until = now + 2.5
            self.happy_until = max(self.happy_until, now + 2.0)
            self.bond += 2
            self.bond_today += 2
            return "purr"
        return ""

    def wake(self, now: float, seconds: float = 25.0) -> str:
        """A click while she is drowsy wakes her for a while."""
        self.awake_until = now + seconds
        return "woke"

    def glance_at(self, pointer_x: float, centre_x: float) -> str:
        """Which way she should look, from the pointer relative to her."""
        dx = pointer_x - centre_x
        if abs(dx) < 30:
            self.glance = ""
        else:
            self.glance = "look_left" if dx < 0 else "look_right"
        return self.glance

    def stroke(self, now: float) -> str:
        """A slow pass across her: she leans in and purrs."""
        self.strokes += 1
        self.last_touch = now
        self.happy_until = now + 2.2
        return "stroked"

    def state(self, now: float, period_name: str, world_running: bool) -> str:
        """The frame state to show: happy | annoyed | sleep | idle."""
        if now < self.purring_until:
            return "happy"
        if now < self.awake_until and period_name == "Curtain-Fall Hour":
            return "look_left" if self.glance == "look_left" else (
                "look_right" if self.glance == "look_right" else "idle")
        if now < self.annoyed_until:      # annoyance wins over the happy glow it interrupted
            return "annoyed"
        if now < self.happy_until:
            return "happy"
        if not world_running:
            return "sleep"
        if period_name == "Curtain-Fall Hour":
            return "sleep"
        return "idle"

    def overlay(self, now: float) -> Optional[str]:
        """A small reaction mark drawn beside her: hearts, sparks, or a puff."""
        if now < self.annoyed_until:
            return "puff"
        if now < self.happy_until:
            return "hearts" if self.strokes else "spark"
        return None


def routine_for(period_name: str) -> str:
    """The mood the period itself suggests (before interactions)."""
    return ROUTINE.get(period_name, "calm")
