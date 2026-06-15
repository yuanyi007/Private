"""
PUBG Recoil Control — Configuration Constants
==============================================
Central place for all tunable parameters.
"""

import os
import sys

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
# When running from source:
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# When bundled by PyInstaller, sys._MEIPASS contains extracted data files
if getattr(sys, 'frozen', False):
    BASE_DIR = sys._MEIPASS

WEAPONS_JSON_PATH = os.path.join(BASE_DIR, 'weapons.json')

# ---------------------------------------------------------------------------
# Serial / Arduino
# ---------------------------------------------------------------------------
TARGET_VID = 0x046D       # Logitech
TARGET_PID = 0xC077       # G300s
SERIAL_BAUD = 115200
SERIAL_TIMEOUT = 0.01     # 10 ms (non-blocking reads not actually used;
                           # we only write, but keep for port open)
FRAME_SYNC = 0xAA
MAX_FRAME_OFFSET = 127    # int8 max — larger offsets split across frames
MIN_FRAME_OFFSET = -128   # int8 min

# Auto-reconnect backoff (seconds)
RECONNECT_BASE_DELAY = 1.0
RECONNECT_MAX_DELAY  = 30.0
RECONNECT_BACKOFF    = 2.0   # Exponential multiplier

# ---------------------------------------------------------------------------
# Hooks
# ---------------------------------------------------------------------------
DEFAULT_TOGGLE_HOTKEY = 'f8'     # pynput canonical name
DEFAULT_WEAPON_KEYS = ['1', '2', '3', '4', '5']

# ---------------------------------------------------------------------------
# Recoil Engine
# ---------------------------------------------------------------------------
# When the offset for one tick exceeds ±127, we split it into multiple
# frames.  This is the inter-frame delay in seconds.
SPLIT_FRAME_DELAY = 0.001   # 1 ms between split frames

# ---------------------------------------------------------------------------
# WebSocket
# ---------------------------------------------------------------------------
WS_HOST = '127.0.0.1'
WS_PORT = 9876
WS_HEARTBEAT_INTERVAL = 1.0  # Seconds between status pushes
