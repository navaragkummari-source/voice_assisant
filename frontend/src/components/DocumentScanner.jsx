import React, { useState, useRef } from 'react';
import toast from 'react-hot-toast';
import { scanDocument } from '../utils/api';

export default function DocumentScanner({ docType = 'auto', onExtracted, onClose }) {
  const [scanning, setScanning] = useState(false);
  const [preview, setPreview] = useState(null);
  const [cameraActive, setCameraActive] = useState(false);
  const [result, setResult] = useState(null);
  const videoRef = useRef(null);
  const streamRef = useRef(null);
  const fileInputRef = useRef(null);

  const startCamera = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'environment' } });
      streamRef.current = stream;
      if (videoRef.current) videoRef.current.srcObject = stream;
      setCameraActive(true);
    } catch {
      toast.error('Camera not available. Please upload a photo of your document.');
    }
  };

  const stopCamera = () => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((t) => t.stop());
      streamRef.current = null;
    }
    setCameraActive(false);
  };

  const capturePhoto = () => {
    if (!videoRef.current) return;
    const canvas = document.createElement('canvas');
    canvas.width = videoRef.current.videoWidth || 640;
    canvas.height = videoRef.current.videoHeight || 480;
    canvas.getContext('2d').drawImage(videoRef.current, 0, 0);
    canvas.toBlob(async (blob) => {
      stopCamera();
      setPreview(URL.createObjectURL(blob));
      await processFile(new File([blob], `${docType}_scan.jpg`, { type: 'image/jpeg' }));
    }, 'image/jpeg');
  };

  const processFile = async (file) => {
    setScanning(true);
    try {
      const res = await scanDocument(file, '', docType);
      setResult(res);
      toast.success('Document scanned! ID numbers extracted.');
      onExtracted?.(res);
    } catch {
      toast.error('Could not scan document. Please try again.');
    } finally {
      setScanning(false);
    }
  };

  return (
    <div className="bg-white rounded-3xl border-2 border-navy-200 p-5 shadow-xl space-y-4">
      <div className="flex items-center justify-between">
        <h3 className="text-lg font-bold text-navy-900 flex items-center gap-2">
          <span>📷</span> Document Camera Scanner (OCR)
        </h3>
        {onClose && (
          <button
            onClick={() => { stopCamera(); onClose(); }}
            className="px-3 py-1 bg-gray-100 hover:bg-gray-200 rounded-full text-sm font-bold text-gray-600"
          >
            ✕ Close
          </button>
        )}
      </div>

      <p className="text-sm text-gray-600">
        Hold up your Pension Slip, Ration Card, Aadhaar, or Electricity Bill — we extract the ID number automatically.
      </p>

      {cameraActive && (
        <div className="space-y-3">
          <video ref={videoRef} autoPlay playsInline className="w-full rounded-2xl bg-black max-h-64 object-cover" />
          <div className="flex gap-2">
            <button onClick={capturePhoto} className="flex-1 btn-success py-3">📸 Capture & Scan</button>
            <button onClick={stopCamera} className="btn-civic bg-gray-200 text-gray-700 py-3">Cancel</button>
          </div>
        </div>
      )}

      {preview && !cameraActive && (
        <img src={preview} alt="Scanned document" className="w-full max-h-48 object-contain rounded-2xl border" />
      )}

      {!cameraActive && (
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <button onClick={startCamera} className="btn-primary py-3 text-base flex items-center justify-center gap-2">
            <span>📷</span> Open Camera
          </button>
          <button
            onClick={() => fileInputRef.current?.click()}
            className="btn-secondary py-3 text-base flex items-center justify-center gap-2"
          >
            <span>📁</span> Upload Photo
          </button>
          <input
            ref={fileInputRef}
            type="file"
            accept="image/*"
            className="hidden"
            onChange={(e) => {
              const f = e.target.files?.[0];
              if (f) {
                setPreview(URL.createObjectURL(f));
                processFile(f);
              }
            }}
          />
        </div>
      )}

      {scanning && (
        <div className="text-center py-3 text-navy-700 font-bold animate-pulse">
          🔍 Reading document numbers...
        </div>
      )}

      {result && (
        <div className="bg-civic-50 border border-civic-200 rounded-2xl p-4 space-y-2">
          <p className="text-sm font-bold text-civic-800">✅ Extracted Details:</p>
          {Object.entries(result.extracted_fields || {}).map(([k, v]) => (
            <div key={k} className="flex justify-between text-sm">
              <span className="text-gray-600 capitalize">{k.replace(/_/g, ' ')}:</span>
              <span className="font-mono font-bold text-navy-800">{v}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
