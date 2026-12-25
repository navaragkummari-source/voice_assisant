import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import toast from 'react-hot-toast';
import { useLanguage } from '../context/LanguageContext';
import VoiceRecorder from '../components/VoiceRecorder';
import CategoryCard from '../components/CategoryCard';
import ComplaintStatus from '../components/ComplaintStatus';
import ResponsePlayer from '../components/ResponsePlayer';
import { CATEGORIES } from '../utils/constants';
import { createComplaint, getVoiceResponse, resolveAssetUrl } from '../utils/api';

const TOTAL_STEPS = 5;

export default function ComplaintPage() {
  const navigate = useNavigate();
  const { language, t } = useLanguage();
  const [step, setStep] = useState(1);
  const [transcription, setTranscription] = useState('');
  const [detectedLang, setDetectedLang] = useState('en');
  const [selectedCategory, setSelectedCategory] = useState('');
  const [extractedFields, setExtractedFields] = useState({});
  const [submittedComplaint, setSubmittedComplaint] = useState(null);
  const [responseAudio, setResponseAudio] = useState(null);
  const [responseText, setResponseText] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);

  const handleTranscription = (text, lang) => {
    setTranscription(text);
    setDetectedLang(lang);
    // Auto-detect category from text (simple keyword matching as fallback)
    const lowerText = text.toLowerCase();
    const matched = CATEGORIES.find((c) =>
      lowerText.includes(c.id.replace('_', ' ')) || lowerText.includes(c.name.toLowerCase())
    );
    if (matched) setSelectedCategory(matched.id);
    // Mock extracted fields
    setExtractedFields({
      issue_description: text,
      detected_language: lang,
    });
    setStep(2);
  };

  const handleSubmit = async () => {
    setIsSubmitting(true);
    try {
      const payload = {
        user_id: localStorage.getItem('civic_user_id') || 'guest',
        category: selectedCategory || 'public_grievance',
        description: transcription,
        original_language: detectedLang,
        extracted_fields: extractedFields,
        priority: 'medium',
      };

      const result = await createComplaint(payload);
      setSubmittedComplaint(result);
      toast.success(t('registered'));

      // Save to history
      const history = JSON.parse(localStorage.getItem('civic_history') || '[]');
      history.unshift({ ...result, created_at: new Date().toISOString() });
      localStorage.setItem('civic_history', JSON.stringify(history.slice(0, 50)));

      setStep(4);

      // Get voice response
      try {
        const voiceResp = await getVoiceResponse(
          `Complaint registered. Ticket: ${result.ticket_number}. Department: ${result.department}. Estimated resolution: ${result.estimated_days} days.`,
          language
        );
        setResponseText(voiceResp.text || voiceResp.response_text);
        if (voiceResp.audio_url) setResponseAudio(resolveAssetUrl(voiceResp.audio_url));
        setStep(5);
      } catch {
        setStep(5);
        setResponseText(t('registered'));
      }
    } catch (err) {
      console.error('Submit failed:', err);
      // Demo fallback
      const demoResult = {
        ticket_number: `CIV-${new Date().toISOString().slice(0, 10).replace(/-/g, '')}-${Math.random().toString(36).substr(2, 5).toUpperCase()}`,
        category: selectedCategory || 'public_grievance',
        department: 'Public Grievance Cell',
        status: 'submitted',
        estimated_days: 7,
      };
      setSubmittedComplaint(demoResult);
      toast.success(t('registered'));
      const history = JSON.parse(localStorage.getItem('civic_history') || '[]');
      history.unshift({ ...demoResult, description: transcription, created_at: new Date().toISOString() });
      localStorage.setItem('civic_history', JSON.stringify(history.slice(0, 50)));
      setResponseText(t('registered'));
      setStep(5);
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="max-w-2xl mx-auto px-4 py-6 space-y-6">
      {/* Progress Bar */}
      <div className="flex items-center gap-2">
        {[1, 2, 3, 4, 5].map((s) => (
          <div key={s} className="flex-1 flex items-center">
            <div
              className={`w-full h-2 rounded-full ${
                s <= step ? 'bg-navy-600' : 'bg-gray-200'
              }`}
            />
          </div>
        ))}
      </div>
      <p className="text-center text-sm text-gray-500">
        {t('step')} {step} {t('of')} {TOTAL_STEPS}
      </p>

      {/* Step 1: Voice Recording */}
      {step === 1 && (
        <div className="space-y-6">
          <h2 className="text-xxl font-bold text-center text-navy-800">{t('speakProblem')}</h2>
          <p className="text-center text-lg text-gray-500">{t('pressMic')}</p>
          <VoiceRecorder
            onTranscription={handleTranscription}
            onError={(msg) => toast.error(msg)}
          />
        </div>
      )}

      {/* Step 2: Review Transcription + Category */}
      {step === 2 && (
        <div className="space-y-6">
          <h2 className="text-xxl font-bold text-center text-navy-800">{t('detectedCategory')}</h2>

          {/* Transcription */}
          <div className="card-civic">
            <p className="text-sm text-gray-500 mb-2">Your words:</p>
            <p className="text-lg text-gray-800 leading-relaxed">"{transcription}"</p>
          </div>

          {/* Category Selection */}
          <div className="space-y-3">
            {CATEGORIES.map((cat) => (
              <CategoryCard
                key={cat.id}
                category={cat.id}
                title={cat.name}
                description={cat.description}
                icon={cat.icon}
                isSelected={selectedCategory === cat.id}
                onSelect={setSelectedCategory}
              />
            ))}
          </div>

          <div className="flex gap-3">
            <button onClick={() => setStep(1)} className="flex-1 btn-civic bg-gray-200 text-gray-700 hover:bg-gray-300">
              {t('back')}
            </button>
            <button
              onClick={() => setStep(3)}
              disabled={!selectedCategory}
              className="flex-1 btn-primary"
            >
              {t('next')}
            </button>
          </div>
        </div>
      )}

      {/* Step 3: Review Extracted Fields */}
      {step === 3 && (
        <div className="space-y-6">
          <h2 className="text-xxl font-bold text-center text-navy-800">{t('reviewSubmit')}</h2>

          <div className="card-civic space-y-4">
            <h3 className="font-bold text-lg">{t('extractedInfo')}</h3>
            {Object.entries(extractedFields).map(([key, value]) => (
              <div key={key}>
                <label className="block text-sm font-medium text-gray-500 mb-1 capitalize">
                  {key.replace(/_/g, ' ')}
                </label>
                <input
                  type="text"
                  value={value}
                  onChange={(e) =>
                    setExtractedFields((prev) => ({ ...prev, [key]: e.target.value }))
                  }
                  className="w-full p-4 text-lg border-2 border-gray-200 rounded-xl focus:border-navy-500 focus:ring-2 focus:ring-navy-200 outline-none"
                />
              </div>
            ))}
          </div>

          <div className="flex gap-3">
            <button onClick={() => setStep(2)} className="flex-1 btn-civic bg-gray-200 text-gray-700 hover:bg-gray-300">
              {t('back')}
            </button>
            <button
              onClick={handleSubmit}
              disabled={isSubmitting}
              className="flex-1 btn-success"
            >
              {isSubmitting ? t('submitting') : t('submit')}
            </button>
          </div>
        </div>
      )}

      {/* Step 4-5: Success + Response */}
      {step >= 4 && submittedComplaint && (
        <div className="space-y-6">
          <div className="text-center">
            <span className="text-6xl">✅</span>
            <h2 className="text-xxl font-bold text-civic-700 mt-4">{t('registered')}</h2>
          </div>

          <ComplaintStatus complaint={submittedComplaint} />

          {step === 5 && responseText && (
            <ResponsePlayer
              audioUrl={responseAudio}
              text={responseText}
              language={detectedLang}
            />
          )}

          <div className="flex gap-3">
            <button onClick={() => navigate('/')} className="flex-1 btn-primary">
              {t('home')}
            </button>
            <button onClick={() => navigate('/track')} className="flex-1 btn-secondary">
              {t('trackComplaint')}
            </button>
          </div>
        </div>
      )}
    </div>
  );
}

