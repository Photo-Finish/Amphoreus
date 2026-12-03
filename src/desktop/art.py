# -*- coding: utf-8 -*-
"""Mem's frames, drawn with PIL — a small pink creature, furry, a little like a little dog.

Nothing here is photographic or traced: the creature is built from soft ellipses, a fur
edge made of short jittered strokes, and a few expressions. That keeps the pet shipping
with the project instead of depending on art that does not exist yet, and it means her
mood can be a parameter (`idle`, `blink`, `happy`, `worried`, `sleep`).

All frames are cached under `world_runtime/mem_frames/` and rebuilt only when missing.
"""
from __future__ import annotations

import math
import random
from pathlib import Path
from typing import Dict, List

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[2]
FRAME_DIR = ROOT / "world_runtime" / "mem_frames"

SIZE = 160
SS = 3                       # supersampling factor for smooth edges

BODY = (242, 167, 195, 255)
BODY_LIGHT = (255, 211, 227, 255)
BODY_DARK = (214, 133, 166, 255)
BELLY = (255, 226, 236, 255)
EAR_IN = (226, 140, 172, 255)
EYE = (58, 36, 48, 255)
BLUSH = (245, 143, 180, 255)
NOSE = (214, 106, 147, 255)

STATES = ("idle", "blink", "happy", "worried", "sleep")


def _fur(draw: ImageDraw.ImageDraw, cx: float, cy: float, rx: float, ry: float,
         rng: random.Random, colour, count: int = 190) -> None:
    """A fuzzy edge: short strokes leaning outward from an ellipse."""
    for i in range(count):
        a = 2 * math.pi * i / count + rng.uniform(-0.05, 0.05)
        x = cx + math.cos(a) * rx
        y = cy + math.sin(a) * ry
        length = rng.uniform(rx * 0.028, rx * 0.062)
        wob = rng.uniform(-0.22, 0.22)
        x2 = x + math.cos(a + wob) * length
        y2 = y + math.sin(a + wob) * length
        shade = tuple(min(255, max(0, c + rng.randint(-5, 7))) for c in colour[:3]) + (255,)
        draw.line((x, y, x2, y2), fill=shade, width=max(1, int(rx * 0.013)))


