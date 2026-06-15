"""
PUBG Recoil Control — Serial Manager
=====================================
Handles COM port discovery, connection, and frame transmission
to the Arduino Pro Micro.
"""

import time
import logging
from typing import Optional, Callable

import serial
import serial.tools.list_ports

from config import (
    TARGET_VID, TARGET_PID, SERIAL_BAUD, SERIAL_TIMEOUT,
    FRAME_SYNC, MAX_FRAME_OFFSET, MIN_FRAME_OFFSET,
    RECONNECT_BASE_DELAY, RECONNECT_MAX_DELAY, RECONNECT_BACKOFF,
    SPLIT_FRAME_DELAY,
)

log = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Callback types
# ---------------------------------------------------------------------------
StatusCallback = Callable[[bool], None]  # True = connected, False = disconnected


# ---------------------------------------------------------------------------
# SerialManager
# ---------------------------------------------------------------------------
class SerialManager:
    """
    Manages the serial connection to the Arduino device.

    Features:
    - Auto-discovery of Arduino COM port via USB VID/PID matching
    - Auto-reconnect with exponential backoff on disconnection
    - Binary frame transmission with splitting for large offsets
    - Connection status callbacks (used by WebSocket server to notify GUI)
    """

    def __init__(self) -> None:
        self._port: Optional[serial.Serial] = None
        self._connected: bool = False
        self._callbacks: list[StatusCallback] = []
        self._reconnect_delay: float = RECONNECT_BASE_DELAY

    # -----------------------------------------------------------------------
    # Public API
    # -----------------------------------------------------------------------

    @property
    def connected(self) -> bool:
        return self._connected

    def on_status_change(self, callback: StatusCallback) -> None:
        """Register a callback invoked when connection status changes."""
        self._callbacks.append(callback)

    def find_port(self) -> Optional[str]:
        """
        Scan all COM ports and return the device path for the first port
        matching our TARGET_VID / TARGET_PID.
        """
        ports = serial.tools.list_ports.comports()
        for port in ports:
            if port.vid is not None and port.pid is not None:
                # VID/PID from pyserial are integers; compare case-insensitive
                # by value.
                if port.vid == TARGET_VID and port.pid == TARGET_PID:
                    log.info(
                        'Found target device on %s (VID=0x%04X PID=0x%04X: %s)',
                        port.device, port.vid, port.pid, port.description,
                    )
                    return port.device
        return None

    def connect(self, port: Optional[str] = None) -> bool:
        """
        Open the serial port. If *port* is None, auto-discover.

        Returns True on success.
        """
        if self._connected:
            return True

        if port is None:
            port = self.find_port()

        if port is None:
            log.warning('No Arduino device found')
            return False

        try:
            self._port = serial.Serial(
                port=port,
                baudrate=SERIAL_BAUD,
                bytesize=serial.EIGHTBITS,
                parity=serial.PARITY_NONE,
                stopbits=serial.STOPBITS_ONE,
                timeout=SERIAL_TIMEOUT,
                write_timeout=1.0,
            )
            # Give the Arduino a moment to reset after DTR toggle
            time.sleep(1.5)
            self._connected = True
            self._reconnect_delay = RECONNECT_BASE_DELAY
            log.info('Connected to Arduino on %s', port)
            self._notify(True)
            return True
        except (serial.SerialException, OSError) as exc:
            log.error('Failed to open %s: %s', port, exc)
            self._connected = False
            return False

    def disconnect(self) -> None:
        """Close the serial port gracefully."""
        if self._port is not None and self._port.is_open:
            try:
                self._port.close()
            except Exception:
                pass
        self._port = None
        self._connected = False
        self._notify(False)

    def send_frame(self, dx: int, dy: int) -> None:
        """
        Send a single HID movement frame to the Arduino.

        If *dx* or *dy* exceeds the int8 range [-128, 127], the offset
        is split across multiple frames sent in rapid succession.
        """
        if not self._connected or self._port is None:
            return

        # Clamp to int16-safe range (arbitrary safety limit)
        dx = max(-32768, min(32767, dx))
        dy = max(-32768, min(32767, dy))

        # Split large movements into int8-sized chunks
        while dx != 0 or dy != 0:
            chunk_dx = max(MIN_FRAME_OFFSET, min(MAX_FRAME_OFFSET, dx))
            chunk_dy = max(MIN_FRAME_OFFSET, min(MAX_FRAME_OFFSET, dy))
            dx -= chunk_dx
            dy -= chunk_dy

            self._write_frame(chunk_dx, chunk_dy)

            if dx != 0 or dy != 0:
                time.sleep(SPLIT_FRAME_DELAY)

    def try_reconnect(self) -> bool:
        """
        Attempt reconnection with exponential backoff.
        Call this periodically from the main loop.
        """
        if self._connected:
            return True

        port = self.find_port()
        if port is None:
            return False

        if self.connect(port):
            return True

        # Back off
        time.sleep(self._reconnect_delay)
        self._reconnect_delay = min(
            self._reconnect_delay * RECONNECT_BACKOFF,
            RECONNECT_MAX_DELAY,
        )
        return False

    # -----------------------------------------------------------------------
    # Internal
    # -----------------------------------------------------------------------

    def _write_frame(self, dx: int, dy: int) -> None:
        """Write a single 3-byte frame: [0xAA, dx, dy]."""
        try:
            assert self._port is not None
            # Convert signed ints to unsigned bytes for transmission
            frame = bytes([FRAME_SYNC, dx & 0xFF, dy & 0xFF])
            self._port.write(frame)
            self._port.flush()
        except (serial.SerialException, OSError) as exc:
            log.error('Serial write error: %s', exc)
            self._handle_disconnect()

    def _handle_disconnect(self) -> None:
        """Called when a write/read fails — mark as disconnected."""
        was_connected = self._connected
        if self._port is not None:
            try:
                self._port.close()
            except Exception:
                pass
        self._port = None
        self._connected = False
        if was_connected:
            self._notify(False)

    def _notify(self, status: bool) -> None:
        for cb in self._callbacks:
            try:
                cb(status)
            except Exception:
                pass
