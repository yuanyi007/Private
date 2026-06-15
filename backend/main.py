"""
PUBG Recoil Control — Main Entry Point
=======================================
Starts the Python backend: loads weapon config, connects to Arduino,
launches global keyboard/mouse hooks, and runs the WebSocket server
for GUI communication.

Usage:
    python main.py                 # Normal start
    python main.py --verbose       # Debug logging
"""

import argparse
import asyncio
import logging
import signal
import sys
import time
import threading

from config import DEFAULT_TOGGLE_HOTKEY, DEFAULT_WEAPON_KEYS
from weapon_data import WeaponData
from serial_manager import SerialManager
from recoil_engine import RecoilEngine
from hook_manager import HookManager
from ws_server import WsServer
from osd_overlay import OsdOverlay

log = logging.getLogger('pubg_recoil')


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description='PUBG Recoil Control Backend')
    p.add_argument('--verbose', '-v', action='store_true', help='Enable DEBUG logging')
    p.add_argument('--no-osd', action='store_true', help='Disable on-screen display overlay')
    return p.parse_args()


# ---------------------------------------------------------------------------
# Main application
# ---------------------------------------------------------------------------

class Application:
    """
    Orchestrates all backend components.

    Lifecycle:
      1. Load weapon data
      2. Start WebSocket server (async)
      3. Connect to Arduino
      4. Register hook callbacks
      5. Start hook listeners + recoil engine
      6. Run event loop
    """

    def __init__(self, enable_osd: bool = True) -> None:
        self.weapon_data = WeaponData()
        self.serial_mgr = SerialManager()
        self.engine = RecoilEngine(self.serial_mgr, self.weapon_data)
        self.hook_mgr = HookManager()
        self.ws_server = WsServer(self.weapon_data, self.serial_mgr, self.engine)
        self.osd = OsdOverlay() if enable_osd else None

        self._shutdown_flag = threading.Event()

    def run(self) -> None:
        """Start everything and enter the asyncio event loop."""
        log.info('=' * 60)
        log.info('PUBG Recoil Control Backend v1.0')
        log.info('=' * 60)

        # 1. Try connecting to Arduino
        self._connect_arduino()

        # 2. Setup hook callbacks
        self._setup_hooks()

        # 3. Start hooks & engine
        self.hook_mgr.start()
        self.engine.start()

        # 4. Start OSD overlay
        if self.osd is not None:
            self.osd.start()
            self._refresh_osd()

        # 5. Run async event loop (WebSocket server)
        try:
            asyncio.run(self._async_main())
        except KeyboardInterrupt:
            log.info('Shutdown requested (Ctrl+C)')
        finally:
            self._shutdown()

    # -------------------------------------------------------------------
    # Internal setup
    # -------------------------------------------------------------------

    def _connect_arduino(self) -> None:
        """Attempt initial Arduino connection (non-blocking)."""
        ok = self.serial_mgr.connect()
        if ok:
            log.info('Arduino connected on startup')
        else:
            log.warning(
                'Arduino not found on startup. '
                'Plug in the device — auto-reconnect is active.'
            )

    def _setup_hooks(self) -> None:
        """Wire pynput events to the recoil engine."""

        # Left mouse button → firing control
        self.hook_mgr.on_left_down(self.engine.on_left_down)
        self.hook_mgr.on_left_up(self.engine.on_left_up)

        # Keyboard → weapon hotkeys + toggle
        self.hook_mgr.on_key(self._handle_key)

    def _handle_key(self, key_name: str) -> None:
        """
        Dispatch key presses.

        Weapon slot keys (1-5): switch active weapon by slot.
        Toggle hotkey (default F8): enable/disable recoil control.
        """
        # Weapon slot hotkeys
        weapon_slots = self.weapon_data.settings.get('weapon_slots', {})
        if key_name in weapon_slots:
            weapon = weapon_slots[key_name]
            if weapon and self.weapon_data.has_weapon(weapon):
                self.engine.switch_weapon(weapon)
                self._refresh_osd()
                log.info('Hotkey: switched to %s (slot %s)', weapon, key_name)
                return

        # Toggle hotkey
        toggle_key = self.weapon_data.hotkey_toggle
        if key_name == toggle_key:
            new_state = not self.weapon_data.enabled
            self.engine.set_enabled(new_state)
            self._refresh_osd()
            log.info(
                'Hotkey: recoil %s (key=%s)',
                'ENABLED' if new_state else 'DISABLED',
                key_name,
            )
            return

    def _refresh_osd(self) -> None:
        """Push current state to the OSD overlay."""
        if self.osd is None:
            return
        self.osd.update(
            weapon=self.weapon_data.active_weapon,
            scope=self.weapon_data.active_scope,
            enabled=self.weapon_data.enabled,
            arduino_ok=self.serial_mgr.connected,
        )

    # -------------------------------------------------------------------
    # Async main
    # -------------------------------------------------------------------

    async def _async_main(self) -> None:
        """Start WebSocket server and run reconnect loop."""
        await self.ws_server.start()

        # Run a periodic reconnect + health-check loop
        while not self._shutdown_flag.is_set():
            await asyncio.sleep(2.0)
            if not self.serial_mgr.connected:
                self.serial_mgr.try_reconnect()
            self._refresh_osd()

    # -------------------------------------------------------------------
    # Shutdown
    # -------------------------------------------------------------------

    def _shutdown(self) -> None:
        """Graceful teardown of all components."""
        log.info('Shutting down...')
        self._shutdown_flag.set()
        self.hook_mgr.stop()
        self.engine.stop()
        self.serial_mgr.disconnect()
        if self.osd is not None:
            self.osd.stop()
        log.info('Backend stopped')


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main() -> None:
    args = parse_args()

    # Logging setup
    level = logging.DEBUG if args.verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
        datefmt='%H:%M:%S',
    )

    # Suppress overly verbose third-party loggers
    logging.getLogger('websockets').setLevel(logging.WARNING)
    logging.getLogger('pynput').setLevel(logging.WARNING)

    app = Application(enable_osd=not args.no_osd)
    app.run()


if __name__ == '__main__':
    main()
