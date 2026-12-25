"""
Translation service for multilingual support.
Translates between Indian regional languages and English.
"""

import os
import logging
import httpx

logger = logging.getLogger(__name__)

DEMO_MODE = os.environ.get("DEMO_MODE", "true").lower() == "true"

LANGUAGE_MAP = {
    "te": "Telugu",
    "hi": "Hindi",
    "ta": "Tamil",
    "kn": "Kannada",
    "ml": "Malayalam",
    "bn": "Bengali",
    "mr": "Marathi",
    "en": "English",
}

# Common phrases for demo mode
DEMO_TRANSLATIONS = {
    "hi": {
        "Your complaint has been registered": "आपकी शिकायत दर्ज कर ली गई है",
        "Thank you": "धन्यवाद",
        "Please wait": "कृपया प्रतीक्षा करें",
    },
    "te": {
        "Your complaint has been registered": "మీ ఫిర్యాదు నమోదు చేయబడింది",
        "Thank you": "ధన్యవాదాలు",
        "Please wait": "దయచేసి వేచి ఉండండి",
    },
    "ta": {
        "Your complaint has been registered": "உங்கள் புகார் பதிவு செய்யப்பட்டது",
        "Thank you": "நன்றி",
        "Please wait": "தயவுசெய்து காத்திருங்கள்",
    },
}


async def translate_text(text: str, source_lang: str, target_lang: str) -> str:
    """
    Translate text between any supported Indian language and English.
    """
    if source_lang == target_lang:
        return text

    if DEMO_MODE:
        logger.info(f"DEMO MODE: Mock translation {source_lang} → {target_lang}")
        if target_lang in DEMO_TRANSLATIONS and text in DEMO_TRANSLATIONS[target_lang]:
            return DEMO_TRANSLATIONS[target_lang][text]
        return f"[{LANGUAGE_MAP.get(target_lang, target_lang)}] {text}"

    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise ValueError("OPENAI_API_KEY not set")

    source_name = LANGUAGE_MAP.get(source_lang, source_lang)
    target_name = LANGUAGE_MAP.get(target_lang, target_lang)

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                "https://api.openai.com/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": "gpt-4",
                    "messages": [
                        {
                            "role": "system",
                            "content": f"You are a translator. Translate the following text from {source_name} to {target_name}. Return ONLY the translated text, nothing else.",
                        },
                        {"role": "user", "content": text},
                    ],
                    "temperature": 0.1,
                    "max_tokens": 2000,
                },
            )
            response.raise_for_status()
            return response.json()["choices"][0]["message"]["content"].strip()
    except Exception as e:
        logger.error(f"Translation failed: {e}")
        return text


async def detect_language(text: str) -> str:
    """Detect the language of input text. Returns language code."""
    if DEMO_MODE:
        # Simple heuristic detection based on Unicode ranges
        for char in text:
            code = ord(char)
            if 0x0C00 <= code <= 0x0C7F:
                return "te"  # Telugu
            elif 0x0900 <= code <= 0x097F:
                return "hi"  # Devanagari (Hindi/Marathi)
            elif 0x0B80 <= code <= 0x0BFF:
                return "ta"  # Tamil
            elif 0x0C80 <= code <= 0x0CFF:
                return "kn"  # Kannada
            elif 0x0D00 <= code <= 0x0D7F:
                return "ml"  # Malayalam
            elif 0x0980 <= code <= 0x09FF:
                return "bn"  # Bengali
        return "en"

    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        return "en"

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.post(
                "https://api.openai.com/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": "gpt-4",
                    "messages": [
                        {
                            "role": "system",
                            "content": "Detect the language of the text. Reply with ONLY the ISO 639-1 code: en, hi, te, ta, kn, ml, bn, or mr.",
                        },
                        {"role": "user", "content": text},
                    ],
                    "temperature": 0.0,
                    "max_tokens": 5,
                },
            )
            response.raise_for_status()
            lang = response.json()["choices"][0]["message"]["content"].strip().lower()
            return lang if lang in LANGUAGE_MAP else "en"
    except Exception as e:
        logger.error(f"Language detection failed: {e}")
        return "en"

