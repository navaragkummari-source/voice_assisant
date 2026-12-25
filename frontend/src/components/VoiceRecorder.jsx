import React, { useState, useRef, useEffect, useCallback } from 'react';
import { useLanguage } from '../context/LanguageContext';
import { API_BASE_URL } from '../utils/api';

export default function VoiceRecorder({ onTranscription, onError }) {
  const { t } = useLanguage();
  const [status, setStatus] = useState('idle'); // idle | recording | processing
  const [duration, setDuration] = useState(0);
  const [errorMsg, setErrorMsg] = useState('');
  const mediaRecorderRef = useRef(null);
  const chunksRef = useRef([]);
  const timerRef = useRef(null);
  const streamRef = useRef(null);

  useEffect(() => {
    return () => {
      if (timerRef.current) clearInterval(timerRef.current);
      if (streamRef.current) streamRef.current.getTracks().forEach((t) => t.stop());
    };
  }, []);

  const startRecording = useCallback(async () => {
    setErrorMsg('');
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: { echoCancellation: true, noiseSuppression: true, sampleRate: 16000 },
      });
      streamRef.current = stream;

      const mimeType = MediaRecorder.isTypeSupported('audio/webm;codecs=opus')
        ? 'audio/webm;codecs=opus'
        : 'audio/webm';
      const mediaRecorder = new MediaRecorder(stream, { mimeType });
      mediaRecorderRef.current = mediaRecorder;
      chunksRef.current = [];

      mediaRecorder.ondataavailable = (e) => {
        if (e.data.size > 0) chunksRef.current.push(e.data);
      };

      mediaRecorder.onstop = async () => {
        stream.getTracks().forEach((t) => t.stop());
        if (timerRef.current) clearInterval(timerRef.current);

        const blob = new Blob(chunksRef.current, { type: mimeType });
        if (blob.size < 1000) {
          setStatus('idle');
          setErrorMsg('Recording too short. Please try again.');
          return;
        }

        setStatus('processing');

        try {
          // Try online upload
          const formData = new FormData();
          formData.append('audio_file', blob, 'recording.webm');
          const response = await fetch(`${API_BASE_URL}/voice/upload`, { method: 'POST', body: formData });

          if (!response.ok) throw new Error(`Server error: ${response.status}`);
          const data = await response.json();
          onTranscription?.(data.text || data.transcription, data.language || 'en');
        } catch (err) {
          // Offline fallback: save to IndexedDB
          console.warn('Upload failed, saving offline:', err);
          try {
            await saveOffline(blob);
            onTranscription?.(
              '[Saved offline — will be processed when connection is restored]',
              'en'
            );
          } catch {
            const msg = 'Could not process recording. Please check your connection.';
            setErrorMsg(msg);
            onError?.(msg);
          }
        } finally {
          setStatus('idle');
          setDuration(0);
        }
      };

      mediaRecorder.start(1000);
      setStatus('recording');
      setDuration(0);
      timerRef.current = setInterval(() => {
        setDuration((d) => {
          if (d >= 59) {
            mediaRecorderRef.current?.stop();
            return d;
          }
          return d + 1;
        });
      }, 1000);
    } catch (err) {
      const msg = 'Microphone access denied. Please allow microphone permission.';
      setErrorMsg(msg);
      onError?.(msg);
    }
  }, [onTranscription, onError]);

  const stopRecording = useCallback(() => {
    if (mediaRecorderRef.current && mediaRecorderRef.current.state === 'recording') {
      mediaRecorderRef.current.stop();
    }
  }, []);

  const handleClick = () => {
    if (status === 'recording') stopRecording();
    else if (status === 'idle') startRecording();
  };

  const formatTime = (s) => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;

  return (
    <div className="flex flex-col items-center gap-6">
      {/* Mic Button */}
      <button
        onClick={handleClick}
        disabled={status === 'processing'}
        className={`relative w-32 h-32 sm:w-40 sm:h-40 rounded-full flex items-center justify-center text-5xl sm:text-6xl transition-all duration-300 focus-visible:ring-4 focus-visible:ring-offset-4 ${
          status === 'idle'
            ? 'bg-navy-600 hover:bg-navy-700 text-white shadow-xl hover:shadow-2xl hover:scale-105 focus-visible:ring-navy-400'
            : status === 'recording'
            ? 'bg-red-500 text-white mic-recording scale-110 focus-visible:ring-red-400'
            : 'bg-blue-400 text-white cursor-wait focus-visible:ring-blue-400'
        }`}
        aria-label={
          status === 'idle'
            ? t('startSpeaking')
            : status === 'recording'
            ? t('stopRecording')
            : t('processing')
        }
      >
        {status === 'idle' && '🎤'}
        {status === 'recording' && '⏹️'}
        {status === 'processing' && (
          <div className="w-12 h-12 border-4 border-white border-t-transparent rounded-full animate-spin" />
        )}
      </button>

      {/* Status text */}
      <div className="text-center min-h-[3rem]">
        {status === 'idle' && (
          <p className="text-lg text-gray-500 font-medium">{t('startSpeaking')}</p>
        )}
        {status === 'recording' && (
          <div className="space-y-2">
            <p className="text-xl text-red-600 font-bold">{t('recording')}</p>
            <p className="text-3xl font-mono text-red-700">{formatTime(duration)}</p>
            {/* Wave animation */}
            <div className="flex items-center justify-center gap-1 h-10">
              {[...Array(5)].map((_, i) => (
                <div key={i} className="w-2 bg-red-400 rounded-full wave-bar" />
              ))}
            </div>
            <p className="text-sm text-gray-500">{t('stopRecording')}</p>
          </div>
        )}
        {status === 'processing' && (
          <p className="text-xl text-blue-600 font-bold">{t('processing')}</p>
        )}
      </div>

      {/* Error */}
      {errorMsg && (
        <div className="bg-red-50 border-2 border-red-200 rounded-2xl p-4 max-w-sm text-center">
          <p className="text-red-700 font-medium">⚠️ {errorMsg}</p>
        </div>
      )}
    </div>
  );
}

async function saveOffline(blob) {
  return new Promise((resolve, reject) => {
    const request = indexedDB.open('CivicVoiceDB', 1);
    request.onupgradeneeded = (e) => {
      e.target.result.createObjectStore('recordings', { keyPath: 'id', autoIncrement: true });
    };
    request.onsuccess = (e) => {
      const db = e.target.result;
      const tx = db.transaction('recordings', 'readwrite');
      tx.objectStore('recordings').add({ blob, timestamp: Date.now(), synced: false });
      tx.oncomplete = () => resolve();
      tx.onerror = () => reject(tx.error);
    };
    request.onerror = () => reject(request.error);
  });
}

