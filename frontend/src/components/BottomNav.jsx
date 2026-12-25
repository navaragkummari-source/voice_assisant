import React from 'react';
import { Link, useLocation } from 'react-router-dom';
import { useLanguage } from '../context/LanguageContext';

const NAV_ITEMS = [
  { path: '/', label: 'Home', icon: '🏠' },
  { path: '/assistant', label: 'AI Voice', icon: '🎙️', isCenter: true },
  { path: '/complaint', label: 'Complain', icon: '📝' },
  { path: '/track', label: 'Track', icon: '📋' },
  { path: '/emergency', label: 'Emergency', icon: '🆘' },
];

export default function BottomNav() {
  const location = useLocation();
  const { t } = useLanguage();

  return (
    <nav className="fixed bottom-0 left-0 right-0 bg-white border-t-2 border-gray-200 shadow-[0_-4px_12px_rgba(0,0,0,0.1)] z-50">
      <div className="max-w-4xl mx-auto flex items-center justify-around px-2">
        {NAV_ITEMS.map((item) => {
          const isActive = location.pathname === item.path;

          if (item.isCenter) {
            return (
              <Link
                key={item.path}
                to={item.path}
                className={`flex flex-col items-center justify-center -mt-5 transition-transform active:scale-95`}
                aria-label="AI Voice Assistant"
              >
                <div className={`w-16 h-16 rounded-full flex items-center justify-center text-3xl shadow-xl transition-all ${
                  isActive
                    ? 'bg-gradient-to-tr from-navy-800 to-navy-600 text-white ring-4 ring-navy-300 scale-105'
                    : 'bg-gradient-to-tr from-saffron-500 to-saffron-600 text-white hover:scale-105'
                }`}>
                  🎙️
                </div>
                <span className={`text-xs font-bold mt-1 ${isActive ? 'text-navy-800' : 'text-gray-700'}`}>
                  AI Voice
                </span>
              </Link>
            );
          }

          return (
            <Link
              key={item.path}
              to={item.path}
              className={`flex-1 flex flex-col items-center justify-center py-2.5 min-h-[72px] transition-all duration-200 ${
                isActive
                  ? 'bg-navy-50 text-navy-700 font-bold border-t-4 border-navy-600'
                  : 'text-gray-500 hover:text-navy-600 hover:bg-gray-50 font-medium'
              }`}
            >
              <span className="text-2xl mb-1">{item.icon}</span>
              <span className="text-xs truncate max-w-[64px] text-center">
                {item.label}
              </span>
            </Link>
          );
        })}
      </div>
    </nav>
  );
}

