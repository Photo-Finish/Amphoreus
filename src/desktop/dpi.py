# -*- coding: utf-8 -*-
"""Physical pixels, honestly.

The pet was DPI-**unaware**: Windows virtualised the 2560×1600 screen to 1707×1067 and
bitmap-stretched the whole window by 150%, which is why both the text and Mem looked soft.
Nothing was wrong with the fonts; the window was being upscaled.

This module makes the process per-monitor DPI aware *before* Tk starts, then offers the two
primitives the UI needs: a scale factor, and sizes expressed in physical pixels. Font sizes
are given as **negative** Tk sizes (pixels), so a glyph is laid out at the physical size and
never resampled.
"""
from __future__ import annotations

import ctypes

DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2 = -4

_enabled: bool | None = None
_scale: float = 1.0


def enable() -> bool:
    """Make this process per-monitor DPI aware. Safe to call more than once."""
    global _enabled, _scale
    if _enabled is not None:
        return _enabled
    ok = False
    try:
        ok = bool(ctypes.windll.user32.SetProcessDpiAwarenessContext(
            ctypes.c_void_p(DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2)))
    except Exception:
        ok = False
    if not ok:
        try:                                   # older Windows: system-aware
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
            ok = True
        except Exception:
            ok = False
    _enabled = ok
    _scale = _query_scale()
    return ok


def _query_scale() -> float:
    """dpi / 96 for the primary monitor.

    LOGPIXELSX is not enough: a process whose manifest declares system-DPI awareness
    (pythonw.exe does) gets 96 from it even on a 150 % monitor. GetDpiForMonitor reports
    the real 144, so it is tried first.
    """
    try:
        hmon = ctypes.windll.user32.MonitorFromWindow(0, 1)   # MONITOR_DEFAULTTOPRIMARY
        dx = ctypes.c_uint()
        ctypes.windll.shcore.GetDpiForMonitor(hmon, 0, ctypes.byref(dx), ctypes.byref(dx))
        if dx.value:
            return dx.value / 96.0
    except Exception:
        pass
    try:
        dpi = ctypes.windll.user32.GetDpiForSystem()
        if dpi:
            return dpi / 96.0
    except Exception:
        pass
    try:
        dc = ctypes.windll.user32.GetDC(0)
        dpi = ctypes.windll.gdi32.GetDeviceCaps(dc, 88)
        ctypes.windll.user32.ReleaseDC(0, dc)
        if dpi:
            return dpi / 96.0
    except Exception:
        pass
    return 1.0


def scale() -> float:
    """The physical/logical ratio for this display (1.5 at 150 %)."""
    return _scale


def refresh() -> float:
    global _scale
    _scale = _query_scale()
    return _scale


def px(logical: float) -> int:
    """A logical size in physical pixels (never below 1)."""
    return max(1, int(round(logical * _scale)))


def font(size_pt: float, *, family: str = "Segoe UI", bold: bool = False):
    """A Tk font tuple in **physical pixels** (negative size means pixels).

    With 	k scaling pinned to 1.0 the widget units are physical pixels, so a pixel font is
    rendered at exactly this height and never resampled. Points are converted at 96 dpi and
    multiplied by the monitor scale, so callers can keep thinking in points.
    """
    pixels = max(8, int(round(size_pt * (96.0 / 72.0) * _scale)))
    return (family, -pixels, "bold") if bold else (family, -pixels)


def screen() -> tuple:
    """Physical screen size."""
    try:
        return (ctypes.windll.user32.GetSystemMetrics(0),
                ctypes.windll.user32.GetSystemMetrics(1))
    except Exception:
        return (0, 0)
