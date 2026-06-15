"""
PUBG Recoil Control — Global Hook Manager
==========================================
Monitors global keyboard and mouse events using pynput.

CRITICAL SAFETY RULE:
  This module ONLY READS input events. It MUST NEVER call any
  Windows mouse API (SendInput, mouse_event, SetCursorPos, etc.)
  or inject mouse events via Interception driver.

  All mouse movement originates EXCLUSIVELY from Arduino hardware.
"""

import logging
from typing import Callable, Optional

from pynput import mouse, keyboard
from pynput.keyboard import Key, KeyCode

log = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Callback types
# ---------------------------------------------------------------------------
MouseCallback = Callable[[], None]        # left down / left up
KeyCallback = Callable[[str], None]       # key pressed (canonical name)


# ---------------------------------------------------------------------------
# HookManager
# ---------------------------------------------------------------------------
class HookManager:
    """
    Runs pynput listeners in background threads.

    Events emitted:
      on_left_down()   — left mouse button pressed
      on_left_up()     — left mouse button released
      on_key(name)     — any keyboard key pressed (canonical name)

    Weapon hotkeys (1-5) and the toggle hotkey are compared against
    the canonical pynput key name (lowercase for characters, special
    names for function keys like 'f8').

    See pynput docs for the full key name list:
      https://pynput.readthedocs.io/en/latest/keyboard.html
    """

    def __init__(self) -> None:
        self._mouse_listener: Optional[mouse.Listener] = None
        self._keyboard_listener: Optional[keyboard.Listener] = None

        # Callback registries
        self._on_left_down: list[MouseCallback] = []
        self._on_left_up: list[MouseCallback] = []
        self._on_key: list[KeyCallback] = []

    # -------------------------------------------------------------------
    # Callback registration
    # -------------------------------------------------------------------

    def on_left_down(self, cb: MouseCallback) -> None:
        self._on_left_down.append(cb)

    def on_left_up(self, cb: MouseCallback) -> None:
        self._on_left_up.append(cb)

    def on_key(self, cb: KeyCallback) -> None:
        self._on_key.append(cb)

    # -------------------------------------------------------------------
    # Lifecycle
    # -------------------------------------------------------------------

    def start(self) -> None:
        """Launch mouse and keyboard listeners as daemon threads."""
        if self._mouse_listener is not None:
            return  # Already running

        self._mouse_listener = mouse.Listener(
            on_click=self._handle_click,
        )
        self._keyboard_listener = keyboard.Listener(
            on_press=self._handle_key_press,
        )

        self._mouse_listener.daemon = True
        self._keyboard_listener.daemon = True

        self._mouse_listener.start()
        self._keyboard_listener.start()

        log.info('Global hooks started')

    def stop(self) -> None:
        """Stop all listeners."""
        if self._mouse_listener is not None:
            self._mouse_listener.stop()
            self._mouse_listener = None
        if self._keyboard_listener is not None:
            self._keyboard_listener.stop()
            self._keyboard_listener = None
        log.info('Global hooks stopped')

    @property
    def running(self) -> bool:
        return self._mouse_listener is not None

    # -------------------------------------------------------------------
    # Internal handlers
    # -------------------------------------------------------------------

    def _handle_click(self, x: int, y: int, button: mouse.Button, pressed: bool) -> bool:
        """Called by pynput on any mouse button event."""
        # IMPORTANT: We NEVER use x, y for anything game-related.
        # They are received passively from pynput and immediately discarded
        # for safety — no screen-coordinate-based logic.
        if button == mouse.Button.left:
            if pressed:
                for cb in self._on_left_down:
                    _safe_call(cb)
            else:
                for cb in self._on_left_up:
                    _safe_call(cb)
        # Return True to keep the listener alive
        return True

    def _handle_key_press(self, key: Key | KeyCode | None) -> bool:
        """Called by pynput on any keyboard press."""
        name = _key_to_name(key)
        if name is None:
            return True

        for cb in self._on_key:
            _safe_call(cb, name)

        return True


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _key_to_name(key: Key | KeyCode | None) -> Optional[str]:
    """
    Convert a pynput key object to a canonical lowercase string.

    Examples:
      Key.f8   → 'f8'
      KeyCode.from_char('1') → '1'
      Key.ctrl_l → 'ctrl_l'
    """
    if key is None:
        return None

    if isinstance(key, KeyCode):
        # Char key: e.g. '1', 'a', '['  → lowercased
        ch = key.char
        return ch.lower() if ch else None

    # Special Key: e.g. Key.f8, Key.ctrl, Key.shift
    try:
        # Key.name returns something like 'f8', 'ctrl_l', 'shift_r'
        return key.name.lower() if key.name else None
    except AttributeError:
        return None


def _safe_call(cb: Callable, *args: object) -> None:
    """Invoke a callback, logging but never raising exceptions."""
    try:
        cb(*args)
    except Exception:
        log.exception('Unhandled exception in hook callback')
