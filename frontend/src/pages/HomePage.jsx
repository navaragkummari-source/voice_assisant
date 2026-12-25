import React from 'react';
import { useNavigate } from 'react-router-dom';
import { useLanguage } from '../context/LanguageContext';
import LanguageSelector from '../components/LanguageSelector';

const ACTION_CARDS = [
  { path: '/complaint', labelKey: 'speakProblem', icon: '🎤', desc: 'pressMic', color: 'from-navy-600 to-navy-700' },
  { path: '/track', labelKey: 'trackComplaint', icon: '📋', desc: 'enterTicket', color: 'from-saffron-500 to-saffron-600' },
  { path: '/emergency', labelKey: 'emergencyHelp', icon: '🆘', desc: 'callEmergency', color: 'from-red-500 to-red-600' },
];

export default function HomePage() {
  const navigate = useNavigate();
  const { language, t } = useLanguage();

  return (
    <div className="max-w-2xl mx-auto px-4 py-6 space-y-8">
      {/* Header */}
      <div className="text-center space-y-3">
        <h1 className="text-xxxl sm:text-4xl font-bold text-navy-800">{t('welcome')}</h1>
        <p className="text-lg text-gray-600">{t('subtitle')}</p>
      </div>

      {/* Language Selection */}
      <div className="card-civic">
        <h2 className="text-xl font-bold text-gray-800 mb-4 text-center">{t('selectLanguage')}</h2>
        <LanguageSelector currentLanguage={language} onLanguageChange={() => { }} />
      </div>

      {/* How can we help */}
      <div className="text-center">
        <h2 className="text-xxl font-bold text-gray-800">{t('howCanWeHelp')}</h2>
      </div>

      {/* Action Cards */}
      <div className="space-y-4">
        {/* Primary Hero: AI Voice-to-Voice Assistant */}
        <button
          onClick={() => navigate('/assistant')}
          className="w-full bg-gradient-to-r from-saffron-500 via-orange-500 to-amber-600 text-white rounded-3xl p-6 sm:p-8 flex items-center gap-5 shadow-2xl transition-all duration-300 hover:scale-[1.02] active:scale-[0.98] ring-4 ring-orange-200"
          aria-label="Talk to AI Voice Assistant"
        >
          <div className="w-16 h-16 sm:w-20 sm:h-20 rounded-full bg-white text-orange-600 flex items-center justify-center text-4xl sm:text-5xl shadow-lg flex-shrink-0 animate-pulse">
            🎙️
          </div>
          <div className="text-left flex-1">
            <div className="inline-block bg-white/20 text-white text-xs font-bold uppercase tracking-wider px-2.5 py-1 rounded-full mb-1">
              Voice-to-Voice AI
            </div>
            <h3 className="text-2xl sm:text-3xl font-extrabold">Talk with AI Assistant</h3>
            <p className="text-sm sm:text-base opacity-95 mt-1 font-medium">
              Speak in your language • AI replies in voice out loud
            </p>
          </div>
          <svg className="w-8 h-8 opacity-90 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2.5} d="M9 5l7 7-7 7" />
          </svg>
        </button>

        {ACTION_CARDS.map((card) => (
          <button
            key={card.path}
            onClick={() => navigate(card.path)}
            className={`w-full bg-gradient-to-r ${card.color} text-white rounded-3xl p-6 sm:p-8 flex items-center gap-5 shadow-xl hover:shadow-2xl transition-all duration-300 hover:scale-[1.02] active:scale-[0.98]`}
            aria-label={t(card.labelKey)}
          >
            <span className="text-5xl sm:text-6xl">{card.icon}</span>
            <div className="text-left flex-1">
              <h3 className="text-xl sm:text-2xl font-bold">{t(card.labelKey)}</h3>
              <p className="text-base opacity-90 mt-1">{t(card.desc)}</p>
            </div>
            <svg className="w-8 h-8 opacity-80" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
            </svg>
          </button>
        ))}
      </div>

      {/* Complaint History, Civic Services & Officer Admin Links */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
        <button
          onClick={() => navigate('/services')}
          className="btn-civic bg-civic-50 text-civic-800 border border-civic-200 hover:bg-civic-100 flex items-center justify-center gap-2 text-base px-4"
        >
          <span className="text-xl">🏛️</span>
          <span>Civic Services</span>
        </button>
        <button
          onClick={() => navigate('/history')}
          className="btn-civic bg-gray-100 text-gray-700 hover:bg-gray-200 flex items-center justify-center gap-2 text-base px-4"
        >
          <span className="text-xl">📂</span>
          <span>{t('complaintHistory')}</span>
        </button>
        <button
          onClick={() => navigate('/admin')}
          className="btn-civic bg-navy-50 text-navy-800 border border-navy-200 hover:bg-navy-100 flex items-center justify-center gap-2 text-base px-4"
        >
          <span className="text-xl">🛡️</span>
          <span>Officer Admin</span>
        </button>
      </div>
    </div>
  );
}

