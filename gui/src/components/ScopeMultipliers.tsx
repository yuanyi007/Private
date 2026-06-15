import React, { useState, useCallback } from 'react';
import { useI18n } from '../i18n/I18nContext';

interface Props {
  scopes: Record<string, number>;
  onSetScope: (scope: string, value: number) => void;
}

const SLIDER_MIN = 0.5;
const SLIDER_MAX = 2.5;
const SLIDER_STEP = 0.01;

const SCOPE_ORDER = ['1x', '2x', '3x', '4x', '6x', '8x'];

const ScopeMultipliers: React.FC<Props> = ({ scopes, onSetScope }) => {
  const [collapsed, setCollapsed] = useState(true);
  const { t } = useI18n();

  const toggleCollapsed = useCallback(() => {
    setCollapsed((prev) => !prev);
  }, []);

  return (
    <div className="scope-multipliers">
      <button className="collapse-toggle" onClick={toggleCollapsed}>
        {collapsed ? '▶' : '▼'} {t.scopeMultipliers}
      </button>

      {!collapsed && (
        <div className="scope-list">
          {SCOPE_ORDER.map((scope) => {
            const value = scopes[scope] ?? 1.0;
            return (
              <div key={scope} className="slider-row">
                <label className="form-label">
                  {scope}: <strong>{value.toFixed(2)}</strong>
                </label>
                <input
                  type="range"
                  className="form-range"
                  min={SLIDER_MIN}
                  max={SLIDER_MAX}
                  step={SLIDER_STEP}
                  value={value}
                  onChange={(e) =>
                    onSetScope(scope, parseFloat(e.target.value))
                  }
                />
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
};

export default ScopeMultipliers;
