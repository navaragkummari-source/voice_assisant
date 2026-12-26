"""Voice processing routes for the AI-Powered Multilingual Voice Civic Assistant."""

import os
import uuid
import logging
from fastapi import APIRouter, UploadFile, File, Form, WebSocket, WebSocketDisconnect, HTTPException, status
from pydantic import BaseModel
from typing import Optional, List, Dict, Any

from app.models.database import get_database
from app.services import transcribe_audio, synthesize_speech, generate_conversational_response

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/voice", tags=["Voice"])


class RespondRequest(BaseModel):
    text: str
    target_language: Optional[str] = None
    language: Optional[str] = None


class TranscriptionResponse(BaseModel):
    transcription: str
    detected_language: str
    confidence: Optional[float] = None


class SpeechResponse(BaseModel):
    audio_url: str
    target_language: str
    text: Optional[str] = None
    language: Optional[str] = None


@router.post(
    "/upload",
    response_model=TranscriptionResponse,
    status_code=status.HTTP_200_OK,
    summary="Upload audio for transcription",
)
async def upload_audio(
    file: Optional[UploadFile] = File(None),
    audio_file: Optional[UploadFile] = File(None),
):
    """Accept an audio file, transcribe it using speech-to-text, and return the
    transcription together with the detected language."""
    upload = file or audio_file
    if upload is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No audio file provided. Send either 'file' or 'audio_file'.",
        )

    logger.info("Received audio upload: filename=%s, content_type=%s", upload.filename, upload.content_type)

    try:
        audio_bytes = await upload.read()
        if not audio_bytes:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Uploaded audio file is empty.",
            )

        result = await transcribe_audio(audio_bytes)
        text = result.get("transcription") or result.get("text", "")
        lang = result.get("detected_language") or result.get("language", "en")
        confidence = result.get("confidence", 0.95)

        logger.info("Transcription complete: language=%s, text=%s", lang, text[:50])

        return TranscriptionResponse(
            transcription=text,
            detected_language=lang,
            confidence=confidence,
        )
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Error processing audio upload")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process audio: {str(exc)}",
        )


@router.post(
    "/respond",
    response_model=SpeechResponse,
    status_code=status.HTTP_200_OK,
    summary="Synthesize text to speech",
)
async def respond_with_speech(request: RespondRequest):
    """Accept text and a target language, synthesize speech, and return a URL to
    the generated audio."""
    target_lang = (request.target_language or request.language or "en").strip()
    logger.info("Speech synthesis requested: target_language=%s, text_length=%d", target_lang, len(request.text))

    if not request.text.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Text must not be empty.",
        )

    try:
        import uuid
        from app.config import settings
        result = await synthesize_speech(request.text, target_lang)

        if isinstance(result, bytes) and len(result) > 0:
            ext = "mp3" if result.startswith(b"\xff\xfb") or result.startswith(b"ID3") or len(result) > 2000 else "wav"
            filename = f"speech_{uuid.uuid4().hex[:8]}.{ext}"
            filepath = os.path.join(settings.UPLOAD_DIR, filename)
            os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
            with open(filepath, "wb") as f:
                f.write(result)
            audio_url = f"/uploads/{filename}"
        elif isinstance(result, dict):
            audio_url = result.get("audio_url", "")
        else:
            audio_url = ""

        logger.info("Speech synthesis complete: audio_url=%s", audio_url)

        return SpeechResponse(
            audio_url=audio_url,
            target_language=target_lang,
            text=request.text,
            language=target_lang,
        )
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Error synthesizing speech")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to synthesize speech: {str(exc)}",
        )


class VoiceChatResponse(BaseModel):
    user_text: str
    detected_language: str
    ai_response_text: str
    audio_url: str
    category: str
    is_emergency: bool
    is_scam: bool = False
    ticket_number: Optional[str] = None
    pdf_url: Optional[str] = None
    form_state: Optional[Dict[str, Any]] = None
    suggested_actions: List[Dict[str, Any]] = []


