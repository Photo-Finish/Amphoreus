# -*- coding: utf-8 -*-
"""A genuinely frosted card: capture the backdrop, blur it, tint it, draw text on top.

Tk always paints an opaque widget background, which is why DWM acrylic could not show through
the card (and why the card became invisible when the tint was pale). A layered window with
per-pixel alpha has no such background: the "glass" is the desktop behind it, blurred, and the
text is drawn at full opacity over it.

    frost = FrostCard(root)
    frost.render(x, y, lines, palette)      # x, y = top-left in physical pixels
"""
from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
from typing import List, Sequence, Tuple

from PIL import Image, ImageDraw, ImageFilter, ImageFont

user32 = ctypes.windll.user32
gdi32 = ctypes.windll.gdi32

WS_EX_LAYERED = 0x00080000
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_NOACTIVATE = 0x08000000
GWL_EXSTYLE = -20
ULW_ALPHA = 0x00000002
AC_SRC_ALPHA = 0x00000001


class BLENDFUNCTION(ctypes.Structure):
    _fields_ = [("BlendOp", ctypes.c_ubyte), ("BlendFlags", ctypes.c_ubyte),
                ("SourceConstantAlpha", ctypes.c_ubyte), ("AlphaFormat", ctypes.c_ubyte)]


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [("biSize", wt.DWORD), ("biWidth", wt.LONG), ("biHeight", wt.LONG),
                ("biPlanes", wt.WORD), ("biBitCount", wt.WORD),
                ("biCompression", wt.DWORD), ("biSizeImage", wt.DWORD),
                ("biXPelsPerMeter", wt.LONG), ("biYPelsPerMeter", wt.LONG),
                ("biClrUsed", wt.DWORD), ("biClrImportant", wt.DWORD)]


class BITMAPINFO(ctypes.Structure):
    _fields_ = [("bmiHeader", BITMAPINFOHEADER), ("bmiColors", wt.DWORD * 3)]


def capture(x: int, y: int, w: int, h: int) -> Image.Image:
    """The desktop underneath a rectangle, as RGB."""
    screen = user32.GetDC(0)
    try:
        mem = gdi32.CreateCompatibleDC(screen)
        bmp = gdi32.CreateCompatibleBitmap(screen, w, h)
        gdi32.SelectObject(mem, bmp)
        gdi32.BitBlt(mem, 0, 0, w, h, screen, int(x), int(y), 0x00CC0020)  # SRCCOPY

        class BMI(ctypes.Structure):
            _fields_ = BITMAPINFO._fields_

        bmi = BITMAPINFO()
        bmi.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
        bmi.bmiHeader.biWidth = w
        bmi.bmiHeader.biHeight = -h
        bmi.bmiHeader.biPlanes = 1
        bmi.bmiHeader.biBitCount = 32
        bmi.bmiHeader.biCompression = 0
        buf = ctypes.create_string_buffer(w * h * 4)
        gdi32.GetDIBits(mem, bmp, 0, h, buf, ctypes.byref(bmi), 0)
        img = Image.frombuffer("RGBA", (w, h), buf, "raw", "BGRA", 0, 1)
        gdi32.DeleteObject(bmp)
        gdi32.DeleteDC(mem)
        return img.convert("RGB")
    finally:
        user32.ReleaseDC(0, screen)


