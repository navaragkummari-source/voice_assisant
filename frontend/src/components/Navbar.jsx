import React, { useState } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { useLanguage } from '../context/LanguageContext';
import { LANGUAGES } from '../utils/constants';

export default function Navbar() {
  const { language, setLanguage, t } = useLanguage();
  const [showLangMenu, setShowLangMenu] = useState(false);
  const location = useLocation();

  const currentLang = LANGUAGES.find((l) => l.code === language);

  return (
    <nav className="bg-navy-700 text-white shadow-lg sticky top-0 z-50">
      <div className="max-w-4xl mx-auto px-4 py-3 flex items-center justify-between">
        <Link to="/" className="flex items-center gap-2">
          <span className="text-2xl">🏛️</span>
          <span className="font-bold text-lg hidden sm:inline">
            {t('appTitle').replace('🏛️ ', '')}
          </span>
        </Link>

        <div className="relative">
          <button
            onClick={() => setShowLangMenu(!showLangMenu)}
            className="flex items-center gap-2 bg-navy-600 hover:bg-navy-500 px-4 py-2 rounded-xl text-base font-medium transition-colors min-h-touch"
            aria-label={t('selectLanguage')}
          >
            <span className="text-xl">🌐</span>
            <span>{currentLang?.nativeName || 'English'}</span>
            <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
            </svg>
          </button>

          {showLangMenu && (
            <>
              <div className="fixed inset-0 z-40" onClick={() => setShowLangMenu(false)} />
              <div className="absolute right-0 mt-2 w-56 bg-white rounded-2xl shadow-2xl border border-gray-200 z-50 overflow-hidden">
                {LANGUAGES.map((lang) => (
                  <button
                    key={lang.code}
                    onClick={() => { setLanguage(lang.code); setShowLangMenu(false); }}
                    className={`w-full text-left px-4 py-3 text-base flex items-center justify-between hover:bg-gray-50 transition-colors ${
                      language === lang.code ? 'bg-navy-50 text-navy-700 font-semibold' : 'text-gray-700'
                    }`}
                  >
                    <span>{lang.nativeName}</span>
                    <span className="text-sm text-gray-400">{lang.name}</span>
                  </button>
                ))}
              </div>
            </>
          )}
        </div>
      </div>
    </nav>
  );
}

