import React, { useState, useEffect } from 'react';
import toast from 'react-hot-toast';
import { useLanguage } from '../context/LanguageContext';
import EmergencyButton from '../components/EmergencyButton';
import { EMERGENCY_NUMBERS } from '../utils/constants';
import { getCaretaker } from '../utils/api';

export default function EmergencyPage() {
  const { t } = useLanguage();
  const [selectedType, setSelectedType] = useState(null);
  const [caretaker, setCaretaker] = useState(null);

  useEffect(() => {
    getCaretaker('guest').then(setCaretaker).catch(() => {});
  }, []);

  const triggerFamilySOS = () => {
    const shareAndDial = (mapsUrl = '') => {
      const msg = `🚨 EMERGENCY SOS! I need urgent help.${mapsUrl ? ` My GPS location: ${mapsUrl}` : ''}`;
      if (caretaker?.phone) {
        const clean = caretaker.phone.replace(/\D/g, '');
        window.open(`https://wa.me/${clean}?text=${encodeURIComponent(msg)}`, '_blank');
        toast.success(`SOS sent to ${caretaker.caretaker_name || 'Family'}! Dialing 112...`);
      } else {
        window.open(`https://wa.me/?text=${encodeURIComponent(msg)}`, '_blank');
        toast.success('Opening WhatsApp SOS! Dialing 112...');
      }
      window.open('tel:112', '_self');
    };

    if (navigator.geolocation) {
      navigator.geolocation.getCurrentPosition(
        (pos) => shareAndDial(`https://maps.google.com/?q=${pos.coords.latitude},${pos.coords.longitude}`),
        () => shareAndDial('')
      );
    } else {
      shareAndDial('');
    }
  };

  return (
    <div className="max-w-2xl mx-auto px-4 py-6 space-y-6">
      <h1 className="text-xxl font-bold text-center text-red-700">{t('emergencyTitle')}</h1>
      <p className="text-center text-lg text-gray-600">{t('callEmergency')}</p>

      {/* Main Emergency Button */}
      <EmergencyButton onEmergencySelect={setSelectedType} />

      {/* One-Tap SOS to Family + 112 */}
      <button
        onClick={triggerFamilySOS}
        className="w-full btn-civic bg-red-700 hover:bg-red-800 text-white shadow-xl flex items-center justify-center gap-3 text-lg"
      >
        <span className="text-3xl">📍</span>
        <span>
          One-Tap SOS to {caretaker?.caretaker_name ? `${caretaker.caretaker_name} + 112` : 'Family + 112'}
        </span>
      </button>

      {/* All Helplines */}
      <div className="space-y-3 mt-8">
        <h2 className="text-xl font-bold text-gray-800">All Helpline Numbers</h2>
        {Object.entries(EMERGENCY_NUMBERS).map(([key, info]) => (
          <a
            key={key}
            href={`tel:${info.number}`}
            className="card-civic flex items-center gap-4 hover:bg-gray-50 active:bg-gray-100"
          >
            <span className="text-4xl">{info.icon}</span>
            <div className="flex-1">
              <p className="font-bold text-lg text-gray-800">{info.label}</p>
            </div>
            <div className="text-right">
              <p className="text-2xl font-mono font-bold text-navy-700">{info.number}</p>
              <p className="text-sm text-navy-500 font-medium">{t('callNow')} →</p>
            </div>
          </a>
        ))}
      </div>

      {/* Quick Location Share */}
      <button
        onClick={() => {
          if (navigator.geolocation) {
            navigator.geolocation.getCurrentPosition(
              (pos) => {
                const { latitude, longitude } = pos.coords;
                alert(`Location shared: ${latitude.toFixed(4)}, ${longitude.toFixed(4)}`);
              },
              () => alert('Location access denied. Please enable GPS.')
            );
          }
        }}
        className="w-full btn-civic bg-blue-100 text-blue-800 hover:bg-blue-200 flex items-center justify-center gap-2"
      >
        <span className="text-2xl">📍</span>
        Share My Location
      </button>
    </div>
  );
}

