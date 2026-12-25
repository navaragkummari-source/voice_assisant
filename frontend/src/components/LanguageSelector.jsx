import React from 'react';
import { useLanguage } from '../context/LanguageContext';
import { LANGUAGES } from '../utils/constants';

export default function LanguageSelector({ onLanguageChange, currentLanguage }) {
  const { setLanguage } = useLanguage();

  const handleSelect = (code) => {
    setLanguage(code);
    onLanguageChange?.(code);
  };

  return (
    <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
      {LANGUAGES.map((lang) => (
        <button
          key={lang.code}
          onClick={() => handleSelect(lang.code)}
          className={`flex flex-col items-center justify-center p-4 rounded-2xl border-3 transition-all duration-200 min-h-touch-lg ${
            currentLanguage === lang.code
              ? 'border-navy-600 bg-navy-50 shadow-lg scale-105'
              : 'border-gray-200 bg-white hover:border-navy-300 hover:bg-gray-50'
          }`}
          aria-pressed={currentLanguage === lang.code}
          aria-label={`${lang.name} - ${lang.nativeName}`}
        >
          <span className="text-xl sm:text-2xl font-bold text-gray-800">{lang.nativeName}</span>
          <span className="text-sm text-gray-500 mt-1">{lang.name}</span>
          {currentLanguage === lang.code && (
            <span className="text-navy-600 text-lg mt-1">✓</span>
          )}
        </button>
      ))}
    </div>
  );
}

