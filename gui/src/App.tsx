import React from 'react';
import { useWebSocket } from './hooks/useWebSocket';
import { useI18n } from './i18n/I18nContext';
import ConnectionStatus from './components/ConnectionStatus';
import OnOffToggle from './components/OnOffToggle';
import WeaponSelector from './components/WeaponSelector';
import SensitivitySliders from './components/SensitivitySliders';
import ScopeMultipliers from './components/ScopeMultipliers';
import HotkeyConfig from './components/HotkeyConfig';

const App: React.FC = () => {
  const ws = useWebSocket();
  const { status, wsConnected, arduinoConnected } = ws;
  const { t, toggleLang } = useI18n();

  return (
    <div className="app-container">
      {/* ============================================================ */}
      {/* Header */}
      {/* ============================================================ */}
      <header className="app-header">
        <div className="header-left">
          <h1 className="app-title">{t.appTitle}</h1>
          <ConnectionStatus
            wsConnected={wsConnected}
            arduinoConnected={arduinoConnected}
          />
        </div>
        <div className="header-right">
          <button className="lang-toggle" onClick={toggleLang} title="Switch language">
            {t.language}
          </button>
          <OnOffToggle
            enabled={status?.enabled ?? false}
            onToggle={ws.toggle}
          />
        </div>
      </header>

      {/* ============================================================ */}
      {/* Main Content */}
      {/* ============================================================ */}
      <main className="app-main">
        {/* Weapon Selection */}
        <section className="panel">
          <h2 className="panel-title">{t.weaponConfig}</h2>
          <WeaponSelector
            weaponList={status?.weapon_list ?? []}
            activeWeapon={status?.active_weapon ?? 'M416'}
            weaponSlots={status?.weapon_slots ?? {}}
            activeScope={status?.active_scope ?? '1x'}
            scopes={status?.scopes ?? {}}
            onSetWeapon={ws.setWeapon}
            onSetWeaponSlot={ws.setWeaponSlot}
            onSetActiveScope={ws.setActiveScope}
          />
        </section>

        {/* Sensitivity */}
        <section className="panel">
          <h2 className="panel-title">{t.sensitivity}</h2>
          <SensitivitySliders
            vertical={status?.vertical_sensitivity ?? 1.0}
            horizontal={status?.horizontal_sensitivity ?? 1.0}
            onSetVertical={ws.setVerticalSensitivity}
            onSetHorizontal={ws.setHorizontalSensitivity}
          />
        </section>

        {/* Scope Multipliers */}
        <section className="panel">
          <ScopeMultipliers
            scopes={status?.scopes ?? {}}
            onSetScope={ws.setScopeMultiplier}
          />
        </section>

        {/* Hotkey */}
        <section className="panel">
          <h2 className="panel-title">{t.hotkeySettings}</h2>
          <HotkeyConfig
            hotkey={status?.hotkey_toggle ?? 'f8'}
            onSetHotkey={ws.setHotkey}
          />
        </section>
      </main>

      {/* ============================================================ */}
      {/* Footer */}
      {/* ============================================================ */}
      <footer className="app-footer">
        <span className="footer-text">
          {t.engine}: {status?.engine_state === 'firing' ? t.firing : t.idle}
        </span>
        <span className="footer-text">v1.0.0</span>
      </footer>
    </div>
  );
};

export default App;
