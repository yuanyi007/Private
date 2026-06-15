"""
PUBG Recoil Control — WebSocket Server
=======================================
Async WebSocket server that bridges the Electron GUI and the
Python backend. Runs on ws://127.0.0.1:9876.

JSON message protocol (GUI → Backend):
  {"type": "set_weapon",     "weapon": "M416"}
  {"type": "set_vertical",   "value": 1.2}
  {"type": "set_horizontal", "value": 0.9}
  {"type": "set_scope",      "scope": "4x", "value": 1.3}
  {"type": "set_hotkey",     "hotkey": "f8"}
  {"type": "toggle",         "enabled": true}
  {"type": "get_status"}

JSON message protocol (Backend → GUI):
  {"type": "status", ...full snapshot...}
  {"type": "arduino_status", "connected": true|false}
"""

import json
import asyncio
import logging
from typing import Any, Callable, Optional, Set

import websockets
from websockets.server import WebSocketServerProtocol

from config import WS_HOST, WS_PORT, WS_HEARTBEAT_INTERVAL
from weapon_data import WeaponData
from serial_manager import SerialManager
from recoil_engine import RecoilEngine

log = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Type alias
# ---------------------------------------------------------------------------
MessageHandler = Callable[[dict], None]


class WsServer:
    """
    Async WebSocket server.

    Maintains a set of connected GUI clients and broadcasts status
    updates on a periodic heartbeat.
    """

    def __init__(
        self,
        weapon_data: WeaponData,
        serial_mgr: SerialManager,
        engine: RecoilEngine,
    ) -> None:
        self._wdata = weapon_data
        self._serial = serial_mgr
        self._engine = engine

        self._clients: Set[WebSocketServerProtocol] = set()
        self._server: Optional[websockets.Server] = None
        self._heartbeat_task: Optional[asyncio.Task] = None

        # Register for Arduino status changes
        self._serial.on_status_change(self._on_arduino_status)

    # -------------------------------------------------------------------
    # Server lifecycle
    # -------------------------------------------------------------------

    async def start(self) -> None:
        """Bind and start the WebSocket server + heartbeat."""
        self._server = await websockets.serve(
            self._handle_client,
            WS_HOST,
            WS_PORT,
        )
        self._heartbeat_task = asyncio.create_task(self._heartbeat_loop())
        log.info('WebSocket server listening on ws://%s:%d', WS_HOST, WS_PORT)

    async def stop(self) -> None:
        """Graceful shutdown."""
        if self._heartbeat_task is not None:
            self._heartbeat_task.cancel()
            try:
                await self._heartbeat_task
            except asyncio.CancelledError:
                pass
        if self._server is not None:
            self._server.close()
            await self._server.wait_closed()
        log.info('WebSocket server stopped')

    # -------------------------------------------------------------------
    # Client handler
    # -------------------------------------------------------------------

    async def _handle_client(self, ws: WebSocketServerProtocol) -> None:
        """Per-client connection handler."""
        self._clients.add(ws)
        peer = ws.remote_address
        log.info('GUI client connected: %s', peer)

        # Send full status snapshot immediately
        await self._send(ws, self._build_status())

        try:
            async for raw in ws:
                try:
                    msg = json.loads(raw)
                    await self._dispatch(ws, msg)
                except json.JSONDecodeError:
                    log.warning('Invalid JSON from %s: %s', peer, raw)
        except websockets.ConnectionClosed:
            pass
        finally:
            self._clients.discard(ws)
            log.info('GUI client disconnected: %s', peer)

    # -------------------------------------------------------------------
    # Message dispatch
    # -------------------------------------------------------------------

    async def _dispatch(self, ws: WebSocketServerProtocol, msg: dict) -> None:
        """Route an incoming JSON message to the appropriate handler."""
        msg_type = msg.get('type', '')

        if msg_type == 'set_weapon':
            weapon = msg.get('weapon', '')
            if weapon:
                self._engine.switch_weapon(weapon)
            await self._broadcast_status()

        elif msg_type == 'set_vertical':
            value = float(msg.get('value', 1.0))
            self._wdata.set_vertical_sensitivity(value)
            await self._broadcast_status()

        elif msg_type == 'set_horizontal':
            value = float(msg.get('value', 1.0))
            self._wdata.set_horizontal_sensitivity(value)
            await self._broadcast_status()

        elif msg_type == 'set_scope':
            scope = msg.get('scope', '1x')
            value = float(msg.get('value', 1.0))
            self._wdata.set_scope_multiplier(scope, value)
            await self._broadcast_status()

        elif msg_type == 'set_active_scope':
            scope = msg.get('scope', '1x')
            self._wdata.active_scope = scope
            await self._broadcast_status()

        elif msg_type == 'set_hotkey':
            hotkey = msg.get('hotkey', 'f8')
            self._wdata.hotkey_toggle = hotkey
            await self._broadcast_status()

        elif msg_type == 'toggle':
            enabled = bool(msg.get('enabled', False))
            self._engine.set_enabled(enabled)
            await self._broadcast_status()

        elif msg_type == 'set_weapon_slot':
            slot = str(msg.get('slot', '1'))
            weapon = str(msg.get('weapon', ''))
            if weapon:
                self._wdata.set_weapon_slot(slot, weapon)
            await self._broadcast_status()

        elif msg_type == 'get_status':
            await self._send(ws, self._build_status())

        else:
            log.warning('Unknown message type: %s', msg_type)

    # -------------------------------------------------------------------
    # Broadcasting
    # -------------------------------------------------------------------

    async def _broadcast_status(self) -> None:
        """Send a full status update to all connected GUI clients."""
        msg = self._build_status()
        await self._broadcast(msg)

    async def _broadcast(self, data: dict) -> None:
        if not self._clients:
            return
        payload = json.dumps(data)
        # Send to all clients; remove dead ones
        dead: list[WebSocketServerProtocol] = []
        for ws in self._clients:
            try:
                await ws.send(payload)
            except websockets.ConnectionClosed:
                dead.append(ws)
        for ws in dead:
            self._clients.discard(ws)

    async def _send(self, ws: WebSocketServerProtocol, data: dict) -> None:
        try:
            await ws.send(json.dumps(data))
        except websockets.ConnectionClosed:
            self._clients.discard(ws)

    # -------------------------------------------------------------------
    # Status payload builder
    # -------------------------------------------------------------------

    def _build_status(self) -> dict:
        """Build a comprehensive status snapshot for the GUI."""
        s = self._wdata.settings
        return {
            'type': 'status',
            'arduino_connected': self._serial.connected,
            'enabled': self._wdata.enabled,
            'active_weapon': self._wdata.active_weapon,
            'active_scope': self._wdata.active_scope,
            'vertical_sensitivity': self._wdata.get_vertical_sensitivity(),
            'horizontal_sensitivity': self._wdata.get_horizontal_sensitivity(),
            'scopes': s.get('scopes', {}),
            'weapon_slots': s.get('weapon_slots', {}),
            'weapon_list': self._wdata.list_weapons(),
            'hotkey_toggle': self._wdata.hotkey_toggle,
            'engine_state': self._engine.state,
        }

    # -------------------------------------------------------------------
    # Arduino status callback
    # -------------------------------------------------------------------

    def _on_arduino_status(self, connected: bool) -> None:
        """Called from SerialManager when Arduino connects/disconnects."""
        # Schedule a broadcast on the asyncio event loop
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            return  # No event loop (shouldn't happen in normal operation)
        payload = json.dumps({
            'type': 'arduino_status',
            'connected': connected,
        })
        asyncio.run_coroutine_threadsafe(
            self._broadcast_raw(payload), loop,
        )

    async def _broadcast_raw(self, payload: str) -> None:
        """Broadcast a pre-serialized JSON string to all clients."""
        dead = []
        for ws in self._clients:
            try:
                await ws.send(payload)
            except websockets.ConnectionClosed:
                dead.append(ws)
        for ws in dead:
            self._clients.discard(ws)

    # -------------------------------------------------------------------
    # Heartbeat
    # -------------------------------------------------------------------

    async def _heartbeat_loop(self) -> None:
        """Periodically push status to all clients."""
        while True:
            await asyncio.sleep(WS_HEARTBEAT_INTERVAL)
            try:
                await self._broadcast_status()
            except Exception:
                log.exception('Heartbeat error')
