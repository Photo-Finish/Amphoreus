# -*- coding: utf-8 -*-
"""The sky over the desktop: a transparent, click-through overlay that plays the wonders.

It is a Win32 layered window with **per-pixel alpha** (`UpdateLayeredWindow`), so the art is
smooth and needs no colour key and casts no rectangle over the desktop. `WS_EX_TRANSPARENT`
keeps every click passing through it, and `WS_EX_NOACTIVATE` keeps it from stealing focus.

The effects are generated: layered value-noise nebulae, gradient moons with limb darkening,
particle meteors with tapered trails and bloom. Nothing is a concatenation of geometric
shapes — the shapes are noise fields and light, composited in floating point.
"""
from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import math
import random
import time
from datetime import datetime
from pathlib import Path
from typing import Optional

from PIL import Image, ImageFilter

from src.desktop import astronomy

try:
    import numpy as np
except Exception:                                     # pragma: no cover
    np = None

user32 = ctypes.windll.user32
gdi32 = ctypes.windll.gdi32

WS_EX_LAYERED = 0x00080000
WS_EX_TRANSPARENT = 0x00000020
WS_EX_NOACTIVATE = 0x08000000
WS_EX_TOOLWINDOW = 0x00000080
GWL_EXSTYLE = -20
ULW_ALPHA = 0x00000002
AC_SRC_ALPHA = 0x00000001


# ------------------------------------------------------------------ noise / gradients
def _value_noise(h: int, w: int, cells: int, rng: random.Random) -> "np.ndarray":
    """Smooth value noise: a coarse random grid, bilinearly upsampled."""
    grid = np.array([[rng.random() for _ in range(cells + 1)] for _ in range(cells + 1)],
                    dtype=np.float32)
    ys = np.linspace(0, cells, h, dtype=np.float32)
    xs = np.linspace(0, cells, w, dtype=np.float32)
    y0 = np.floor(ys).astype(int).clip(0, cells - 1)
    x0 = np.floor(xs).astype(int).clip(0, cells - 1)
    fy = (ys - y0)[:, None]
    fx = (xs - x0)[None, :]
    fy = fy * fy * (3 - 2 * fy)
    fx = fx * fx * (3 - 2 * fx)
    a = grid[np.ix_(y0, x0)]
    b = grid[np.ix_(y0, x0 + 1)]
    c = grid[np.ix_(y0 + 1, x0)]
    d = grid[np.ix_(y0 + 1, x0 + 1)]
    top = a * (1 - fx) + b * fx
    bottom = c * (1 - fx) + d * fx
    return top * (1 - fy) + bottom * fy


def _fractal(h: int, w: int, octaves: int, rng: random.Random) -> "np.ndarray":
    total = np.zeros((h, w), dtype=np.float32)
    amp, norm, cells = 1.0, 0.0, 3
    for _ in range(octaves):
        total += amp * _value_noise(h, w, cells, rng)
        norm += amp
        amp *= 0.5
        cells *= 2
    return total / max(norm, 1e-6)


def _radial(h: int, w: int, cx: float, cy: float, radius: float,
            power: float = 2.0) -> "np.ndarray":
    ys = (np.arange(h, dtype=np.float32)[:, None] - cy) / max(radius, 1.0)
    xs = (np.arange(w, dtype=np.float32)[None, :] - cx) / max(radius, 1.0)
    dist = np.sqrt(xs * xs + ys * ys)
    return np.clip(1.0 - dist, 0.0, 1.0) ** power


# ------------------------------------------------------------------ effects
def _rgba(alpha: "np.ndarray", colour) -> Image.Image:
    """Compose a colour over an alpha field into a straight-alpha RGBA image."""
    a = np.clip(alpha, 0.0, 1.0)
    h, w = a.shape
    rgb = np.zeros((h, w, 3), dtype=np.float32)
    for i, c in enumerate(colour):
        rgb[..., i] = c
    arr = np.dstack([rgb, a * 255.0]).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def _bloom(img: Image.Image, radius: int = 12) -> Image.Image:
    """Add a soft glow: the frame plus a blurred copy of its own light."""
    glow = img.filter(ImageFilter.GaussianBlur(radius))
    return Image.alpha_composite(Image.new("RGBA", img.size, (0, 0, 0, 0)), glow) \
        if False else Image.alpha_composite(img, glow)


