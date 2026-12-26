import axios from 'axios';

export const BACKEND_URL = (import.meta.env.VITE_API_URL || '').replace(/\/+$/, '');
export const API_BASE_URL = BACKEND_URL ? `${BACKEND_URL}/api` : '/api';

export function resolveAssetUrl(path) {
  if (!path) return '';
  if (/^https?:\/\//i.test(path)) return path;
  const normalized = path.startsWith('/') ? path : `/${path}`;
  return `${BACKEND_URL}${normalized}`;
}

export function getPdfUrl(ticketNumber, customUrl) {
  const path = customUrl || `/api/complaints/${ticketNumber}/pdf`;
  const url = resolveAssetUrl(path);
  if (/^https?:\/\//i.test(url)) return url;
  return `${window.location.origin}${url}`;
}

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 60000,
  headers: { 'Content-Type': 'application/json' },
});

// Retry logic
api.interceptors.response.use(
  (res) => res,
  async (err) => {
    const config = err.config;
    if (!config._retryCount) config._retryCount = 0;
    if (config._retryCount < 2 && (!err.response || err.response.status >= 500)) {
      config._retryCount++;
      await new Promise((r) => setTimeout(r, 1000 * config._retryCount));
      return api(config);
    }
    return Promise.reject(err);
  }
);

export async function voiceChat({ audioBlob, text, language, sessionId, startForm, formCategory }) {
  const formData = new FormData();
  if (audioBlob) {
    formData.append('audio_file', audioBlob, 'recording.webm');
  }
  if (text) {
    formData.append('text', text);
  }
  formData.append('language', language || 'en');
  if (sessionId) formData.append('session_id', sessionId);
  if (startForm) formData.append('start_form', 'true');
  if (formCategory) formData.append('form_category', formCategory);
  const { data } = await api.post('/voice/chat', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
  return data;
}

export async function saveCaretaker(payload) {
  const { data } = await api.post('/civic/caretaker', payload);
  return data;
}

export async function getCaretaker(userId = 'guest') {
  const { data } = await api.get(`/civic/caretaker/${userId}`);
  return data;
}

export async function getLifeCertificate(userId = 'guest') {
  const { data } = await api.get('/civic/life-certificate', { params: { user_id: userId } });
  return data;
}

export async function updateLifeCertificate(payload) {
  const { data } = await api.post('/civic/life-certificate', payload);
  return data;
}

export async function locateOffices(lat, lng, category = 'all') {
  const { data } = await api.get('/civic/offices', { params: { lat, lng, category } });
  return data;
}

export async function createAppointment(payload) {
  const { data } = await api.post('/civic/appointments', payload);
  return data;
}

export async function getAppointments(userId) {
  const { data } = await api.get('/civic/appointments', { params: userId ? { user_id: userId } : {} });
  return data;
}

export async function scanDocument(file, rawText, docType = 'auto') {
  const formData = new FormData();
  if (file) formData.append('file', file);
  if (rawText) formData.append('raw_text', rawText);
  formData.append('doc_type', docType);
  const { data } = await api.post('/civic/ocr', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
  return data;
}

export async function adminListComplaints(status = 'all', category = 'all') {
  const { data } = await api.get('/civic/admin/complaints', { params: { status, category } });
  return data;
}

export async function adminUpdateStatus(ticketNumber, status, remarks = '', language = 'en') {
  const { data } = await api.put(`/civic/admin/complaints/${ticketNumber}/status`, { status, remarks, language });
  return data;
}

export async function uploadAudio(blob) {
  const formData = new FormData();
  formData.append('audio_file', blob, 'recording.wav');
  const { data } = await api.post('/voice/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
  return data;
}

export async function getVoiceResponse(text, language) {
  const { data } = await api.post('/voice/respond', { text, target_language: language, language });
  return data;
}

export async function createComplaint(complaintData) {
  const { data } = await api.post('/complaints/', complaintData);
  return data;
}

export async function getComplaint(complaintId) {
  const { data } = await api.get(`/complaints/${complaintId}`);
  return data;
}

export async function trackByTicket(ticketNumber) {
  const { data } = await api.get(`/complaints/track/${ticketNumber}`);
  return data;
}

export async function getUserComplaints(userId) {
  const { data } = await api.get(`/complaints/user/${userId}`);
  return data;
}

export async function generateForm(complaintId) {
  const { data } = await api.post(`/complaints/${complaintId}/form`);
  return data;
}

export async function detectEmergency(text, language) {
  const { data } = await api.post('/emergency/detect', { text, language });
  return data;
}

export async function getEmergencyHelplines(state) {
  const { data } = await api.get('/emergency/helplines', { params: { state } });
  return data;
}

export async function getDepartments() {
  const { data } = await api.get('/departments/');
  return data;
}

export async function routeToDepartment(category, priority, location) {
  const { data } = await api.post('/departments/route', { category, priority, location });
  return data;
}

export async function registerUser(userData) {
  const { data } = await api.post('/users/', userData);
  return data;
}

export async function getUser(userId) {
  const { data } = await api.get(`/users/${userId}`);
  return data;
}

export default api;

