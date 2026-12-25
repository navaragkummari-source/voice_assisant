"""
Emergency Detection service.
Detects urgent situations from text in multiple Indian languages.
"""

import os
import logging
from typing import Optional

logger = logging.getLogger(__name__)

DEMO_MODE = os.environ.get("DEMO_MODE", "true").lower() == "true"

# Emergency keywords in multiple languages
EMERGENCY_KEYWORDS = {
    "medical": {
        "en": ["heart attack", "chest pain", "unconscious", "breathing problem", "accident", "bleeding", "stroke", "seizure", "poison", "burn", "fracture", "emergency", "dying", "critical"],
        "hi": ["दिल का दौरा", "सीने में दर्द", "बेहोश", "सांस", "दुर्घटना", "खून", "आपातकालीन", "मर", "गंभीर", "एम्बुलेंस"],
        "te": ["గుండెపోటు", "ఛాతీ నొప్పి", "స్పృహ లేదు", "ఊపిరి", "ప్రమాదం", "రక్తం", "అత్యవసరం", "ఆంబులెన్స్"],
        "ta": ["மாரடைப்பு", "நெஞ்சு வலி", "சுயநினைவு", "மூச்சு", "விபத்து", "இரத்தம்", "அவசரம்", "ஆம்புலன்ஸ்"],
        "kn": ["ಹೃದಯಾಘಾತ", "ಎದೆ ನೋವು", "ಪ್ರಜ್ಞಾಹೀನ", "ಉಸಿರು", "ಅಪಘಾತ", "ರಕ್ತ", "ತುರ್ತು"],
        "ml": ["ഹൃദയാഘാതം", "നെഞ്ചുവേദന", "ബോധം", "ശ്വാസം", "അപകടം", "രക്തം", "അടിയന്തരം"],
        "bn": ["হৃদরোগ", "বুকে ব্যথা", "অজ্ঞান", "শ্বাস", "দুর্ঘটনা", "রক্ত", "জরুরি"],
        "mr": ["हृदयविकाराचा झटका", "छातीत दुखणे", "बेशुद्ध", "श्वास", "अपघात", "रक्त", "आणीबाणी"],
    },
    "fire": {
        "en": ["fire", "burning", "flames", "smoke", "explosion", "gas leak"],
        "hi": ["आग", "जल रहा", "धुआं", "विस्फोट", "गैस लीक"],
        "te": ["అగ్ని", "మంటలు", "పొగ", "పేలుడు", "గ్యాస్ లీక్"],
        "ta": ["தீ", "எரிகிறது", "புகை", "வெடிப்பு", "எரிவாயு"],
        "kn": ["ಬೆಂಕಿ", "ಉರಿಯುತ್ತಿದೆ", "ಹೊಗೆ", "ಸ್ಫೋಟ"],
        "ml": ["തീ", "കത്തുന്നു", "പുക", "സ്ഫോടനം"],
        "bn": ["আগুন", "জ্বলছে", "ধোঁয়া", "বিস্ফোরণ"],
        "mr": ["आग", "जळत आहे", "धूर", "स्फोट"],
    },
    "police": {
        "en": ["robbery", "theft", "attack", "violence", "kidnap", "murder", "assault", "threatening", "stalking", "abuse"],
        "hi": ["चोरी", "लूट", "हमला", "हिंसा", "अपहरण", "धमकी", "मारपीट"],
        "te": ["దొంగతనం", "దాడి", "హింస", "అపహరణ", "బెదిరింపు"],
        "ta": ["திருட்டு", "தாக்குதல்", "வன்முறை", "கடத்தல்", "மிரட்டல்"],
        "kn": ["ಕಳ್ಳತನ", "ದಾಳಿ", "ಹಿಂಸೆ", "ಅಪಹರಣ", "ಬೆದರಿಕೆ"],
        "ml": ["മോഷണം", "ആക്രമണം", "അക്രമം", "തട്ടിക്കൊണ്ടുപോകൽ"],
        "bn": ["চুরি", "ডাকাতি", "আক্রমণ", "হিংসা", "অপহরণ"],
        "mr": ["चोरी", "दरोडा", "हल्ला", "हिंसा", "अपहरण"],
    },
    "disaster": {
        "en": ["flood", "earthquake", "cyclone", "landslide", "tsunami", "storm", "collapsed"],
        "hi": ["बाढ़", "भूकंप", "तूफान", "भूस्खलन", "सुनामी"],
        "te": ["వరదలు", "భూకంపం", "తుఫాను", "కొండచరియలు", "సునామీ"],
        "ta": ["வெள்ளம்", "நிலநடுக்கம்", "புயல்", "நிலச்சரிவு", "சுனாமி"],
        "kn": ["ಪ್ರವಾಹ", "ಭೂಕಂಪ", "ಚಂಡಮಾರುತ", "ಭೂಕುಸಿತ"],
        "ml": ["വെള്ളപ്പൊക്കം", "ഭൂകമ്പം", "ചുഴലിക്കാറ്റ്", "ഉരുൾപൊട്ടൽ"],
        "bn": ["বন্যা", "ভূমিকম্প", "ঘূর্ণিঝড়", "ভূমিধস"],
        "mr": ["पूर", "भूकंप", "वादळ", "भूस्खलन"],
    },
}

