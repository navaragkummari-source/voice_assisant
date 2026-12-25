import React, { useState, useEffect, useCallback } from 'react';
import toast from 'react-hot-toast';
import { uploadAudio } from '../utils/api';
import { speakText } from '../utils/speech';
import { useLanguage } from '../context/LanguageContext';

export default function OfflineSyncBanner() {
  const { language } = useLanguage();
  const [isOnline, setIsOnline] = useState(typeof navigator !== 'undefined' ? navigator.onLine : true);
  const [pendingCount, setPendingCount] = useState(0);
  const [syncing, setSyncing] = useState(false);

  const checkPending = useCallback(() => {
    if (typeof indexedDB === 'undefined') return;
    try {
      const req = indexedDB.open('CivicVoiceDB', 1);
      req.onupgradeneeded = (e) => {
        if (!e.target.result.objectStoreNames.contains('recordings')) {
          e.target.result.createObjectStore('recordings', { keyPath: 'id', autoIncrement: true });
        }
      };
      req.onsuccess = (e) => {
        const db = e.target.result;
        if (!db.objectStoreNames.contains('recordings')) return;
        const tx = db.transaction('recordings', 'readonly');
        const getAll = tx.objectStore('recordings').getAll();
        getAll.onsuccess = () => {
          const unsynced = (getAll.result || []).filter((r) => !r.synced);
          setPendingCount(unsynced.length);
        };
      };
    } catch {}
  }, []);

  const syncNow = useCallback(async () => {
    if (!navigator.onLine || syncing) return;
    setSyncing(true);
    try {
      const req = indexedDB.open('CivicVoiceDB', 1);
      req.onsuccess = async (e) => {
        const db = e.target.result;
        if (!db.objectStoreNames.contains('recordings')) {
          setSyncing(false);
          return;
        }
        const tx = db.transaction('recordings', 'readonly');
        const getAll = tx.objectStore('recordings').getAll();
        getAll.onsuccess = async () => {
          const unsynced = (getAll.result || []).filter((r) => !r.synced);
          if (unsynced.length === 0) {
            setSyncing(false);
            return;
          }
          let syncedCount = 0;
          for (const rec of unsynced) {
            try {
              await uploadAudio(rec.blob);
              const wtx = db.transaction('recordings', 'readwrite');
              wtx.objectStore('recordings').delete(rec.id);
              syncedCount++;
            } catch {}
          }
          if (syncedCount > 0) {
            const msg = `${syncedCount} offline voice recording${syncedCount > 1 ? 's' : ''} synced and submitted!`;
            toast.success(msg);
            speakText(msg, language);
          }
          checkPending();
          setSyncing(false);
        };
      };
    } catch {
      setSyncing(false);
    }
  }, [syncing, language, checkPending]);

  useEffect(() => {
    checkPending();
    const onOnline = () => {
      setIsOnline(true);
      syncNow();
    };
    const onOffline = () => setIsOnline(false);
    window.addEventListener('online', onOnline);
    window.addEventListener('offline', onOffline);
    const interval = setInterval(checkPending, 10000);
    return () => {
      window.removeEventListener('online', onOnline);
      window.removeEventListener('offline', onOffline);
      clearInterval(interval);
    };
  }, [checkPending, syncNow]);

  if (isOnline && pendingCount === 0) return null;

  return (
    <div className={`px-4 py-2.5 text-sm font-semibold flex items-center justify-between gap-3 ${
      !isOnline ? 'bg-amber-100 text-amber-900 border-b border-amber-300' : 'bg-blue-50 text-blue-900 border-b border-blue-200'
    }`}>
      <div className="flex items-center gap-2">
        <span>{!isOnline ? '📶 Offline Mode:' : '🔄'}</span>
        <span>
          {!isOnline
            ? `You are offline. Voice recordings will be saved locally (${pendingCount} queued).`
            : `${pendingCount} offline voice recording(s) waiting to sync.`}
        </span>
      </div>
      {isOnline && pendingCount > 0 && (
        <button
          onClick={syncNow}
          disabled={syncing}
          className="px-3 py-1 bg-navy-600 text-white rounded-full text-xs font-bold hover:bg-navy-700"
        >
          {syncing ? 'Syncing...' : 'Sync Now'}
        </button>
      )}
    </div>
  );
}