def _meteor_frame(w: int, h: int, t: float, *, colour=(255, 226, 196),
                  period: float = 6.0, seed: int = 0, erratic: bool = True) -> Image.Image:
    """A meteor crossing the sky: a continuous, tapered trail with a bright head.

    The trail is accumulated as gaussian falloff along the path (not stamped discs), so it
    reads as one streak of light rather than a string of beads.
    """
    rng = random.Random(seed)
    cycle = (t % period) / period
    x0 = -0.08 * w
    y0 = 0.16 * h + rng.uniform(-0.04, 0.04) * h
    x1 = 1.08 * w
    bend = rng.uniform(-0.16, 0.16) * h if erratic else 0.0
    head = cycle * 1.3
    steps = 420
    alpha = np.zeros((h, w), dtype=np.float32)
    ys = np.arange(h, dtype=np.float32)[:, None]
    xs = np.arange(w, dtype=np.float32)[None, :]
    base_r = max(1.4, w * 0.0026)
    for i in range(steps):
        s_ = head - i * 0.0030
        if not (0.0 <= s_ <= 1.0):
            continue
        cx = x0 + (x1 - x0) * s_
        cy = y0 + (0.60 * h - y0) * s_ + bend * math.sin(math.pi * s_)
        fall = (1.0 - i / steps) ** 1.6
        radius = base_r * (0.45 + 0.55 * (1.0 - i / steps)) + 1.0
        d2 = (xs - cx) ** 2 + (ys - cy) ** 2
        alpha += np.exp(-d2 / (2.0 * radius * radius)) * fall * 0.85
    # the head: a small, harder core so the meteor has a point of light
    s_head = head
    if 0.0 <= s_head <= 1.0:
        hx = x0 + (x1 - x0) * s_head
        hy = y0 + (0.60 * h - y0) * s_head + bend * math.sin(math.pi * s_head)
        d2 = (xs - hx) ** 2 + (ys - hy) ** 2
        alpha += np.exp(-d2 / (2.0 * (base_r * 1.25) ** 2)) * 1.4
    if float(alpha.max()) <= 0.0:
        return Image.new("RGBA", (w, h), (0, 0, 0, 0))
    img = _rgba(np.clip(alpha, 0.0, 1.0), colour)
    return _bloom(img, max(2, int(w * 0.004)))


