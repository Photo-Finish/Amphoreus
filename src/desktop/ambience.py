# -*- coding: utf-8 -*-
"""Ambient-aware card tint, acrylic backdrop, and a foreground priority rule.

The card used to be a fixed near-black slab. On a dark editor that reads fine; over a white
browser it looks like a hole. Three pieces, each small and testable:

* `palette(luminance)` picks a light or dark card (and its text colours) from what is *behind*
  the card, sampled from the screen;
* `apply_acrylic(hwnd, tint, alpha)` asks DWM for a blurred, translucent backdrop (ground
  glass) with a tint that matches the palette; if the API refuses, the caller falls back to a
  plain translucent window;
* `covered_by_fullscreen(fg_rect, monitor_rect)` says whether a fullscreen app owns the screen,
  in which case Mem and the card withdraw until it does not.
"""
from __future__ import annotations

import ctypes
import ctypes.wintypes
from typing import Optional, Tuple

# ------------------------------------------------------------------ colour
DARK_CARD = (34, 27, 36)
LIGHT_CARD = (229, 223, 235)
DARK_TEXT = (247, 233, 241)
LIGHT_TEXT = (43, 34, 45)
DARK_DIM = (185, 162, 180)
LIGHT_DIM = (92, 78, 96)


def is_light(luminance: float) -> bool:
    """Is the surface behind the card bright? (Rec. 709 relative luminance 0..1.)"""
    return luminance >= 0.55


def palette(luminance: float) -> dict:
    """Card background and text colours for a given backdrop luminance."""
    if is_light(luminance):
        return {"card": LIGHT_CARD, "text": LIGHT_TEXT, "dim": LIGHT_DIM,
                "state_ok": (34, 120, 74), "state_bad": (168, 46, 68),
                "tint": (250, 247, 252), "dark": False,
                "border": (150, 138, 162), "alpha": 244, "glass": False}
    return {"card": DARK_CARD, "text": DARK_TEXT, "dim": DARK_DIM,
            "state_ok": (143, 214, 168), "state_bad": (228, 106, 127),
            "tint": (28, 22, 30), "dark": True,
            "border": (92, 78, 96), "alpha": 232, "glass": False}


def luminance_of(rgb: Tuple[int, int, int]) -> float:
    r, g, b = [c / 255.0 for c in rgb]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


# ------------------------------------------------------------------ sampling
def sample_screen(x: int, y: int, radius: int = 24) -> Tuple[int, int, int]:
    """Average colour of a small patch of the desktop (what the card will sit on)."""
    user32 = ctypes.windll.user32
    gdi32 = ctypes.windll.gdi32
    dc = user32.GetDC(0)
    if not dc:
        return (128, 128, 128)
    try:
        totals = [0, 0, 0]
        n = 0
        for dx in (-radius, 0, radius):
            for dy in (-radius, 0, radius):
                value = gdi32.GetPixel(dc, int(x + dx), int(y + dy))
                if value == -1:                       # CLR_INVALID
                    continue
                totals[0] += value & 0xFF
                totals[1] += (value >> 8) & 0xFF
                totals[2] += (value >> 16) & 0xFF
                n += 1
        if not n:
            return (128, 128, 128)
        return tuple(int(t / n) for t in totals)
    finally:
        user32.ReleaseDC(0, dc)


# ------------------------------------------------------------------ acrylic
ACCENT_ENABLE_ACRYLICBLURBEHIND = 4
WCA_ACCENT_POLICY = 19


class _ACCENTPOLICY(ctypes.Structure):
    _fields_ = [("AccentState", ctypes.c_int), ("AccentFlags", ctypes.c_int),
                ("GradientColor", ctypes.c_uint), ("AnimationId", ctypes.c_int)]


class _WINCOMPATTRDATA(ctypes.Structure):
    _fields_ = [("Attribute", ctypes.c_int), ("Data", ctypes.c_void_p),
                ("SizeOfData", ctypes.c_size_t)]


def apply_acrylic(hwnd: int, tint: Tuple[int, int, int], alpha: int = 180) -> bool:
    """Ground glass: DWM blurs what is behind and tints it. False when unsupported."""
    try:
        # GradientColor is AABBGGRR
        r, g, b = tint
        gradient = (int(alpha) << 24) | (b << 16) | (g << 8) | r
        policy = _ACCENTPOLICY(ACCENT_ENABLE_ACRYLICBLURBEHIND, 0, gradient, 0)
        data = _WINCOMPATTRDATA(WCA_ACCENT_POLICY, ctypes.cast(ctypes.byref(policy),
                                                               ctypes.c_void_p),
                                ctypes.sizeof(policy))
        proc = ctypes.windll.user32.SetWindowCompositionAttribute
        return bool(proc(ctypes.c_void_p(hwnd), ctypes.byref(data)))
    except Exception:
        return False


# ------------------------------------------------------------------ priority
def covered_by_fullscreen(fg_rect: Optional[Tuple[int, int, int, int]],
                          monitor_rect: Tuple[int, int, int, int],
                          tolerance: int = 2) -> bool:
    """A foreground window that fills the monitor means Mem must step aside."""
    if not fg_rect:
        return False
    l, t, r, b = fg_rect
    ml, mt, mr, mb = monitor_rect
    return (l <= ml + tolerance and t <= mt + tolerance and
            r >= mr - tolerance and b >= mb - tolerance)


def fullscreen_app() -> bool:
    """True when Windows itself reports a fullscreen app (2 busy, 3 D3D, 4 presentation).

    This is the signal Task Manager and the shell use; a merely *maximised* window does not
    qualify, which is exactly the distinction the pet needs.
    """
    try:
        state = ctypes.c_int(0)
        hr = ctypes.windll.shell32.SHQueryUserNotificationState(ctypes.byref(state))
        return bool(hr == 0 and state.value in (2, 3, 4))
    except Exception:
        return False


def foreground_rect() -> Optional[Tuple[int, int, int, int]]:
    """Screen rect of the foreground window, or None."""
    try:
        user32 = ctypes.windll.user32
        hwnd = user32.GetForegroundWindow()
        if not hwnd:
            return None
        rect = ctypes.wintypes.RECT()
        user32.GetWindowRect(hwnd, ctypes.byref(rect))
        return (rect.left, rect.top, rect.right, rect.bottom)
    except Exception:
        return None


def monitor_rect() -> Tuple[int, int, int, int]:
    try:
        user32 = ctypes.windll.user32
        return (0, 0, user32.GetSystemMetrics(0), user32.GetSystemMetrics(1))
    except Exception:
        return (0, 0, 1920, 1080)
