import React, { useState, useCallback, useEffect, useRef } from 'react';
import { useI18n } from '../i18n/I18nContext';

interface Props {
  hotkey: string;
  onSetHotkey: (hotkey: string) => void;
}

const HotkeyConfig: React.FC<Props> = ({ hotkey, onSetHotkey }) => {
  const { t } = useI18n();
  const [recording, setRecording] = useState(false);
  const [displayKey, setDisplayKey] = useState(formatHotkey(hotkey));
  const inputRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!recording) return;

    const handleKeyDown = (e: KeyboardEvent) => {
      e.preventDefault();
      e.stopPropagation();

      let name = '';
      if (e.ctrlKey) name += 'ctrl+';
      if (e.altKey) name += 'alt+';
      if (e.shiftKey) name += 'shift+';

      const key = e.key.toLowerCase();
      if (['control', 'alt', 'shift', 'meta'].includes(key)) {
        return;
      }
      name += key;

      onSetHotkey(name);
      setDisplayKey(formatHotkey(name));
      setRecording(false);
    };

    const handleBlur = () => {
      setRecording(false);
    };

    window.addEventListener('keydown', handleKeyDown, true);
    window.addEventListener('blur', handleBlur);

    return () => {
      window.removeEventListener('keydown', handleKeyDown, true);
      window.removeEventListener('blur', handleBlur);
    };
  }, [recording, onSetHotkey]);

  useEffect(() => {
    setDisplayKey(formatHotkey(hotkey));
  }, [hotkey]);

  const startRecording = useCallback(() => {
    setRecording(true);
  }, []);

  return (
    <div className="hotkey-config">
      <div className="form-row">
        <label className="form-label">{t.toggleHotkey}</label>
        <div
          ref={inputRef}
          className={`hotkey-input ${recording ? 'recording' : ''}`}
          onClick={startRecording}
          tabIndex={0}
          role="button"
        >
          {recording ? t.pressKey : displayKey}
        </div>
      </div>
      <p className="form-hint">{t.clickToRecord}</p>
    </div>
  );
};

function formatHotkey(raw: string): string {
  return raw
    .split('+')
    .map((part) => part.trim())
    .map((part) => {
      if (part.startsWith('f') && /^f\d+$/.test(part)) {
        return part.toUpperCase();
      }
      return part.length === 1 ? part.toUpperCase() : part;
    })
    .join(' + ');
}

export default HotkeyConfig;
