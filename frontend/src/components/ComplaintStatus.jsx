import React from 'react';
import { STATUS_STEPS } from '../utils/constants';
import { useLanguage } from '../context/LanguageContext';
import { getPdfUrl } from '../utils/api';

export default function ComplaintStatus({ complaint }) {
  const { t } = useLanguage();

  if (!complaint) return null;

  const currentStepIdx = STATUS_STEPS.findIndex((s) => s.key === complaint.status);

  return (
    <div className="card-civic">
      {/* Ticket Number */}
      <div className="text-center mb-6">
        <p className="text-sm text-gray-500 font-medium">{t('ticketNumber')}</p>
        <p className="text-2xl sm:text-3xl font-mono font-bold text-navy-700 tracking-wider mt-1">
          {complaint.ticket_number || 'N/A'}
        </p>
      </div>

      {/* Status Steps */}
      <div className="flex items-center justify-between mb-6">
        {STATUS_STEPS.map((step, idx) => (
          <React.Fragment key={step.key}>
            <div className="flex flex-col items-center gap-1">
              <div
                className={`w-12 h-12 sm:w-14 sm:h-14 rounded-full flex items-center justify-center text-xl sm:text-2xl ${
                  idx < currentStepIdx
                    ? 'bg-civic-500 text-white'
                    : idx === currentStepIdx
                    ? 'bg-navy-600 text-white ring-4 ring-navy-200'
                    : 'bg-gray-200 text-gray-400'
                }`}
              >
                {idx < currentStepIdx ? '✓' : step.icon}
              </div>
              <span
                className={`text-xs sm:text-sm font-medium text-center ${
                  idx <= currentStepIdx ? 'text-gray-800' : 'text-gray-400'
                }`}
              >
                {step.label}
              </span>
            </div>
            {idx < STATUS_STEPS.length - 1 && (
              <div
                className={`flex-1 h-1 mx-1 rounded ${
                  idx < currentStepIdx ? 'bg-civic-500' : 'bg-gray-200'
                }`}
              />
            )}
          </React.Fragment>
        ))}
      </div>

      {/* Details */}
      <div className="space-y-3 text-base">
        {complaint.category && (
          <div className="flex justify-between">
            <span className="text-gray-500">{t('detectedCategory')}:</span>
            <span className="font-semibold capitalize">{complaint.category.replace('_', ' ')}</span>
          </div>
        )}
        {complaint.department && (
          <div className="flex justify-between">
            <span className="text-gray-500">{t('department')}:</span>
            <span className="font-semibold">{complaint.department}</span>
          </div>
        )}
        {complaint.estimated_days && (
          <div className="flex justify-between">
            <span className="text-gray-500">{t('successMessage')}:</span>
            <span className="font-semibold text-civic-700">{complaint.estimated_days} {t('days')}</span>
          </div>
        )}
      </div>

      {/* Actions: Download PDF & Share to Family */}
      {complaint.ticket_number && (
        <div className="flex flex-wrap gap-2 mt-5 pt-4 border-t border-gray-100">
          <a
            href={getPdfUrl(complaint.ticket_number)}
            target="_blank"
            rel="noreferrer"
            className="flex-1 text-center px-4 py-3 bg-saffron-500 hover:bg-saffron-600 text-white font-bold rounded-xl text-sm transition-colors"
          >
            📄 Download PDF Form
          </a>
          <a
            href={`https://wa.me/?text=${encodeURIComponent(`Civic Complaint Ticket: ${complaint.ticket_number} (${complaint.status || 'submitted'}). PDF Form: ${getPdfUrl(complaint.ticket_number)}`)}`}
            target="_blank"
            rel="noreferrer"
            className="flex-1 text-center px-4 py-3 bg-civic-600 hover:bg-civic-700 text-white font-bold rounded-xl text-sm transition-colors"
          >
            👨‍👩‍👧 Share to Family
          </a>
        </div>
      )}
    </div>
  );
}