class FrostCard:
    def __init__(self, root, *, radius: int = 10, alpha: int = 150):
        import tkinter as tk

        self.root = root
        self.radius = radius
        self.pane_alpha = alpha
        self.top = tk.Toplevel(root)
        self.top.overrideredirect(True)
        self.top.attributes("-topmost", True)
        self.top.withdraw()
        self._hwnd = None
        self._dib = None
        self._dc = None
        self._bits = None
        self._size = (0, 0)

    def _ensure(self) -> None:
        if self._hwnd:
            return
        self.top.update_idletasks()
        hwnd = user32.GetAncestor(self.top.winfo_id(), 2)
        style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
        user32.SetWindowLongW(hwnd, GWL_EXSTYLE,
                              style | WS_EX_LAYERED | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE)
        self._hwnd = hwnd
        self.top.deiconify()

    def _dib_for(self, w: int, h: int) -> None:
        if self._size == (w, h):
            return
        screen = user32.GetDC(0)
        bmi = BITMAPINFO()
        bmi.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
        bmi.bmiHeader.biWidth = w
        bmi.bmiHeader.biHeight = -h
        bmi.bmiHeader.biPlanes = 1
        bmi.bmiHeader.biBitCount = 32
        bmi.bmiHeader.biCompression = 0
        bits = ctypes.c_void_p()
        self._dib = gdi32.CreateDIBSection(screen, ctypes.byref(bmi), 0,
                                           ctypes.byref(bits), None, 0)
        self._dc = gdi32.CreateCompatibleDC(screen)
        gdi32.SelectObject(self._dc, self._dib)
        self._bits = bits
        self._size = (w, h)
        user32.ReleaseDC(0, screen)

    def render(self, x: int, y: int, lines: Sequence[Tuple[str, str]], palette: dict,
               *, head_px: int = 15, body_px: int = 14) -> Tuple[int, int]:
        """Blur what is behind, tint it, draw the lines, and paint the layered window."""
        self._ensure()
        try:
            head = ImageFont.truetype("segoeui.ttf", head_px)
            body = ImageFont.truetype("segoeui.ttf", body_px)
        except Exception:
            head = body = ImageFont.load_default()
        pad, gap = 10, 6
        probe = ImageDraw.Draw(Image.new("RGBA", (8, 8)))
        widths, heights = [], []
        for text, kind in lines:
            font = head if kind in {"head", "state"} else body
            box = probe.textbbox((0, 0), text or " ", font=font)
            widths.append(box[2] - box[0])
            try:
                asc, desc = font.getmetrics()
                heights.append(asc + desc)
            except Exception:
                heights.append(box[3] - box[1] + 4)
        w = max(widths) + pad * 2
        h = sum(heights) + gap * max(0, len(lines) - 1) + pad * 2

        # the frost: the real desktop, blurred heavily, then tinted
        try:
            backdrop = capture(x, y, w, h).filter(ImageFilter.GaussianBlur(self.radius))
        except Exception:
            backdrop = Image.new("RGB", (w, h), palette["card"])
        tint = Image.new("RGB", (w, h), palette["card"])
        glass = Image.blend(backdrop, tint, 0.55).convert("RGBA")
        glass.putalpha(self.pane_alpha)

        layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        layer.alpha_composite(glass)
        draw = ImageDraw.Draw(layer)
        border = palette.get("border")
        if border:
            draw.rounded_rectangle((0, 0, w - 1, h - 1), radius=8,
                                   outline=(border[0], border[1], border[2], 210), width=1)
        yy = pad
        for text, kind in lines:
            font = head if kind in {"head", "state"} else body
            colour = palette["text"] if kind == "head" else palette["dim"]
            if kind == "state":
                colour = palette["state_ok"] if text.startswith("● running") else palette["state_bad"]
            draw.text((pad, yy), text, font=font, fill=colour + (255,))
            box = draw.textbbox((pad, yy), text or " ", font=font)
            yy = box[3] + gap

        self._dib_for(w, h)
        arr = __import__("numpy").array(layer, dtype=__import__("numpy").float32)
        a = arr[..., 3:4] / 255.0
        bgra = __import__("numpy").dstack([arr[..., 2::-1] * a, arr[..., 3:4]]).astype(
            __import__("numpy").uint8)
        ctypes.memmove(self._bits, bgra.ctypes.data, bgra.nbytes)
        src = wt.POINT(0, 0)
        size = wt.SIZE(w, h)
        dst = wt.POINT(int(x), int(y))
        blend = BLENDFUNCTION(0, 0, 255, AC_SRC_ALPHA)
        user32.UpdateLayeredWindow(self._hwnd, 0, ctypes.byref(dst), ctypes.byref(size),
                                   self._dc, ctypes.byref(src), 0, ctypes.byref(blend),
                                   ULW_ALPHA)
        return w, h

    def hide(self) -> None:
        try:
            self.top.withdraw()
        except Exception:
            pass

    def show(self) -> None:
        try:
            self.top.deiconify()
        except Exception:
            pass
