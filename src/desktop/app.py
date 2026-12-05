# -*- coding: utf-8 -*-
"""Mem on the desktop, and the Monitor behind her.

Two windows, one process:

* the **pet** — a frameless, always-on-top Mem (official art, no shadow, no empty margin),
  draggable, with a compact card beside her: the in-world calendar, the next period, CPU/RAM,
  both GPUs with their VRAM, and the world state;
* the **monitor** — a normal window with World / Performance / Supervisor / Controls / Log.

A supervisor thread asks `supervisor.decide()` every half minute and, if the world is down
and auto-heal is on, starts it — unless someone else owns the chronicle. Closing hides; only
*Quit (stops the world)* ends the process, and it asks the engine to stop first.

Run it with `python -m src.desktop.app` (or `tools/start_pet.ps1` for no console window).
"""
from __future__ import annotations

import ctypes.wintypes as wt
import json
import threading
import time
from datetime import datetime
import tkinter as tk
from pathlib import Path
from tkinter import ttk
from typing import Optional

from PIL import Image, ImageTk

from src.desktop import (ambience, art, astronomy, dpi, frost, layout, mood as mood_mod,
                         sky, status, supervisor)

# before any Tk object exists: without this Windows stretches the window by 150%
DPI_AWARE = dpi.enable()

ROOT = Path(__file__).resolve().parents[2]
STATE_FILE = ROOT / "world_runtime" / "pet_state.json"
KEY = "#010203"                 # the transparency key; never used in the art
BG = "#221b24"
FG = "#f7e9f1"
DIM = "#b9a2b4"
ACCENT = "#f2a7c3"
BAD = "#e46a7f"
GOOD = "#8fd6a8"

REFRESH_MS = 2000
SUPERVISOR_S = 30
ANIM_MS = 260

_PET_H = dpi.px(art.SIZE)
_PET_W = _PET_H


def _measure_geometry_scale(root) -> float:
    """How many geometry units make one physical pixel.

    Measured with Tk's own reported width: `winfo_width` is physical, so 200 units that
    produce 133 physical pixels mean a factor of 1.5. This differs between a console process
    (per-monitor aware, factor 1.0) and pythonw (manifest system-aware, factor 1.5), which is
    exactly why it is measured rather than assumed.
    """
    probe = tk.Toplevel(root)
    probe.overrideredirect(True)
    try:
        probe.geometry("200x200+0+0")
        probe.update_idletasks()
        probe.update()
        width = probe.winfo_width()
        return round(200.0 / width, 3) if width > 0 else 1.0
    except Exception:
        return 1.0
    finally:
        probe.destroy()


def _load_state() -> dict:
    try:
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _save_state(state: dict) -> None:
    try:
        STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
        STATE_FILE.write_text(json.dumps(state, indent=2), encoding="utf-8")
    except Exception:
        pass


def _keyed(img: Image.Image) -> Image.Image:
    """Flatten against the key colour: the art is already hard-alpha, so nothing blends."""
    bg = Image.new("RGBA", img.size, KEY)
    return Image.alpha_composite(bg, img).convert("RGB")


def _configured_model(s: status.Snapshot) -> str:
    """The voice model the world is set to use, for when nothing is loaded yet."""
    for name in s.installed:
        if name.startswith("gemma4"):
            return name.split(":")[0]
    return s.installed[0].split(":")[0] if s.installed else "no model"


def _fmt_gpu(g: status.GpuDevice) -> str:
    """One line per adapter, in the compact readout shape: usage %, temperature, memory."""
    if g.kind == "dgpu":
        util = f"{g.util:3d}%" if g.util is not None else "  — "
        used = f"{g.used_gb:.1f}" if g.used_gb is not None else "—"
        return f"GPU {util}  {used}/{g.vram_gb:.1f}G"
    return f"iGPU  {g.vram_gb:.1f}G"


