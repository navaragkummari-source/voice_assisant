import React, { useState } from 'react';
import toast from 'react-hot-toast';
import { useLanguage } from '../context/LanguageContext';
import ComplaintStatus from '../components/ComplaintStatus';
import { trackByTicket } from '../utils/api';

export default function TrackPage() {
  const { t } = useLanguage();
  const [ticketNumber, setTicketNumber] = useState('');
  const [complaint, setComplaint] = useState(null);
  const [loading, setLoading] = useState(false);

  const handleSearch = async () => {
    if (!ticketNumber.trim()) {
      toast.error('Please enter a ticket number');
      return;
    }
    setLoading(true);
    try {
      const result = await trackByTicket(ticketNumber.trim());
      setComplaint(result);
    } catch {
      // Check local history
      const history = JSON.parse(localStorage.getItem('civic_history') || '[]');
      const found = history.find(
        (h) => h.ticket_number?.toLowerCase() === ticketNumber.trim().toLowerCase()
      );
      if (found) {
        setComplaint(found);
      } else {
        toast.error('Complaint not found. Please check the ticket number.');
        setComplaint(null);
      }
    } finally {
      setLoading(false);
    }
  };

  // Load recent from history
  const history = JSON.parse(localStorage.getItem('civic_history') || '[]');

  return (
    <div className="max-w-2xl mx-auto px-4 py-6 space-y-6">
      <h1 className="text-xxl font-bold text-center text-navy-800">{t('trackComplaint')}</h1>

      {/* Search Bar */}
      <div className="card-civic">
        <label className="block text-lg font-medium text-gray-700 mb-3">{t('enterTicket')}</label>
        <div className="flex gap-3">
          <input
            type="text"
            value={ticketNumber}
            onChange={(e) => setTicketNumber(e.target.value.toUpperCase())}
            placeholder="CIV-20261118-XXXXX"
            className="flex-1 p-4 text-lg font-mono border-2 border-gray-200 rounded-xl focus:border-navy-500 focus:ring-2 focus:ring-navy-200 outline-none uppercase"
            onKeyDown={(e) => e.key === 'Enter' && handleSearch()}
            aria-label={t('enterTicket')}
          />
          <button
            onClick={handleSearch}
            disabled={loading}
            className="btn-primary px-6"
            aria-label={t('search')}
          >
            {loading ? '...' : '🔍'}
          </button>
        </div>
      </div>

      {/* Search Result */}
      {complaint && <ComplaintStatus complaint={complaint} />}

      {/* Recent History */}
      {history.length > 0 && !complaint && (
        <div className="space-y-4">
          <h2 className="text-xl font-bold text-gray-700">{t('complaintHistory')}</h2>
          {history.slice(0, 5).map((item, idx) => (
            <button
              key={idx}
              onClick={() => {
                setTicketNumber(item.ticket_number || '');
                setComplaint(item);
              }}
              className="w-full card-civic text-left hover:bg-gray-50"
            >
              <div className="flex items-center justify-between">
                <div>
                  <p className="font-mono font-bold text-navy-700">{item.ticket_number}</p>
                  <p className="text-sm text-gray-500 capitalize mt-1">
                    {(item.category || '').replace('_', ' ')}
                  </p>
                </div>
                <div className="text-right">
                  <span
                    className={`inline-block px-3 py-1 rounded-full text-sm font-semibold ${
                      item.status === 'resolved'
                        ? 'bg-green-100 text-green-800'
                        : item.status === 'in_progress'
                        ? 'bg-blue-100 text-blue-800'
                        : 'bg-yellow-100 text-yellow-800'
                    }`}
                  >
                    {item.status || 'submitted'}
                  </span>
                  <p className="text-xs text-gray-400 mt-1">
                    {item.created_at ? new Date(item.created_at).toLocaleDateString() : ''}
                  </p>
                </div>
              </div>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}

