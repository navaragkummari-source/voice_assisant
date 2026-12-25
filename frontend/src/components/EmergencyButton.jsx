import React, { useState } from 'react';
import { EMERGENCY_NUMBERS } from '../utils/constants';
import { useLanguage } from '../context/LanguageContext';

export default function EmergencyButton({ onEmergencySelect }) {
  const { t } = useLanguage();
  const [showOptions, setShowOptions] = useState(false);

  const handleEmergency = () => setShowOptions(true);

  const handleCall = (type) => {
    onEmergencySelect?.(type);
    const num = EMERGENCY_NUMBERS[type];
    if (num) window.open(`tel:${num.number}`, '_self');
  };

  if (!showOptions) {
    return (
      <button
        onClick={handleEmergency}
        className="w-full btn-danger text-2xl py-6 emergency-pulse flex items-center justify-center gap-3"
        aria-label={t('emergencyHelp')}
      >
        <span className="text-4xl">🚨</span>
        <span>{t('emergencyHelp')}</span>
      </button>
    );
  }

  return (
    <div className="space-y-3">
      <h3 className="text-xl font-bold text-red-700 text-center">{t('callNow')}</h3>
      <div className="grid grid-cols-2 gap-3">
        {Object.entries(EMERGENCY_NUMBERS).slice(0, 4).map(([key, info]) => (
          <button
            key={key}
            onClick={() => handleCall(key)}
            className="bg-red-50 hover:bg-red-100 border-2 border-red-300 rounded-2xl p-4 flex flex-col items-center gap-2 min-h-touch-lg transition-colors"
            aria-label={`${t('callNow')} ${info.label} ${info.number}`}
          >
            <span className="text-4xl">{info.icon}</span>
            <span className="font-bold text-red-800 text-lg">{info.label}</span>
            <span className="text-2xl font-mono font-bold text-red-600">{info.number}</span>
          </button>
        ))}
      </div>
      <button
        onClick={() => setShowOptions(false)}
        className="w-full btn-civic bg-gray-200 text-gray-700 hover:bg-gray-300"
      >
        {t('cancel')}
      </button>
    </div>
  );
}

