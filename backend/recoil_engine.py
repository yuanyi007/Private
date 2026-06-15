"""
PUBG Recoil Control — Recoil Engine
====================================
Core pattern-playback state machine.

When the user holds the left mouse button and the system is enabled,
the engine advances through the weapon's vertical/horizontal offset
arrays at the weapon's fire rate, sending frame commands to the
Arduino via SerialManager.

State machine:
  IDLE  ──(left down + enabled)──▶ FIRING
  FIRING ──(left up or disabled)──▶ IDLE
"""

import time
import threading
import logging
from typing import Dict, Any, Optional

from serial_manager import SerialManager
from weapon_data import WeaponData

log = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# States
# ---------------------------------------------------------------------------
STATE_IDLE   = 'idle'
STATE_FIRING = 'firing'


class RecoilEngine:
    """
    Manages the recoil playback lifecycle.

    Call `update()` periodically (e.g. every tick or from a dedicated
    thread) to advance bullet timing, or use the built-in timer thread.
    """

    def __init__(
        self,
        serial_mgr: SerialManager,
        weapon_data: WeaponData,
    ) -> None:
        self._serial = serial_mgr
        self._wdata = weapon_data

        self._state: str = STATE_IDLE
        self._bullet_index: int = 0
        self._last_bullet_time: float = 0.0
        self._fire_interval: float = 0.0  # seconds between rounds

        self._lock = threading.Lock()
        self._running = False
        self._thread: Optional[threading.Thread] = None

    # -------------------------------------------------------------------
    # Public API
    # -------------------------------------------------------------------

    @property
    def state(self) -> str:
        return self._state

    @property
    def bullet_index(self) -> int:
        return self._bullet_index

    def start(self) -> None:
        """Launch the engine's internal tick thread."""
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._tick_loop, daemon=True)
        self._thread.start()
        log.info('Recoil engine started')

    def stop(self) -> None:
        """Stop the engine thread."""
        self._running = False
        if self._thread is not None:
            self._thread.join(timeout=2.0)
            self._thread = None
        self._reset()
        log.info('Recoil engine stopped')

    def on_left_down(self) -> None:
        """
        Called when the left mouse button is pressed.
        Starts pattern playback if the system is enabled.
        """
        with self._lock:
            if not self._wdata.enabled:
                return
            if self._state == STATE_FIRING:
                return  # Already firing (shouldn't normally happen)
            pattern = self._wdata.get_current_pattern()
            if pattern is None:
                log.warning('No pattern for weapon %s', self._wdata.active_weapon)
                return
            self._begin_firing(pattern)

    def on_left_up(self) -> None:
        """Called when the left mouse button is released."""
        with self._lock:
            if self._state == STATE_FIRING:
                self._reset()

    def set_enabled(self, enabled: bool) -> None:
        """Enable or disable the system from GUI."""
        self._wdata.enabled = enabled
        if not enabled:
            with self._lock:
                self._reset()
        log.info('Recoil control %s', 'ENABLED' if enabled else 'DISABLED')

    # -------------------------------------------------------------------
    # Internal
    # -------------------------------------------------------------------

    def _begin_firing(self, pattern: Dict[str, Any]) -> None:
        """Transition to FIRING state and reset the bullet counter."""
        self._state = STATE_FIRING
        self._bullet_index = 0
        self._last_bullet_time = time.perf_counter()
        rpm = pattern.get('rpm', 600)
        rpm = max(1, int(rpm))  # avoid divide by zero
        self._fire_interval = 60.0 / rpm
        # Send the first bullet immediately
        self._send_bullet(pattern)
        self._bullet_index = 1

    def _reset(self) -> None:
        """Return to IDLE and clear all firing state."""
        self._state = STATE_IDLE
        self._bullet_index = 0
        self._last_bullet_time = 0.0
        self._fire_interval = 0.0

    def _tick_loop(self) -> None:
        """
        Main engine loop — runs in a daemon thread.
        Checks if it's time to fire the next bullet.
        """
        while self._running:
            try:
                self._tick()
            except Exception:
                log.exception('Error in recoil tick')
            # Sleep a short interval so we don't busy-wait
            time.sleep(0.001)  # 1 ms granularity

    def _tick(self) -> None:
        """Single tick: check if next bullet is due."""
        with self._lock:
            if self._state != STATE_FIRING:
                return

            pattern = self._wdata.get_current_pattern()
            if pattern is None:
                self._reset()
                return

            now = time.perf_counter()
            elapsed = now - self._last_bullet_time
            if elapsed < self._fire_interval:
                return  # Not yet time

            # Check if we've exhausted the pattern
            vertical = pattern.get('vertical', [])
            if self._bullet_index >= len(vertical):
                # Pattern exhausted — hold at last offset (no more movement)
                # but stay in FIRING state
                return

            self._send_bullet(pattern)
            self._last_bullet_time = now
            self._bullet_index += 1

    def _send_bullet(self, pattern: Dict[str, Any]) -> None:
        """
        Compute and send the offset for the current bullet index.
        Applies sensitivity and scope multipliers.
        """
        idx = self._bullet_index
        vertical = pattern.get('vertical', [])
        horizontal = pattern.get('horizontal', [])

        # Get offset for this bullet (or 0 if index out of range)
        v = vertical[idx] if idx < len(vertical) else 0
        h = horizontal[idx] if idx < len(horizontal) else 0

        # Apply user sensitivity
        v_sens = self._wdata.get_vertical_sensitivity()
        h_sens = self._wdata.get_horizontal_sensitivity()

        # Apply scope multiplier
        scope = self._wdata.active_scope
        scope_mult = self._wdata.get_scope_multiplier(scope)

        # Calculate final offset
        dx = int(round(h * h_sens * scope_mult))
        dy = int(round(v * v_sens * scope_mult))

        if dx == 0 and dy == 0:
            return  # Nothing to send

        # Fire-and-forget: SerialManager handles int8 splitting
        self._serial.send_frame(dx, dy)

    def switch_weapon(self, weapon_name: str) -> None:
        """Switch to a different weapon (called from GUI or hotkey)."""
        if not self._wdata.has_weapon(weapon_name):
            log.warning('Unknown weapon: %s', weapon_name)
            return
        self._wdata.active_weapon = weapon_name
        with self._lock:
            was_firing = self._state == STATE_FIRING
            self._reset()
            if was_firing:
                # Restart firing with new pattern if still holding
                pattern = self._wdata.get_current_pattern()
                if pattern:
                    self._begin_firing(pattern)
        log.info('Switched to %s', weapon_name)
