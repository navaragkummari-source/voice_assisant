import React, { useState, useEffect } from 'react';
import toast from 'react-hot-toast';
import { useLanguage } from '../context/LanguageContext';
import {
  locateOffices,
  getLifeCertificate,
  updateLifeCertificate,
  createAppointment,
  getAppointments,
  saveCaretaker,
  getCaretaker,
} from '../utils/api';
import { speakText } from '../utils/speech';

export default function ServicesPage() {
  const { language } = useLanguage();
  const [activeTab, setActiveTab] = useState('offices'); // offices | jeevan | appointments | caretaker

  // Offices
  const [offices, setOffices] = useState([]);
  const [loadingOffices, setLoadingOffices] = useState(false);

  // Life Certificate
  const [lifeCert, setLifeCert] = useState(null);

  // Appointments
  const [appointments, setAppointments] = useState([]);
  const [apptForm, setApptForm] = useState({
    citizen_name: '',
    phone: '',
    department: 'Pension Department',
    appointment_type: 'officer_callback',
    preferred_date: '2026-12-26',
    preferred_time: '10:30 AM',
    notes: '',
  });

  // Caretaker
  const [caretakerForm, setCaretakerForm] = useState({
    caretaker_name: '',
    phone: '',
    relationship: 'Son / Daughter',
    notify_whatsapp: true,
    notify_sms: true,
  });

  useEffect(() => {
    loadOffices(17.385, 78.4867);
    getLifeCertificate('guest').then(setLifeCert).catch(() => {});
    getAppointments().then((d) => setAppointments(d.appointments || [])).catch(() => {});
    getCaretaker('guest').then((d) => {
      if (d?.caretaker_name || d?.phone) setCaretakerForm(d);
    }).catch(() => {});
  }, []);

  const loadOffices = async (lat, lng) => {
    setLoadingOffices(true);
    try {
      const data = await locateOffices(lat, lng);
      setOffices(data.offices || []);
    } catch {
      toast.error('Could not load nearby offices.');
    } finally {
      setLoadingOffices(false);
    }
  };

  const detectGPSOffices = () => {
    if (!navigator.geolocation) {
      toast.error('GPS not supported in this browser.');
      return;
    }
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        toast.success('GPS location updated!');
        loadOffices(pos.coords.latitude, pos.coords.longitude);
      },
      () => toast.error('Location permission denied. Showing default area offices.')
    );
  };

  const handleBookAppointment = async (e) => {
    e.preventDefault();
    try {
      const created = await createAppointment({ ...apptForm, user_id: 'guest' });
      setAppointments((prev) => [created, ...prev]);
      toast.success(`Appointment scheduled! Ref: ${created.reference_id}`);
      speakText(`Your ${apptForm.appointment_type.replace('_', ' ')} with ${apptForm.department} is scheduled for ${apptForm.preferred_date} at ${apptForm.preferred_time}.`, language);
    } catch {
      toast.error('Could not schedule appointment.');
    }
  };

  const handleSaveCaretaker = async (e) => {
    e.preventDefault();
    try {
      await saveCaretaker({ ...caretakerForm, user_id: 'guest' });
      toast.success('Family / Caretaker contact saved!');
      speakText(`Saved ${caretakerForm.caretaker_name} as your family assist contact.`, language);
    } catch {
      toast.error('Could not save caretaker contact.');
    }
  };

  return (
    <div className="max-w-3xl mx-auto px-4 py-6 space-y-6">
      <div className="text-center">
        <h1 className="text-xxl font-extrabold text-navy-900">🏛️ Civic Services Hub</h1>
        <p className="text-gray-600">Offices, Pension Life Certificate, Callbacks & Family Assist</p>
      </div>

      {/* Tabs */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
        {[
          { id: 'offices', label: '📍 Offices' },
          { id: 'jeevan', label: '👴 Jeevan Pramaan' },
          { id: 'appointments', label: '📅 Callbacks' },
          { id: 'caretaker', label: '👨‍👩‍👧 Family Assist' },
        ].map((tab) => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            className={`py-3 px-3 rounded-2xl text-sm font-bold transition-all ${
              activeTab === tab.id
                ? 'bg-navy-600 text-white shadow-md'
                : 'bg-white text-gray-700 border border-gray-200 hover:bg-gray-50'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* 1. Nearest Govt Office / MeeSeva / CSC Locator */}
      {activeTab === 'offices' && (
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-xl font-bold text-gray-800">Nearest Govt Offices & CSCs</h2>
            <button onClick={detectGPSOffices} className="px-4 py-2 bg-navy-600 text-white rounded-xl text-sm font-bold">
              📍 Use My GPS
            </button>
          </div>

          {loadingOffices ? (
            <p className="text-center py-8 text-gray-500">Finding nearest offices...</p>
          ) : (
            <div className="space-y-3">
              {offices.map((o, i) => (
                <div key={i} className="card-civic space-y-2">
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <h3 className="text-lg font-bold text-navy-900">{o.name}</h3>
                      <p className="text-sm text-gray-500">🕒 {o.timings}</p>
                      <p className="text-sm text-civic-700 font-semibold mt-1">📍 {o.distance_km} km away • 📞 {o.phone}</p>
                    </div>
                  </div>
                  <div className="flex flex-wrap gap-2 pt-2">
                    <a
                      href={o.directions_url}
                      target="_blank"
                      rel="noreferrer"
                      className="px-4 py-2 bg-navy-600 text-white rounded-xl text-sm font-bold"
                    >
                      🗺️ Directions
                    </a>
                    <button
                      onClick={() => speakText(`${o.name} is ${o.distance_km} kilometers away. Timings are ${o.timings}.`, language)}
                      className="px-4 py-2 bg-amber-100 text-amber-900 rounded-xl text-sm font-bold"
                    >
                      🔊 Read Aloud
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* 2. Jeevan Pramaan Life Certificate Reminder */}
      {activeTab === 'jeevan' && lifeCert && (
        <div className="card-civic space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-xl font-bold text-navy-900">👴 Jeevan Pramaan (Life Certificate)</h2>
            <button
              onClick={() => speakText(lifeCert.voice_reminder, language)}
              className="px-4 py-2 bg-civic-600 text-white rounded-xl text-sm font-bold"
            >
              🔊 Hear Voice Alert
            </button>
          </div>
          <div className="bg-amber-50 border border-amber-200 rounded-2xl p-4 text-sm text-amber-900">
            {lifeCert.voice_reminder}
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-sm">
            <div>
              <label className="text-gray-500 block mb-1">Pensioner Name</label>
              <input
                type="text"
                value={lifeCert.pensioner_name}
                onChange={(e) => setLifeCert({ ...lifeCert, pensioner_name: e.target.value })}
                className="w-full p-3 border rounded-xl"
              />
            </div>
            <div>
              <label className="text-gray-500 block mb-1">PPO Number</label>
              <input
                type="text"
                value={lifeCert.ppo_number}
                onChange={(e) => setLifeCert({ ...lifeCert, ppo_number: e.target.value })}
                className="w-full p-3 border rounded-xl font-mono"
              />
            </div>
            <div>
              <label className="text-gray-500 block mb-1">Next Due Date</label>
              <input
                type="date"
                value={lifeCert.next_due_date}
                onChange={(e) => setLifeCert({ ...lifeCert, next_due_date: e.target.value })}
                className="w-full p-3 border rounded-xl"
              />
            </div>
          </div>
          <button
            onClick={async () => {
              await updateLifeCertificate(lifeCert);
              toast.success('Life Certificate reminder updated!');
            }}
            className="w-full btn-primary"
          >
            💾 Save Reminder
          </button>
        </div>
      )}

      {/* 3. Appointment & Callback Scheduling */}
      {activeTab === 'appointments' && (
        <div className="space-y-4">
          <form onSubmit={handleBookAppointment} className="card-civic space-y-4">
            <h2 className="text-xl font-bold text-navy-900">📅 Schedule Officer Callback / Clinic Visit</h2>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <input
                type="text"
                required
                placeholder="Your Full Name"
                value={apptForm.citizen_name}
                onChange={(e) => setApptForm({ ...apptForm, citizen_name: e.target.value })}
                className="p-3 border rounded-xl"
              />
              <input
                type="tel"
                required
                placeholder="Phone Number"
                value={apptForm.phone}
                onChange={(e) => setApptForm({ ...apptForm, phone: e.target.value })}
                className="p-3 border rounded-xl"
              />
              <select
                value={apptForm.department}
                onChange={(e) => setApptForm({ ...apptForm, department: e.target.value })}
                className="p-3 border rounded-xl"
              >
                <option>Pension Department</option>
                <option>Food & Civil Supplies</option>
                <option>Health & Family Welfare (Clinic)</option>
                <option>Water & Electricity Board</option>
                <option>Municipal Revenue</option>
              </select>
              <select
                value={apptForm.appointment_type}
                onChange={(e) => setApptForm({ ...apptForm, appointment_type: e.target.value })}
                className="p-3 border rounded-xl"
              >
                <option value="officer_callback">📞 Officer Phone Callback</option>
                <option value="clinic_visit">🏥 Govt Clinic Visit</option>
                <option value="office_visit">🏛️ In-Person Office Slot</option>
              </select>
              <input
                type="date"
                value={apptForm.preferred_date}
                onChange={(e) => setApptForm({ ...apptForm, preferred_date: e.target.value })}
                className="p-3 border rounded-xl"
              />
              <input
                type="text"
                value={apptForm.preferred_time}
                onChange={(e) => setApptForm({ ...apptForm, preferred_time: e.target.value })}
                className="p-3 border rounded-xl"
              />
            </div>
            <button type="submit" className="w-full btn-success">✅ Book Appointment</button>
          </form>

          {appointments.length > 0 && (
            <div className="space-y-2">
              <h3 className="font-bold text-gray-700">Scheduled Appointments</h3>
              {appointments.map((a) => (
                <div key={a.id} className="card-civic flex items-center justify-between">
                  <div>
                    <p className="font-mono font-bold text-navy-700">{a.reference_id} — {a.department}</p>
                    <p className="text-sm text-gray-600">{a.citizen_name} • {a.preferred_date} at {a.preferred_time}</p>
                  </div>
                  <span className="px-3 py-1 bg-green-100 text-green-800 rounded-full text-xs font-bold uppercase">
                    {a.status}
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* 4. Caretaker / Family Member Assist */}
      {activeTab === 'caretaker' && (
        <form onSubmit={handleSaveCaretaker} className="card-civic space-y-4">
          <h2 className="text-xl font-bold text-navy-900">👨‍👩‍👧 Caretaker / Family Member Assist</h2>
          <p className="text-sm text-gray-600">
            Save a trusted family member's WhatsApp/SMS number so ticket updates, PDF forms, and SOS alerts can be shared in one tap.
          </p>
          <div className="space-y-3">
            <input
              type="text"
              required
              placeholder="Family Member Name"
              value={caretakerForm.caretaker_name}
              onChange={(e) => setCaretakerForm({ ...caretakerForm, caretaker_name: e.target.value })}
              className="w-full p-3.5 border rounded-xl text-base"
            />
            <input
              type="tel"
              required
              placeholder="WhatsApp / Mobile Number (e.g. +919876543210)"
              value={caretakerForm.phone}
              onChange={(e) => setCaretakerForm({ ...caretakerForm, phone: e.target.value })}
              className="w-full p-3.5 border rounded-xl text-base"
            />
            <input
              type="text"
              placeholder="Relationship (Son, Daughter, Caretaker)"
              value={caretakerForm.relationship}
              onChange={(e) => setCaretakerForm({ ...caretakerForm, relationship: e.target.value })}
              className="w-full p-3.5 border rounded-xl text-base"
            />
          </div>
          <button type="submit" className="w-full btn-primary">💾 Save Family Contact</button>
        </form>
      )}
    </div>
  );
}
