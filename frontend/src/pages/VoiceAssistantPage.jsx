import React, { useState, useRef, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import toast from 'react-hot-toast';
import { useLanguage } from '../context/LanguageContext';
import { voiceChat, getCaretaker, resolveAssetUrl, getPdfUrl } from '../utils/api';
import {
  speakText,
  playAudioUrl,
  stopSpeaking,
  createSpeechRecognizer,
  isSpeechRecognitionSupported,
} from '../utils/speech';
import DocumentScanner from '../components/DocumentScanner';
import { LANGUAGES } from '../utils/constants';

const QUICK_PROMPTS = {
  te: [
    { text: 'గత మూడు నెలలుగా నా పెన్షన్ రాలేదు', label: '👴 పెన్షన్ రాలేదు' },
    { text: 'నాకు కొత్త రేషన్ కార్డు కోసం ఏ డాక్యుమెంట్లు కావాలి?', label: '🍚 రేషన్ డాక్యుమెంట్లు' },
    { text: 'మా వీధిలో మంచినీటి సరఫరా ఆగిపోయింది', label: '💧 మంచినీటి సమస్య' },
    { text: 'నా టికెట్ CIV-20261225-ABC12 స్థితి ఏమిటి?', label: '📋 టికెట్ స్థితి' },
    { text: 'ఆయుష్మాన్ భారత్ అర్హత ఉందా?', label: '🏥 ఆయుష్మాన్ అర్హత' },
  ],
  hi: [
    { text: 'मेरी 3 महीने से पेंशन नहीं आई है', label: '👴 पेंशन समस्या' },
    { text: 'राशन कार्ड के लिए कौन से दस्तावेज चाहिए?', label: '🍚 राशन दस्तावेज' },
    { text: 'पानी का बिल गलत आया है', label: '💧 पानी बिल' },
    { text: 'मेरा टिकट CIV-20261225-ABC12 चेक करें', label: '📋 टिकट स्थिति' },
    { text: 'क्या मैं पीएम किसान के लिए पात्र हूँ?', label: '🌾 पीएम किसान' },
  ],
  ta: [
    { text: 'எனது ஓய்வூதியம் வரவில்லை', label: '👴 ஓய்வூதியம்' },
    { text: 'புதிய ரேஷன் கார்டு வேண்டும்', label: '🍚 ரேஷன் கார்டு' },
    { text: 'குடிநீர் விநியோகம் இல்லை', label: '💧 குடிநீர் பிரச்சனை' },
    { text: 'அவசர ஆம்புலன்ஸ் உதவி தேவை', label: '🚨 அவசர உதவி' },
  ],
  en: [
    { text: 'What documents are needed for ration card?', label: '🍚 Ration Docs' },
    { text: 'Check my ticket CIV-20261225-ABC12', label: '📋 Ticket Status' },
    { text: 'Am I eligible for PM Kisan?', label: '🌾 PM Kisan' },
    { text: 'Water supply is blocked in our locality', label: '💧 Water Issue' },
    { text: 'Someone asked for my OTP for pension KYC', label: '🛡️ Scam Check' },
  ],
};

export default function VoiceAssistantPage() {
  const navigate = useNavigate();
  const { language, setLanguage } = useLanguage();

  // Assistant states: 'idle' | 'listening' | 'thinking' | 'speaking'
  const [state, setState] = useState('idle');
  const [interimText, setInterimText] = useState('');
  const [textInput, setTextInput] = useState('');
  const [duration, setDuration] = useState(0);
  const [autoSpeak, setAutoSpeak] = useState(true);
  const [continuousMode, setContinuousMode] = useState(false);
  const [speechSpeed, setSpeechSpeed] = useState(1.15);
  const [showScanner, setShowScanner] = useState(false);
  const [activeFormState, setActiveFormState] = useState(null);
  const [speakingMsgId, setSpeakingMsgId] = useState(null);
  const [readAlongWordIdx, setReadAlongWordIdx] = useState(-1);
  const [caretaker, setCaretaker] = useState(null);

  const [messages, setMessages] = useState([
    {
      id: 'welcome',
      role: 'assistant',
      text: getWelcomeMessage(language),
      time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
    },
  ]);

  const sessionIdRef = useRef(`sess-${Date.now()}`);
  const recognizerRef = useRef(null);
  const silenceTimerRef = useRef(null);
  const interimTextRef = useRef('');
  const submittedRef = useRef(false);
  const continuousModeRef = useRef(false);
  const readAlongIntervalRef = useRef(null);
  const mediaRecorderRef = useRef(null);
  const chunksRef = useRef([]);
  const timerRef = useRef(null);
  const streamRef = useRef(null);
  const messagesEndRef = useRef(null);

  useEffect(() => {
    continuousModeRef.current = continuousMode;
  }, [continuousMode]);

  useEffect(() => {
    getCaretaker('guest').then(setCaretaker).catch(() => {});
  }, []);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, state, interimText, activeFormState]);

  useEffect(() => {
    setMessages([
      {
        id: 'welcome',
        role: 'assistant',
        text: getWelcomeMessage(language),
        time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
      },
    ]);
  }, [language]);

  const clearReadAlong = () => {
    if (readAlongIntervalRef.current) {
      clearInterval(readAlongIntervalRef.current);
      readAlongIntervalRef.current = null;
    }
    setSpeakingMsgId(null);
    setReadAlongWordIdx(-1);
  };

  useEffect(() => {
    return () => {
      stopSpeaking();
      clearReadAlong();
      if (silenceTimerRef.current) clearTimeout(silenceTimerRef.current);
      if (recognizerRef.current) {
        try { recognizerRef.current.abort(); } catch {}
      }
      if (timerRef.current) clearInterval(timerRef.current);
      if (streamRef.current) streamRef.current.getTracks().forEach((t) => t.stop());
    };
  }, []);

  const startReadAlongHighlight = (msgId, text, rate) => {
    clearReadAlong();
    if (!msgId || !text) return;
    const words = text.split(/\s+/);
    setSpeakingMsgId(msgId);
    setReadAlongWordIdx(0);
    const msPerWord = Math.round(320 / (rate || 1));
    let idx = 0;
    readAlongIntervalRef.current = setInterval(() => {
      idx++;
      if (idx >= words.length) {
        clearReadAlong();
      } else {
        setReadAlongWordIdx(idx);
      }
    }, msPerWord);
  };

  const finishSpeaking = useCallback(() => {
    clearReadAlong();
    setState('idle');
    if (continuousModeRef.current) {
      setTimeout(() => {
        startListeningRef.current?.();
      }, 400);
    }
  }, []);

  // Speak AI response out loud in user's native language with visual read-along
  const playVoiceResponse = useCallback(
    (responseText, audioUrl, responseLang, msgId = null, overrideSpeed = null) => {
      if (!autoSpeak && overrideSpeed === null) {
        setState('idle');
        return;
      }

      const rateToUse = overrideSpeed || speechSpeed;
      setState('speaking');
      const targetLanguage = responseLang || language;

      const onAudioStart = () => {
        setState('speaking');
        startReadAlongHighlight(msgId, responseText, rateToUse);
      };

      // Use browser SpeechSynthesis when user specifically requests slow repeat (0.75x)
      if (overrideSpeed !== null) {
        speakText(responseText, targetLanguage, onAudioStart, finishSpeaking, overrideSpeed);
        return;
      }

      if (audioUrl && audioUrl.endsWith('.mp3')) {
        let played = false;
        playAudioUrl(
          resolveAssetUrl(audioUrl),
          () => {
            played = true;
            onAudioStart();
          },
          () => {
            if (!played) {
              speakText(responseText, targetLanguage, onAudioStart, finishSpeaking, rateToUse);
            } else {
              finishSpeaking();
            }
          }
        );
        return;
      }

      speakText(responseText, targetLanguage, onAudioStart, finishSpeaking, rateToUse);
    },
    [autoSpeak, language, speechSpeed, finishSpeaking]
  );

  // Process text, audio, or guided form start
  const handleQuery = async ({ text, audioBlob, startForm = false, formCategory = null }) => {
    setState('thinking');
    setInterimText('');

    try {
      const data = await voiceChat({
        text,
        audioBlob,
        language,
        sessionId: sessionIdRef.current,
        startForm,
        formCategory,
      });

      const msgId = `ai-${Date.now()}`;
      const newMessages = [];
      if (!startForm && (data.user_text || text)) {
        newMessages.push({
          id: `user-${Date.now()}`,
          role: 'user',
          text: data.user_text || text,
          time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        });
      }

      newMessages.push({
        id: msgId,
        role: 'assistant',
        text: data.ai_response_text,
        audio_url: data.audio_url,
        detected_language: data.detected_language || language,
        category: data.category,
        is_emergency: data.is_emergency,
        is_scam: data.is_scam,
        ticket_number: data.ticket_number,
        pdf_url: data.pdf_url,
        actions: data.suggested_actions,
        time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
      });

      setMessages((prev) => [...prev, ...newMessages]);
      setActiveFormState(data.form_state?.active ? data.form_state : null);

      if (data.ticket_number) {
        toast.success(`Ticket Registered: ${data.ticket_number}`);
        const history = JSON.parse(localStorage.getItem('civic_history') || '[]');
        history.unshift({
          ticket_number: data.ticket_number,
          category: data.category,
          status: 'submitted',
          description: data.user_text,
          created_at: new Date().toISOString(),
        });
        localStorage.setItem('civic_history', JSON.stringify(history.slice(0, 50)));
      }

      playVoiceResponse(data.ai_response_text, data.audio_url, data.detected_language || language, msgId);
    } catch (err) {
      console.error('Voice chat failed:', err);
      setState('idle');
      const fallbackText = getFallbackResponse(language);
      const msgId = `ai-${Date.now()}`;
      setMessages((prev) => [
        ...prev,
        {
          id: msgId,
          role: 'assistant',
          text: fallbackText,
          time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        },
      ]);
      playVoiceResponse(fallbackText, null, language, msgId);
    }
  };

  const startListeningRef = useRef(null);

  const startListening = async () => {
    stopSpeaking();
    clearReadAlong();
    setInterimText('');
    interimTextRef.current = '';
    submittedRef.current = false;
    setState('listening');
    setDuration(0);

    const submitOnce = (text) => {
      if (submittedRef.current || !text.trim()) return;
      submittedRef.current = true;
      if (silenceTimerRef.current) clearTimeout(silenceTimerRef.current);
      if (timerRef.current) clearInterval(timerRef.current);
      try { recognizerRef.current?.stop(); } catch {}
      handleQuery({ text: text.trim() });
    };

    if (isSpeechRecognitionSupported()) {
      try {
        const recognizer = createSpeechRecognizer(language);
        recognizerRef.current = recognizer;

        recognizer.onresult = (event) => {
          let transcript = '';
          for (let i = event.resultIndex; i < event.results.length; i++) {
            transcript += event.results[i][0].transcript;
          }
          const currentText = transcript.trim();
          if (currentText) {
            setInterimText(currentText);
            interimTextRef.current = currentText;

            if (silenceTimerRef.current) clearTimeout(silenceTimerRef.current);
            silenceTimerRef.current = setTimeout(() => {
              submitOnce(currentText);
            }, 750);
          }

          const lastResult = event.results[event.results.length - 1];
          if (lastResult.isFinal && currentText) {
            submitOnce(currentText);
          }
        };

        recognizer.onerror = (event) => {
          if (event.error === 'not-allowed') {
            setState('idle');
            toast.error('Microphone access denied.');
            return;
          }
          if (!submittedRef.current) startMediaRecorderFallback();
        };

        recognizer.onend = () => {
          if (timerRef.current) clearInterval(timerRef.current);
          if (!submittedRef.current) {
            if (interimTextRef.current.trim()) {
              submitOnce(interimTextRef.current);
            } else {
              setState('idle');
            }
          }
        };

        recognizer.start();
        timerRef.current = setInterval(() => {
          setDuration((d) => {
            if (d >= 30) {
              if (interimTextRef.current.trim()) submitOnce(interimTextRef.current);
              else recognizer.stop();
              return d;
            }
            return d + 1;
          });
        }, 1000);
        return;
      } catch (e) {
        console.warn('Speech recognition fallback:', e);
      }
    }

    startMediaRecorderFallback();
  };

  startListeningRef.current = startListening;

  const startMediaRecorderFallback = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: { echoCancellation: true, noiseSuppression: true, sampleRate: 16000 },
      });
      streamRef.current = stream;
      const mimeType = MediaRecorder.isTypeSupported('audio/webm;codecs=opus')
        ? 'audio/webm;codecs=opus'
        : 'audio/webm';
      const recorder = new MediaRecorder(stream, { mimeType });
      mediaRecorderRef.current = recorder;
      chunksRef.current = [];

      recorder.ondataavailable = (e) => {
        if (e.data.size > 0) chunksRef.current.push(e.data);
      };
      recorder.onstop = async () => {
        stream.getTracks().forEach((t) => t.stop());
        if (timerRef.current) clearInterval(timerRef.current);
        const blob = new Blob(chunksRef.current, { type: mimeType });
        if (blob.size < 1200) {
          setState('idle');
          return;
        }
        handleQuery({ audioBlob: blob });
      };
      recorder.start(1000);
      timerRef.current = setInterval(() => {
        setDuration((d) => {
          if (d >= 30) {
            mediaRecorderRef.current?.stop();
            return d;
          }
          return d + 1;
        });
      }, 1000);
    } catch {
      setState('idle');
      toast.error('Microphone access denied.');
    }
  };

  const stopListening = () => {
    if (silenceTimerRef.current) clearTimeout(silenceTimerRef.current);
    if (timerRef.current) clearInterval(timerRef.current);
    try { recognizerRef.current?.stop(); } catch {}
    if (mediaRecorderRef.current?.state === 'recording') {
      mediaRecorderRef.current.stop();
    }
    const pending = interimTextRef.current.trim();
    if (pending && !submittedRef.current) {
      submittedRef.current = true;
      handleQuery({ text: pending });
    }
  };

  const triggerSOS = () => {
    const familyPhone = caretaker?.phone;
    if (navigator.geolocation) {
      navigator.geolocation.getCurrentPosition(
        (pos) => {
          const mapsUrl = `https://maps.google.com/?q=${pos.coords.latitude},${pos.coords.longitude}`;
          const sosText = `🚨 EMERGENCY SOS! Please help! Location: ${mapsUrl}`;
          if (familyPhone) {
            window.open(`https://wa.me/${familyPhone.replace(/\D/g, '')}?text=${encodeURIComponent(sosText)}`, '_blank');
          }
          toast.success('SOS location prepared! Dialing 112...');
          window.open('tel:112', '_self');
        },
        () => {
          toast.success('Dialing National Emergency 112...');
          window.open('tel:112', '_self');
        }
      );
    } else {
      window.open('tel:112', '_self');
    }
  };

  const shareWithCaretaker = (ticketNum) => {
    const msg = `Civic Voice Assistant Update: Complaint registered! Ticket Number: ${ticketNum}. Download Form: ${getPdfUrl(ticketNum)}`;
    if (caretaker?.phone) {
      const cleanPhone = caretaker.phone.replace(/\D/g, '');
      window.open(`https://wa.me/${cleanPhone}?text=${encodeURIComponent(msg)}`, '_blank');
      toast.success(`Sharing ticket ${ticketNum} with ${caretaker.caretaker_name || 'Family'}!`);
    } else {
      window.open(`https://wa.me/?text=${encodeURIComponent(msg)}`, '_blank');
    }
  };

  const handleActionClick = (action) => {
    if (action.type === 'call') {
      window.open(`tel:${action.number}`, '_self');
    } else if (action.type === 'sos') {
      triggerSOS();
    } else if (action.type === 'voice_form') {
      handleQuery({ startForm: true, formCategory: action.category || 'public_grievance' });
    } else if (action.type === 'pdf') {
      window.open(getPdfUrl(action.ticket_number, action.url), '_blank');
    } else if (action.type === 'share_caretaker') {
      shareWithCaretaker(action.ticket_number);
    } else if (action.type === 'offices') {
      navigate('/services');
    } else if (action.type === 'complaint') {
      navigate('/complaint');
    } else if (action.type === 'track') {
      navigate('/track');
    }
  };

  const formatTimer = (s) => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;
  const prompts = QUICK_PROMPTS[language] || QUICK_PROMPTS.en;

  return (
    <div className="max-w-3xl mx-auto px-4 py-4 space-y-5">
      {/* Top Bar */}
      <div className="flex flex-col sm:flex-row items-center justify-between gap-3 bg-white p-4 rounded-2xl shadow-sm border border-gray-100">
        <div>
          <h1 className="text-2xl font-extrabold text-navy-900 flex items-center gap-2">
            <span>🎙️</span> AI Multilingual Voice Assistant
          </h1>
          <p className="text-xs sm:text-sm text-gray-500">
            Speaking Language: <span className="font-bold text-navy-700">{getLanguageName(language)}</span>
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2 justify-end">
          <button
            onClick={() => {
              const next = !continuousMode;
              setContinuousMode(next);
              toast.success(next ? 'Hands-Free Conversation Mode ON' : 'Hands-Free Mode OFF');
            }}
            className={`px-3 py-1.5 rounded-full text-xs font-bold transition-colors ${
              continuousMode ? 'bg-purple-600 text-white shadow' : 'bg-purple-50 text-purple-800 border border-purple-200'
            }`}
          >
            {continuousMode ? '🔄 Hands-Free ON' : '🔄 Hands-Free'}
          </button>

          <button
            onClick={() => {
              const speeds = [1.0, 1.15, 1.3];
              const nextIdx = (speeds.indexOf(speechSpeed) + 1) % speeds.length;
              setSpeechSpeed(speeds[nextIdx]);
              toast.success(`Speech speed: ${speeds[nextIdx]}x`);
            }}
            className="px-3 py-1.5 rounded-full text-xs font-bold bg-amber-100 text-amber-900 hover:bg-amber-200"
          >
            ⚡ {speechSpeed}x
          </button>

          <button
            onClick={() => setAutoSpeak(!autoSpeak)}
            className={`px-3 py-1.5 rounded-full text-xs font-semibold ${
              autoSpeak ? 'bg-civic-100 text-civic-800' : 'bg-gray-100 text-gray-500'
            }`}
          >
            {autoSpeak ? '🔊 Voice On' : '🔇 Muted'}
          </button>
        </div>
      </div>

      {/* Language Quick-Switch Chips */}
      <div className="flex items-center gap-2 overflow-x-auto pb-1 scrollbar-none">
        {LANGUAGES.map((lang) => (
          <button
            key={lang.code}
            onClick={() => {
              stopSpeaking();
              clearReadAlong();
              setLanguage(lang.code);
            }}
            className={`px-3.5 py-2 rounded-xl text-sm font-bold flex-shrink-0 transition-all ${
              language === lang.code
                ? 'bg-navy-600 text-white shadow-md scale-105 ring-2 ring-navy-300'
                : 'bg-white text-gray-700 hover:bg-gray-100 border border-gray-200'
            }`}
          >
            {lang.nativeName} ({lang.name})
          </button>
        ))}
      </div>

      {/* Guided Voice Form Progress Banner */}
      {activeFormState && (
        <div className="bg-saffron-50 border-2 border-saffron-300 rounded-2xl p-4 flex items-center justify-between gap-3">
          <div>
            <p className="font-bold text-saffron-900 text-sm">
              📝 Voice Form Filling — Step {activeFormState.step} of {activeFormState.total_steps} ({activeFormState.category?.replace('_', ' ')})
            </p>
            <p className="text-xs text-saffron-700">Answer by voice or tap Cancel anytime.</p>
          </div>
          <button
            onClick={() => handleQuery({ text: 'cancel' })}
            className="px-3 py-1.5 bg-white border border-saffron-300 rounded-xl text-xs font-bold text-saffron-800"
          >
            Cancel
          </button>
        </div>
      )}

      {/* Main Interactive Assistant Orb */}
      <div className="card-civic flex flex-col items-center justify-center p-6 sm:p-8 bg-gradient-to-b from-navy-50 to-white shadow-xl relative overflow-hidden">
        <div className="relative mb-5">
          {state === 'listening' && <div className="absolute inset-0 rounded-full bg-red-400 opacity-75 animate-ping" />}
          {state === 'speaking' && <div className="absolute inset-0 rounded-full bg-civic-400 opacity-60 animate-pulse scale-125" />}
          {state === 'thinking' && <div className="absolute -inset-3 rounded-full border-4 border-dashed border-navy-500 animate-spin" />}

          <button
            onClick={() => {
              if (state === 'listening') stopListening();
              else if (state === 'speaking') {
                stopSpeaking();
                clearReadAlong();
                setState('idle');
              } else if (state === 'idle') startListening();
            }}
            disabled={state === 'thinking'}
            className={`w-32 h-32 sm:w-40 sm:h-40 rounded-full flex flex-col items-center justify-center shadow-2xl transition-all duration-300 relative z-10 ${
              state === 'idle'
                ? 'bg-gradient-to-tr from-navy-700 via-navy-600 to-blue-600 text-white hover:scale-105 active:scale-95'
                : state === 'listening'
                ? 'bg-red-500 text-white scale-110 shadow-red-300'
                : state === 'thinking'
                ? 'bg-amber-500 text-white cursor-wait'
                : 'bg-civic-600 text-white scale-105 shadow-civic-300'
            }`}
            aria-label="Microphone"
          >
            {state === 'idle' && (
              <>
                <span className="text-5xl mb-1">🎤</span>
                <span className="text-xs font-bold uppercase">{getSpeakButtonLabel(language)}</span>
              </>
            )}
            {state === 'listening' && (
              <>
                <span className="text-5xl animate-bounce mb-1">⏹️</span>
                <span className="text-xs font-mono font-bold">{formatTimer(duration)}</span>
              </>
            )}
            {state === 'thinking' && (
              <>
                <div className="w-10 h-10 border-4 border-white border-t-transparent rounded-full animate-spin mb-2" />
                <span className="text-xs font-bold">Thinking...</span>
              </>
            )}
            {state === 'speaking' && (
              <>
                <span className="text-5xl animate-pulse mb-1">🔊</span>
                <span className="text-xs font-bold">Speaking...</span>
              </>
            )}
          </button>
        </div>

        {/* Status Message */}
        <div className="text-center min-h-[2.5rem] w-full px-2">
          {state === 'idle' && <p className="text-base text-gray-700 font-semibold">{getPromptInstruction(language)}</p>}
          {state === 'listening' && (
            <div className="space-y-2">
              <p className="text-lg text-red-600 font-bold">Listening in {getLanguageName(language)}...</p>
              {interimText && (
                <p className="text-base font-medium text-gray-800 bg-white/80 p-2 rounded-xl border border-red-100">
                  "{interimText}"
                </p>
              )}
            </div>
          )}
          {state === 'thinking' && (
            <p className="text-base text-navy-700 font-bold animate-pulse">Solving your query in {getLanguageName(language)}...</p>
          )}
          {state === 'speaking' && (
            <button
              onClick={() => { stopSpeaking(); clearReadAlong(); setState('idle'); }}
              className="px-4 py-1.5 bg-gray-200 hover:bg-gray-300 rounded-full text-xs font-semibold text-gray-700"
            >
              Stop Audio
            </button>
          )}
        </div>

        {/* Quick Voice Action Toolbar */}
        <div className="mt-4 flex flex-wrap justify-center gap-2">
          <button
            onClick={() => handleQuery({ startForm: true, formCategory: 'public_grievance' })}
            className="px-3.5 py-2 bg-saffron-100 hover:bg-saffron-200 text-saffron-900 rounded-xl text-xs font-bold"
          >
            📝 Voice Form Fill
          </button>
          <button
            onClick={() => setShowScanner(!showScanner)}
            className="px-3.5 py-2 bg-blue-100 hover:bg-blue-200 text-blue-900 rounded-xl text-xs font-bold"
          >
            📷 Scan Bill / ID (OCR)
          </button>
          <button
            onClick={() => navigate('/services')}
            className="px-3.5 py-2 bg-green-100 hover:bg-green-200 text-green-900 rounded-xl text-xs font-bold"
          >
            📍 Nearest Govt Office
          </button>
        </div>

        {/* Quick Prompts */}
        {prompts && state === 'idle' && (
          <div className="mt-4 w-full pt-3 border-t border-gray-100 flex flex-wrap justify-center gap-2">
            {prompts.map((p, idx) => (
              <button
                key={idx}
                onClick={() => handleQuery({ text: p.text })}
                className="bg-white hover:bg-navy-50 text-navy-800 border border-gray-200 px-3 py-1.5 rounded-full text-xs font-semibold shadow-sm"
              >
                {p.label}
              </button>
            ))}
          </div>
        )}

        {/* Quick Text Input */}
        <form
          onSubmit={(e) => {
            e.preventDefault();
            if (!textInput.trim() || state === 'thinking') return;
            const q = textInput.trim();
            setTextInput('');
            handleQuery({ text: q });
          }}
          className="mt-4 w-full flex gap-2"
        >
          <input
            type="text"
            value={textInput}
            onChange={(e) => setTextInput(e.target.value)}
            placeholder={`Ask any question in ${getLanguageName(language)}...`}
            className="flex-1 px-4 py-3 text-base border-2 border-gray-200 rounded-2xl focus:border-navy-500 outline-none bg-white"
            disabled={state === 'thinking'}
          />
          <button
            type="submit"
            disabled={!textInput.trim() || state === 'thinking'}
            className="px-5 py-3 bg-navy-600 hover:bg-navy-700 disabled:opacity-50 text-white font-bold rounded-2xl"
          >
            Ask 🔊
          </button>
        </form>
      </div>

      {/* Document Camera Scanner Modal */}
      {showScanner && (
        <DocumentScanner
          onClose={() => setShowScanner(false)}
          onExtracted={(res) => {
            const fieldsStr = Object.entries(res.extracted_fields || {})
              .map(([k, v]) => `${k.replace(/_/g, ' ')}: ${v}`)
              .join(', ');
            if (fieldsStr) {
              setShowScanner(false);
              handleQuery({ text: `Scanned document details: ${fieldsStr}` });
            }
          }}
        />
      )}

      {/* Conversation Thread with Read-Along Highlighting */}
      <div className="space-y-4">
        <h2 className="text-lg font-bold text-gray-700 px-1">Conversation</h2>

        <div className="space-y-4 max-h-[460px] overflow-y-auto p-2">
          {messages.map((msg) => {
            const isSpeakingThis = speakingMsgId === msg.id;
            const words = msg.text.split(/\s+/);

            return (
              <div key={msg.id} className={`flex flex-col ${msg.role === 'user' ? 'items-end' : 'items-start'}`}>
                <div
                  className={`max-w-[88%] rounded-3xl p-5 shadow-sm ${
                    msg.is_scam
                      ? 'bg-red-50 border-2 border-red-400 text-red-950 rounded-bl-none'
                      : msg.role === 'user'
                      ? 'bg-navy-600 text-white rounded-br-none'
                      : 'bg-white border-2 border-gray-100 text-gray-800 rounded-bl-none'
                  }`}
                >
                  <div className="flex items-center justify-between gap-3 mb-2 opacity-80 text-xs">
                    <span className="font-semibold">
                      {msg.is_scam ? '🛡️ SCAM ALERT' : msg.role === 'user' ? '👤 You' : '🏛️ Civic AI'}
                    </span>
                    <span>{msg.time}</span>
                  </div>

                  {/* Read-Along Word Highlighting */}
                  <p className="text-base sm:text-lg leading-relaxed">
                    {isSpeakingThis
                      ? words.map((w, i) => (
                          <span
                            key={i}
                            className={i === readAlongWordIdx ? 'bg-yellow-200 text-navy-900 font-bold px-1 rounded' : ''}
                          >
                            {w}{' '}
                          </span>
                        ))
                      : msg.text}
                  </p>

                  {msg.role === 'assistant' && (
                    <div className="mt-3 flex flex-wrap gap-2">
                      <button
                        onClick={() => playVoiceResponse(msg.text, msg.audio_url, msg.detected_language || language, msg.id)}
                        className="flex items-center gap-1.5 text-xs font-semibold text-navy-600 bg-navy-50 hover:bg-navy-100 px-3 py-1.5 rounded-full"
                      >
                        <span>🔊 Listen</span>
                      </button>
                      <button
                        onClick={() => playVoiceResponse(msg.text, null, msg.detected_language || language, msg.id, 0.75)}
                        className="flex items-center gap-1.5 text-xs font-semibold text-amber-800 bg-amber-50 hover:bg-amber-100 px-3 py-1.5 rounded-full"
                      >
                        <span>🐢 Repeat Slowly (0.75x)</span>
                      </button>
                    </div>
                  )}

                  {msg.actions && msg.actions.length > 0 && (
                    <div className="mt-4 pt-3 border-t border-gray-100 flex flex-wrap gap-2">
                      {msg.actions.map((act, i) => (
                        <button
                          key={i}
                          onClick={() => handleActionClick(act)}
                          className={`px-4 py-2 rounded-xl text-sm font-bold transition-all shadow-sm active:scale-95 ${
                            act.color === 'red'
                              ? 'bg-red-600 text-white hover:bg-red-700'
                              : 'bg-navy-600 text-white hover:bg-navy-700'
                          }`}
                        >
                          {act.type === 'call' ? `📞 ${act.label}` : act.type === 'pdf' ? `📄 ${act.label}` : act.label}
                        </button>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            );
          })}
          <div ref={messagesEndRef} />
        </div>
      </div>
    </div>
  );
}

function getWelcomeMessage(lang) {
  const welcomes = {
    te: 'నమస్కారం! నేను మీ సివిక్ వాయిస్ అసిస్టెంట్‌ని. తెలుగు లేదా ఇంగ్లీష్‌లో మాట్లాడండి — నేను వాయిస్‌లోనే సమాధానం ఇస్తాను.',
    hi: 'नमस्ते! मैं आपका नागरिक आवाज़ सहायक हूँ। अपनी भाषा में बोलें — मैं आवाज़ में ही जवाब दूँगा।',
    ta: 'வணக்கம்! நான் உங்கள் குடிமை குரல் உதவியாளர். உங்கள் மொழியில் பேசுங்கள்.',
    en: 'Namaste! I am your AI Civic Voice Assistant. Speak naturally in any language or mixed dialect, and I will solve your query in voice.',
  };
  return welcomes[lang] || welcomes.en;
}

function getFallbackResponse(lang) {
  const fallbacks = {
    te: 'మీరు చెప్పినది విన్నాను. సంబంధిత శాఖతో పరిష్కారానికి సిద్ధం చేస్తున్నాను.',
    hi: 'मैंने आपकी बात सुन ली है। संबंधित विभाग से सहायता की जा रही है।',
    en: 'I heard you clearly. I am preparing the civic assistance for your request.',
  };
  return fallbacks[lang] || fallbacks.en;
}

function getSpeakButtonLabel(lang) {
  const labels = {
    te: 'మాట్లాడటానికి నొక్కండి',
    hi: 'बोलने के लिए दबाएं',
    ta: 'பேச அழுத்தவும்',
    en: 'Tap to Speak',
  };
  return labels[lang] || labels.en;
}

function getPromptInstruction(lang) {
  const instructions = {
    te: 'మైక్రోఫోన్ నొక్కి మీ సమస్యను చెప్పండి. అసిస్టెంట్ తెలుగులోనే మాట్లాడుతుంది.',
    hi: 'माइक्रोफोन दबाएं और अपनी समस्या बताएं। सहायक आवाज़ में जवाब देगा।',
    en: 'Press the microphone and speak your problem. The assistant will talk back in voice.',
  };
  return instructions[lang] || instructions.en;
}

function getLanguageName(code) {
  const found = LANGUAGES.find((l) => l.code === code);
  return found ? `${found.nativeName} (${found.name})` : code;
}
