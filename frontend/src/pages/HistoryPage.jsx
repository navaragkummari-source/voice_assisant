import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useLanguage } from '../context/LanguageContext';
import { CATEGORIES } from '../utils/constants';

export default function HistoryPage() {
  const { t } = useLanguage();
  const navigate = useNavigate();
  const [filter, setFilter] = useState('all');
  const [history, setHistory] = useState([]);

  useEffect(() => {
    const data = JSON.parse(localStorage.getItem('civic_history') || '[]');
    setHistory(data);
  }, []);

  const filtered =
    filter === 'all'
      ? history
      : history.filter((h) =>
          filter === 'active'
            ? ['submitted', 'in_progress', 'under_review'].includes(h.status)
            : h.status === 'resolved'
        );

  const getCategoryInfo = (catId) => CATEGORIES.find((c) => c.id === catId) || { icon: '📢', name: catId };

  return (
    <div className="max-w-2xl mx-auto px-4 py-6 space-y-6">
      <h1 className="text-xxl font-bold text-center text-navy-800">{t('complaintHistory')}</h1>

      {/* Filters */}
      <div className="flex gap-2">
        {['all', 'active', 'resolved'].map((f) => (
          <button
            key={f}
            onClick={() => setFilter(f)}
            className={`flex-1 py-3 px-4 rounded-xl text-base font-semibold transition-all ${
              filter === f
                ? 'bg-navy-600 text-white shadow-md'
                : 'bg-gray-100 text-gray-600 hover:bg-gray-200'
            }`}
          >
            {f.charAt(0).toUpperCase() + f.slice(1)}
          </button>
        ))}
      </div>

      {/* Complaint List */}
      {filtered.length === 0 ? (
        <div className="text-center py-16 space-y-4">
          <span className="text-6xl">📭</span>
          <p className="text-xl text-gray-500">{t('noComplaints')}</p>
          <button onClick={() => navigate('/complaint')} className="btn-primary">
            {t('newComplaint')}
          </button>
        </div>
      ) : (
        <div className="space-y-3">
          {filtered.map((item, idx) => {
            const catInfo = getCategoryInfo(item.category);
            return (
              <div key={idx} className="card-civic">
                <div className="flex items-start gap-4">
                  <span className="text-3xl flex-shrink-0">{catInfo.icon}</span>
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center justify-between gap-2">
                      <p className="font-mono font-bold text-navy-700 text-sm">
                        {item.ticket_number}
                      </p>
                      <span
                        className={`px-3 py-1 rounded-full text-xs font-bold uppercase tracking-wide ${
                          item.status === 'resolved'
                            ? 'bg-green-100 text-green-800'
                            : item.status === 'in_progress'
                            ? 'bg-blue-100 text-blue-800'
                            : item.status === 'rejected'
                            ? 'bg-red-100 text-red-800'
                            : 'bg-yellow-100 text-yellow-800'
                        }`}
                      >
                        {item.status || 'submitted'}
                      </span>
                    </div>
                    <p className="font-semibold text-gray-800 mt-1">{catInfo.name}</p>
                    {item.description && (
                      <p className="text-sm text-gray-500 mt-1 line-clamp-2">{item.description}</p>
                    )}
                    <div className="flex items-center gap-4 mt-2 text-xs text-gray-400">
                      {item.department && <span>📌 {item.department}</span>}
                      {item.created_at && (
                        <span>🕐 {new Date(item.created_at).toLocaleDateString()}</span>
                      )}
                    </div>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}

