import React from 'react';
import { useI18n } from '../i18n/I18nContext';

interface Props {
  wsConnected: boolean;
  arduinoConnected: boolean;
}

const ConnectionStatus: React.FC<Props> = ({ wsConnected, arduinoConnected }) => {
  const { t } = useI18n();

  const wsLabel = wsConnected
    ? `${t.backend} ${t.connected}`
    : `${t.backend} ${t.disconnected}`;
  const wsColor = wsConnected ? '#4caf50' : '#f44336';

  const arduinoLabel = arduinoConnected
    ? `${t.arduino} ${t.connected}`
    : `${t.arduino} ${t.disconnected}`;
  const arduinoColor = arduinoConnected ? '#4caf50' : '#f44336';

  return (
    <div className="connection-status">
      <div className="status-dot-row">
        <span
          className="status-dot"
          style={{ backgroundColor: wsColor }}
          title={wsLabel}
        />
        <span className="status-label">{t.backend}</span>
      </div>
      <div className="status-dot-row">
        <span
          className="status-dot"
          style={{ backgroundColor: arduinoColor }}
          title={arduinoLabel}
        />
        <span className="status-label">{t.arduino}</span>
      </div>
    </div>
  );
};

export default ConnectionStatus;
