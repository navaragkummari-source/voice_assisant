"""
Pydantic v2 models for the AI-Powered Multilingual Voice Civic Assistant.
"""

from __future__ import annotations

import re
import uuid
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, field_validator, model_validator


# ═══════════════════════════════════════════════════════════════════════════
# Enums
# ═══════════════════════════════════════════════════════════════════════════

class Language(str, Enum):
    """Supported Indian languages + English."""
    TELUGU = "te"
    HINDI = "hi"
    TAMIL = "ta"
    KANNADA = "kn"
    MALAYALAM = "ml"
    BENGALI = "bn"
    MARATHI = "mr"
    ENGLISH = "en"


class ComplaintCategory(str, Enum):
    """Categories of civic complaints."""
    PENSION = "pension"
    RATION_CARD = "ration_card"
    HEALTHCARE = "healthcare"
    WATER_ELECTRICITY = "water_electricity"
    PROPERTY_TAX = "property_tax"
    GOVT_SCHEMES = "govt_schemes"
    PUBLIC_GRIEVANCE = "public_grievance"


class ComplaintStatus(str, Enum):
    SUBMITTED = "submitted"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"
    REJECTED = "rejected"


class Priority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


class TicketStatus(str, Enum):
    OPEN = "open"
    ASSIGNED = "assigned"
    IN_PROGRESS = "in_progress"
    PENDING_INFO = "pending_info"
    RESOLVED = "resolved"
    CLOSED = "closed"


class EmergencyType(str, Enum):
    MEDICAL = "medical"
    FIRE = "fire"
    POLICE = "police"
    DISASTER = "disaster"


# ═══════════════════════════════════════════════════════════════════════════
# Helpers
# ═══════════════════════════════════════════════════════════════════════════

def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _new_id() -> str:
    return str(uuid.uuid4())


# ═══════════════════════════════════════════════════════════════════════════
# Sub-models
# ═══════════════════════════════════════════════════════════════════════════

class Message(BaseModel):
    """A single message inside a conversation."""
    role: str = Field(..., description="'user', 'assistant', or 'system'")
    content: str = Field(..., min_length=1)
    timestamp: datetime = Field(default_factory=_utcnow)
    language: Language = Language.ENGLISH

    @field_validator("role")
    @classmethod
    def validate_role(cls, v: str) -> str:
        allowed = {"user", "assistant", "system"}
        if v not in allowed:
            raise ValueError(f"role must be one of {allowed}")
        return v


class TicketNote(BaseModel):
    """A note attached to a ticket."""
    author: str
    content: str = Field(..., min_length=1)
    timestamp: datetime = Field(default_factory=_utcnow)


# ═══════════════════════════════════════════════════════════════════════════
# Domain models
# ═══════════════════════════════════════════════════════════════════════════

class User(BaseModel):
    """Citizen / end-user of the civic assistant."""
    id: str = Field(default_factory=_new_id, alias="_id")
    name: str = Field(..., min_length=1, max_length=200)
    phone: str = Field(..., description="Indian mobile number, e.g. +919876543210")
    preferred_language: Language = Language.ENGLISH
    age: Optional[int] = Field(None, ge=0, le=150)
    address: Optional[str] = None
    created_at: datetime = Field(default_factory=_utcnow)

    model_config = {"populate_by_name": True}

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, v: str) -> str:
        pattern = r"^\+91[6-9]\d{9}$"
        if not re.match(pattern, v):
            raise ValueError(
                "phone must be a valid Indian mobile number in +91XXXXXXXXXX format"
            )
        return v