def _moon_frame(w: int, h: int, t: float, *, colour=(214, 92, 104),
                cx=0.76, cy=0.24, r=0.115) -> Image.Image:
    """A moon: a lit sphere with limb darkening, mottled maria and an outer glow."""
    rng = random.Random(11)
    px, py = cx * w, cy * h
    radius = r * min(w, h)
    ys = (np.arange(h, dtype=np.float32)[:, None] - py) / radius
    xs = (np.arange(w, dtype=np.float32)[None, :] - px) / radius
    dist = np.sqrt(xs * xs + ys * ys)
    inside = np.clip(1.0 - dist, 0.0, 1.0)
    # spherical shading: the limb falls off, the terminator leans to the lower-left
    light = np.clip(0.55 + 0.45 * (-0.35 * xs - 0.45 * ys), 0.0, 1.0)
    limb = np.sqrt(np.clip(1.0 - dist * dist, 0.0, 1.0)) ** 0.32
    # the maria must vary over the disc, not over the screen: build the noise small and
    # upsample it onto the moon's footprint, or every moon looks like flat paint
    dsize = max(8, int(radius * 2))
    small = Image.fromarray((_value_noise(dsize // 4 or 8, dsize // 4 or 8, 7, rng) * 255)
                            .astype("uint8")).resize((dsize, dsize), Image.BICUBIC)
    maria = np.zeros((h, w), dtype=np.float32)
    x0 = int(round(px - radius))
    y0 = int(round(py - radius))
    xs0, ys0 = max(0, x0), max(0, y0)
    xs1, ys1 = min(w, x0 + dsize), min(h, y0 + dsize)
    if xs1 > xs0 and ys1 > ys0:
        patch = np.asarray(small, dtype=np.float32)[ys0 - y0:ys1 - y0, xs0 - x0:xs1 - x0]
        maria[ys0:ys1, xs0:xs1] = patch / 255.0
    body = inside * limb * (0.58 + 0.52 * light) * (0.38 + 0.86 * maria)
    alpha = np.clip(body, 0.0, 1.0)
    base = np.array(colour, dtype=np.float32)
    shade = (0.78 + 0.34 * maria)[..., None]
    rgb = np.clip(base[None, None, :] * shade, 0, 255)
    arr = np.dstack([rgb, alpha * 255.0]).astype(np.uint8)
    img = Image.fromarray(arr, "RGBA")
    glow = _rgba(np.clip(_radial(h, w, px, py, radius * 3.2, power=2.8) * 0.45, 0, 1),
                 (255, 236, 214))
    return _bloom(Image.alpha_composite(glow, img), max(2, int(radius * 0.06)))


def _stars_frame(w: int, h: int, t: float, *, count: int = 420,
                 tint=(206, 222, 255)) -> Image.Image:
    """A high, ticketed sky: a noise nebula plus a field of twinkling stars."""
    rng = random.Random(5)
    neb = _fractal(h, w, 5, rng)
    neb = np.clip((neb - 0.45) * 1.6, 0.0, 1.0) ** 1.4
    alpha = neb * 0.35
    ys = np.arange(h, dtype=np.float32)[:, None]
    xs = np.arange(w, dtype=np.float32)[None, :]
    for i in range(count):
        sx = rng.random() * w
        sy = rng.random() * h * 0.9
        b = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(t * (0.7 + rng.random()) + i))
        size = 0.7 + rng.random() * 1.5
        dist = np.sqrt((xs - sx) ** 2 + (ys - sy) ** 2)
        alpha += (dist < size * 2.2).astype(np.float32) * b * 0.55
    img = _rgba(np.clip(alpha, 0, 1), tint)
    return _bloom(img, 3)


def _dawn_frame(w: int, h: int, t: float, *, bright: bool = True) -> Image.Image:
    """The Dawn Device: a low sun and the light it throws up into the sky."""
    rng = random.Random(3)
    px, py = 0.5 * w, (1.02 if bright else 1.16) * h
    radius = (0.34 if bright else 0.24) * min(w, h)
    core = _radial(h, w, px, py, radius, power=1.1)
    haze = _radial(h, w, px, py, radius * 2.6, power=1.9)
    dust = _fractal(h, w, 4, rng)
    alpha = np.clip(core * (0.9 if bright else 0.55) + haze * 0.45 * (0.8 + 0.2 * dust),
                    0.0, 1.0)
    colour = (255, 226, 168) if bright else (168, 182, 214)
    return _bloom(_rgba(alpha, colour), 22)


# ------------------------------------------------------------------ the window
class SkyOverlay:
    def __init__(self, root, top, *, on_log=None, compact: bool = True,
                 compact_size=(420, 300)):
        self.root = root
        self.top = top
        self.on_log = on_log
        self._hwnd = None
        self._enabled = True
        self._preview: Optional[tuple] = None      # (event, until_ts)
        self._last_key: Optional[str] = None
        self._last_log: Optional[str] = None
        self._dib = None
        self._dib_dc = None
        self._dib_bits = None
        self._size = (0, 0)
        self._frame = 0
        self._started = time.time()
        self._compact = compact
        self._compact_size = compact_size
        self._tick()

    # -- window plumbing ---------------------------------------------------------
    def _ensure_window(self) -> bool:
        if self._hwnd:
            return True
        try:
            top = self.top
            top.overrideredirect(True)
            top.attributes("-topmost", True)
            top.attributes("-alpha", 0.0)           # it is painted by UpdateLayeredWindow only
            hwnd = user32.GetAncestor(top.winfo_id(), 2)      # GA_ROOT
            style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
            user32.SetWindowLongW(hwnd, GWL_EXSTYLE,
                                  style | WS_EX_LAYERED | WS_EX_TRANSPARENT |
                                  WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW)
            if self._compact:
                # a wonder is an object on the desktop, not a takeover of it
                w, h = self._compact_size
                x = max(0, (user32.GetSystemMetrics(0) - w) // 2)
                y = max(0, int(user32.GetSystemMetrics(1) * 0.18))
            else:
                x = user32.GetSystemMetrics(76)     # SM_XVIRTUALSCREEN
                y = user32.GetSystemMetrics(77)
                w = user32.GetSystemMetrics(78) or user32.GetSystemMetrics(0)
                h = user32.GetSystemMetrics(79) or user32.GetSystemMetrics(1)
            self._size = (w, h)
            top.geometry(f"{w}x{h}+{x}+{y}")
            top.deiconify()
            user32.ShowWindow(hwnd, 8)              # SW_SHOWNA: show without activating
            self._hwnd = hwnd
            self._make_dib(w, h)
            return True
        except Exception:
            return False

    def _make_dib(self, w: int, h: int) -> None:
        class BITMAPINFOHEADER(ctypes.Structure):
            _fields_ = [("biSize", wt.DWORD), ("biWidth", wt.LONG), ("biHeight", wt.LONG),
                        ("biPlanes", wt.WORD), ("biBitCount", wt.WORD),
                        ("biCompression", wt.DWORD), ("biSizeImage", wt.DWORD),
                        ("biXPelsPerMeter", wt.LONG), ("biYPelsPerMeter", wt.LONG),
                        ("biClrUsed", wt.DWORD), ("biClrImportant", wt.DWORD)]

        class BITMAPINFO(ctypes.Structure):
            _fields_ = [("bmiHeader", BITMAPINFOHEADER), ("bmiColors", wt.DWORD * 3)]

        bmi = BITMAPINFO()
        bmi.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
        bmi.bmiHeader.biWidth = w
        bmi.bmiHeader.biHeight = -h                 # top-down
        bmi.bmiHeader.biPlanes = 1
        bmi.bmiHeader.biBitCount = 32
        bmi.bmiHeader.biCompression = 0
        screen_dc = user32.GetDC(0)
        bits = ctypes.c_void_p()
        self._dib = gdi32.CreateDIBSection(screen_dc, ctypes.byref(bmi), 0,
                                           ctypes.byref(bits), None, 0)
        self._dib_dc = gdi32.CreateCompatibleDC(screen_dc)
        gdi32.SelectObject(self._dib_dc, self._dib)
        self._dib_bits = bits
        user32.ReleaseDC(0, screen_dc)

    def _blit(self, img: Image.Image) -> None:
        if not self._hwnd or self._dib is None:
            return
        w, h = self._size
        if img.size != (w, h):
            img = img.resize((w, h), Image.BILINEAR)
        # premultiplied BGRA is what UpdateLayeredWindow expects
        arr = np.array(img, dtype=np.float32)
        alpha = arr[..., 3:4] / 255.0
        rgb = arr[..., :3][..., ::-1] * alpha
        bgra = np.dstack([rgb, arr[..., 3:4]]).astype(np.uint8)
        ctypes.memmove(self._dib_bits, bgra.ctypes.data, bgra.nbytes)

        class BLENDFUNCTION(ctypes.Structure):
            _fields_ = [("BlendOp", ctypes.c_ubyte), ("BlendFlags", ctypes.c_ubyte),
                        ("SourceConstantAlpha", ctypes.c_ubyte),
                        ("AlphaFormat", ctypes.c_ubyte)]

        blend = BLENDFUNCTION(0, 0, 255, AC_SRC_ALPHA)
        src_pos = wt.POINT(0, 0)
        size = wt.SIZE(w, h)
        x = user32.GetSystemMetrics(76)
        y = user32.GetSystemMetrics(77)
        dst = wt.POINT(x, y)
        user32.UpdateLayeredWindow(self._hwnd, 0, ctypes.byref(dst), ctypes.byref(size),
                                   self._dib_dc, ctypes.byref(src_pos), 0,
                                   ctypes.byref(blend), ULW_ALPHA)

    # -- public ------------------------------------------------------------------
    def set_enabled(self, on: bool) -> None:
        self._enabled = on
        if not on:
            self.clear()

    @property
    def enabled(self) -> bool:
        return self._enabled

    def preview(self, key: str, seconds: float = 12.0) -> bool:
        event = next((e for e in astronomy.EVENTS if e.key == key), None)
        if event is None:
            return False
        # a preview is explicit: show it even if the automatic sky is switched off
        self._enabled = True
        self._preview = (event, time.time() + seconds)
        self._last_key = None
        return True

    def clear(self) -> None:
        if self._hwnd:
            blank = Image.new("RGBA", self._size, (0, 0, 0, 0))
            self._blit(blank)

    def current(self) -> Optional[astronomy.AstroEvent]:
        """What should be playing right now (a preview wins over the schedule)."""
        if self._preview:
            event, until = self._preview
            if time.time() < until:
                return event
            self._preview = None
        live = astronomy.active_at(datetime.now())
        return live[0][0] if live else None

    # -- frame loop ----------------------------------------------------------------
    def _tick(self) -> None:
        try:
            self._frame_once()
        except Exception:
            pass
        try:
            self.root.after(60, self._tick)
        except Exception:
            pass

    def _frame_once(self) -> None:
        if not self._enabled:
            return
        event = self.current()
        if event is None:
            if self._last_key is not None:
                self.clear()
                self._last_key = None
            return
        if not self._ensure_window():
            return
        w, h = self._size
        t = time.time() - self._started
        key = event.key
        if key == "thief-star" or key == "meteoric-eagle":
            colour = (236, 226, 255) if key == "meteoric-eagle" else (255, 226, 196)
            img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            img = Image.alpha_composite(img, _meteor_frame(
                w, h, t, colour=colour, period=6.0 if key == "meteoric-eagle" else 4.5,
                seed=3 if key == "meteoric-eagle" else 1))
        elif key == "thief-star-crimson":
            img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            img = Image.alpha_composite(img, _meteor_frame(
                w, h, t, colour=(224, 74, 88), period=3.2, seed=9, erratic=True))
            img = Image.alpha_composite(img, _rgba(
                _radial(h, w, w * 0.5, h * 0.5, min(w, h) * 0.9, 3.0) * 0.12, (120, 20, 40)))
        elif key in {"red-moon", "gold-moon"}:
            colour = (214, 92, 104) if key == "red-moon" else (238, 206, 132)
            img = _moon_frame(w, h, t, colour=colour)
        elif key == "dies-astrorum":
            img = _stars_frame(w, h, t)
        else:                                          # dawn kinds
            img = _dawn_frame(w, h, t, bright=(key == "dawn-blaze"))
        self._blit(img)
        if key != self._last_key:
            self._last_key = key
            if self.on_log:
                self.on_log(event)
