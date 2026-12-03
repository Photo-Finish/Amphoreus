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

    def pat(self, now: float) -> str:
        """A tap on her: she perks up. Too many too fast and she is annoyed."""
        if now - self.last_touch < 0.35 and self.pats >= 3:
            self.annoyed_until = now + 1.6
            return "annoyed"
        self.pats += 1
        self.last_touch = now
        self.happy_until = now + 1.4
        return "patted"

    def stroke(self, now: float) -> str:
        """A slow pass across her: she leans in and purrs."""
        self.strokes += 1
        self.last_touch = now
        self.happy_until = now + 2.2
        return "stroked"

    def state(self, now: float, period_name: str, world_running: bool) -> str:
        """The frame state to show: happy | annoyed | sleep | idle."""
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
