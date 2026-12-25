import React, { useState, useEffect } from 'react';
import toast from 'react-hot-toast';
import { adminListComplaints, adminUpdateStatus, resolveAssetUrl, getPdfUrl } from '../utils/api';
import { playAudioUrl, speakText } from '../utils/speech';

export default function AdminPage() {
  const [complaints, setComplaints] = useState([]);
  const [stats, setStats] = useState({ total: 0, submitted: 0, under_review: 0, in_progress: 0, resolved: 0 });
  const [statusFilter, setStatusFilter] = useState('all');
  const [remarksMap, setRemarksMap] = useState({});
  const [loading, setLoading] = useState(true);

  const loadData = async () => {
    setLoading(true);
    try {
      const data = await adminListComplaints(statusFilter, 'all');
      setComplaints(data.complaints || []);
      setStats(data.stats || {});
    } catch {
      toast.error('Failed to load officer dashboard.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [statusFilter]);

  const handleStatusChange = async (ticketNumber, newStatus, lang) => {
    try {
      const remarks = remarksMap[ticketNumber] || `Status updated to ${newStatus.replace('_', ' ')}.`;
      const res = await adminUpdateStatus(ticketNumber, newStatus, remarks, lang);
      toast.success(`Updated ${ticketNumber} → ${newStatus}`);
      if (res.audio_url && res.audio_url.endsWith('.mp3')) {
        playAudioUrl(resolveAssetUrl(res.audio_url));
      } else if (res.voice_update_text) {
        speakText(res.voice_update_text, lang);
      }
      loadData();
    } catch {
      toast.error('Failed to update ticket status.');
    }
  };

  return (
    <div className="max-w-4xl mx-auto px-4 py-6 space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-xxl font-extrabold text-navy-900">🛡️ Department Officer Dashboard</h1>
          <p className="text-sm text-gray-500">Review voice grievances, download PDFs & send automated voice updates</p>
        </div>
        <button onClick={loadData} className="px-4 py-2 bg-navy-600 text-white rounded-xl text-sm font-bold">
          🔄 Refresh
        </button>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-2 sm:grid-cols-5 gap-3">
        {[
          { label: 'Total', value: stats.total, color: 'bg-gray-100 text-gray-800' },
          { label: 'Submitted', value: stats.submitted, color: 'bg-yellow-100 text-yellow-900' },
          { label: 'Under Review', value: stats.under_review, color: 'bg-purple-100 text-purple-900' },
          { label: 'In Progress', value: stats.in_progress, color: 'bg-blue-100 text-blue-900' },
          { label: 'Resolved', value: stats.resolved, color: 'bg-green-100 text-green-900' },
        ].map((s) => (
          <div key={s.label} className={`${s.color} rounded-2xl p-4 text-center shadow-sm`}>
            <p className="text-2xl font-extrabold">{s.value ?? 0}</p>
            <p className="text-xs font-bold uppercase">{s.label}</p>
          </div>
        ))}
      </div>

      {/* Filter */}
      <div className="flex flex-wrap gap-2">
        {['all', 'submitted', 'under_review', 'in_progress', 'resolved'].map((f) => (
          <button
            key={f}
            onClick={() => setStatusFilter(f)}
            className={`px-4 py-2 rounded-xl text-sm font-bold capitalize ${
              statusFilter === f ? 'bg-navy-600 text-white' : 'bg-white border text-gray-600'
            }`}
          >
            {f.replace('_', ' ')}
          </button>
        ))}
      </div>

      {/* Complaints List */}
      {loading ? (
        <p className="text-center py-8 text-gray-500">Loading complaints...</p>
      ) : complaints.length === 0 ? (
        <p className="text-center py-8 text-gray-500">No complaints match this filter.</p>
      ) : (
        <div className="space-y-4">
          {complaints.map((c) => (
            <div key={c.ticket_number} className="card-civic space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <span className="font-mono font-extrabold text-navy-800 text-lg">{c.ticket_number}</span>
                  <span className="ml-3 text-xs font-bold px-2.5 py-1 bg-navy-50 text-navy-700 rounded-full uppercase">
                    {c.department || c.category}
                  </span>
                </div>
                <span className="px-3 py-1 rounded-full text-xs font-bold uppercase bg-blue-100 text-blue-800">
                  {c.status?.replace('_', ' ')}
                </span>
              </div>

              <p className="text-base text-gray-800">{c.description}</p>

              {c.audio_url && (
                <audio controls src={resolveAssetUrl(c.audio_url)} className="w-full h-10" />
              )}

              <div className="flex flex-wrap items-center gap-2 pt-2 border-t border-gray-100">
                <input
                  type="text"
                  placeholder="Officer remarks (spoken to citizen)..."
                  value={remarksMap[c.ticket_number] ?? c.remarks ?? ''}
                  onChange={(e) => setRemarksMap({ ...remarksMap, [c.ticket_number]: e.target.value })}
                  className="flex-1 min-w-[200px] px-3 py-2 text-sm border rounded-xl"
                />
                <select
                  value={c.status}
                  onChange={(e) => handleStatusChange(c.ticket_number, e.target.value, c.original_language || 'en')}
                  className="px-3 py-2 text-sm font-bold border-2 border-navy-200 rounded-xl bg-white"
                >
                  <option value="submitted">Submitted</option>
                  <option value="under_review">Under Review</option>
                  <option value="in_progress">In Progress</option>
                  <option value="resolved">Resolved</option>
                </select>
                <a
                  href={getPdfUrl(c.ticket_number)}
                  target="_blank"
                  rel="noreferrer"
                  className="px-3 py-2 bg-saffron-500 text-white rounded-xl text-xs font-bold"
                >
                  📄 PDF Form
                </a>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
