# -*- coding: utf-8 -*-
"""Where Mem and her card go, so both stay on screen.

Pure geometry: given the pet's size and the card's size, the desired pet position and the
screen rectangle, decide where each should sit. Kept free of Tk and Win32 so it can be tested
without a display.
"""
from __future__ import annotations

from typing import Tuple

MARGIN = 6          # keep this many pixels of air at the screen edge
GAP = 2             # space between Mem and the card


def clamp_pet(x: int, y: int, pet_w: int, pet_h: int, screen_w: int, screen_h: int,
              margin: int = MARGIN) -> Tuple[int, int]:
    """Keep the whole of Mem inside the screen."""
    x = max(margin, min(int(x), screen_w - pet_w - margin))
    y = max(margin, min(int(y), screen_h - pet_h - margin))
    return x, y


def card_position(pet_x: int, pet_y: int, pet_w: int, pet_h: int,
                  card_w: int, card_h: int, screen_w: int, screen_h: int,
                  margin: int = MARGIN, gap: int = GAP) -> Tuple[int, int]:
    """The card goes right of Mem; if it would leave the screen, it goes left instead.

    Vertically it lines up with Mem's top third, but is pulled back inside the screen so a
    Mem near the bottom edge still shows a fully visible card.
    """
    right_x = pet_x + pet_w + gap
    left_x = pet_x - card_w - gap
    if right_x + card_w <= screen_w - margin:
        x = right_x
    elif left_x >= margin:
        x = left_x                                   # flip to the other side
    else:
        x = max(margin, screen_w - card_w - margin)  # no room either side: hug the edge
    y = pet_y + 14
    y = max(margin, min(y, screen_h - card_h - margin))
    return int(x), int(y)


def place(pet_xy, pet_wh, card_wh, screen_wh, margin: int = MARGIN):
    """Convenience: clamp Mem, then place the card relative to her.

    Returns ((pet_x, pet_y), (card_x, card_y), side) where side is "right" or "left".
    """
    pet_x, pet_y = clamp_pet(pet_xy[0], pet_xy[1], pet_wh[0], pet_wh[1],
                             screen_wh[0], screen_wh[1], margin)
    card_x, card_y = card_position(pet_x, pet_y, pet_wh[0], pet_wh[1],
                                   card_wh[0], card_wh[1], screen_wh[0], screen_wh[1],
                                   margin)
    side = "right" if card_x >= pet_x else "left"
    return (pet_x, pet_y), (card_x, card_y), side
