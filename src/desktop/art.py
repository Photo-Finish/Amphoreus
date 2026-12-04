# -*- coding: utf-8 -*-
"""Mem, on the desktop.

The creature is **official art** when it is present: `assets/pet/mem_official/mem.png`
(the render kept locally, not redistributed). Everything else here is transforms of that one
image — a gentle bob, a hop, a tilt, a dimming — so she moves without pretending to have
frames nobody has drawn.

If the official render is missing, a clearly-marked stand-in is drawn instead, so the pet
still runs on a fresh checkout.

Two rules from the desktop: **no drop shadow**, and **no semi-transparent fringe** — the
window is drawn with a colour key, so every pixel is either part of her or the key. The
final image is cropped to her silhouette, so the window has no empty margin.
"""
from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Optional, Tuple

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

ROOT = Path(__file__).resolve().parents[2]
OFFICIAL = ROOT / "assets" / "pet" / "mem_official" / "mem.png"
STATES_DIR = ROOT / "assets" / "pet" / "mem_states"

# a generated picture per mood wins over any transform of the one official still
STATE_FILES = {
    "sleep": "sleep.png", "happy": "happy.png", "annoyed": "annoyed.png",
    "dangle": "stretch.png", "look_left": "glance.png",
    "look_right": "glance.png",
}

FRAME_DIR = ROOT / "world_runtime" / "mem_frames"

SIZE = 118                     # the pet's height on the desktop, in pixels
STATES = ("idle", "happy", "worried", "sleep", "annoyed", "look_left", "look_right", "dangle")


# ---------------------------------------------------------------- official art
def official() -> Optional[Image.Image]:
    """The official render, cropped to her silhouette, or None."""
    try:
        img = Image.open(OFFICIAL).convert("RGBA")
        bbox = img.getbbox()
        return img.crop(bbox) if bbox else img
    except Exception:
        return None


def _hard_alpha(img: Image.Image) -> Image.Image:
    """Threshold alpha so no pixel blends into the window's colour key."""
    alpha = img.getchannel("A").point(lambda a: 255 if a >= 128 else 0)
    img.putalpha(alpha)
    return img


def _fit(img: Image.Image, height: int) -> Image.Image:
    ratio = height / img.height
    return img.resize((max(1, round(img.width * ratio)), height), Image.LANCZOS)


def _tilt(img: Image.Image, degrees: float) -> Image.Image:
    return img.rotate(degrees, resample=Image.BICUBIC, expand=True)