def _form_prompts(lang: str) -> dict:
    return {
        "te": {
            "ask_name": "సరే! నేను మీ ఫిర్యాదును వాయిస్ ద్వారా నమోదు చేస్తాను. దయచేసి మీ పూర్తి పేరు చెప్పండి.",
            "ask_id": "ధన్యవాదాలు! ఇప్పుడు మీ పెన్షన్ PPO నంబర్, రేషన్ కార్డు నంబర్ లేదా కన్స్యూమర్ నంబర్ చెప్పండి (లేకపోతే 'లేదు' అని చెప్పండి).",
            "ask_details": "చివరగా, మీ చిరునామా మరియు సమస్య గురించి ఒక్క మాటలో చెప్పండి. నేను వెంటనే నమోదు చేస్తాను.",
            "done": "మీ ఫిర్యాదు విజయవంతంగా నమోదు చేయబడింది! మీ టికెట్ నంబర్ {ticket}. మీరు క్రింద PDF ఫారమ్‌ను డౌన్‌లోడ్ చేసుకోవచ్చు లేదా మీ కుటుంబ సభ్యులకు పంపవచ్చు.",
        },
        "hi": {
            "ask_name": "ठीक है! मैं आपकी शिकायत आवाज़ से दर्ज करूँगा। कृपया अपना पूरा नाम बताएं।",
            "ask_id": "धन्यवाद! अब अपना पेंशन PPO नंबर, राशन कार्ड नंबर या उपभोक्ता संख्या बताएं (यदि नहीं है तो 'नहीं' बोलें)।",
            "ask_details": "अंत में, कृपया अपना पता और समस्या बताएं। मैं तुरंत शिकायत दर्ज कर दूँगा।",
            "done": "आपकी शिकायत सफलतापूर्वक दर्ज हो गई है! आपका टिकट नंबर {ticket} है। आप नीचे से PDF फॉर्म डाउनलोड कर सकते हैं।",
        },
        "en": {
            "ask_name": "Sure! I will fill and submit your complaint by voice. First, please tell me your full name.",
            "ask_id": "Thank you! Now please tell me your PPO, Ration Card, or Consumer number (or say 'skip' if not handy).",
            "ask_details": "Lastly, please tell me your address and brief issue details so I can submit your form right away.",
            "done": "Your complaint has been registered automatically! Your ticket number is {ticket}. You can download the pre-filled PDF form or share it with your family below.",
        },
    }.get(lang, {
        "ask_name": "Sure! I will fill and submit your complaint by voice. First, please tell me your full name.",
        "ask_id": "Thank you! Now please tell me your PPO, Ration Card, or Consumer number (or say 'skip' if not handy).",
        "ask_details": "Lastly, please tell me your address and brief issue details so I can submit your form right away.",
        "done": "Your complaint has been registered automatically! Your ticket number is {ticket}. You can download the pre-filled PDF form or share it with your family below.",
    })


