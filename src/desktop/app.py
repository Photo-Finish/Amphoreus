# -*- coding: utf-8 -*-
"""Mem on the desktop, and the Monitor behind her.

Two windows, one process:

* the **pet** — a frameless, transparent, always-on-top creature you can drag, with a small
  status card beside her (in-world calendar, next period, CPU/GPU/RAM);
* the **monitor** — a normal window with World / Performance / Supervisor / Controls / Log.

A supervisor thread asks `supervisor.decide()` every half minute and, if the world is down
and auto-heal is on, starts it — unless someone else owns the chronicle. Closing the pet or
the monitor hides them; only *Quit (stops the world)* ends the process, and it asks the
engine to stop first so the world's rest marker is written.

Run it with `python -m src.desktop.app` (or `tools/start_pet.ps1` for no console window).
"""
from __future__ import annotations

import json
import threading
import time
import tkinter as tk
from pathlib import Path
from tkinter import ttk
from typing import Optional

from PIL import Image, ImageTk

from src.desktop import art, status, supervisor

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
ANIM_MS = 220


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


def _keyed(img: Image.Image, size: int) -> Image.Image:
    """Flatten alpha against the key colour with a hard edge, so no fringe shows."""
    img = img.convert("RGBA").resize((size, size), Image.LANCZOS)
    bg = Image.new("RGBA", img.size, KEY)
    out = Image.alpha_composite(bg, img)
    return out.convert("RGB")


