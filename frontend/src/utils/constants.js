export const LANGUAGES = [
  { code: 'en', name: 'English', nativeName: 'English', script: 'Latin' },
  { code: 'hi', name: 'Hindi', nativeName: 'हिन्दी', script: 'Devanagari' },
  { code: 'te', name: 'Telugu', nativeName: 'తెలుగు', script: 'Telugu' },
  { code: 'ta', name: 'Tamil', nativeName: 'தமிழ்', script: 'Tamil' },
  { code: 'kn', name: 'Kannada', nativeName: 'ಕನ್ನಡ', script: 'Kannada' },
  { code: 'ml', name: 'Malayalam', nativeName: 'മലയാളം', script: 'Malayalam' },
  { code: 'bn', name: 'Bengali', nativeName: 'বাংলা', script: 'Bengali' },
  { code: 'mr', name: 'Marathi', nativeName: 'मराठी', script: 'Devanagari' },
];

export const CATEGORIES = [
  { id: 'pension', name: 'Pension Issues', icon: '👴', description: 'Pension not received, pension card issues', color: 'bg-amber-100 text-amber-800' },
  { id: 'ration_card', name: 'Ration Card Services', icon: '🍚', description: 'New card, corrections, ration issues', color: 'bg-green-100 text-green-800' },
  { id: 'healthcare', name: 'Healthcare Assistance', icon: '🏥', description: 'Hospital services, Ayushman Bharat', color: 'bg-blue-100 text-blue-800' },
  { id: 'water_electricity', name: 'Water & Electricity', icon: '💧', description: 'Supply issues, billing, connections', color: 'bg-cyan-100 text-cyan-800' },
  { id: 'property_tax', name: 'Property Tax', icon: '🏠', description: 'Tax assessment, payment issues', color: 'bg-purple-100 text-purple-800' },
  { id: 'govt_schemes', name: 'Government Schemes', icon: '📋', description: 'PM Kisan, Awas Yojana, other schemes', color: 'bg-indigo-100 text-indigo-800' },
  { id: 'public_grievance', name: 'Public Grievances', icon: '📢', description: 'General complaints and grievances', color: 'bg-red-100 text-red-800' },
];

export const EMERGENCY_NUMBERS = {
  ambulance: { number: '108', label: 'Ambulance', icon: '🚑' },
  police: { number: '100', label: 'Police', icon: '🚔' },
  fire: { number: '101', label: 'Fire Brigade', icon: '🚒' },
  emergency: { number: '112', label: 'Emergency', icon: '🆘' },
  women: { number: '181', label: 'Women Helpline', icon: '👩' },
  child: { number: '1098', label: 'Child Helpline', icon: '👶' },
  senior: { number: '14567', label: 'Senior Citizen', icon: '🧓' },
  disaster: { number: '1078', label: 'Disaster', icon: '⚠️' },
};

export const STATUS_STEPS = [
  { key: 'submitted', label: 'Submitted', icon: '📝' },
  { key: 'under_review', label: 'Under Review', icon: '🔍' },
  { key: 'in_progress', label: 'In Progress', icon: '⚙️' },
  { key: 'resolved', label: 'Resolved', icon: '✅' },
];

export const API_ENDPOINTS = {
  VOICE_UPLOAD: '/api/voice/upload',
  VOICE_RESPOND: '/api/voice/respond',
  COMPLAINTS: '/api/complaints',
  COMPLAINTS_TRACK: '/api/complaints/track',
  EMERGENCY_DETECT: '/api/emergency/detect',
  EMERGENCY_HELPLINES: '/api/emergency/helplines',
  DEPARTMENTS: '/api/departments',
  DEPARTMENTS_ROUTE: '/api/departments/route',
  USERS: '/api/users',
  HEALTH: '/api/health',
};