class Complaint(BaseModel):
    """A civic complaint filed by a user."""
    id: str = Field(default_factory=_new_id, alias="_id")
    user_id: str
    category: ComplaintCategory
    description: str = Field(..., min_length=1)
    original_language: Language = Language.ENGLISH
    translated_description: Optional[str] = None
    extracted_fields: Dict[str, Any] = Field(default_factory=dict)
    status: ComplaintStatus = ComplaintStatus.SUBMITTED
    department_id: Optional[str] = None
    ticket_number: Optional[str] = None
    priority: Priority = Priority.MEDIUM
    audio_file_url: Optional[str] = None
    created_at: datetime = Field(default_factory=_utcnow)
    updated_at: datetime = Field(default_factory=_utcnow)

    model_config = {"populate_by_name": True}

    @field_validator("ticket_number")
    @classmethod
    def validate_ticket_number(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            pattern = r"^CIV-\d{8}-[A-Z0-9]{5}$"
            if not re.match(pattern, v):
                raise ValueError(
                    "ticket_number must follow CIV-YYYYMMDD-XXXXX format"
                )
        return v

    @field_validator("audio_file_url")
    @classmethod
    def validate_audio_url(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and not v.startswith(("http://", "https://", "s3://")):
            raise ValueError("audio_file_url must be a valid URL")
        return v


class Ticket(BaseModel):
    """Tracking ticket linked to a complaint."""
    id: str = Field(default_factory=_new_id, alias="_id")
    complaint_id: str
    ticket_number: str = Field(
        ..., description="Format: CIV-YYYYMMDD-XXXXX"
    )
    department: str
    status: TicketStatus = TicketStatus.OPEN
    assigned_to: Optional[str] = None
    notes: List[TicketNote] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=_utcnow)
    updated_at: datetime = Field(default_factory=_utcnow)

    model_config = {"populate_by_name": True}

    @field_validator("ticket_number")
    @classmethod
    def validate_ticket_number(cls, v: str) -> str:
        pattern = r"^CIV-\d{8}-[A-Z0-9]{5}$"
        if not re.match(pattern, v):
            raise ValueError(
                "ticket_number must follow CIV-YYYYMMDD-XXXXX format"
            )
        return v


class Department(BaseModel):
    """Government department that handles complaints."""
    id: str = Field(default_factory=_new_id, alias="_id")
    name: str = Field(..., min_length=1)
    code: str = Field(..., min_length=1, max_length=20)
    services: List[str] = Field(default_factory=list)
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None
    description: Optional[str] = None

    model_config = {"populate_by_name": True}

    @field_validator("contact_email")
    @classmethod
    def validate_email(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            pattern = r"^[\w.+-]+@[\w-]+\.[\w.]+$"
            if not re.match(pattern, v):
                raise ValueError("contact_email must be a valid email address")
        return v


class Conversation(BaseModel):
    """A multi-turn conversation session with a citizen."""
    id: str = Field(default_factory=_new_id, alias="_id")
    user_id: str
    messages: List[Message] = Field(default_factory=list)
    intent_detected: Optional[str] = None
    entities_extracted: Dict[str, Any] = Field(default_factory=dict)
    session_active: bool = True
    created_at: datetime = Field(default_factory=_utcnow)

    model_config = {"populate_by_name": True}


class EmergencyAlert(BaseModel):
    """An emergency reported by a citizen."""
    id: str = Field(default_factory=_new_id, alias="_id")
    user_id: str
    emergency_type: EmergencyType
    location: Optional[str] = None
    status: str = Field(default="active")
    contacted_services: List[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=_utcnow)

    model_config = {"populate_by_name": True}

    @field_validator("status")
    @classmethod
    def validate_status(cls, v: str) -> str:
        allowed = {"active", "responding", "resolved", "false_alarm"}
        if v not in allowed:
            raise ValueError(f"status must be one of {allowed}")
        return v


class FormData(BaseModel):
    """Auto-generated form data for a complaint."""
    id: str = Field(default_factory=_new_id, alias="_id")
    complaint_id: str
    form_type: str = Field(..., min_length=1)
    fields: Dict[str, Any] = Field(default_factory=dict)
    generated_pdf_url: Optional[str] = None
    created_at: datetime = Field(default_factory=_utcnow)

    model_config = {"populate_by_name": True}

    @field_validator("generated_pdf_url")
    @classmethod
    def validate_pdf_url(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and not v.startswith(("http://", "https://", "s3://")):
            raise ValueError("generated_pdf_url must be a valid URL")
        return v
