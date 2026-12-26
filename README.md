# 🏛️ AI-Powered Multilingual Voice Civic Assistant

> **An inclusive civic service platform where elderly citizens can simply speak their problem in their native language and receive government assistance — no forms, no typing, no complexity.**

![Python](https://img.shields.io/badge/Python-3.11-blue?logo=python)
![React](https://img.shields.io/badge/React-18.3-61DAFB?logo=react)
![FastAPI](https://img.shields.io/badge/FastAPI-0.111-009688?logo=fastapi)
![MongoDB](https://img.shields.io/badge/MongoDB-7.0-47A248?logo=mongodb)
![Tailwind](https://img.shields.io/badge/Tailwind_CSS-3.4-06B6D4?logo=tailwindcss)

---

## 🎯 Problem Statement

Millions of elderly citizens and digitally underserved people in India struggle to access government services because existing platforms require:
- Reading and filling complex forms
- Navigating multi-step websites
- Understanding English or typed text input

**This system eliminates all these barriers by using voice as the only input.**

---

## 💡 Solution Overview

Citizens simply **speak their problem in their native language** and the system:
1. 🎤 **Listens** — Converts speech to text in any of 8 regional languages
2. 🧠 **Understands** — Uses AI to detect the category, priority, and urgency
3. 📝 **Auto-fills** — Generates government forms from the conversation
4. 🏢 **Routes** — Sends the complaint to the right department
5. 🎫 **Tracks** — Issues a ticket number for follow-up
6. 🔊 **Responds** — Explains next steps in the citizen's own language

---

## ✨ Key Features

| Feature | Description |
|---------|-------------|
| 🎤 **Speech Recognition** | Multi-language voice input using OpenAI Whisper |
| 🧠 **AI Understanding** | GPT-4 powered complaint analysis and categorization |
| 📝 **Auto Form Filling** | Extracts fields from voice and fills government forms |
| 🏢 **Smart Routing** | Automatically sends complaints to correct departments |
| 🔊 **Voice Response** | Text-to-Speech replies in the user's preferred language |
| 🚨 **Emergency Detection** | Detects urgent situations and provides helpline guidance |
| 👴 **Senior-Friendly UI** | Large buttons, one-touch mic, simple interface |
| 📶 **Offline Support** | Records voice offline, syncs when connected |

---

## 🌐 Supported Languages

| Language | Native Name | Script |
|----------|-------------|--------|
| English | English | Latin |
| Hindi | हिन्दी | Devanagari |
| Telugu | తెలుగు | Telugu |
| Tamil | தமிழ் | Tamil |
| Kannada | ಕನ್ನಡ | Kannada |
| Malayalam | മലയാളം | Malayalam |
| Bengali | বাংলা | Bengali |
| Marathi | मराठी | Devanagari |

---

## 🏛️ Service Categories

| Category | Icon | Department |
|----------|------|------------|
| Pension Issues | 👴 | Pension Department |
| Ration Card Services | 🍚 | Food & Civil Supplies |
| Healthcare Assistance | 🏥 | Health & Family Welfare |
| Water & Electricity | 💧 | Water & Electricity Board |
| Property Tax | 🏠 | Municipal Revenue Dept. |
| Government Schemes | 📋 | Social Welfare Dept. |
| Public Grievances | 📢 | Public Grievance Cell |

---

## 🛠️ Tech Stack

| Layer | Technology |
|-------|-----------|
| **Frontend** | React 18 + Tailwind CSS + Vite |
| **Backend** | Python FastAPI + Uvicorn |
| **Database** | MongoDB 7.0 (via Motor async driver) |
| **Speech-to-Text** | OpenAI Whisper API |
| **NLP/AI** | GPT-4 (OpenAI) |
| **Text-to-Speech** | Azure Speech Services |
| **Translation** | GPT-4 based translation |
| **Containerization** | Docker + Docker Compose |

---

## 🚀 Quick Start

### Prerequisites
- Python 3.11+
- Node.js 20+
- MongoDB 7.0+ (or Docker)

### Option 1: Docker (Recommended)

```bash
# Clone the repository
git clone <repo-url>
cd voice-civic-assistant

# Copy environment file
cp .env.example .env
# Edit .env with your API keys (or use DEMO_MODE=true)

# Start all services
docker-compose up --build
```

Frontend: http://localhost:3000  
Backend API: http://localhost:8000  
API Docs: http://localhost:8000/docs

### Option 2: Manual Setup

**Backend:**
```bash
cd backend
python -m venv venv
venv\Scripts\activate      # Windows
# source venv/bin/activate  # Linux/Mac
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --port 8000
```

**Frontend:**
```bash
cd frontend
npm install
npm run dev
```

---

## 📡 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/voice/upload` | Upload audio for transcription |
| `POST` | `/api/voice/respond` | Get TTS audio response |
| `POST` | `/api/complaints/` | Create new complaint |
| `GET` | `/api/complaints/{id}` | Get complaint details |
| `GET` | `/api/complaints/track/{ticket}` | Track by ticket number |
| `POST` | `/api/emergency/detect` | Detect emergency in text |
| `GET` | `/api/emergency/helplines` | Get helpline numbers |
| `GET` | `/api/departments/` | List all departments |
| `POST` | `/api/departments/route` | Auto-route complaint |
| `POST` | `/api/users/` | Register user |
| `GET` | `/api/health` | Health check |

---

## 🧪 Demo Mode

Set `DEMO_MODE=true` in `.env` to run without real API keys. The system will:
- Return mock transcriptions
- Simulate AI analysis
- Generate demo ticket numbers
- Work fully offline for UI testing

---

## 📁 Project Structure

```
voice-civic-assistant/
├── backend/
│   ├── app/
│   │   ├── main.py                 # FastAPI entry point
│   │   ├── config.py               # App configuration
│   │   ├── models/
│   │   │   ├── database.py         # MongoDB connection
│   │   │   ├── schemas.py          # Pydantic models
│   │   │   └── seed_data.py        # Department seed data
│   │   ├── routes/
│   │   │   ├── voice.py            # Voice processing endpoints
│   │   │   ├── complaints.py       # Complaint CRUD
│   │   │   ├── emergency.py        # Emergency detection
│   │   │   ├── departments.py      # Department routing
│   │   │   └── users.py            # User management
│   │   ├── services/
│   │   │   ├── speech_service.py   # Whisper STT + Azure TTS
│   │   │   ├── nlp_service.py      # GPT-4 complaint analysis
│   │   │   ├── translation_service.py  # Multi-language translation
│   │   │   ├── routing_service.py  # Department routing + tickets
│   │   │   ├── emergency_service.py    # Emergency detection
│   │   │   └── form_service.py     # Auto form generation
│   │   └── utils/
│   │       └── helpers.py          # Utility functions
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── App.jsx                 # Main app with routing
│   │   ├── main.jsx                # React entry point
│   │   ├── index.css               # Global styles + animations
│   │   ├── components/
│   │   │   ├── VoiceRecorder.jsx   # Core mic recording component
│   │   │   ├── LanguageSelector.jsx    # 8-language picker
│   │   │   ├── CategoryCard.jsx    # Service category display
│   │   │   ├── ComplaintStatus.jsx # Status timeline tracker
│   │   │   ├── EmergencyButton.jsx # Emergency quick actions
│   │   │   ├── ResponsePlayer.jsx  # Audio response player
│   │   │   ├── Navbar.jsx          # Top navigation
│   │   │   └── BottomNav.jsx       # Bottom tab navigation
│   │   ├── pages/
│   │   │   ├── HomePage.jsx        # Landing page
│   │   │   ├── ComplaintPage.jsx   # 5-step voice complaint flow
│   │   │   ├── TrackPage.jsx       # Ticket tracking
│   │   │   ├── EmergencyPage.jsx   # Emergency helplines
│   │   │   └── HistoryPage.jsx     # Complaint history
│   │   ├── context/
│   │   │   └── LanguageContext.jsx # i18n with 8 languages
│   │   ├── hooks/
│   │   │   └── useVoiceRecorder.js # MediaRecorder hook
│   │   └── utils/
│   │       ├── api.js              # Axios API client
│   │       └── constants.js        # App constants
│   ├── package.json
│   ├── vite.config.js
│   ├── tailwind.config.js
│   └── Dockerfile
├── docker-compose.yml
├── .env.example
├── .gitignore
└── README.md
```

---

## 🚨 Emergency Helplines (India)

| Service | Number |
|---------|--------|
| 🚑 Ambulance | 108 |
| 🚔 Police | 100 |
| 🚒 Fire Brigade | 101 |
| 🆘 National Emergency | 112 |
| 👩 Women Helpline | 181 |
| 👶 Child Helpline | 1098 |
| 🧓 Senior Citizen | 14567 |
| ⚠️ Disaster Management | 1078 |

---

## 👩‍💻 Developer

**Navarag** — B.Sc. (Honours) Computer Science

---

## 🌐 Cloud Deployment (Access from Any Device over HTTPS)

Mobile browsers require **HTTPS** for microphone, camera (OCR), and GPS access.

### One-Click Deploy on Render
1. Go to [Render](https://render.com) → **New +** → **Blueprint**.
2. Connect this repository (`navaragkummari-source/voice_assisant`).
3. Render automatically reads `render.yaml` and deploys both `voice-civic-backend` and `voice-civic-frontend`, wiring `VITE_API_URL` automatically.
4. Open the generated `https://...onrender.com/assistant` link on any phone or computer!

---

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

---

## 📄 License

This project is licensed under the MIT License — see the [LICENSE](LICENSE) file for details.

---

## 🙏 Acknowledgments

- **OpenAI** — Whisper API for multilingual speech recognition, GPT-4 for NLP
- **Microsoft Azure** — Speech Services for Text-to-Speech in Indian languages
- **Government of India** — Inspiration from Digital India initiative
- **Indian Language Communities** — For font and translation support

---

<div align="center">

**Made with ❤️ for India's elderly citizens**

*Because every voice deserves to be heard, in every language.*

</div>