def _squash(img: Image.Image, sx: float, sy: float) -> Image.Image:
    """Stretch horizontally and squash vertically, for a held or landing pose."""
    w, h = img.size
    new = img.resize((max(1, int(w * sx)), max(1, int(h * sy))), Image.LANCZOS)
    canvas = Image.new("RGBA", (max(w, new.width), max(h, new.height)), (0, 0, 0, 0))
    canvas.alpha_composite(new, ((canvas.width - new.width) // 2, canvas.height - new.height))
    return canvas


def _sparkle(img: Image.Image) -> Image.Image:
    """A few small four-point stars, for the happy state."""
    d = ImageDraw.Draw(img)
    w, h = img.size
    for cx, cy, r in ((w * 0.14, h * 0.30, w * 0.045), (w * 0.88, h * 0.20, w * 0.035),
                      (w * 0.92, h * 0.56, w * 0.025)):
        d.polygon([(cx, cy - r), (cx + r * 0.32, cy - r * 0.32), (cx + r, cy),
                   (cx + r * 0.32, cy + r * 0.32), (cx, cy + r),
                   (cx - r * 0.32, cy + r * 0.32), (cx - r, cy),
                   (cx - r * 0.32, cy - r * 0.32)],
                  fill=(255, 246, 251, 240))
    return img


def _zzz(img: Image.Image) -> Image.Image:
    d = ImageDraw.Draw(img)
    w, h = img.size
    for i, _ in enumerate((1.0, 0.72)):
        d.text((w * 0.76 + i * w * 0.08, h * 0.08 + i * h * 0.10), "z",
               fill=(178, 154, 204, 240))
    return img


def _mark(img: Image.Image, char: str, colour) -> Image.Image:
    d = ImageDraw.Draw(img)
    w, h = img.size
    d.text((w * 0.86, h * 0.08), char, fill=colour)
    return img


def _compose(base: Image.Image, size: int) -> Dict[str, List[Image.Image]]:
    """Every mood as transforms of one still, on a shared canvas, bottom-centre anchored."""
    still = _fit(base, size)
    small = _fit(base, max(8, size - 2))
    variants: Dict[str, List[Tuple[Image.Image, int]]] = {
        "idle": [(still, 0), (small, 1)],
        "happy": [(_sparkle(_fit(base, size)), -size // 14),
                  (_sparkle(_fit(base, size)), -size // 7)],
        "worried": [(_mark(_tilt(_fit(base, size), -3.0), "!", (238, 186, 202, 245)), 0)],
        "sleep": [(_zzz(ImageEnhance.Brightness(_tilt(_fit(base, size), -7.0)).enhance(0.82)),
                   size // 18)],
        "annoyed": [(_mark(_tilt(_fit(base, size), 5.0), "!", (240, 150, 170, 245)),
                      size // 40)],
        "look_left": [(_tilt(_fit(base, size), 6.0), 0)],
        "look_right": [(_tilt(_fit(base, size), -6.0), 0)],
        "dangle": [(_squash(_fit(base, size), 1.05, 0.93), size // 30)],
    }

    width = max(im.width for seq in variants.values() for im, _ in seq)
    height = max(im.height + abs(dy) for seq in variants.values() for im, dy in seq) + 2
    out: Dict[str, List[Image.Image]] = {}
    for state, seq in variants.items():
        frames: List[Image.Image] = []
        for im, dy in seq:
            canvas = Image.new("RGBA", (width, height), (0, 0, 0, 0))
            canvas.alpha_composite(im, ((width - im.width) // 2, height - im.height + dy))
            frames.append(_hard_alpha(canvas))
        out[state] = frames
    return out


# ---------------------------------------------------------------- stand-in
def _stand_in(size: int) -> Image.Image:
    """A clearly stylised stand-in when the official render is absent (pink, winged ears)."""
    SS = 3
    w = h = size * SS
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    body = (242, 167, 195, 255)
    light = (255, 214, 230, 255)
    dark = (214, 133, 166, 255)
    cx, cy = w / 2, h * 0.60
    rx, ry = w * 0.26, h * 0.23
    for side in (-1, 1):                       # wing-shaped ears
        ex, ey = cx + side * rx * 0.62, cy - ry * 0.85
        d.polygon([(ex, ey + h * 0.10), (ex + side * w * 0.17, ey - h * 0.18),
                   (ex + side * w * 0.20, ey + h * 0.02), (ex + side * w * 0.04, ey + h * 0.12)],
                  fill=(236, 178, 210, 255))
        d.polygon([(ex + side * w * 0.03, ey), (ex + side * w * 0.14, ey - h * 0.13),
                   (ex + side * w * 0.15, ey - h * 0.02), (ex + side * w * 0.05, ey + h * 0.06)],
                  fill=(255, 240, 247, 255))
    d.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=body)
    d.ellipse((cx - rx * 0.55, cy + ry * 0.05, cx + rx * 0.55, cy + ry * 0.92), fill=light)
    for side in (-1, 1):                       # star-glitter blue eyes
        ex, ey = cx + side * rx * 0.38, cy - ry * 0.16
        d.ellipse((ex - w * 0.036, ey - w * 0.036, ex + w * 0.036, ey + w * 0.036),
                  fill=(86, 152, 214, 255), outline=dark, width=max(1, int(w * 0.006)))
        d.ellipse((ex - w * 0.014, ey - w * 0.026, ex + w * 0.004, ey - w * 0.008),
                  fill=(255, 255, 255, 235))
    d.ellipse((cx - w * 0.016, cy + ry * 0.18, cx + w * 0.016, cy + ry * 0.24),
              fill=(214, 106, 147, 255))
    return _hard_alpha(img.resize((size, size), Image.LANCZOS))


# ---------------------------------------------------------------- public
def _state_override(state: str, size: int):
    """A generated picture for this mood, if one has been drawn for it."""
    name = STATE_FILES.get(state)
    if not name:
        return None
    path = STATES_DIR / name
    if not path.is_file():
        return None
    try:
        img = Image.open(path).convert("RGBA")
        img = img.crop(img.getbbox() or (0, 0, img.width, img.height))
        if state == "look_right":
            img = img.transpose(Image.FLIP_LEFT_RIGHT)
        fitted = _fit(img, size)
        canvas = Image.new("RGBA", (fitted.width, fitted.height), (0, 0, 0, 0))
        canvas.alpha_composite(fitted)
        return _hard_alpha(canvas)
    except Exception:
        return None


def frames(size: int = SIZE) -> Dict[str, List[Image.Image]]:
    """Frames per mood, cached on disk and rebuilt if the cache is missing."""
    base = official()
    if base is None:
        built = _compose(_fit(_stand_in(size * 3), size), size)
    else:
        built = _compose(base, size)
    for state in list(built):
        override = _state_override(state, size)
        if override is not None:
            built[state] = [override, override]
    FRAME_DIR.mkdir(parents=True, exist_ok=True)
    out: Dict[str, List[Image.Image]] = {}
    for state, seq in built.items():
        cached: List[Image.Image] = []
        for i, im in enumerate(seq):
            path = FRAME_DIR / f"{state}_{i}_{size}.png"
            if path.is_file():
                try:
                    cached.append(Image.open(path).convert("RGBA"))
                    continue
                except Exception:
                    pass
            try:
                im.save(path)
            except Exception:
                pass
            cached.append(im)
        out[state] = cached
    return out


def canvas_size(size: int = SIZE) -> Tuple[int, int]:
    """The window size the frames need (cropped to her silhouette)."""
    seq = frames(size)
    w = max(im.width for s in seq.values() for im in s)
    h = max(im.height for s in seq.values() for im in s)
    return w, h


def overlay(kind: str, size: int = 96) -> Image.Image:
    """A small reaction mark: hearts for a stroke, a spark for a pat, a puff for annoyance."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if kind == "hearts":
        for i, (cx, cy, r) in enumerate(((0.34, 0.58, 0.15), (0.62, 0.34, 0.11))):
            rr = r * size
            d.ellipse((cx * size - rr, cy * size - rr * 0.9,
                       cx * size, cy * size + rr * 0.1), fill=(244, 122, 160, 240))
            d.ellipse((cx * size, cy * size - rr * 0.9,
                       cx * size + rr, cy * size + rr * 0.1), fill=(244, 122, 160, 240))
            d.polygon([(cx * size - rr, cy * size + rr * 0.15),
                       (cx * size + rr, cy * size + rr * 0.15),
                       (cx * size, cy * size + rr * 1.35)], fill=(244, 122, 160, 240))
    elif kind == "spark":
        cx, cy, r = size * 0.5, size * 0.42, size * 0.17
        d.polygon([(cx, cy - r), (cx + r * 0.3, cy - r * 0.3), (cx + r, cy),
                   (cx + r * 0.3, cy + r * 0.3), (cx, cy + r),
                   (cx - r * 0.3, cy + r * 0.3), (cx - r, cy),
                   (cx - r * 0.3, cy - r * 0.3)], fill=(255, 246, 210, 240))
    else:                                   # puff of annoyance
        for cx, cy, r in ((0.4, 0.5, 0.13), (0.58, 0.44, 0.10), (0.68, 0.56, 0.08)):
            d.ellipse((cx * size - r * size, cy * size - r * size,
                       cx * size + r * size, cy * size + r * size),
                      fill=(206, 198, 214, 220))
    return img.filter(ImageFilter.GaussianBlur(1.2))


def tray_icon(size: int = 64) -> Image.Image:
    base = official()
    if base is None:
        return _stand_in(size)
    head = base.crop((0, 0, base.width, min(base.height, base.width)))
    return _hard_alpha(_fit(head, size))
