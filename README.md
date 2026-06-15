# PUBG Recoil Pro

A hardware-based PUBG recoil control assistant using Arduino Pro Micro to
generate real HID mouse movements — undetectable by software-level anti-cheat.

---

## Architecture

```
[Game Window]
    ↑ Real HID mouse movement
[Arduino Pro Micro]  ←─ Serial (115200) ─ [Python Backend]  ←→  WebSocket  ←→  [Electron + React GUI]
    ↑ Keyboard/Mouse hooks (read-only)                    ws://127.0.0.1:9876
[Player Input]
```

- **Arduino Pro Micro** (ATmega32U4): USB HID mouse, spoofed as Logitech G300s
- **Python 3.11 Backend**: Recoil computation, global input hooks, serial comm, WebSocket server
- **Electron + React GUI**: Configuration panel with system tray support

---

## Project Structure

```
E:\pubg\
├── firmware/pubg_recoil/     Arduino firmware (.ino + boards override)
├── backend/                  Python backend
│   ├── main.py               Entry point
│   ├── config.py             Configuration constants
│   ├── serial_manager.py     COM port discovery & serial I/O
│   ├── hook_manager.py       Global keyboard/mouse hooks (pynput)
│   ├── recoil_engine.py      Pattern playback state machine
│   ├── weapon_data.py        Weapon JSON load/save
│   ├── ws_server.py          WebSocket server (asyncio)
│   └── weapons.json          Weapon recoil data + settings
├── gui/                      Electron + React frontend
│   ├── electron/main.js      Electron main process
│   ├── electron/preload.js   Context bridge
│   ├── src/                  React source
│   └── package.json
├── build/                    Build & packaging scripts
└── README.md
```

---

## Quick Start (Development)

### 1. Arduino Firmware

1. Open `firmware/pubg_recoil/pubg_recoil.ino` in Arduino IDE
2. **Spoof USB descriptors**: Follow instructions in `firmware/pubg_recoil/boards_override.txt`
3. Select board: **Arduino Leonardo** (or SparkFun Pro Micro)
4. Upload the sketch
5. Verify in Windows Device Manager: "Gaming Mouse" under Mice, with VID 046D / PID C077

### 2. Python Backend

```bash
cd backend
pip install -r requirements.txt
python main.py --verbose
```

### 3. Electron GUI

```bash
cd gui
npm install
npm run electron:dev
```

Or run them separately:
```bash
# Terminal 1: Vite dev server
cd gui && npm run dev

# Terminal 2: Electron
cd gui && npx electron .

# Terminal 3: Python backend
cd backend && python main.py --verbose
```

---

## Production Build

### Prerequisites

- Python 3.11 with `pyinstaller`
- Node.js 18+
- (Optional) NSIS for standalone installer

### Full Build Pipeline

```bash
node build/build_installer.js
```

This runs:
1. PyInstaller → `backend/dist/pubg_backend.exe`
2. Vite → React production build
3. Electron-builder → Windows NSIS installer

Output: `gui/dist-electron/PUBG Recoil Pro Setup 1.0.0.exe`

---

## Serial Protocol

| Byte | Field | Description |
|------|-------|-------------|
| 0 | `0xAA` | Sync/start-of-frame marker |
| 1 | `dx` | Signed 8-bit horizontal offset (-128..127) |
| 2 | `dy` | Signed 8-bit vertical offset (-128..127) |

Offsets larger than ±127 are split across multiple frames by the Python backend.

---

## WebSocket Protocol (GUI ↔ Backend)

### GUI → Backend

```json
{"type": "set_weapon",     "weapon": "M416"}
{"type": "set_vertical",   "value": 1.20}
{"type": "set_horizontal", "value": 0.95}
{"type": "set_scope",      "scope": "4x", "value": 1.30}
{"type": "set_active_scope", "scope": "4x"}
{"type": "set_hotkey",     "hotkey": "f8"}
{"type": "toggle",         "enabled": true}
{"type": "set_weapon_slot","slot": "1", "weapon": "M416"}
{"type": "get_status"}
```

### Backend → GUI

```json
{"type": "status", "arduino_connected": true, "enabled": false, "active_weapon": "M416", ...}
{"type": "arduino_status", "connected": true}
```

---

## Safety Notes

- **All mouse movement originates from Arduino hardware only**
- Python backend uses `pynput` for **read-only** keyboard/mouse monitoring
- No `SendInput`, `mouse_event`, `SetCursorPos`, or Interception driver
- Arduino USB descriptors spoofed as a common gaming mouse
- Use at your own risk — modifying game behavior may violate ToS

---

## Configuration

Weapon recoil patterns and settings are stored in `backend/weapons.json`.

### Adding a New Weapon

Add an entry under `"weapons"`:

```json
"AUG": {
  "rpm": 720,
  "vertical":   [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 12, 12, ...],
  "horizontal": [0, 0, 0, 0, 0, 0, 0, 0, 0, 0,  0,  0,  0,  0,  0, ...]
}
```

- `vertical` / `horizontal`: Per-bullet cumulative pixel offsets
- `rpm`: Rounds per minute (for fire rate timing)

---

## Troubleshooting

| Symptom | Solution |
|---------|----------|
| Arduino not detected | Check USB cable, verify VID/PID in Device Manager |
| No mouse movement | Ensure Arduino firmware is flashed with spoofed descriptors |
| GUI shows "Disconnected" | Start Python backend first, check firewall on port 9876 |
| Antivirus flags the exe | PyInstaller output may trigger false positives; add exclusion |

---

## License

MIT — see [LICENSE.txt](LICENSE.txt)

**Disclaimer**: This project is for educational purposes only.