@router.post(
    "/chat",
    response_model=VoiceChatResponse,
    status_code=status.HTTP_200_OK,
    summary="Interactive Voice-to-Voice AI Assistant conversation",
)
async def voice_chat(
    file: Optional[UploadFile] = File(None),
    audio_file: Optional[UploadFile] = File(None),
    text: Optional[str] = Form(None),
    language: Optional[str] = Form("en"),
    session_id: Optional[str] = Form("default"),
    start_form: Optional[bool] = Form(False),
    form_category: Optional[str] = Form(None),
    generate_audio: Optional[bool] = Form(False),
):
    """
    Conversational Voice-to-Voice Assistant endpoint:
    1. Transcribes incoming user speech (if audio provided).
    2. Handles guided in-chat Voice Form Filling, Ticket Lookup, Scheme Eligibility, Scam Alerts, & Emergencies.
    3. Synthesizes real spoken audio response in the user's regional language.
    """
    from datetime import datetime, timezone
    from app.config import settings
    from app.services import store, route_to_department, generate_ticket_number

    upload = file or audio_file
    user_query = (text or "").strip()
    target_lang = (language or "en").strip()

    # Step 1: Fast transcribe if audio is uploaded
    if upload is not None:
        try:
            audio_bytes = await upload.read()
            if audio_bytes:
                stt_res = await transcribe_audio(audio_bytes, language=target_lang)
                user_query = stt_res.get("transcription") or stt_res.get("text") or user_query
                if target_lang == "en" and stt_res.get("language"):
                    target_lang = stt_res.get("language")
        except Exception as e:
            logger.warning(f"Audio transcription failed in chat: {e}")

    if not user_query:
        if target_lang == "te":
            user_query = "నమస్కారం, నాకు సహాయం కావాలి"
        elif target_lang == "hi":
            user_query = "नमस्ते, मुझे सहायता चाहिए"
        else:
            user_query = "Hello, how can you help me?"

    session = store.get_chat_session(session_id or "default")
    prompts = _form_prompts(target_lang)
    is_emergency = False
    is_scam = False
    ticket_number = None
    pdf_url = None
    form_state = None
    actions = []
    category = form_category or "public_grievance"

    # Cancel form if user says cancel
    if session.get("active_form") and any(w in user_query.lower() for w in ["cancel", "stop", "रद्द", "రద్దు"]):
        store.clear_chat_session(session_id or "default")
        ai_text = "Form filling cancelled. How else can I help you?"
    elif start_form:
        session["active_form"] = form_category or "public_grievance"
        session["step"] = 1
        session["fields"] = {}
        ai_text = prompts["ask_name"]
        form_state = {"active": True, "step": 1, "total_steps": 3, "category": session["active_form"]}
    elif session.get("active_form"):
        step = session["step"]
        category = session["active_form"]
        if step == 1:
            session["fields"]["full_name"] = user_query
            session["step"] = 2
            ai_text = prompts["ask_id"]
            form_state = {"active": True, "step": 2, "total_steps": 3, "category": category, "fields": session["fields"]}
        elif step == 2:
            if user_query.lower() not in ("skip", "no", "లేదు", "नहीं"):
                session["fields"]["reference_id"] = user_query
            session["step"] = 3
            ai_text = prompts["ask_details"]
            form_state = {"active": True, "step": 3, "total_steps": 3, "category": category, "fields": session["fields"]}
        else:
            session["fields"]["issue_and_address"] = user_query
            dept_info = await route_to_department(category, "medium")
            ticket_number = dept_info.get("ticket_number") or generate_ticket_number()
            now = datetime.now(timezone.utc).isoformat()
            complaint_doc = {
                "id": str(uuid.uuid4()),
                "ticket_number": ticket_number,
                "user_id": "guest",
                "category": category,
                "department": dept_info.get("department", "Public Grievance Cell"),
                "description": f"{session['fields'].get('full_name', 'Citizen')}: {user_query}",
                "original_language": target_lang,
                "status": "submitted",
                "priority": "medium",
                "extracted_fields": session["fields"],
                "created_at": now,
                "updated_at": now,
            }
            store.save_complaint(complaint_doc)
            pdf_url = f"/api/complaints/{ticket_number}/pdf"
            ai_text = prompts["done"].format(ticket=ticket_number)
            actions = [
                {"label": "Download PDF Form", "type": "pdf", "url": pdf_url, "ticket_number": ticket_number},
                {"label": "Share to Family", "type": "share_caretaker", "ticket_number": ticket_number},
                {"label": "Track Status", "type": "track"},
            ]
            form_state = {"active": False, "completed": True, "ticket_number": ticket_number}
            store.clear_chat_session(session_id or "default")
    else:
        # Normal AI Generative conversation (Emergency, Scam, Ticket Lookup, Scheme Lookup, Topic Solver)
        ai_result = await generate_conversational_response(user_query, target_lang)
        ai_text = ai_result.get("response_text", "")
        category = ai_result.get("category", "public_grievance")
        is_emergency = ai_result.get("is_emergency", False)
        is_scam = ai_result.get("is_scam", False)
        actions = ai_result.get("suggested_actions", [])

    # Step 3: Always synthesize real audible voice response
    audio_url = ""
    try:
        synth_bytes = await synthesize_speech(ai_text, target_lang)
        if isinstance(synth_bytes, bytes) and len(synth_bytes) > 0:
            ext = "mp3" if synth_bytes.startswith(b"\xff\xfb") or synth_bytes.startswith(b"ID3") or len(synth_bytes) > 2000 else "wav"
            filename = f"chat_{uuid.uuid4().hex[:8]}.{ext}"
            filepath = os.path.join(settings.UPLOAD_DIR, filename)
            os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
            with open(filepath, "wb") as f:
                f.write(synth_bytes)
            audio_url = f"/uploads/{filename}"
    except Exception as e:
        logger.error(f"TTS synthesis failed for chat: {e}")

    return VoiceChatResponse(
        user_text=user_query,
        detected_language=target_lang,
        ai_response_text=ai_text,
        audio_url=audio_url,
        category=category,
        is_emergency=is_emergency,
        is_scam=is_scam,
        ticket_number=ticket_number,
        pdf_url=pdf_url,
        form_state=form_state,
        suggested_actions=actions,
    )


@router.websocket("/stream")
async def stream_voice(websocket: WebSocket):
    """Real-time voice streaming endpoint for live transcription.

    The client sends binary audio chunks over the WebSocket.  The server
    streams back JSON messages with partial / final transcription results.
    """
    await websocket.accept()
    logger.info("WebSocket connection accepted for voice streaming")

    try:
        while True:
            audio_chunk = await websocket.receive_bytes()
            logger.debug("Received audio chunk: %d bytes", len(audio_chunk))

            try:
                result = await transcribe_audio(audio_chunk, streaming=True)
                await websocket.send_json({
                    "type": "transcription",
                    "transcription": result.get("transcription", ""),
                    "detected_language": result.get("detected_language", ""),
                    "is_final": result.get("is_final", False),
                })
            except Exception as exc:
                logger.error("Error during streaming transcription: %s", exc)
                await websocket.send_json({
                    "type": "error",
                    "detail": str(exc),
                })
    except WebSocketDisconnect:
        logger.info("WebSocket client disconnected")
    except Exception as exc:
        logger.exception("Unexpected WebSocket error")
        try:
            await websocket.close(code=1011, reason=str(exc))
        except RuntimeError:
            pass