class PetApp:
    # ---------------------------------------------------------------- setup
    def __init__(self, *, with_tray: bool = True):
        self.root = tk.Tk()
        self.root.withdraw()
        self.root.title("Amphoreus · Mem")

        saved = _load_state()
        self.pos: list[int] = list(saved.get("pos") or [80, 520])
        self.auto_heal: bool = bool(saved.get("auto_heal", True))
        self.snap: status.Snapshot = status.collect(with_gpu=True, with_ollama=True)
        self._last_action = 0.0
        self._last_verdict = "starting…"
        self._happy_until = 0.0
        self._frame = 0
        self._hidden = False
        self._alive = True

        self.frames = {k: [ImageTk.PhotoImage(_keyed(im, art.SIZE)) for im in v]
                       for k, v in art.frames(art.SIZE).items()}

        self._build_pet()
        self._build_card()
        self._build_menu()
        self._build_monitor()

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
            except Exception as exc:                 # tray must never sink the pet
                supervisor.log(f"tray unavailable: {type(exc).__name__}: {exc}")

        threading.Thread(target=self._supervisor_loop, daemon=True).start()
        self.root.after(300, self._refresh)
        self.root.after(ANIM_MS, self._animate)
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
        self.pet_img = tk.Label(self.pet, bd=0, bg=KEY, highlightthickness=0)
        self.pet_img.pack()
        self._place_pet()
        self.pet_img.bind("<ButtonPress-1>", self._drag_start)
        self.pet_img.bind("<B1-Motion>", self._drag_move)
        self.pet_img.bind("<ButtonRelease-1>", self._drag_end)
        self.pet_img.bind("<Button-3>", self._popup_menu)
        self.pet_img.bind("<Double-Button-1>", lambda _e: self.show_monitor())

    def _place_pet(self) -> None:
        x, y = self.pos
        self.pet.geometry(f"{art.SIZE}x{art.SIZE}+{x}+{y}")

    def _drag_start(self, event) -> None:
        self._drag_from = (event.x_root, event.y_root)
        self._drag_origin = (self.pet.winfo_x(), self.pet.winfo_y())
        self._dragged = False

    def _drag_move(self, event) -> None:
        dx = event.x_root - self._drag_from[0]
        dy = event.y_root - self._drag_from[1]
        if abs(dx) + abs(dy) > 4:
            self._dragged = True
        self.pos = [self._drag_origin[0] + dx, self._drag_origin[1] + dy]
        self._place_pet()
        self._place_card()

    def _drag_end(self, _event) -> None:
        if not getattr(self, "_dragged", False):
            self._happy_until = time.time() + 1.2
        _save_state({"pos": self.pos, "auto_heal": self.auto_heal})

    # ---------------------------------------------------------------- card
    def _build_card(self) -> None:
        self.card = tk.Toplevel(self.root)
        self.card.overrideredirect(True)
        self.card.attributes("-topmost", True)
        self.card.configure(bg=BG)
        pad = tk.Frame(self.card, bg=BG, padx=10, pady=8)
        pad.pack()
        self.l_cal = tk.Label(pad, text="—", bg=BG, fg=FG, font=("Segoe UI", 9, "bold"),
                              anchor="w", justify="left")
        self.l_cal.pack(fill="x")
        self.l_period = tk.Label(pad, text="—", bg=BG, fg=DIM, font=("Segoe UI", 8),
                                 anchor="w", justify="left")
        self.l_period.pack(fill="x", pady=(0, 4))
        self.bars: dict[str, tk.Canvas] = {}
        self.bar_text: dict[str, tk.Label] = {}
        for key, label in (("cpu", "CPU"), ("gpu", "GPU"), ("ram", "RAM")):
            row = tk.Frame(pad, bg=BG)
            row.pack(fill="x", pady=1)
            tk.Label(row, text=label, bg=BG, fg=DIM, font=("Segoe UI", 7), width=4,
                     anchor="w").pack(side="left")
            c = tk.Canvas(row, width=86, height=8, bg="#3a2f3d", highlightthickness=0)
            c.pack(side="left")
            t = tk.Label(row, text="—", bg=BG, fg=DIM, font=("Segoe UI", 7), width=6,
                         anchor="e")
            t.pack(side="left")
            self.bars[key] = c
            self.bar_text[key] = t
        self.l_state = tk.Label(pad, text="● —", bg=BG, fg=DIM, font=("Segoe UI", 8),
                                anchor="w", cursor="hand2")
        self.l_state.pack(fill="x", pady=(4, 0))
        self.l_state.bind("<Button-1>", lambda _e: self.toggle_world())
        self._place_card()

    def _place_card(self) -> None:
        x = self.pos[0] + art.SIZE - 6
        y = self.pos[1] + 18
        self.card.geometry(f"+{x}+{y}")

    def _set_bar(self, key: str, pct: Optional[float]) -> None:
        c = self.bars[key]
        c.delete("all")
        w = int(c["width"])
        if pct is None:
            self.bar_text[key].configure(text="n/a")
            return
        fill = max(0, min(w, int(w * pct / 100.0)))
        colour = GOOD if pct < 65 else ("#e8c46a" if pct < 85 else BAD)
        c.create_rectangle(0, 0, fill, 8, fill=colour, width=0)
        self.bar_text[key].configure(text=f"{pct:.0f}%")

    # ---------------------------------------------------------------- menu
    def _build_menu(self) -> None:
        self.menu = tk.Menu(self.root, tearoff=0, bg=BG, fg=FG,
                            activebackground=ACCENT, activeforeground="#2a1f2b")
        self.menu.add_command(label="Advanced monitor…", command=self.show_monitor)
        self.menu.add_separator()
        self.menu.add_command(label="Start world", command=self.start_world)
        self.menu.add_command(label="Stop world", command=self.stop_world)
        self.menu.add_separator()
        self.menu.add_command(label="Auto-heal: on", command=self.toggle_auto_heal)
        self.menu.add_command(label="Low power: off", command=self.toggle_low_power)
        self.menu.add_separator()
        self.menu.add_command(label="Hide to tray", command=self.hide_all)
        self.menu.add_command(label="Quit (stops the world)", command=self.quit_app)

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

    # ---------------------------------------------------------------- monitor
    def _build_monitor(self) -> None:
        self.mon = tk.Toplevel(self.root)
        self.mon.title("Amphoreus · Mem — Monitor")
        self.mon.geometry("560x460+%d+%d" % (self.pos[0] + art.SIZE + 250, self.pos[1]))
        self.mon.configure(bg=BG)
        self.mon.protocol("WM_DELETE_WINDOW", self.hide_monitor)
        nb = ttk.Notebook(self.mon)
        nb.pack(fill="both", expand=True, padx=8, pady=8)
        self.nb = nb
        self.tab_world = self._tab(nb, "World")
        self.tab_perf = self._tab(nb, "Performance")
        self.tab_sup = self._tab(nb, "Supervisor")
        self.tab_ctrl = self._tab(nb, "Controls")
        self.tab_log = self._tab(nb, "Log")

        self.world_text = tk.Text(self.tab_world, bg="#2a2230", fg=FG, bd=0,
                                  font=("Consolas", 9), height=14, wrap="word")
        self.world_text.pack(fill="both", expand=True)

        self.perf_text = tk.Text(self.tab_perf, bg="#2a2230", fg=FG, bd=0,
                                 font=("Consolas", 9), height=14, wrap="word")
        self.perf_text.pack(fill="both", expand=True)

        sup = tk.Frame(self.tab_sup, bg=BG)
        sup.pack(fill="both", expand=True)
        self.l_verdict = tk.Label(sup, text="—", bg=BG, fg=FG, anchor="w",
                                  font=("Segoe UI", 9), wraplength=500, justify="left")
        self.l_verdict.pack(fill="x", pady=(6, 2))
        self.l_lastcheck = tk.Label(sup, text="", bg=BG, fg=DIM, anchor="w",
                                    font=("Segoe UI", 8))
        self.l_lastcheck.pack(fill="x")
        self.var_heal = tk.BooleanVar(value=self.auto_heal)
        tk.Checkbutton(sup, text="Auto-heal: start the world when it is down",
                       variable=self.var_heal, command=self._apply_heal,
                       bg=BG, fg=FG, selectcolor="#3a2f3d", activebackground=BG,
                       activeforeground=FG, anchor="w").pack(fill="x", pady=6)
        btns = tk.Frame(sup, bg=BG)
        btns.pack(fill="x", pady=4)
        for label, cmd in (("Check now", self.check_now), ("Start world", self.start_world),
                           ("Stop world", self.stop_world), ("Restart", self.restart_world)):
            tk.Button(btns, text=label, command=cmd, bg="#3a2f3d", fg=FG, bd=0,
                      padx=8, pady=3, activebackground=ACCENT).pack(side="left", padx=3)

        ctrl = tk.Frame(self.tab_ctrl, bg=BG)
        ctrl.pack(fill="both", expand=True)
        self.var_low = tk.BooleanVar(value=False)
        tk.Checkbutton(ctrl, text="Low power (pause the Keeper's day, nights, encounters)",
                       variable=self.var_low, command=self._apply_low,
                       bg=BG, fg=FG, selectcolor="#3a2f3d", activebackground=BG,
                       activeforeground=FG, anchor="w").pack(fill="x", pady=4)
        self.l_senses = tk.Label(ctrl, text="", bg=BG, fg=DIM, anchor="w",
                                 font=("Segoe UI", 8), justify="left")
        self.l_senses.pack(fill="x", pady=4)
        self.l_autostart = tk.Label(ctrl, text="", bg=BG, fg=DIM, anchor="w",
                                    font=("Segoe UI", 8), justify="left")
        self.l_autostart.pack(fill="x", pady=4)
        tk.Button(ctrl, text="Open world folder", command=self._open_folder,
                  bg="#3a2f3d", fg=FG, bd=0, padx=8, pady=3).pack(anchor="w", pady=6)

        self.log_text = tk.Text(self.tab_log, bg="#2a2230", fg=FG, bd=0,
                                font=("Consolas", 8), height=14, wrap="none")
        self.log_text.pack(fill="both", expand=True)

        self.mon.withdraw()                        # the pet is the front door

    def _tab(self, nb, name: str) -> tk.Frame:
        frame = tk.Frame(nb, bg=BG)
        nb.add(frame, text=name)
        return frame

    # ---------------------------------------------------------------- updates
    def _animate(self) -> None:
        if not self._alive:
            return
        self._frame += 1
        if time.time() < self._happy_until:
            state = "happy"
        elif not self.snap.engine_alive:
            state = "sleep"
        elif self.snap.obstructions():
            state = "worried"
        elif self._frame % 18 == 0:
            state = "blink"
        else:
            state = "idle"
        seq = self.frames.get(state) or self.frames["idle"]
        self.pet_img.configure(image=seq[(self._frame // 2) % len(seq)])
        self.root.after(ANIM_MS, self._animate)

    def _refresh(self) -> None:
        if not self._alive:
            return
        try:
            self.snap = status.collect(with_gpu=True, with_ollama=True)
            self._update_card()
            if self.mon.winfo_viewable():
                self._update_monitor()
        except Exception as exc:                    # the pet must survive bad data
            supervisor.log(f"refresh failed: {type(exc).__name__}: {exc}")
        self.root.after(REFRESH_MS, self._refresh)

    def _update_card(self) -> None:
        s = self.snap
        self.l_cal.configure(text=s.world_line)
        nxt = status.hhmmss(s.next_period_s)
        self.l_period.configure(text=f"next period in {nxt}")
        self._set_bar("cpu", s.cpu_pct)
        self._set_bar("gpu", s.gpu_pct)
        self._set_bar("ram", s.ram_pct)
        model = s.resident_model.name if s.resident_model else "no model resident"
        if s.engine_alive:
            self.l_state.configure(text=f"● world running · {model}", fg=GOOD)
        else:
            self.l_state.configure(text="● world stopped · click to start", fg=BAD)

    def _update_monitor(self) -> None:
        s = self.snap
        obst = s.obstructions()
        up = status.hhmmss(s.engine_uptime_s)
        world = (
            f"in-world     {s.world_line}\n"
            f"period       {s.period}   next in {status.hhmmss(s.next_period_s)}\n"
            f"engine       pid {s.engine_pid or '—'} · "
            f"{'alive' if s.engine_alive else 'stopped'} · up {up}\n"
            f"owner        {s.owner}\n"
            f"chronicle    {s.chronicle_rows} rows · last {s.last_row or '—'}\n"
            f"ollama       {'up' if s.ollama_up else 'down'} · "
            f"{len(s.installed)} models installed\n"
            f"obstructions {', '.join(obst) if obst else 'none'}\n"
        )
        self._set_text(self.world_text, world)

        lines = [
            f"cpu          {s.cpu_pct:5.1f} %   {status.bar(s.cpu_pct)}",
            f"gpu          {('%5.1f' % s.gpu_util) if s.gpu_util is not None else '  n/a'} %"
            f"   {status.bar(s.gpu_util)}",
            f"vram         {s.gpu_mem_used_mb or 0:5d} / {s.gpu_mem_total_mb or 0} MB"
            f"   {status.bar(s.gpu_pct)}",
            f"gpu temp     {s.gpu_temp if s.gpu_temp is not None else '—'} °C",
            f"ram          {s.ram_used_gb:5.1f} / {s.ram_total_gb:.1f} GB"
            f"   {status.bar(s.ram_pct)}",
        ]
        if s.models:
            lines.append("")
            lines.append("resident models (Ollama)")
            for m in s.models:
                lines.append(f"  {m.name:22s} {m.total_gb:5.2f} GB "
                             f"(vram {m.vram_gb:4.2f} · cpu {m.cpu_gb:4.2f}) "
                             f"ctx {m.ctx or '—'}")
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
        self._set_text(self.log_text, self._tail_logs())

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
        self._hidden = False
        for w in (self.pet, self.card):
            w.deiconify()
            w.attributes("-topmost", True)
        self._place_pet()
        self._place_card()

    def hide_all(self, *_a) -> None:
        self._hidden = True
        for w in (self.pet, self.card):
            w.withdraw()

    def show_monitor(self, *_a) -> None:
        self.mon.deiconify()
        self.mon.lift()
        self._update_monitor()

    def hide_monitor(self, *_a) -> None:
        self.mon.withdraw()

    def toggle_auto_heal(self) -> None:
        self.auto_heal = not self.auto_heal
        self.var_heal.set(self.auto_heal)
        _save_state({"pos": self.pos, "auto_heal": self.auto_heal})
        supervisor.log(f"auto-heal {'on' if self.auto_heal else 'off'}")

    def _apply_heal(self) -> None:
        self.auto_heal = bool(self.var_heal.get())
        _save_state({"pos": self.pos, "auto_heal": self.auto_heal})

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

    A pid file alone races (two launches a second apart both see no file); msvcrt.locking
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
