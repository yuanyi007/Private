import React from 'react';
import { useI18n } from '../i18n/I18nContext';

interface Props {
  weaponList: string[];
  activeWeapon: string;
  weaponSlots: Record<string, string>;
  activeScope: string;
  scopes: Record<string, number>;
  onSetWeapon: (weapon: string) => void;
  onSetWeaponSlot: (slot: string, weapon: string) => void;
  onSetActiveScope: (scope: string) => void;
}

const WeaponSelector: React.FC<Props> = ({
  weaponList,
  activeWeapon,
  weaponSlots,
  activeScope,
  scopes,
  onSetWeapon,
  onSetWeaponSlot,
  onSetActiveScope,
}) => {
  const { t } = useI18n();

  return (
    <div className="weapon-selector">
      {/* Active Weapon */}
      <div className="form-row">
        <label className="form-label">{t.activeWeapon}</label>
        <select
          className="form-select"
          value={activeWeapon}
          onChange={(e) => onSetWeapon(e.target.value)}
        >
          {weaponList.map((w) => (
            <option key={w} value={w}>{w}</option>
          ))}
        </select>
      </div>

      {/* Weapon Slots (1-5) */}
      <div className="form-row">
        <label className="form-label">{t.slotBindings}</label>
        <div className="slot-grid">
          {['1', '2', '3', '4', '5'].map((slot) => (
            <div key={slot} className="slot-item">
              <span className="slot-key">{slot}</span>
              <select
                className="form-select slot-select"
                value={weaponSlots[slot] ?? ''}
                onChange={(e) => onSetWeaponSlot(slot, e.target.value)}
              >
                <option value="">—</option>
                {weaponList.map((w) => (
                  <option key={w} value={w}>{w}</option>
                ))}
              </select>
            </div>
          ))}
        </div>
      </div>

      {/* Active Scope */}
      <div className="form-row">
        <label className="form-label">{t.activeScope}</label>
        <select
          className="form-select"
          value={activeScope}
          onChange={(e) => onSetActiveScope(e.target.value)}
        >
          {Object.keys(scopes).map((s) => (
            <option key={s} value={s}>{s}</option>
          ))}
        </select>
      </div>
    </div>
  );
};

export default WeaponSelector;
