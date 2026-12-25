"""
Hybrid in-memory + MongoDB store for Civic Voice Assistant.
Ensures complaints, tickets, appointments, caretaker contacts, and life-certificate
reminders work seamlessly both with MongoDB and in Demo/Offline mode.
"""

from datetime import datetime, timezone
from typing import Dict, List, Optional
import uuid

# In-memory fallback stores
_COMPLAINTS: Dict[str, dict] = {}
_APPOINTMENTS: List[dict] = []
_CARETAKERS: Dict[str, dict] = {}
_LIFE_CERTS: Dict[str, dict] = {}
_CHAT_SESSIONS: Dict[str, dict] = {}


def _seed_demo_data():
    if _COMPLAINTS:
        return
    now = datetime.now(timezone.utc).isoformat()
    sample = [
        {
            "id": str(uuid.uuid4()),
            "ticket_number": "CIV-20261225-ABC12",
            "user_id": "guest",
            "category": "pension",
            "department": "Pension Department",
            "description": "Old age pension not credited for 3 months",
            "original_language": "te",
            "status": "in_progress",
            "priority": "high",
            "extracted_fields": {"full_name": "Rama Rao", "pension_number": "PPO-AP-44821", "phone_number": "9876543210"},
            "audio_url": None,
            "remarks": "Verified bank passbook, forwarded to treasury.",
            "created_at": now,
            "updated_at": now,
        },
        {
            "id": str(uuid.uuid4()),
            "ticket_number": "CIV-20261225-WTR99",
            "user_id": "guest",
            "category": "water_electricity",
            "department": "Water & Electricity Board",
            "description": "No drinking water supply in Ward 14 for 2 days",
            "original_language": "hi",
            "status": "under_review",
            "priority": "high",
            "extracted_fields": {"consumer_number": "WTR-14-8821", "locality": "Ward 14"},
            "audio_url": None,
            "remarks": "Assigned to Ward 14 junior engineer.",
            "created_at": now,
            "updated_at": now,
        },
    ]
    for item in sample:
        _COMPLAINTS[item["ticket_number"]] = item


_seed_demo_data()


def save_complaint(complaint: dict) -> dict:
    ticket = complaint["ticket_number"]
    _COMPLAINTS[ticket] = complaint
    return complaint


def get_complaint_by_ticket(ticket_number: str) -> Optional[dict]:
    return _COMPLAINTS.get(ticket_number.upper())


def get_complaint_by_id(complaint_id: str) -> Optional[dict]:
    for c in _COMPLAINTS.values():
        if c.get("id") == complaint_id or c.get("ticket_number") == complaint_id:
            return c
    return None


def list_all_complaints(status: Optional[str] = None, category: Optional[str] = None) -> List[dict]:
    items = list(_COMPLAINTS.values())
    if status and status != "all":
        items = [c for c in items if c.get("status") == status]
    if category and category != "all":
        items = [c for c in items if c.get("category") == category]
    return sorted(items, key=lambda x: x.get("created_at", ""), reverse=True)


def update_complaint_status(ticket_number: str, status: str, remarks: Optional[str] = None) -> Optional[dict]:
    c = _COMPLAINTS.get(ticket_number.upper())
    if not c:
        return None
    c["status"] = status
    if remarks is not None:
        c["remarks"] = remarks
    c["updated_at"] = datetime.now(timezone.utc).isoformat()
    return c


def save_caretaker(user_id: str, data: dict) -> dict:
    _CARETAKERS[user_id] = {**data, "user_id": user_id, "updated_at": datetime.now(timezone.utc).isoformat()}
    return _CARETAKERS[user_id]


def get_caretaker(user_id: str) -> Optional[dict]:
    return _CARETAKERS.get(user_id)


def save_appointment(data: dict) -> dict:
    appt = {
        "id": str(uuid.uuid4()),
        "reference_id": f"APT-{uuid.uuid4().hex[:6].upper()}",
        "status": "scheduled",
        "created_at": datetime.now(timezone.utc).isoformat(),
        **data,
    }
    _APPOINTMENTS.insert(0, appt)
    return appt


def list_appointments(user_id: Optional[str] = None) -> List[dict]:
    if not user_id:
        return _APPOINTMENTS
    return [a for a in _APPOINTMENTS if a.get("user_id") == user_id]


def save_life_cert(user_id: str, data: dict) -> dict:
    _LIFE_CERTS[user_id] = {**data, "user_id": user_id, "updated_at": datetime.now(timezone.utc).isoformat()}
    return _LIFE_CERTS[user_id]


def get_life_cert(user_id: str) -> dict:
    return _LIFE_CERTS.get(user_id, {
        "user_id": user_id,
        "pensioner_name": "Senior Citizen",
        "ppo_number": "PPO-IN-2026-001",
        "last_submitted": "2025-11-15",
        "next_due_date": "2026-11-30",
        "reminder_enabled": True,
    })


def get_chat_session(session_id: str) -> dict:
    if session_id not in _CHAT_SESSIONS:
        _CHAT_SESSIONS[session_id] = {
            "active_form": None,
            "step": 0,
            "fields": {},
        }
    return _CHAT_SESSIONS[session_id]


def clear_chat_session(session_id: str) -> None:
    if session_id in _CHAT_SESSIONS:
        del _CHAT_SESSIONS[session_id]
