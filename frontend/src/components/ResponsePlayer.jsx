import React, { useState, useRef, useEffect } from 'react';

export default function ResponsePlayer({ audioUrl, text, language }) {
  const [isPlaying, setIsPlaying] = useState(false);
  const audioRef = useRef(null);

  useEffect(() => {
    if (audioRef.current) {
      audioRef.current.onended = () => setIsPlaying(false);
      audioRef.current.onerror = () => setIsPlaying(false);
    }
  }, [audioUrl]);

  const togglePlay = () => {
    if (!audioRef.current) return;
    if (isPlaying) {
      audioRef.current.pause();
      setIsPlaying(false);
    } else {
      audioRef.current.play();
      setIsPlaying(true);
    }
  };

  if (!text && !audioUrl) return null;

  return (
    <div className="card-civic">
      <div className="flex items-start gap-4">
        {audioUrl && (
          <button
            onClick={togglePlay}
            className="w-16 h-16 rounded-full bg-civic-600 hover:bg-civic-700 text-white flex items-center justify-center text-2xl flex-shrink-0 transition-colors"
            aria-label={isPlaying ? 'Pause' : 'Play response'}
          >
            {isPlaying ? '⏸️' : '▶️'}
          </button>
        )}
        <div className="flex-1">
          {language && (
            <span className="inline-block text-xs font-semibold uppercase tracking-wide bg-navy-100 text-navy-700 px-3 py-1 rounded-full mb-2">
              {language}
            </span>
          )}
          {text && <p className="text-base leading-relaxed text-gray-700">{text}</p>}
        </div>
      </div>
      {audioUrl && <audio ref={audioRef} src={audioUrl} preload="auto" />}
    </div>
  );
}

