# -*- coding: utf-8 -*-
"""The system-tray icon for Mem.

`pystray` owns its own message loop, so it runs in a thread and every menu callback is
handed back to tkinter through `root.after` by the caller. The menu here is the same set of
actions as Mem's right-click menu, plus *Quit (stops the world)* as the only way to end the
program.
"""
from __future__ import annotations

from typing import Callable, Dict

from PIL import Image


class TrayIcon:
    def __init__(self, icon: Image.Image, callbacks: Dict[str, Callable[[], None]]):
        import pystray

        self._pystray = pystray
        self._icon_img = icon.convert("RGBA")
        self._callbacks = callbacks
        self._icon = None

    # The menu is rebuilt on every open so the labels can reflect the world state.
    def _menu(self):
        pystray = self._pystray

        def call(name: str):
            def _inner(icon=None, item=None):
                fn = self._callbacks.get(name)
                if fn:
                    try:
                        fn()
                    except Exception:
                        pass
            return _inner

        return pystray.Menu(
            pystray.MenuItem("Show Mem", call("show"), default=True),
            pystray.MenuItem("Advanced monitor…", call("monitor")),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Start world", call("start")),
            pystray.MenuItem("Stop world", call("stop")),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Quit (stops the world)", call("quit")),
        )

    def start(self) -> None:
        self._icon = self._pystray.Icon(
            "amphoreus-mem", self._icon_img, "Amphoreus · Mem", self._menu())
        self._icon.run_detached()

    def stop(self) -> None:
        if self._icon is not None:
            try:
                self._icon.stop()
            except Exception:
                pass
            self._icon = None
