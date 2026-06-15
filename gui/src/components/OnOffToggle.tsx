import React from 'react';
import { useI18n } from '../i18n/I18nContext';

interface Props {
  enabled: boolean;
  onToggle: (enabled: boolean) => void;
}

const OnOffToggle: React.FC<Props> = ({ enabled, onToggle }) => {
  const { t } = useI18n();

  return (
    <div className="onoff-toggle">
      <span className={`toggle-label ${enabled ? 'active' : ''}`}>
        {enabled ? t.on : t.off}
      </span>
      <button
        className={`toggle-switch ${enabled ? 'active' : ''}`}
        onClick={() => onToggle(!enabled)}
        title={enabled ? 'Click to disable' : 'Click to enable'}
      >
        <span className="toggle-knob" />
      </button>
    </div>
  );
};

export default OnOffToggle;
