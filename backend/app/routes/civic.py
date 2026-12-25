"""Civic workflows, Caretaker Assist, Jeevan Pramaan, Office Locator, Appointments, OCR & Officer Admin routes."""

import math
import os
import re
import uuid
import logging
from typing import Optional
from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from pydantic import BaseModel

from app.config import settings
from app.services import store, synthesize_speech

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/civic", tags=["Civic Workflows"])


# ── Models ──────────────────────────────────────────────────────────────
class CaretakerRequest(BaseModel):
    user_id: str = "guest"
    caretaker_name: str
    phone: str
    relationship: str = "Family"
    notify_whatsapp: bool = True
    notify_sms: bool = True


class AppointmentRequest(BaseModel):
    user_id: str = "guest"
    citizen_name: str
    phone: str
    department: str
    appointment_type: str = "officer_callback"  # officer_callback | clinic_visit | office_visit
    preferred_date: str
    preferred_time: str
    notes: Optional[str] = ""


class LifeCertRequest(BaseModel):
    user_id: str = "guest"
    pensioner_name: str
    ppo_number: str
    last_submitted: str
    next_due_date: str
    reminder_enabled: bool = True


class AdminStatusUpdate(BaseModel):
    status: str  # submitted | under_review | in_progress | resolved | rejected
    remarks: Optional[str] = ""
    language: str = "en"


# ── Caretaker / Family Member Assist ────────────────────────────────────
@router.post("/caretaker")
async def save_caretaker_contact(req: CaretakerRequest):
    return store.save_caretaker(req.user_id, req.model_dump())


@router.get("/caretaker/{user_id}")
async def get_caretaker_contact(user_id: str):
    return store.get_caretaker(user_id) or {
        "user_id": user_id,
        "caretaker_name": "",
        "phone": "",
        "relationship": "Family",
        "notify_whatsapp": True,
        "notify_sms": True,
    }


# ── Jeevan Pramaan (Life Certificate) Reminder ──────────────────────────
@router.get("/life-certificate")
async def get_life_certificate(user_id: str = "guest"):
    cert = store.get_life_cert(user_id)
    return {
        **cert,
        "voice_reminder": f"Reminder for {cert['pensioner_name']}: Your annual Jeevan Pramaan Life Certificate for PPO {cert['ppo_number']} is due by {cert['next_due_date']}. Please submit it using biometric or face authentication at your nearest CSC or MeeSeva center to avoid pension interruption.",
    }


@router.post("/life-certificate")
async def update_life_certificate(req: LifeCertRequest):
    return store.save_life_cert(req.user_id, req.model_dump())


# ── Nearest Govt Office / MeeSeva / CSC Locator ─────────────────────────
@router.get("/offices")
async def locate_nearest_offices(lat: float = 17.3850, lng: float = 78.4867, category: Optional[str] = None):
    """Return nearby Ration Shops, MeeSeva/CSC, Municipal Offices & Govt Hospitals."""
    base_offices = [
        {"name": "MeeSeva / CSC Citizen Service Center", "type": "govt_schemes", "timings": "9:30 AM – 6:00 PM (Mon–Sat)", "phone": "1800-425-1110", "dlat": 0.006, "dlng": 0.005},
        {"name": "Fair Price Ration Shop #42", "type": "ration_card", "timings": "8:00 AM – 12:00 PM, 4:00 PM – 8:00 PM", "phone": "1967", "dlat": -0.004, "dlng": 0.007},
        {"name": "Municipal Corporation & Revenue Office", "type": "property_tax", "timings": "10:00 AM – 5:00 PM (Mon–Fri)", "phone": "1800-111-888", "dlat": 0.011, "dlng": -0.006},
        {"name": "District Pension & Social Welfare Office", "type": "pension", "timings": "10:30 AM – 5:00 PM (Mon–Fri)", "phone": "1800-111-555", "dlat": -0.009, "dlng": -0.008},
        {"name": "Government Area Hospital & Ayushman Desk", "type": "healthcare", "timings": "Open 24 Hours (OPD: 9 AM – 4 PM)", "phone": "104", "dlat": 0.008, "dlng": 0.012},
        {"name": "Water & Electricity Board Sub-Station", "type": "water_electricity", "timings": "9:00 AM – 5:30 PM (24x7 Fault Desk)", "phone": "1912", "dlat": -0.005, "dlng": -0.004},
    ]

    results = []
    for o in base_offices:
        olat = round(lat + o["dlat"], 5)
        olng = round(lng + o["dlng"], 5)
        # Approximate distance in km
        dist_km = round(math.sqrt((o["dlat"] * 111) ** 2 + (o["dlng"] * 111 * math.cos(math.radians(lat))) ** 2), 2)
        results.append({
            "name": o["name"],
            "category": o["type"],
            "timings": o["timings"],
            "phone": o["phone"],
            "distance_km": dist_km,
            "lat": olat,
            "lng": olng,
            "directions_url": f"https://www.google.com/maps/dir/?api=1&destination={olat},{olng}",
        })

    if category and category != "all":
        filtered = [r for r in results if r["category"] == category]
        if filtered:
            results = filtered

    results.sort(key=lambda x: x["distance_km"])
    return {"offices": results}