class PetApp:
    # ---------------------------------------------------------------- setup
    def __init__(self, *, with_tray: bool = True):
        self.root = tk.Tk()
        self.root.withdraw()
        self.root.title("Amphoreus · Mem")
        # one theme pixel = one physical pixel: no fractional resampling anywhere
        self.root.tk.call("tk", "scaling", 1.0)

        self.geom = _measure_geometry_scale(self.root)

        saved = _load_state()
        self.pos: list[int] = list(saved.get("pos") or [80, 520])
        self.auto_heal: bool = bool(saved.get("auto_heal", True))
        # an empty snapshot first: the windows must appear before any slow probe can run
        self.snap: status.Snapshot = status.Snapshot()
        self._last_action = 0.0
        self._last_verdict = "starting…"
        self._happy_until = 0.0
        self.mood = mood_mod.Mood()
        self.mood.bond = int(saved.get("bond", 0) or 0)
        self.mood.bond_today = int(saved.get("bond_today", 0) or 0)
        self.mood.bond_day = str(saved.get("bond_day", "") or "")
        self._hover_at = 0.0
        self._hover_from = (0, 0)
        self._reaction_top = None
        self._reaction_img = None
        self._reaction_kind = None
        self._frame = 0
        self._alive = True

        self.frames = {k: [ImageTk.PhotoImage(_keyed(im)) for im in v]
                       for k, v in art.frames(_PET_H).items()}
        self.pet_w, self.pet_h = art.canvas_size(_PET_H)

        self._build_pet()
        self._build_card()
        self._build_menu()
        self._build_monitor()

        self.sky_top = tk.Toplevel(self.root)
        self.sky_top.withdraw()
        self.sky = sky.SkyOverlay(self.root, self.sky_top,
                                  on_log=lambda ev: astronomy.log_event(
                                      ev, datetime.now(), "played on the desktop"))
        self.sky.set_enabled(bool(saved.get("astronomy", True)))

        self.tray = None
        if with_tray:
            try:
                from src.desktop.tray import TrayIcon

                self.tray = TrayIcon(
                    art.tray_icon(64),
                    callbacks={
                        "show": self.show_all,
                        "monitor": self.show_monitor,
                        "start": self.start_world,
                        "stop": self.stop_world,
                        "quit": self.quit_app,
                    },
                )
                self.tray.start()
            except Exception as exc:                 # the tray must never sink the pet
                supervisor.log(f"tray unavailable: {type(exc).__name__}: {exc}")

        supervisor.log(f"dpi aware={DPI_AWARE} scale={dpi.scale():.2f} "
                        f"geom={getattr(self, 'geom', 1.0)} "
                        f"pet={self.pet_w}x{self.pet_h} fonts={dpi.font(7)}")
        threading.Thread(target=self._supervisor_loop, daemon=True).start()
        self._last_touch = 0.0
        self._frame_ts = 0.0
        self.root.after(2000, self._watch_foreground)
        self.root.after(1000, self._hardware_tick)
        self._touch()
        self.root.protocol("WM_DELETE_WINDOW", self.hide_all)

    # ---------------------------------------------------------------- pet
    def _build_pet(self) -> None:
        self.pet = tk.Toplevel(self.root)
        self.pet.overrideredirect(True)
        self.pet.attributes("-topmost", True)
        try:
            self.pet.attributes("-transparentcolor", KEY)
        except Exception:
            pass
        self.pet.configure(bg=KEY)
        self.pet_img = tk.Label(self.pet, bd=0, bg=KEY, highlightthickness=0,
                                image=self.frames["idle"][0])
        self.pet_img.pack()
        self._place_pet()
        self.pet_img.bind("<ButtonPress-1>", self._drag_start)
        self.pet_img.bind("<B1-Motion>", self._drag_move)
        self.pet_img.bind("<ButtonRelease-1>", self._drag_end)
        self.pet_img.bind("<Button-3>", self._popup_menu)

        self.pet_img.bind("<ButtonPress-1>", self._touch, add="+")

    def _geom(self, x: int, y: int, w: int, h: int) -> str:
        g = getattr(self, "geom", 1.0) or 1.0
        return (f"{round(w * g)}x{round(h * g)}+{round(x * g)}+{round(y * g)}")

    def _geom_pos(self, x: int, y: int) -> str:
        g = getattr(self, "geom", 1.0) or 1.0
        return f"+{round(x * g)}+{round(y * g)}"

    def _place_physical(self, window, x: int, y: int, w: int = 0, h: int = 0) -> None:
        """Move (and optionally size) a Tk window in physical pixels."""
        import ctypes

        try:
            window.update_idletasks()
            hwnd = ctypes.windll.user32.GetAncestor(window.winfo_id(), 2)
            flags = 0x0004 | 0x0010                      # SWP_NOZORDER | SWP_NOACTIVATE
            if not w or not h:
                flags |= 0x0001                          # SWP_NOSIZE
            ctypes.windll.user32.SetWindowPos(hwnd, 0, int(x), int(y),
                                              int(w), int(h), flags)
        except Exception:
            g = getattr(self, "geom", 1.0) or 1.0
            window.geometry(f"{round(w * g)}x{round(h * g)}+{round(x * g)}+{round(y * g)}")

    def _screen(self):
        return dpi.screen()

    def _card_size(self):
        return getattr(self, "_card_box", (dpi.px(200), dpi.px(90)))

    def _place_pet(self) -> None:
        """Clamp Mem to the screen, then put the card on the side that fits."""
        sw, sh = self._screen()
        import ctypes

        try:
            hwnd = ctypes.windll.user32.GetAncestor(self.pet.winfo_id(), 2)
            rect = ctypes.wintypes.RECT()
            ctypes.windll.user32.GetWindowRect(hwnd, ctypes.byref(rect))
            real = (rect.right - rect.left, rect.bottom - rect.top)
            at = (rect.left, rect.top)
        except Exception:
            real, at = (self.pet_w, self.pet_h), (self.pos[0], self.pos[1])
        if real[0] <= 1 or real[1] <= 1:
            real = (self.pet_w, self.pet_h)
        (px_, py_), (cx_, cy_), side = layout.place(
            (self.pos[0], self.pos[1]), real, self._card_size(), (sw, sh))
        self.pos = [px_, py_]
        self._card_pos = (cx_, cy_)
        self._card_side = side
        self.pet.geometry(f"+{int(px_)}+{int(py_)}")

    def _fit_pet_to_image(self, tries: int = 3) -> None:
        """Make the window exactly the image's size, correcting for Tk's own DPI conversion.

        Measured behaviour differs between a console process and pythonw (a 147×205 request
        becomes 98×137 there), so the correction is measured rather than assumed: request,
        compare, multiply by target/actual, repeat.
        """
        try:
            img = self.frames["idle"][0]
            target_w, target_h = img.width(), img.height()
            req_w, req_h = target_w, target_h
            import ctypes

            for _ in range(tries):
                self.root.update_idletasks()
                self.root.update()
                # Tk reports the *requested* size; the OS applies its own DPI conversion, so
                # the honest measurement is the real window rect.
                hwnd = ctypes.windll.user32.GetAncestor(self.pet.winfo_id(), 2)
                rect = wt.RECT()
                ctypes.windll.user32.GetWindowRect(hwnd, ctypes.byref(rect))
                w, h = rect.right - rect.left, rect.bottom - rect.top
                if w <= 1 or h <= 1:
                    return
                supervisor.log(f"fit: measured {w}x{h}, target {target_w}x{target_h}, "
                               f"request {req_w}x{req_h}")
                if abs(w - target_w) <= 1 and abs(h - target_h) <= 1:
                    return
                req_w = max(1, round(req_w * target_w / w))
                req_h = max(1, round(req_h * target_h / h))
                self.pet.geometry(f"{req_w}x{req_h}+{int(self.pos[0])}+{int(self.pos[1])}")
        except Exception:
            pass

    def _ensure_reaction_window(self) -> None:
        if self._reaction_top is not None and self._reaction_top.winfo_exists():
            return
        self._reaction_top = tk.Toplevel(self.root)
        self._reaction_top.overrideredirect(True)
        self._reaction_top.attributes("-topmost", True)
        try:
            self._reaction_top.attributes("-transparentcolor", KEY)
        except Exception:
            pass
        self._reaction_top.configure(bg=KEY)
        self._reaction_label = tk.Label(self._reaction_top, bd=0, bg=KEY)
        self._reaction_label.pack()

    def _show_reaction(self, kind: str = "") -> None:
        """Show the current reaction mark beside her (hearts, spark, puff)."""
        now = time.time()
        kind = kind or self.mood.overlay(now) or ""
        if not kind:
            return
        self._ensure_reaction_window()
        img = art.overlay(kind, dpi.px(44))
        self._reaction_img = ImageTk.PhotoImage(_keyed(img))
        self._reaction_label.configure(image=self._reaction_img)
        self._reaction_kind = kind
        x = self.pos[0] + self.pet_w - dpi.px(18)
        y = self.pos[1] + dpi.px(6)
        self._reaction_top.geometry(f"+{int(x)}+{int(y)}")
        self._reaction_top.deiconify()
        self.root.after(1600, self._hide_reaction)

    def _hide_reaction(self) -> None:
        if self._reaction_top is not None and self._reaction_top.winfo_exists():
            self._reaction_top.withdraw()
        self._reaction_kind = None

    def _drag_start(self, event) -> None:
        self._drag_from = (event.x_root, event.y_root)
        self._drag_origin = (self.pet.winfo_x(), self.pet.winfo_y())
        self._dragged = False
        self._pressed = True
        self._dragging = True
        pending = getattr(self, "_deferred_id", None)
        if pending:
            try:
                self.root.after_cancel(pending)
            except Exception:
                pass
            self._deferred_id = None
        try:
            self.frost.hide()
        except Exception:
            pass

    def _drag_move(self, event) -> None:
        dx = event.x_root - self._drag_from[0]
        dy = event.y_root - self._drag_from[1]
        if abs(dx) + abs(dy) > 4:
            self._dragged = True
        self.pos = [self._drag_origin[0] + dx, self._drag_origin[1] + dy]
        # follow the pointer immediately; the card is placed once the drag settles, so the
        # frost capture never runs inside a motion event
        import ctypes

        try:
            hwnd = ctypes.windll.user32.GetAncestor(self.pet.winfo_id(), 2)
            ctypes.windll.user32.SetWindowPos(hwnd, 0, int(self.pos[0]), int(self.pos[1]),
                                              0, 0, 0x0001 | 0x0004 | 0x0010)
        except Exception:
            self.pet.geometry(f"+{int(self.pos[0])}+{int(self.pos[1])}")
        # the card is hidden during the drag: it is re-attached where she lands

    def _drag_card(self, dx: int, dy: int) -> None:
        """Move the card window with the pointer; the expensive glass render waits."""
        import ctypes

        try:
            fx, fy = getattr(self, "_card_pos", (0, 0))
            if not getattr(self, "_card_origin", None):
                self._card_origin = (fx, fy)
            ox, oy = self._card_origin
            hwnd = ctypes.windll.user32.GetAncestor(self.card.winfo_id(), 2)
            ctypes.windll.user32.SetWindowPos(hwnd, 0, int(ox + dx), int(oy + dy),
                                              0, 0, 0x0001 | 0x0004 | 0x0010)
        except Exception:
            pass

    def _reattach_card(self) -> None:
        """Place Mem (clamped), render the card where she now stands, then show it."""
        self._card_origin = None
        self._place_pet()
        try:
            self._update_card()
            self._card_sig = None            # force a repaint at the new position
            self._update_card()
            self.frost.show()
        except Exception:
            pass

    def _deferred_card(self) -> None:
        self._deferred_id = None
        if getattr(self, "_dragging", False):
            return                       # still moving: keep following, no glass render
        self._card_origin = None
        self._place_pet()
        try:
            self._update_card()          # re-render the glass where she now stands
        except Exception:
            pass
        if self._reaction_kind:
            self._show_reaction(self._reaction_kind)

    def _drag_end(self, _event) -> None:
        self._pressed = False
        self._dragging = False
        self.root.after(60, self._reattach_card)
        _save_state({"pos": self.pos, "auto_heal": self.auto_heal,
                     "astronomy": self.sky.enabled, "bond": self.mood.bond,
                     "bond_today": self.mood.bond_today, "bond_day": self.mood.bond_day})

    def _double_click(self, _event=None) -> None:
        """A hop and a spark, then the Monitor — she noticed you."""
        self.mood.pat(time.time())
        self._show_reaction("spark")
        self.show_monitor()

    def _greeting(self, _event=None) -> None:
        """Right-clicking her is a greeting: she wakes and looks at the pointer."""
        self.mood.wake(time.time(), 10.0)
        self._show_reaction("spark")

    def _hover_move(self, event) -> None:
        """A slow pass of the pointer across her is a stroke; she purrs."""
        now = time.time()
        x, y = event.x_root, event.y_root
        if now - self._hover_at > 0.8:
            self._hover_from = (x, y)
            self._hover_at = now
            return
        self.mood.glance_at(x, self.pos[0] + self.pet_w // 2)
        moved = abs(x - self._hover_from[0]) + abs(y - self._hover_from[1])
        if moved > 45:
            self.mood.stroke(now)
            self._hover_from = (x, y)
            self._show_reaction()

    # ---------------------------------------------------------------- card
    def _build_card(self) -> None:
        self.card = tk.Toplevel(self.root)
        self.card.overrideredirect(True)
        self.card.attributes("-topmost", True)
        self.card.configure(bg=BG)
        self.card_img = tk.Label(self.card, bd=0, bg=BG, highlightthickness=0)
        self.card_img.pack()
        self._card_photo = None
        self._card_lines: list = []
        self._card_box = (dpi.px(200), dpi.px(90))
        self.USE_FROST = True           # the frosted layer is the card
        self.frost = frost.FrostCard(self.root)                 # the solid card is replaced by the frosted one
        self._render_card()
        self._place_card()

    def _card_fonts(self):
        from PIL import ImageFont

        try:
            head = ImageFont.truetype("segoeui.ttf", 15)
            body = ImageFont.truetype("segoeui.ttf", 14)
        except Exception:
            head = body = ImageFont.load_default()
        return head, body

    def _render_card(self) -> None:
        if getattr(self, "_dragging", False):
            return
        """Draw the card as one RGBA image (background, then the lines, then the dot)."""
        from PIL import Image, ImageDraw

        head, body = self._card_fonts()
        try:
            sample_x = self.pos[0] + self.pet_w + dpi.px(120)
            sample_y = self.pos[1] + dpi.px(60)
            lum = ambience.luminance_of(ambience.sample_screen(sample_x, sample_y))
        except Exception:
            lum = 0.0
        pal = ambience.palette(lum)
        self._card_palette = pal
        lines = self._card_lines or [("Membrance", "head"), ("", "body")]
        pad = dpi.px(6)
        gap = dpi.px(3)
        try:
            probe = ImageDraw.Draw(Image.new("RGBA", (8, 8)))
            widths = []
            heights = []
            for text, kind in lines:
                font = head if kind == "head" else body
                box = probe.textbbox((0, 0), text or " ", font=font)
                widths.append(box[2] - box[0])
                heights.append(box[3] - box[1])
            w = max(widths) + pad * 2
            h = sum(heights) + gap * (len(lines) - 1) + pad * 2
        except Exception:
            w, h = dpi.px(180), dpi.px(90)
        if getattr(self, "USE_FROST", False):
            cx, cy = getattr(self, "_card_pos",
                             (self.pos[0] + self.pet_w + 2, self.pos[1] + 14))
            try:
                w_, h_ = self.frost.render(cx, cy, lines, pal,
                                           head_px=16, body_px=15)
                self._card_box = (w_, h_)
                return
            except Exception:
                pass
        card_rgb = pal["card"]
        img = Image.new("RGBA", (max(w, dpi.px(120)), max(h, dpi.px(60))),
                        (card_rgb[0], card_rgb[1], card_rgb[2], pal["alpha"]))
        draw = ImageDraw.Draw(img)
        # a rim, so a light card does not vanish on a white page
        border = pal.get("border")
        if border:
            draw.rectangle((0, 0, img.width - 1, img.height - 1),
                           outline=(border[0], border[1], border[2], 255),
                           width=max(1, dpi.px(1)))
        y = pad
        for text, kind in lines:
            font = head if kind == "head" else body
            colour = pal["text"] if kind == "head" else pal["dim"]
            if kind == "state":
                colour = pal["state_ok"] if text.startswith("● running") else pal["state_bad"]
            bold = kind == "head" or kind == "state"
            draw.text((pad, y), text, font=font, fill=colour,
                      stroke_width=1 if bold else 0, stroke_fill=colour)
            box = draw.textbbox((pad, y), text or " ", font=font)
            y = box[3] + gap
        self._card_photo = ImageTk.PhotoImage(_keyed(img))
        self.card_img.configure(image=self._card_photo)
        try:
            self.card.geometry("")          # let Tk take the image's size
            self.card.update_idletasks()
        except Exception:
            pass

    def _apply_glass(self) -> None:
        return
        """Ground glass for the card: DWM blur + tint; translucent alpha if unsupported."""
        import ctypes

        pal = getattr(self, "_card_palette", None)
        if not pal:
            return
        try:
            hwnd = ctypes.windll.user32.GetAncestor(self.card.winfo_id(), 2)
            if not pal.get("glass", True):
                self.card.attributes("-alpha", 1.0)
            elif not ambience.apply_acrylic(hwnd, pal["tint"], 190):
                self.card.attributes("-alpha", 0.94)
        except Exception:
            pass

    def _fit_card(self) -> None:
        """Place the card at the side layout.place() chose (right, or left near the edge)."""
        try:
            cx, cy = getattr(self, "_card_pos", (self.pos[0] + self.pet_w + 2,
                                                   self.pos[1] + 14))
            self.card.geometry(f"+{int(cx)}+{int(cy)}")
        except Exception:
            pass

    def _place_card(self) -> None:
        self._fit_card()

    # ---------------------------------------------------------------- menu
    def _build_menu(self) -> None:
        self.menu = tk.Menu(self.root, tearoff=0, bg=BG, fg=FG, font=dpi.font(9),
                            activebackground=ACCENT, activeforeground="#2a1f2b")
        self.menu.add_command(label="Advanced monitor…", command=self._menu(self.show_monitor))
        self.menu.add_separator()
        self.menu.add_command(label="Start world", command=self._menu(self.start_world))
        self.menu.add_command(label="Stop world", command=self._menu(self.stop_world))
        self.menu.add_separator()
        self.menu.add_command(label="Auto-heal: on", command=self._menu(self.toggle_auto_heal))
        self.menu.add_command(label="Low power: off", command=self._menu(self.toggle_low_power))
        self.menu.add_separator()
        self.menu.add_command(label="Astronomy: on", command=self._menu(self.toggle_astronomy))
        self.menu.add_command(label="Preview next wonder", command=self._menu(self.preview_wonder))
        self.menu.add_command(label="Next wonder…", command=self._menu(self.show_next_wonder))
        self.menu.add_command(label="Preview Thief Star", command=self._menu(self.preview_thief_star))
        self.menu.add_command(label="Astronomy log…", command=self._menu(self.open_astronomy_log))
        self.menu.add_separator()
        self.menu.add_command(label="Hide to tray", command=self._menu(self.hide_all))
        self.menu.add_command(label="Quit (stops the world)", command=self._menu(self.quit_app))

    def _menu(self, fn):
        """Wrap a menu command: run it after the menu closes, catch and log any failure."""
        def run():
            try:
                fn()
            except Exception as exc:
                try:
                    supervisor.log(f"menu {getattr(fn, '__name__', 'item')} failed: "
                                   f"{type(exc).__name__}: {exc}")
                    if getattr(self, "sky", None) is not None:
                        self.sky.clear()
                except Exception:
                    pass
        return lambda: self.root.after(10, run)

    def _popup_menu(self, event) -> None:
        self._sync_menu_labels()
        self.menu.tk_popup(event.x_root, event.y_root)

    def _sync_menu_labels(self) -> None:
        self.menu.entryconfigure(5, label=f"Auto-heal: {'on' if self.auto_heal else 'off'}")
        try:
            from src.world import power_mode

            low = power_mode.is_low_power()
        except Exception:
            low = False
        self.menu.entryconfigure(6, label=f"Low power: {'on' if low else 'off'}")
        self.menu.entryconfigure(8, label=f"Astronomy: {'on' if self.sky.enabled else 'off'}")

    # ---------------------------------------------------------------- monitor
    def _build_monitor(self) -> None:
        self.mon = tk.Toplevel(self.root)
        self.mon.title("Amphoreus · Mem — Monitor")
        self._place_physical(self.mon, self.pos[0] + self.pet_w + 250, self.pos[1], dpi.px(540), dpi.px(430))
        self.mon.configure(bg=BG)
        self.mon.protocol("WM_DELETE_WINDOW", self.hide_monitor)
        style = ttk.Style(self.mon)
        try:
            style.configure("TNotebook.Tab", font=dpi.font(11), padding=(dpi.px(8), dpi.px(4)))
        except Exception:
            pass
        nb = ttk.Notebook(self.mon)
        nb.pack(fill="both", expand=True, padx=dpi.px(8), pady=dpi.px(8))
        nb.configure(width=dpi.px(520), height=dpi.px(420))
        self.nb = nb
        self.tab_world = self._tab(nb, "World")
        self.tab_perf = self._tab(nb, "Performance")
        self.tab_sup = self._tab(nb, "Supervisor")
        self.tab_ctrl = self._tab(nb, "Controls")
        self.tab_life = self._tab(nb, "Life")
        self.life_text = tk.Text(self.tab_life, bg="#2a2230", fg=FG, bd=0, width=1,
                                 font=dpi.font(11, family="Consolas"), height=14,
                                 wrap="word")
        self.life_text.pack(fill="both", expand=True)
        self.tab_sky = self._tab(nb, "Sky")
        self.tab_log = self._tab(nb, "Log")

        self.sky_text = tk.Text(self.tab_sky, bg="#2a2230", fg=FG, bd=0, width=1,
                                font=dpi.font(11, family="Consolas"), height=14, wrap="word")
        self.sky_text.pack(fill="both", expand=True)

        self.world_text = tk.Text(self.tab_world, bg="#2a2230", fg=FG, bd=0, width=1,
                                  font=dpi.font(12, family="Consolas"), height=12, wrap="word")
        self.world_text.pack(fill="both", expand=True)
        self.perf_text = tk.Text(self.tab_perf, bg="#2a2230", fg=FG, bd=0, width=1,
                                 font=dpi.font(12, family="Consolas"), height=12, wrap="word")
        self.perf_text.pack(fill="both", expand=True)

        sup = tk.Frame(self.tab_sup, bg=BG)
        sup.pack(fill="both", expand=True)
        self.l_verdict = tk.Label(sup, text="—", bg=BG, fg=FG, anchor="w",
                                  font=dpi.font(12), wraplength=560, justify="left")
        self.l_verdict.pack(fill="x", pady=(6, 2))
        self.l_lastcheck = tk.Label(sup, text="", bg=BG, fg=DIM, anchor="w",
                                    font=dpi.font(8))
        self.l_lastcheck.pack(fill="x")
        self.var_heal = tk.BooleanVar(value=self.auto_heal)
        tk.Checkbutton(sup, text="Auto-heal: start the world when it is down",
                       font=dpi.font(10),
                       variable=self.var_heal, command=self._apply_heal,
                       bg=BG, fg=FG, selectcolor="#3a2f3d", activebackground=BG,
                       activeforeground=FG, anchor="w").pack(fill="x", pady=6)
        btns = tk.Frame(sup, bg=BG)
        btns.pack(fill="x", pady=4)
        for label, cmd in (("Check now", self.check_now), ("Start world", self.start_world),
                           ("Stop world", self.stop_world), ("Restart", self.restart_world)):
            tk.Button(btns, text=label, command=cmd, bg="#3a2f3d", fg=FG, bd=0,
                      font=dpi.font(10),
                      padx=8, pady=3, activebackground=ACCENT).pack(side="left", padx=3)

        ctrl = tk.Frame(self.tab_ctrl, bg=BG)
        ctrl.pack(fill="both", expand=True)
        self.var_low = tk.BooleanVar(value=False)
        tk.Checkbutton(ctrl, text="Low power (pause the Keeper's day, nights, encounters)",
                       font=dpi.font(10),
                       variable=self.var_low, command=self._apply_low,
                       bg=BG, fg=FG, selectcolor="#3a2f3d", activebackground=BG,
                       activeforeground=FG, anchor="w").pack(fill="x", pady=4)
        self.l_senses = tk.Label(ctrl, text="", bg=BG, fg=DIM, anchor="w",
                                 font=dpi.font(9), justify="left")
        self.l_senses.pack(fill="x", pady=4)
        self.l_autostart = tk.Label(ctrl, text="", bg=BG, fg=DIM, anchor="w",
                                    font=dpi.font(9), justify="left")
        self.l_autostart.pack(fill="x", pady=4)
        tk.Button(ctrl, text="Open world folder", command=self._open_folder,
                  font=dpi.font(10),
                  bg="#3a2f3d", fg=FG, bd=0, padx=8, pady=3).pack(anchor="w", pady=6)

        self.log_text = tk.Text(self.tab_log, bg="#2a2230", fg=FG, bd=0, width=1,
                                font=dpi.font(11, family="Consolas"), height=12, wrap="word")
        self.log_text.pack(fill="both", expand=True)
        self.mon.withdraw()

    def _tab(self, nb, name: str) -> tk.Frame:
        frame = tk.Frame(nb, bg=BG)
        nb.add(frame, text=name)
        return frame

    # ---------------------------------------------------------------- updates
    def _advance_frame(self, now: float) -> None:
        if now - getattr(self, "_frame_ts", 0.0) < 0.25:
            return
        self._frame_ts = now
        self._frame += 1
        if getattr(self, "_pressed", False) and getattr(self, "_dragged", False):
            state = "dangle"
        else:
            state = self.mood.state(time.time(), self.snap.period_name,
                                    self.snap.engine_alive)
        if state == "idle":
            pose = mood_mod.routine_pose(time.time(), self.snap.period_name)
            if pose:
                state = pose
        if state == "idle" and self.mood.glance:
            state = self.mood.glance
        if state == "idle" and self.snap.obstructions():
            state = "worried"
        if self._reaction_kind and time.time() >= self.mood.happy_until:
            self._reaction_kind = None
        seq = self.frames.get(state) or self.frames["idle"]
        self.pet_img.configure(image=seq[(self._frame // 2) % len(seq)])

    def _hardware_tick(self) -> None:
        """Sample once a second **off the UI thread**, so dragging never stutters."""
        import threading

        if getattr(self, "_sampling", False) or getattr(self, "_dragging", False):
            self.root.after(500, self._hardware_tick)
            return
        self._sampling = True

        def work():
            try:
                snap = status.collect(with_gpu=True, with_ollama=True)
            except Exception:
                snap = None
            def apply():
                self._sampling = False
                if snap is not None:
                    self.snap = snap
                    try:
                        self._update_card()
                        if self.mon.winfo_viewable():
                            self._update_monitor()
                    except Exception:
                        pass
                self.root.after(1000, self._hardware_tick)
            try:
                self.root.after(0, apply)
            except Exception:
                pass

        threading.Thread(target=work, daemon=True).start()

    def _touch(self, _event=None) -> None:
        """Everything happens when the user does something: refresh, then one frame."""
        now = time.time()
        if now - self._last_touch < 0.25:
            return
        self._last_touch = now
        try:
            self.snap = status.collect(with_gpu=True, with_ollama=True)
            self._update_card()
            if self.mon.winfo_viewable():
                self._update_monitor()
        except Exception as exc:
            supervisor.log(f"touch failed: {type(exc).__name__}: {exc}")
        self._advance_frame(now)

    def _refresh(self) -> None:
        if not self._alive:
            return
        try:
            self.snap = status.collect(with_gpu=True, with_ollama=True)
            self._update_card()
            if self.mon.winfo_viewable():
                self._update_monitor()
        except Exception as exc:
            supervisor.log(f"refresh failed: {type(exc).__name__}: {exc}")
        self.root.after(REFRESH_MS, self._refresh)

    def _update_card(self) -> None:
        s = self.snap
        line = s.world_line
        if " · " in line:
            parts = line.split(" · ")
            line = f"{parts[1].replace('Month of ', '')} · {parts[2]} {parts[3]}"
        gpus = s.gpus or []
        dgpu = next((g for g in gpus if g.kind == "dgpu"), None)
        igpu = next((g for g in gpus if g.kind == "igpu"), None)
        temp = f"{s.gpu_temp}°C" if s.gpu_temp is not None else ""
        gpu_text = ((_fmt_gpu(dgpu) + ("  " + temp if temp else "")) if dgpu
                    else "GPU n/a")
        model = s.resident_model.name.split(":")[0] if s.resident_model else _configured_model(s)
        state = f"● running · {model}" if s.engine_alive else "● stopped · click to start"
        self._card_lines = [
            (line, "head"),
            (f"{s.period_name or '—'} · next {status.hhmmss(s.next_period_s)}", "body"),
            (f"CPU {s.cpu_pct:3.0f}%  RAM {s.ram_used_gb:.1f}/{s.ram_total_gb:.1f}G", "body"),
            (gpu_text, "body"),
            (state, "state"),
        ]
        signature = (tuple(self._card_lines), getattr(self, "_card_dark", None))
        now = time.time()
        moved = getattr(self, "_card_sig_pos", None) != (self.pos[0], self.pos[1])
        due = now - getattr(self, "_frost_ts", 0.0) > 1.5
        if signature != getattr(self, "_card_sig", None) or moved or due:
            self._place_pet()
            self._render_card()
            self._card_sig = (tuple(self._card_lines), getattr(self, "_card_dark", None))
            self._card_sig_pos = (self.pos[0], self.pos[1])
            self._frost_ts = now

    def _update_monitor(self) -> None:
        s = self.snap
        obst = s.obstructions()
        up = status.hhmmss(s.engine_uptime_s)
        world = (
            f"in-world     {s.world_line}\n"
            f"period       {s.period_name or s.period}   next in {status.hhmmss(s.next_period_s)}\n"
            f"engine       pid {s.engine_pid or '—'} · "
            f"{'alive' if s.engine_alive else 'stopped'} · up {up}\n"
            f"owner        {s.owner}\n"
            f"bond         {self.mood.bond_today} today · {self.mood.bond} all time\n"
            f"chronicle    {s.chronicle_rows} rows · last {s.last_row or '—'}\n"
            f"ollama       {'up' if s.ollama_up else 'down'} · "
            f"{len(s.installed)} models installed\n"
            f"obstructions {', '.join(obst) if obst else 'none'}\n"
        )
        issues = status.validate(s)
        world += f"readings     {'ok' if not issues else '; '.join(issues)}\n"
        self._set_text(self.world_text, world)

        lines = [f"cpu          {s.cpu_pct:5.1f} %",
                 f"ram          {s.ram_used_gb:5.1f} / {s.ram_total_gb:.1f} GB"
                 f"   ({s.ram_pct:.0f} %)"]
        for g in (s.gpus or []):
            if g.kind == "dgpu":
                lines.append(f"nGPU         {g.name}")
                lines.append(f"  utilisation {g.util if g.util is not None else '—'} %")
                lines.append(f"  vram        {g.used_gb} / {g.vram_gb} GB")
            else:
                lines.append(f"iGPU         {g.name}")
                lines.append(f"  memory      {g.vram_gb} GB dedicated; shared with "
                             f"system RAM (up to ~{s.ram_total_gb / 2:.1f} GB)")
        if s.gpu_temp is not None:
            lines.append(f"  temperature {s.gpu_temp} °C")
        if s.models:
            lines.append("")
            lines.append("resident models (Ollama)")
            for m in s.models:
                weights = f"{m.weights_gb:.2f} GB weights" if m.weights_gb else "weights n/a"
                lines.append(f"  {m.name:20s} {weights} + {m.runtime_gb:.2f} GB runtime"
                             f"  {m.gpu_fraction:.0%} on GPU  ctx {m.ctx or '—'}")
        else:
            lines.append("")
            lines.append("resident models   none (the engine has not called yet)")
        if s.installed:
            lines.append("")
            lines.append("installed: " + ", ".join(s.installed))
        self._set_text(self.perf_text, "\n".join(lines) + "\n")

        self.l_verdict.configure(text=f"last verdict: {self._last_verdict}")
        self.l_lastcheck.configure(
            text=f"checks every {SUPERVISOR_S}s · auto-heal "
                 f"{'on' if self.auto_heal else 'off'}")
        try:
            from src.world import power_mode

            low = power_mode.is_low_power()
        except Exception:
            low = False
        self.var_low.set(low)
        self.l_senses.configure(
            text=f"senses: SENSES_MODE={os_environ('SENSES_MODE', 'default')} · "
                 f"eye={os_environ('VISION_MODEL', 'gemma4:e4b')} · "
                 f"ear={os_environ('AUDIO_MODEL', 'gemma3n')}")
        self.l_autostart.configure(text=self._autostart_text())
        self._update_life()
        self._update_sky()
        self._set_text(self.log_text, self._tail_logs())

    def _update_life(self) -> None:
        """Latest anecdotes, letters and where every Heir stands."""
        import json

        out = []
        try:
            state = json.loads((ROOT / "world_runtime" / "world_state.json")
                               .read_text(encoding="utf-8"))
        except Exception:
            state = {}
        places = state.get("agent_location") or {}
        if places:
            out.append("where the Heirs are")
            for cid, place in list(places.items())[:13]:
                name = str(cid).replace("-", " ").title()
                out.append(f"  {name:22s} {place}")
            out.append("")
        try:
            lines = (ROOT / "world_runtime" / "anecdotes.jsonl").read_text(
                encoding="utf-8").splitlines()[-4:]
            if lines:
                out.append("latest anecdotes")
                for line in lines:
                    d = json.loads(line)
                    who = str(d.get("heir", "?")).title()
                    raw = d.get("lines") or d.get("title") or ""
                    if isinstance(raw, (list, tuple)):
                        raw = " ".join(str(x) for x in raw)
                    text = str(raw)
                    out.append(f"  {who}: {text}")
                out.append("")
        except Exception:
            pass
        letters = state.get("letters") or state.get("mailbox") or []
        # letters written by the removed template system are not the engine's voice; hide them
        try:
            from src.world.world_events import is_legacy_letter

            hidden = sum(1 for m in letters if isinstance(m, dict)
                         and is_legacy_letter(str(m.get("text") or "")))
            letters = [m for m in letters if isinstance(m, dict)
                       and not is_legacy_letter(str(m.get("text") or ""))]
        except Exception:
            hidden = 0
        if letters:
            out.append("latest messages")
            if not letters and hidden:
                out.append(f"  ({hidden} older template letter{'s' if hidden != 1 else ''} "
                           f"hidden — written before the voice rework)")
            for msg in letters[-4:]:
                if isinstance(msg, dict):
                    body = str(msg.get("text") or msg.get("body") or "")
                    out.append(f"  {msg.get('from', '?')} → {msg.get('to', 'you')}: {body}")
                else:
                    out.append(f"  {str(msg)}")
        if not out:
            out = ["nothing new yet: no anecdotes, letters or positions recorded."]
        import textwrap

        wrapped = []
        for line in out:
            if not line.strip() or len(line) <= 96:
                wrapped.append(line)
                continue
            lead = len(line) - len(line.lstrip())
            indent = " " * lead
            wrapped.extend(textwrap.wrap(line, width=96, subsequent_indent=indent + "    ") or [line])
        self._set_text(self.life_text, "\n".join(wrapped) + "\n")

    def _update_sky(self) -> None:
        from datetime import datetime as _dt

        now = _dt.now()
        lines = []
        current = self.sky.current()
        nxt_begin, nxt = astronomy.next_event(now)
        lines.append(f"overlay      {'on' if self.sky.enabled else 'off'}")
        lines.append(f"now          {current.name if current else 'clear sky'}")
        if nxt is not None:
            wait = max(0, int((nxt_begin - now).total_seconds()))
            lines.append(f"next         {nxt.name} — {nxt_begin:%Y-%m-%d %H:%M} "
                         f"(in {wait // 3600}h {wait % 3600 // 60:02d}m) · "
                         f"{nxt.certainty_label}")
        lines.append("")
        lines.append("schedule (next 12)")
        for begin, event in astronomy.occurrences(now, days=120)[:12]:
            lines.append(f"  {begin:%Y-%m-%d %H:%M}  {event.name:34s} {event.certainty_label}")
        lines.append("")
        lines.append("catalogue")
        for row in astronomy.catalogue_rows():
            lines.append(f"  {row['name']:34s} {row['certainty']:15s} {row['rule']}")
            lines.append(f"      source: {row['source']}")
        lines.append("")
        lines.append("omissions (named in the databank, deliberately not scheduled)")
        for item in astronomy.OMISSIONS:
            lines.append(f"  {item['item']} — {item['why']}")
        log = astronomy.read_log(8)
        if log:
            lines.append("")
            lines.append("event log (last 8)")
            for entry in log:
                lines.append(f"  {entry['ts']}  {entry['name']}  ({entry['certainty']})")
        self._set_text(self.sky_text, "\n".join(lines) + "\n")

    def toggle_astronomy(self) -> None:
        on = not self.sky.enabled
        self.sky.set_enabled(on)
        _save_state({"pos": self.pos, "auto_heal": self.auto_heal, "astronomy": on})
        supervisor.log(f"astronomy {'on' if on else 'off'}")

    def preview_wonder(self) -> None:
        from datetime import datetime as _dt

        current = self.sky.current()
        if current is not None:
            begin = _dt.now()
        else:
            begin, current = astronomy.next_event(_dt.now())
        if current is None:
            return
        self.sky.preview(current.key, 15.0)
        astronomy.log_event(current, begin or _dt.now(), "previewed")
        self.root.after(15500, self.sky.clear)      # never leave a full-screen overlay up

    def preview_thief_star(self) -> None:
        """Preview the Thief Star directly, whatever else is scheduled."""
        from datetime import datetime as _dt

        entry = next((e for e in astronomy.EVENTS if e.key == "thief-star-crimson"),
                     None) or next((e for e in astronomy.EVENTS if e.key == "thief-star"), None)
        if entry is None:
            return
        self.sky.preview(entry.key, 15.0)
        astronomy.log_event(entry, _dt.now(), "previewed")
        self.root.after(15500, self.sky.clear)

    def show_next_wonder(self) -> None:
        from datetime import datetime as _dt
        from tkinter import messagebox

        begin, event = astronomy.next_event(_dt.now())
        if event is None:
            messagebox.showinfo("Astronomy", "No wonder is scheduled.", parent=self.mon)
            return
        messagebox.showinfo(
            f"{event.name}",
            f"{event.name}\n\n{begin:%Y-%m-%d %H:%M}\n\n{event.description}\n\n"
            f"Certainty: {event.certainty_label}\nSource: {event.source}",
            parent=self.mon)

    def open_astronomy_log(self) -> None:
        import os

        astronomy.LOG.parent.mkdir(parents=True, exist_ok=True)
        astronomy.LOG.touch(exist_ok=True)
        os.startfile(str(astronomy.LOG))            # noqa: S606 - intentional

    @staticmethod
    def _set_text(widget: tk.Text, text: str) -> None:
        widget.configure(state="normal")
        widget.delete("1.0", "end")
        widget.insert("1.0", text)
        widget.configure(state="disabled")

    def _tail_logs(self) -> str:
        out = []
        for label, path in (("engine", ROOT / "world_runtime" / "engine_run.log"),
                            ("pet", ROOT / "world_runtime" / "pet.log")):
            try:
                lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
                out.append(f"--- {label} (last 12) ---")
                out.extend(lines[-12:])
            except Exception:
                out.append(f"--- {label}: no log yet ---")
        return "\n".join(out) + "\n"

    def _autostart_text(self) -> str:
        vbs = Path.home() / "AppData" / "Roaming" / "Microsoft" / "Windows" / \
            "Start Menu" / "Programs" / "Startup" / "Amphoreus World.vbs"
        ok = vbs.is_file()
        return f"autostart at login: {'installed' if ok else 'not installed'} ({vbs.name})"

    # ---------------------------------------------------------------- actions
    def show_all(self, *_a) -> None:
        self.root.after(120, self._fit_pet_to_image)
        try:
            if getattr(self, "USE_FROST", False):
                self.frost.show()
        except Exception:
            pass
        for w in (self.pet, self.card):
            w.deiconify()
            w.attributes("-topmost", True)
        self._place_pet()
        self._place_card()

    def hide_all(self, *_a) -> None:
        for w in (self.pet, self.card):
            w.withdraw()
        try:
            if getattr(self, "USE_FROST", False):
                self.frost.hide()
        except Exception:
            pass

    def show_monitor(self, *_a) -> None:
        import ctypes

        self.mon.deiconify()
        self._update_monitor()
        try:
            self.mon.update_idletasks()
            sw, sh = dpi.screen()
            w = max(self.mon.winfo_reqwidth(), dpi.px(540))
            h = max(self.mon.winfo_reqheight(), dpi.px(430))
            x = max(dpi.px(8), min(self.pos[0] + self.pet_w + dpi.px(250), sw - w - dpi.px(8)))
            y = max(dpi.px(8), min(self.pos[1], sh - h - dpi.px(8)))
            hwnd = ctypes.windll.user32.GetAncestor(self.mon.winfo_id(), 2)
            ctypes.windll.user32.SetWindowPos(hwnd, 0, int(x), int(y), int(w), int(h),
                                              0x0004 | 0x0010)
        except Exception:
            pass
        self.mon.lift()

    def hide_monitor(self, *_a) -> None:
        self.mon.withdraw()

    def toggle_auto_heal(self) -> None:
        self.auto_heal = not self.auto_heal
        self.var_heal.set(self.auto_heal)
        _save_state({"pos": self.pos, "auto_heal": self.auto_heal, "astronomy": self.sky.enabled, "bond": self.mood.bond, "bond_today": self.mood.bond_today, "bond_day": self.mood.bond_day})
        supervisor.log(f"auto-heal {'on' if self.auto_heal else 'off'}")

    def _apply_heal(self) -> None:
        self.auto_heal = bool(self.var_heal.get())
        _save_state({"pos": self.pos, "auto_heal": self.auto_heal, "astronomy": self.sky.enabled, "bond": self.mood.bond, "bond_today": self.mood.bond_today, "bond_day": self.mood.bond_day})

    def _apply_low(self) -> None:
        try:
            from src.world import power_mode

            power_mode.set_low_power(bool(self.var_low.get()))
        except Exception as exc:
            supervisor.log(f"low power failed: {exc}")

    def toggle_low_power(self) -> None:
        try:
            from src.world import power_mode

            power_mode.set_low_power(not power_mode.is_low_power())
        except Exception as exc:
            supervisor.log(f"low power failed: {exc}")

    def start_world(self) -> None:
        threading.Thread(target=supervisor.start_world, daemon=True).start()
        self._last_verdict = "start requested"

    def stop_world(self) -> None:
        threading.Thread(target=supervisor.stop_world, daemon=True).start()
        self._last_verdict = "stop requested"

    def restart_world(self) -> None:
        threading.Thread(target=supervisor.act,
                         args=(supervisor.Decision("restart", "manual"),),
                         daemon=True).start()
        self._last_verdict = "restart requested"

    def toggle_world(self) -> None:
        (self.stop_world if self.snap.engine_alive else self.start_world)()

    def check_now(self) -> None:
        threading.Thread(target=self._supervise_once, daemon=True).start()

    def _open_folder(self) -> None:
        import os

        os.startfile(str(ROOT))                     # noqa: S606 - intentional

    # ---------------------------------------------------------------- supervisor
    def _supervise_once(self) -> None:
        try:
            snap = status.collect()
            decision = supervisor.decide(
                snap, auto_heal=self.auto_heal, last_action_ts=self._last_action)
            self._last_verdict = f"{decision.action} — {decision.reason}"
            if decision.acts:
                self._last_action = time.time()
                ok, detail = supervisor.act(decision)
                self._last_verdict += f" · {'ok' if ok else 'failed'}"
                supervisor.log(f"supervisor {decision.action}: {detail[-160:]}")
        except Exception as exc:
            self._last_verdict = f"error: {type(exc).__name__}: {exc}"

    def _foreground_is_mine(self) -> bool:
        import ctypes
        import os

        try:
            hwnd = ctypes.windll.user32.GetForegroundWindow()
            if not hwnd:
                return False
            pid = ctypes.c_ulong(0)
            ctypes.windll.user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            return int(pid.value) == os.getpid()
        except Exception:
            return False

    def _watch_foreground(self) -> None:
        """Step aside for a fullscreen app; come back when it is gone."""
        try:
            covered = (not self._foreground_is_mine()) and ambience.fullscreen_app()
            if covered and not getattr(self, "_hidden_fullscreen", False):
                self.hide_all()
                self._hidden_fullscreen = True
            elif not covered and getattr(self, "_hidden_fullscreen", False):
                self._hidden_fullscreen = False
                self.show_all()
        except Exception:
            pass
        finally:
            try:
                self.root.after(1500, self._watch_foreground)
            except Exception:
                pass

    def _supervisor_loop(self) -> None:
        time.sleep(5)
        while self._alive:
            self._supervise_once()
            time.sleep(SUPERVISOR_S)

    # ---------------------------------------------------------------- lifecycle
    def quit_app(self) -> None:
        self._alive = False
        try:
            supervisor.log("quit requested — stopping the world")
            supervisor.stop_world()
        finally:
            if self.tray:
                try:
                    self.tray.stop()
                except Exception:
                    pass
            try:
                self.root.destroy()
            except Exception:
                pass

    def run(self) -> None:
        self.show_all()
        self.root.mainloop()


def os_environ(name: str, default: str) -> str:
    import os

    return os.environ.get(name, default)


def _single_instance() -> bool:
    """One Mem per desktop: an OS-level file lock, held for the process lifetime.

    A pid file alone races (two launches a second apart both see no file); `msvcrt.locking`
    is atomic, and the handle stays open so Windows releases it only when this process ends.
    """
    import msvcrt
    import os

    runtime = ROOT / "world_runtime"
    runtime.mkdir(parents=True, exist_ok=True)
    lock_path = runtime / "pet.lock"
    fh = open(lock_path, "a+b")
    try:
        fh.seek(0)
        # lock one byte and never write into it: truncating a locked region releases it, and
        # that (not the lock itself) is what let two pets start earlier.
        msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
    except OSError:
        fh.close()
        return False
    globals()["_LOCK_FH"] = fh                        # keep the lock for the whole run
    try:
        (runtime / "pet.pid").write_text(str(os.getpid()), encoding="utf-8")
    except Exception:
        pass
    return True


def main() -> int:
    import sys

    if "--selftest" not in sys.argv and not _single_instance():
        return 0

    if "--selftest" in sys.argv:
        # Build both windows, run two refresh cycles and quit WITHOUT stopping the world.
        app = PetApp(with_tray="--tray" in sys.argv)

        def _stop():
            app._alive = False
            if app.tray:                     # pystray keeps a thread alive; stop it first
                try:
                    app.tray.stop()
                except Exception:
                    pass
            try:
                app.root.destroy()
            except Exception:
                pass

        app.show_all()
        app.root.after(2200, _stop)
        app.root.mainloop()
        print("selftest ok")
        return 0

    PetApp(with_tray=True).run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
