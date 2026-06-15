import React, { useCallback } from 'react';
import { useI18n } from '../i18n/I18nContext';

interface Props {
  vertical: number;
  horizontal: number;
  onSetVertical: (value: number) => void;
  onSetHorizontal: (value: number) => void;
}

const SLIDER_MIN = 0.5;
const SLIDER_MAX = 2.0;
const SLIDER_STEP = 0.01;

const SensitivitySliders: React.FC<Props> = ({
  vertical,
  horizontal,
  onSetVertical,
  onSetHorizontal,
}) => {
  const { t } = useI18n();

  const handleVertical = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      onSetVertical(parseFloat(e.target.value));
    },
    [onSetVertical],
  );

  const handleHorizontal = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      onSetHorizontal(parseFloat(e.target.value));
    },
    [onSetHorizontal],
  );

  return (
    <div className="sensitivity-sliders">
      <div className="slider-row">
        <label className="form-label">
          {t.vertical}: <strong>{vertical.toFixed(2)}</strong>
        </label>
        <input
          type="range"
          className="form-range"
          min={SLIDER_MIN}
          max={SLIDER_MAX}
          step={SLIDER_STEP}
          value={vertical}
          onChange={handleVertical}
        />
        <div className="range-labels">
          <span>{SLIDER_MIN}</span>
          <span>{SLIDER_MAX}</span>
        </div>
      </div>

      <div className="slider-row">
        <label className="form-label">
          {t.horizontal}: <strong>{horizontal.toFixed(2)}</strong>
        </label>
        <input
          type="range"
          className="form-range"
          min={SLIDER_MIN}
          max={SLIDER_MAX}
          step={SLIDER_STEP}
          value={horizontal}
          onChange={handleHorizontal}
        />
        <div className="range-labels">
          <span>{SLIDER_MIN}</span>
          <span>{SLIDER_MAX}</span>
        </div>
      </div>
    </div>
  );
};

export default SensitivitySliders;