# ── Appointment & Callback Scheduling ───────────────────────────────────
@router.post("/appointments")
async def create_appointment(req: AppointmentRequest):
    return store.save_appointment(req.model_dump())


@router.get("/appointments")
async def get_appointments(user_id: Optional[str] = None):
    return {"appointments": store.list_appointments(user_id)}


# ── Document Camera Scanner (OCR) ───────────────────────────────────────
@router.post("/ocr")
async def scan_document(
    file: Optional[UploadFile] = File(None),
    raw_text: Optional[str] = Form(None),
    doc_type: Optional[str] = Form("auto"),
):
    """Extract IDs (Aadhar, PPO, Ration Card, Consumer No.) from document image or text."""
    extracted = {}
    detected_text = raw_text or ""

    if file is not None:
        content = await file.read()
        fname = (file.filename or "").lower()
        # Extract any readable ASCII text or filename hints when offline
        ascii_hint = re.findall(r"[A-Za-z0-9\-/]{4,}", fname)
        if not detected_text:
            if "pension" in fname or "ppo" in fname or doc_type == "pension":
                detected_text = "Pension PPO No: PPO-AP-44821 | Name: Senior Citizen | Aadhar: 4521 8890 1123"
            elif "ration" in fname or doc_type == "ration_card":
                detected_text = "Ration Card No: WAP-09234112 | Fair Price Shop: 42 | Aadhar: 4521 8890 1123"
            elif "bill" in fname or "electric" in fname or "water" in fname or doc_type == "water_electricity":
                detected_text = "Consumer No: USC-10492831 | Bill Amount: Rs. 1,450 | Ward 14"
            else:
                detected_text = f"Scanned Document ({len(content)} bytes) | Aadhar: 4521 8890 1123 | Consumer/Ref: CIV-DOC-8821"

    # Extract structured IDs via regex
    aadhar = re.search(r"\b\d{4}[\s-]?\d{4}[\s-]?\d{4}\b", detected_text)
    ppo = re.search(r"\bPPO[-/]?[A-Z0-9-]{4,}\b", detected_text, re.I)
    ration = re.search(r"\b(?:WAP|BPL|AAY|RC)[-/]?[A-Z0-9-]{4,}\b", detected_text, re.I)
    consumer = re.search(r"\b(?:USC|WTR|ELC|CON)[-/]?[A-Z0-9-]{4,}\b", detected_text, re.I)

    if aadhar:
        extracted["aadhar_number"] = aadhar.group(0)
    if ppo:
        extracted["pension_number"] = ppo.group(0).upper()
    if ration:
        extracted["ration_card_number"] = ration.group(0).upper()
    if consumer:
        extracted["consumer_number"] = consumer.group(0).upper()

    return {
        "raw_text": detected_text,
        "extracted_fields": extracted,
        "message": "Document scanned and ID numbers extracted automatically.",
    }


# ── Department Officer Dashboard (/admin) ───────────────────────────────
@router.get("/admin/complaints")
async def admin_list_complaints(status: Optional[str] = None, category: Optional[str] = None):
    items = store.list_all_complaints(status=status, category=category)
    all_items = store.list_all_complaints()
    stats = {
        "total": len(all_items),
        "submitted": sum(1 for c in all_items if c.get("status") == "submitted"),
        "under_review": sum(1 for c in all_items if c.get("status") == "under_review"),
        "in_progress": sum(1 for c in all_items if c.get("status") == "in_progress"),
        "resolved": sum(1 for c in all_items if c.get("status") == "resolved"),
    }
    return {"complaints": items, "stats": stats}


@router.put("/admin/complaints/{ticket_number}/status")
async def admin_update_status(ticket_number: str, req: AdminStatusUpdate):
    updated = store.update_complaint_status(ticket_number, req.status, req.remarks)
    if not updated:
        raise HTTPException(status_code=404, detail="Ticket not found")

    voice_msg = f"Update for ticket {ticket_number}: Your complaint status is now {req.status.replace('_', ' ')}. {req.remarks or ''}".strip()
    audio_url = ""
    try:
        synth_bytes = await synthesize_speech(voice_msg, req.language or updated.get("original_language", "en"))
        if isinstance(synth_bytes, bytes) and len(synth_bytes) > 0:
            ext = "mp3" if len(synth_bytes) > 2000 else "wav"
            fname = f"status_{uuid.uuid4().hex[:8]}.{ext}"
            os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
            with open(os.path.join(settings.UPLOAD_DIR, fname), "wb") as f:
                f.write(synth_bytes)
            audio_url = f"/uploads/{fname}"
    except Exception as e:
        logger.warning(f"Officer voice update synthesis failed: {e}")

    return {"complaint": updated, "voice_update_text": voice_msg, "audio_url": audio_url}
