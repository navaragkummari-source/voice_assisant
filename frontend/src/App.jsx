import React from 'react';
import { Routes, Route } from 'react-router-dom';
import Navbar from './components/Navbar';
import BottomNav from './components/BottomNav';
import OfflineSyncBanner from './components/OfflineSyncBanner';
import HomePage from './pages/HomePage';
import ComplaintPage from './pages/ComplaintPage';
import TrackPage from './pages/TrackPage';
import EmergencyPage from './pages/EmergencyPage';
import HistoryPage from './pages/HistoryPage';
import VoiceAssistantPage from './pages/VoiceAssistantPage';
import ServicesPage from './pages/ServicesPage';
import AdminPage from './pages/AdminPage';

export default function App() {
  return (
    <div className="min-h-screen bg-gray-50 flex flex-col">
      <Navbar />
      <OfflineSyncBanner />
      <main className="flex-1 pb-24">
        <Routes>
          <Route path="/" element={<HomePage />} />
          <Route path="/assistant" element={<VoiceAssistantPage />} />
          <Route path="/complaint" element={<ComplaintPage />} />
          <Route path="/track" element={<TrackPage />} />
          <Route path="/services" element={<ServicesPage />} />
          <Route path="/admin" element={<AdminPage />} />
          <Route path="/emergency" element={<EmergencyPage />} />
          <Route path="/history" element={<HistoryPage />} />
        </Routes>
      </main>
      <BottomNav />
    </div>
  );
}

