"""
Utility / helper functions used across the Voice Civic Assistant backend.
"""

import re
import uuid
from datetime import datetime
from typing import Optional

# ── Language constants ───────────────────────────────────────────────────────
LANGUAGES = {
    "en": {"code": "en", "name": "English",   "native": "English"},
    "hi": {"code": "hi", "name": "Hindi",     "native": "हिन्दी"},
    "ta": {"code": "ta", "name": "Tamil",     "native": "தமிழ்"},
    "te": {"code": "te", "name": "Telugu",    "native": "తెలుగు"},
    "kn": {"code": "kn", "name": "Kannada",   "native": "ಕನ್ನಡ"},
    "ml": {"code": "ml", "name": "Malayalam", "native": "മലയാളം"},
    "mr": {"code": "mr", "name": "Marathi",   "native": "मराठी"},
    "bn": {"code": "bn", "name": "Bengali",   "native": "বাংলা"},
}


def format_datetime(dt: Optional[datetime] = None, fmt: str = "%d %b %Y, %I:%M %p") -> str:
    """Return a human-friendly string for the given (or current) datetime.

    Examples
    --------
    >>> format_datetime(datetime(2026, 11, 18, 15, 30))
    '18 Nov 2026, 03:30 PM'
    """
    if dt is None:
        dt = datetime.utcnow()
    return dt.strftime(fmt)


def sanitize_phone(phone: str) -> Optional[str]:
    """Validate and normalise an Indian phone number.

    Accepts 10-digit numbers with an optional +91 / 91 / 0 prefix.
    Returns the number in **+91XXXXXXXXXX** format, or ``None`` if invalid.

    Examples
    --------
    >>> sanitize_phone("  +91-98765 43210 ")
    '+919876543210'
    >>> sanitize_phone("12345")  # too short
    """
    if not phone:
        return None

    # Strip whitespace, dashes, parentheses
    cleaned = re.sub(r"[\s\-\(\)]+", "", phone.strip())

    # Remove leading +91, 91, or 0 prefix
    if cleaned.startswith("+91"):
        cleaned = cleaned[3:]
    elif cleaned.startswith("91") and len(cleaned) == 12:
        cleaned = cleaned[2:]
    elif cleaned.startswith("0"):
        cleaned = cleaned[1:]

    # Must now be exactly 10 digits starting with 6-9
    if re.fullmatch(r"[6-9]\d{9}", cleaned):
        return f"+91{cleaned}"

    return None


def get_language_name(code: str) -> str:
    """Map an ISO-639-1 language code to its English name.

    Returns ``"Unknown"`` for unrecognised codes.

    >>> get_language_name("ta")
    'Tamil'
    """
    lang = LANGUAGES.get(code)
    return lang["name"] if lang else "Unknown"


def generate_reference_id(prefix: str = "CIV") -> str:
    """Generate a unique, human-readable reference ID.

    Format: ``<PREFIX>-<YYYYMMDD>-<SHORT_UUID>``

    >>> ref = generate_reference_id("EMR")
    >>> ref.startswith("EMR-")
    True
    """
    date_part = datetime.utcnow().strftime("%Y%m%d")
    unique_part = uuid.uuid4().hex[:8].upper()
    return f"{prefix}-{date_part}-{unique_part}"
