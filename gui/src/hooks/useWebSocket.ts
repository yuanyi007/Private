import { useState, useEffect, useRef, useCallback } from 'react';

// ---------------------------------------------------------------------------
// Types
// ---------------------------------------------------------------------------

export interface AppStatus {
  type: 'status';
  arduino_connected: boolean;
  enabled: boolean;
  active_weapon: string;
  active_scope: string;
  vertical_sensitivity: number;
  horizontal_sensitivity: number;
  scopes: Record<string, number>;
  weapon_slots: Record<string, string>;
  weapon_list: string[];
  hotkey_toggle: string;
  engine_state: string;
}

export interface ArduinoStatus {
  type: 'arduino_status';
  connected: boolean;
}

type ServerMessage = AppStatus | ArduinoStatus;

const WS_URL = 'ws://127.0.0.1:9876';
const RECONNECT_DELAY = 2000; // ms

// ---------------------------------------------------------------------------
// Hook
// ---------------------------------------------------------------------------

export function useWebSocket() {
  const [status, setStatus] = useState<AppStatus | null>(null);
  const [connected, setConnected] = useState(false);
  const [arduinoConnected, setArduinoConnected] = useState(false);
  const wsRef = useRef<WebSocket | null>(null);
  const reconnectTimer = useRef<ReturnType<typeof setTimeout> | null>(null);

  // ---- Connection ----

  const connect = useCallback(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) return;

    const ws = new WebSocket(WS_URL);
    wsRef.current = ws;

    ws.onopen = () => {
      console.log('[WS] Connected');
      setConnected(true);
    };

    ws.onmessage = (event) => {
      try {
        const msg: ServerMessage = JSON.parse(event.data);
        if (msg.type === 'status') {
          setStatus(msg);
          setArduinoConnected(msg.arduino_connected);
        } else if (msg.type === 'arduino_status') {
          setArduinoConnected(msg.connected);
        }
      } catch {
        // Ignore malformed messages
      }
    };

    ws.onclose = () => {
      console.log('[WS] Disconnected — reconnecting in', RECONNECT_DELAY, 'ms');
      setConnected(false);
      wsRef.current = null;
      reconnectTimer.current = setTimeout(connect, RECONNECT_DELAY);
    };

    ws.onerror = () => {
      ws.close();
    };
  }, []);

  useEffect(() => {
    connect();
    return () => {
      if (reconnectTimer.current) clearTimeout(reconnectTimer.current);
      if (wsRef.current) wsRef.current.close();
    };
  }, [connect]);

  // ---- Send helpers ----

  const send = useCallback((msg: Record<string, unknown>) => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify(msg));
    }
  }, []);

  const setWeapon = useCallback((weapon: string) => {
    send({ type: 'set_weapon', weapon });
  }, [send]);

  const setVerticalSensitivity = useCallback((value: number) => {
    send({ type: 'set_vertical', value });
  }, [send]);

  const setHorizontalSensitivity = useCallback((value: number) => {
    send({ type: 'set_horizontal', value });
  }, [send]);

  const setScopeMultiplier = useCallback((scope: string, value: number) => {
    send({ type: 'set_scope', scope, value });
  }, [send]);

  const setActiveScope = useCallback((scope: string) => {
    send({ type: 'set_active_scope', scope });
  }, [send]);

  const toggle = useCallback((enabled: boolean) => {
    send({ type: 'toggle', enabled });
  }, [send]);

  const setHotkey = useCallback((hotkey: string) => {
    send({ type: 'set_hotkey', hotkey });
  }, [send]);

  const setWeaponSlot = useCallback((slot: string, weapon: string) => {
    send({ type: 'set_weapon_slot', slot, weapon });
  }, [send]);

  return {
    status,
    wsConnected: connected,
    arduinoConnected,
    send,
    setWeapon,
    setVerticalSensitivity,
    setHorizontalSensitivity,
    setScopeMultiplier,
    setActiveScope,
    toggle,
    setHotkey,
    setWeaponSlot,
  };
}
