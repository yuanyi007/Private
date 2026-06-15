"""
PUBG Recoil Control — On-Screen Display (OSD) Overlay
======================================================
A transparent, click-through overlay window that shows the
current weapon name, enabled/disabled status, and active scope.

Uses tkinter (included with Python on Windows) — no extra
dependencies needed. The window is always-on-top, transparent,
and passes clicks through to the game underneath.
"""

import threading
import logging
from typing import Optional

log = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
FONT_FAMILY = 'Consolas'
FONT_SIZE = 14
OVERLAY_WIDTH = 260
OVERLAY_HEIGHT = 80
BG_COLOR = '#000000'
TEXT_COLOR_GREEN = '#00ff00'
TEXT_COLOR_RED = '#ff4444'
TEXT_COLOR_WHITE = '#ffffff'
ALPHA = 0.7  # Window transparency (0.0–1.0)


class OsdOverlay:
    """
    Transparent overlay managed in a separate thread via tkinter.

    Thread safety: all tkinter calls are dispatched via `after()`
    to the tkinter main thread.
    """

    def __init__(self) -> None:
        self._root = None
        self._label = None
        self._thread: Optional[threading.Thread] = None
        self._running = False

        self._weapon: str = '—'
        self._scope: str = '1x'
        self._enabled: bool = False
        self._arduino_ok: bool = False

    # -------------------------------------------------------------------
    # Public API (thread-safe)
    # -------------------------------------------------------------------

    def start(self) -> None:
        """Launch the tkinter overlay in a daemon thread."""
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._tk_main, daemon=True)
        self._thread.start()
        log.info('OSD overlay started')

    def stop(self) -> None:
        """Close the overlay window."""
        self._running = False
        if self._root is not None:
            self._root.after(0, self._root.destroy)
        if self._thread is not None:
            self._thread.join(timeout=2.0)
        log.info('OSD overlay stopped')

    def update(self, weapon: str, scope: str, enabled: bool, arduino_ok: bool) -> None:
        """
        Update the displayed text. Thread-safe — can be called from any thread.

        Args:
            weapon: Active weapon name (e.g. 'M416')
            scope: Active scope (e.g. '4x')
            enabled: Whether recoil control is ON
            arduino_ok: Whether Arduino is connected
        """
        self._weapon = weapon
        self._scope = scope
        self._enabled = enabled
        self._arduino_ok = arduino_ok

        if self._root is not None:
            self._root.after(0, self._refresh)

    # -------------------------------------------------------------------
    # Internal
    # -------------------------------------------------------------------

    def _tk_main(self) -> None:
        """Tkinter main loop — runs in a dedicated thread."""
        import tkinter as tk

        self._root = tk.Tk()
        self._root.title('PUBG Recoil OSD')
        self._root.geometry(f'{OVERLAY_WIDTH}x{OVERLAY_HEIGHT}+100+100')

        # --- Window properties for game overlay ---
        self._root.overrideredirect(True)         # No title bar / borders
        self._root.attributes('-topmost', True)   # Always on top
        self._root.attributes('-alpha', ALPHA)     # Semi-transparent
        self._root.attributes('-transparentcolor', BG_COLOR)  # Click-through
        self._root.configure(bg=BG_COLOR)

        # Make window click-through on Windows
        try:
            import ctypes
            import ctypes.wintypes

            GWL_EXSTYLE = -20
            WS_EX_LAYERED = 0x00080000
            WS_EX_TRANSPARENT = 0x00000020
            WS_EX_TOOLWINDOW = 0x00000080

            hwnd = ctypes.windll.user32.GetParent(self._root.winfo_id())
            style = ctypes.windll.user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
            style = style | WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_TOOLWINDOW
            ctypes.windll.user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style)
            # Also hide from taskbar
            ctypes.windll.user32.SetWindowPos(
                hwnd, 0, 0, 0, 0, 0,
                0x0002 | 0x0001,  # SWP_NOMOVE | SWP_NOSIZE
            )
        except Exception:
            log.warning('Could not set extended window styles for OSD')

        # --- Label ---
        self._label = tk.Label(
            self._root,
            text='',
            font=(FONT_FAMILY, FONT_SIZE),
            fg=TEXT_COLOR_GREEN,
            bg=BG_COLOR,
            justify='left',
        )
        self._label.pack(padx=8, pady=6, anchor='w')

        # Initial refresh
        self._refresh()

        # Start main loop
        self._root.mainloop()
        self._root = None

    def _refresh(self) -> None:
        """Redraw the overlay text."""
        if self._label is None:
            return

        status = 'ON' if self._enabled else 'OFF'
        status_color = TEXT_COLOR_GREEN if self._enabled else TEXT_COLOR_RED
        hw_status = 'OK' if self._arduino_ok else 'NO HW'
        hw_color = TEXT_COLOR_GREEN if self._arduino_ok else TEXT_COLOR_RED

        lines = [
            f'Weapon:  {self._weapon}',
            f'Scope:   {self._scope}',
            f'Status:  {status}    HW: {hw_status}',
        ]
        self._label.config(text='\n'.join(lines), fg=TEXT_COLOR_WHITE)

        # Color-code the status line (use tags for mixed colors if needed,
        # but keeping it simple with uniform white text is sufficient)