def _draw_mem(state: str, size: int = SIZE) -> Image.Image:
    rng = random.Random(7)                    # deterministic frames, not fuzzy noise
    w = h = size * SS
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx, cy = w / 2, h * 0.54
    rx, ry = w * 0.30, h * 0.27

    # tail first, so the body overlaps its root
    wag = {"happy": 0.30, "idle": 0.05, "blink": 0.03, "worried": -0.12, "sleep": -0.2}[state]
    tx = cx + rx * 0.92
    ty = cy + ry * 0.30
    d.arc((tx - w * 0.06, ty - h * 0.10 + wag * h * 0.02,
           tx + w * 0.10, ty + h * 0.02 + wag * h * 0.02),
          start=300, end=120, fill=BODY, width=int(w * 0.035))

    # soft shadow under her
    shadow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).ellipse(
        (cx - rx * 0.9, cy + ry * 0.82, cx + rx * 0.9, cy + ry * 1.02),
        fill=(60, 30, 40, 55))
    img = Image.alpha_composite(img, shadow.filter(ImageFilter.GaussianBlur(w * 0.012)))
    d = ImageDraw.Draw(img)

    # ears (floppy, dog-like)
    for side in (-1, 1):
        ex = cx + side * rx * 0.72
        ey = cy - ry * 0.62
        d.ellipse((ex - w * 0.075, ey - h * 0.075, ex + w * 0.075, ey + h * 0.10),
                  fill=BODY, outline=BODY_DARK, width=max(1, int(w * 0.006)))
        d.ellipse((ex - w * 0.042, ey - h * 0.040, ex + w * 0.042, ey + h * 0.062),
                  fill=EAR_IN)

    # body
    d.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=BODY)
    _fur(d, cx, cy, rx, ry, rng, BODY)
    d.ellipse((cx - rx * 0.58, cy - ry * 0.05, cx + rx * 0.58, cy + ry * 0.88),
              fill=BELLY)

    # feet
    for side in (-1, 1):
        fx = cx + side * rx * 0.42
        fy = cy + ry * 0.86
        d.ellipse((fx - w * 0.055, fy - h * 0.028, fx + w * 0.055, fy + h * 0.030),
                  fill=BODY_LIGHT)

    # face
    eye_y = cy - ry * 0.16
    eye_dx = rx * 0.40
    eye_r = w * 0.030
    if state in {"blink", "sleep"}:
        for side in (-1, 1):
            ex = cx + side * eye_dx
            d.arc((ex - eye_r, eye_y - eye_r * 0.8, ex + eye_r, eye_y + eye_r * 0.8),
                  start=200, end=340, fill=EYE, width=max(2, int(w * 0.008)))
    elif state == "happy":
        for side in (-1, 1):
            ex = cx + side * eye_dx
            d.arc((ex - eye_r, eye_y - eye_r * 0.1, ex + eye_r, eye_y + eye_r * 1.1),
                  start=200, end=340, fill=EYE, width=max(2, int(w * 0.009)))
    else:
        droop = 0.0 if state == "idle" else ry * 0.05
        for side in (-1, 1):
            ex = cx + side * eye_dx
            d.ellipse((ex - eye_r, eye_y - eye_r + droop,
                       ex + eye_r, eye_y + eye_r + droop), fill=EYE)
            d.ellipse((ex - eye_r * 0.42, eye_y - eye_r * 0.55,
                       ex - eye_r * 0.02, eye_y - eye_r * 0.05),
                      fill=(255, 255, 255, 235))
        if state == "worried":
            for side in (-1, 1):
                ex = cx + side * eye_dx
                d.line((ex - eye_r, eye_y - eye_r * 1.5, ex + eye_r, eye_y - eye_r * 1.05),
                       fill=BODY_DARK, width=max(2, int(w * 0.007)))

    # blush
    for side in (-1, 1):
        bx = cx + side * rx * 0.62
        by = eye_y + ry * 0.30
        d.ellipse((bx - w * 0.035, by - h * 0.018, bx + w * 0.035, by + h * 0.018),
                  fill=BLUSH[:3] + (110,))

    # nose + mouth
    nose_y = cy + ry * 0.10
    d.polygon([(cx - w * 0.016, nose_y), (cx + w * 0.016, nose_y),
               (cx, nose_y + h * 0.020)], fill=NOSE)
    if state == "happy":
        d.arc((cx - w * 0.030, nose_y + h * 0.010, cx + w * 0.030, nose_y + h * 0.055),
              start=0, end=180, fill=EYE, width=max(2, int(w * 0.007)))
    elif state == "worried":
        d.arc((cx - w * 0.028, nose_y + h * 0.035, cx + w * 0.028, nose_y + h * 0.070),
              start=180, end=360, fill=EYE, width=max(2, int(w * 0.006)))
    else:
        d.arc((cx - w * 0.022, nose_y + h * 0.008, cx + w * 0.022, nose_y + h * 0.040),
              start=10, end=170, fill=EYE, width=max(2, int(w * 0.006)))

    # sleep: a little z
    if state == "sleep":
        zx, zy = cx + rx * 0.62, cy - ry * 0.95
        for i, scale in enumerate((1.0, 0.7)):
            d.text((zx + i * w * 0.045, zy + i * h * 0.05), "z",
                   fill=(120, 90, 120, 220))

    return img.resize((size, size), Image.LANCZOS)


def frames(size: int = SIZE) -> Dict[str, List[Image.Image]]:
    """All frames, cached on disk so a restart does not redraw them."""
    out: Dict[str, List[Image.Image]] = {}
    FRAME_DIR.mkdir(parents=True, exist_ok=True)
    counts = {"idle": 2, "blink": 1, "happy": 2, "worried": 1, "sleep": 1}
    for state in STATES:
        seq: List[Image.Image] = []
        for i in range(counts[state]):
            path = FRAME_DIR / f"{state}_{i}_{size}.png"
            if path.is_file():
                try:
                    seq.append(Image.open(path).convert("RGBA"))
                    continue
                except Exception:
                    pass
            img = _draw_mem(state, size)
            seq.append(img)
            try:
                img.save(path)
            except Exception:
                pass
        out[state] = seq
    return out


def tray_icon(size: int = 64) -> Image.Image:
    """The head, on its own, for the system tray."""
    img = _draw_mem("idle", SIZE)
    crop = img.crop((int(SIZE * 0.20), int(SIZE * 0.16), int(SIZE * 0.80), int(SIZE * 0.76)))
    return crop.resize((size, size), Image.LANCZOS)