EMERGENCY_HELPLINES = {
    "general": {
        "police": {"number": "100", "name": "Police"},
        "fire": {"number": "101", "name": "Fire Brigade"},
        "ambulance": {"number": "108", "name": "Ambulance"},
        "emergency": {"number": "112", "name": "National Emergency"},
        "women_helpline": {"number": "181", "name": "Women Helpline"},
        "child_helpline": {"number": "1098", "name": "Child Helpline"},
        "disaster": {"number": "1078", "name": "Disaster Management"},
        "senior_citizen": {"number": "14567", "name": "Senior Citizen Helpline"},
        "mental_health": {"number": "08046110007", "name": "NIMHANS Helpline"},
    },
    "states": {
        "telangana": {"cm_helpline": "1100", "covid": "104"},
        "andhra_pradesh": {"cm_helpline": "1902", "covid": "104"},
        "tamil_nadu": {"cm_helpline": "1100", "covid": "104"},
        "karnataka": {"cm_helpline": "1092", "covid": "104"},
        "kerala": {"cm_helpline": "1100", "covid": "1056"},
        "west_bengal": {"cm_helpline": "1800-345-0000"},
        "maharashtra": {"cm_helpline": "1800-120-8040"},
    },
}


async def detect_emergency(text: str, language: str) -> dict:
    """
    Detect if text contains an emergency situation.
    Returns emergency type, severity, and recommended action.
    """
    text_lower = text.lower()
    detected_type = None
    severity = "none"
    matched_keywords = []

    for etype, lang_keywords in EMERGENCY_KEYWORDS.items():
        # Check all languages (user might mix languages)
        for lang, keywords in lang_keywords.items():
            for keyword in keywords:
                if keyword.lower() in text_lower:
                    detected_type = etype
                    matched_keywords.append(keyword)

    if detected_type:
        # Determine severity based on number of matches
        if len(matched_keywords) >= 3:
            severity = "critical"
        elif len(matched_keywords) >= 2:
            severity = "high"
        else:
            severity = "medium"

        actions = {
            "medical": f"Call Ambulance immediately at 108 or National Emergency at 112. Stay calm and keep the patient comfortable.",
            "fire": f"Call Fire Brigade at 101 and evacuate the area immediately. Call 112 for general emergency.",
            "police": f"Call Police at 100 or National Emergency at 112. Move to a safe location if possible.",
            "disaster": f"Call Disaster Management at 1078. Move to higher ground if flooding. Follow local authority instructions.",
        }

        return {
            "is_emergency": True,
            "emergency_type": detected_type,
            "severity": severity,
            "matched_keywords": matched_keywords,
            "recommended_action": actions.get(detected_type, "Call 112 for immediate assistance."),
            "primary_helpline": EMERGENCY_HELPLINES["general"].get(
                detected_type, EMERGENCY_HELPLINES["general"]["emergency"]
            ),
        }

    return {
        "is_emergency": False,
        "emergency_type": None,
        "severity": "none",
        "matched_keywords": [],
        "recommended_action": None,
        "primary_helpline": None,
    }


def get_emergency_helplines(state: Optional[str] = None) -> dict:
    """Return emergency numbers, optionally filtered by state."""
    result = {"national": EMERGENCY_HELPLINES["general"]}
    if state and state.lower() in EMERGENCY_HELPLINES["states"]:
        result["state"] = EMERGENCY_HELPLINES["states"][state.lower()]
    return result

