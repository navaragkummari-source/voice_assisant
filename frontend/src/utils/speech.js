/**
 * Speech synthesis & recognition utility for Indian regional languages.
 * Provides voice-to-voice bidirectional capabilities in Telugu, Hindi, Tamil, Kannada, Malayalam, Bengali, Marathi, and English.
 */

export const BROWSER_LANG_CODES = {
  te: 'te-IN',
  hi: 'hi-IN',
  ta: 'ta-IN',
  kn: 'kn-IN',
  ml: 'ml-IN',
  bn: 'bn-IN',
  mr: 'mr-IN',
  en: 'en-IN',
};

const LANG_VOICE_NAMES = {
  te: ['telugu', 'te-in', 'te_in', 'te'],
  hi: ['hindi', 'hi-in', 'hi_in', 'hi'],
  ta: ['tamil', 'ta-in', 'ta_in', 'ta'],
  kn: ['kannada', 'kn-in', 'kn_in', 'kn'],
  ml: ['malayalam', 'ml-in', 'ml_in', 'ml'],
  bn: ['bengali', 'bn-in', 'bn_in', 'bn'],
  mr: ['marathi', 'mr-in', 'mr_in', 'mr'],
  en: ['en-in', 'india', 'english', 'en'],
};

let cachedVoices = [];
let currentAudio = null;

function loadVoices() {
  if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
    cachedVoices = window.speechSynthesis.getVoices();
  }
}

if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
  loadVoices();
  window.speechSynthesis.onvoiceschanged = loadVoices;
}

export function stopSpeaking() {
  if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
    window.speechSynthesis.cancel();
  }
  if (currentAudio) {
    currentAudio.pause();
    currentAudio.currentTime = 0;
    currentAudio = null;
  }
}

/**
 * Speaks text out loud in the specified regional language.
 */
export function speakText(text, langCode = 'en', onStart = null, onEnd = null, speedRate = 1.05) {
  stopSpeaking();

  if (typeof window === 'undefined' || !('speechSynthesis' in window)) {
    onEnd?.();
    return;
  }

  const cleanText = (text || '').trim();
  if (!cleanText) {
    onEnd?.();
    return;
  }

  const utterance = new SpeechSynthesisUtterance(cleanText);
  const targetTag = BROWSER_LANG_CODES[langCode] || 'en-IN';
  utterance.lang = targetTag;

  // Find matching regional voice
  const voices = cachedVoices.length ? cachedVoices : window.speechSynthesis.getVoices();
  const searchTerms = LANG_VOICE_NAMES[langCode] || ['en'];

  const matchedVoice = voices.find((v) => {
    const vLang = (v.lang || '').toLowerCase();
    const vName = (v.name || '').toLowerCase();
    return searchTerms.some((term) => vLang.includes(term) || vName.includes(term));
  });

  if (matchedVoice) {
    utterance.voice = matchedVoice;
    utterance.lang = matchedVoice.lang;
  }

  // Fast, crisp, natural conversational pace
  utterance.rate = Math.max(0.9, Math.min(1.4, speedRate || 1.05));
  utterance.pitch = 1.0;

  utterance.onstart = () => {
    onStart?.();
  };

  utterance.onend = () => {
    onEnd?.();
  };

  utterance.onerror = (e) => {
    console.warn('SpeechSynthesis error:', e);
    onEnd?.();
  };

  window.speechSynthesis.speak(utterance);
}

export function playAudioUrl(url, onStart = null, onEnd = null) {
  stopSpeaking();
  if (!url) {
    onEnd?.();
    return;
  }

  try {
    const audio = new Audio(url);
    currentAudio = audio;
    audio.volume = 1.0;
    audio.onplay = () => onStart?.();
    audio.onended = () => {
      currentAudio = null;
      onEnd?.();
    };
    audio.onerror = (e) => {
      console.warn('Audio play error:', e);
      currentAudio = null;
      onEnd?.();
    };
    const p = audio.play();
    if (p !== undefined) {
      p.catch((err) => {
        console.warn('Audio autoplay blocked or failed:', err);
        onEnd?.();
      });
    }
  } catch (err) {
    console.warn('Audio setup error:', err);
    onEnd?.();
  }
}

/**
 * Checks if browser SpeechRecognition is available.
 */
export function isSpeechRecognitionSupported() {
  if (typeof window === 'undefined') return false;
  return !!(window.SpeechRecognition || window.webkitSpeechRecognition);
}

/**
 * Creates browser SpeechRecognition instance configured for the regional language.
 */
export function createSpeechRecognizer(langCode = 'en') {
  if (!isSpeechRecognitionSupported()) return null;

  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  const recognizer = new SpeechRecognition();
  recognizer.lang = BROWSER_LANG_CODES[langCode] || 'en-IN';
  recognizer.continuous = false;
  recognizer.interimResults = true;
  recognizer.maxAlternatives = 1;

  return recognizer;
}
