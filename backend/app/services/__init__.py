"""AI services package for Voice Civic Assistant."""

from app.services.speech_service import transcribe_audio, synthesize_speech, get_supported_languages
from app.services.nlp_service import analyze_complaint, extract_form_fields, generate_response, generate_conversational_response
from app.services.translation_service import translate_text, detect_language
from app.services.routing_service import (
    generate_ticket_number,
    route_to_department,
    update_ticket_status,
    get_department_info,
)
from app.services.emergency_service import detect_emergency, get_emergency_helplines
from app.services.form_service import generate_form, get_form_template

__all__ = [
    "transcribe_audio",
    "synthesize_speech",
    "get_supported_languages",
    "analyze_complaint",
    "extract_form_fields",
    "generate_response",
    "translate_text",
    "detect_language",
    "generate_ticket_number",
    "route_to_department",
    "update_ticket_status",
    "get_department_info",
    "detect_emergency",
    "get_emergency_helplines",
    "generate_form",
    "get_form_template",
]
