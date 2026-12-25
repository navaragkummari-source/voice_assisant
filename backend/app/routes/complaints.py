"""Complaint management routes for the AI-Powered Multilingual Voice Civic Assistant."""

import logging
from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException, status
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from bson import ObjectId
import os
import uuid

from app.config import settings
from app.models.database import get_database
from app.models.schemas import Complaint, Ticket, FormData
from app.services import analyze_complaint, generate_form, generate_ticket_number, route_to_department, store
from app.services.pdf_service import generate_complaint_pdf

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/complaints", tags=["Complaints"])


class CreateComplaintRequest(BaseModel):
    user_id: str = "guest"
    transcription: Optional[str] = None
    description: Optional[str] = None
    language: Optional[str] = None
    original_language: Optional[str] = "en"
    category: Optional[str] = None
    priority: Optional[str] = "medium"
    extracted_fields: Optional[Dict[str, Any]] = None
    location: Optional[str] = None


class StatusUpdateRequest(BaseModel):
    status: str
    remarks: Optional[str] = None


class ComplaintResponse(BaseModel):
    id: str
    user_id: str
    description: str
    category: str
    status: str
    ticket_number: str
    department: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class FormGenerationRequest(BaseModel):
    language: Optional[str] = "en"


@router.post(
    "/",
    response_model=ComplaintResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new complaint",
)
async def create_complaint(request: CreateComplaintRequest):
    """Create a new complaint from processed voice input.  The transcription is
    analysed to determine category and routed to the appropriate department."""
    text_input = (request.transcription or request.description or "").strip()
    lang = request.language or request.original_language or "en"
    logger.info("Creating complaint for user_id=%s, language=%s", request.user_id, lang)

    if not text_input:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Transcription or description text must not be empty.",
        )

    try:
        db = get_database()

        # Analyse the transcription to extract complaint details
        analysis = await analyze_complaint(text_input, lang)
        category = request.category or analysis.get("category", "public_grievance")
        priority = request.priority or analysis.get("priority", "medium")

        # Route to the right department
        department_info = await route_to_department(category, priority, request.location)
        ticket_number = department_info.get("ticket_number") or generate_ticket_number()

        now = datetime.now(timezone.utc)
        cid = str(uuid.uuid4())
        complaint_doc = {
            "id": cid,
            "user_id": request.user_id,
            "description": analysis.get("summary", text_input),
            "original_transcription": text_input,
            "original_language": lang,
            "category": category,
            "status": "submitted",
            "priority": priority,
            "ticket_number": ticket_number,
            "department": department_info.get("department", "Public Grievance Cell"),
            "extracted_fields": request.extracted_fields or analysis.get("extracted_fields", {}),
            "location": request.location,
            "created_at": now.isoformat(),
            "updated_at": now.isoformat(),
        }

        store.save_complaint(complaint_doc)

        if db is not None:
            try:
                mongo_doc = {**complaint_doc, "created_at": now, "updated_at": now}
                result = await db.complaints.insert_one(mongo_doc)
                complaint_doc["id"] = str(result.inserted_id)
            except Exception as db_err:
                logger.warning("Mongo insert skipped: %s", db_err)

        logger.info("Complaint created: id=%s, ticket=%s", complaint_doc["id"], ticket_number)

        return ComplaintResponse(
            id=complaint_doc["id"],
            user_id=complaint_doc["user_id"],
            description=complaint_doc["description"],
            category=complaint_doc["category"],
            status=complaint_doc["status"],
            ticket_number=complaint_doc["ticket_number"],
            department=complaint_doc.get("department"),
            created_at=now,
            updated_at=now,
        )
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Error creating complaint")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create complaint: {str(exc)}",
        )


@router.get(
    "/{complaint_id}",
    response_model=ComplaintResponse,
    summary="Get complaint details",
)
async def get_complaint(complaint_id: str):
    """Retrieve the full details of a complaint by its ID."""
    logger.info("Fetching complaint: id=%s", complaint_id)

    try:
        db = await get_database()
        complaint = await db.complaints.find_one({"_id": ObjectId(complaint_id)})

        if not complaint:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Complaint {complaint_id} not found.",
            )

        return ComplaintResponse(
            id=str(complaint["_id"]),
            user_id=complaint["user_id"],
            description=complaint["description"],
            category=complaint["category"],
            status=complaint["status"],
            ticket_number=complaint["ticket_number"],
            department=complaint.get("department"),
            created_at=complaint["created_at"],
            updated_at=complaint["updated_at"],
        )
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Error fetching complaint %s", complaint_id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch complaint: {str(exc)}",
        )


@router.get(
    "/user/{user_id}",
    response_model=List[ComplaintResponse],
    summary="List complaints by user",
)
async def list_user_complaints(user_id: str):
    """Return all complaints filed by a given user."""
    logger.info("Listing complaints for user_id=%s", user_id)

    try:
        db = await get_database()
        cursor = db.complaints.find({"user_id": user_id}).sort("created_at", -1)
        complaints = await cursor.to_list(length=100)

        return [
            ComplaintResponse(
                id=str(c["_id"]),
                user_id=c["user_id"],
                description=c["description"],
                category=c["category"],
                status=c["status"],
                ticket_number=c["ticket_number"],
                department=c.get("department"),
                created_at=c["created_at"],
                updated_at=c["updated_at"],
            )
            for c in complaints
        ]
    except Exception as exc:
        logger.exception("Error listing complaints for user %s", user_id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list complaints: {str(exc)}",
        )


@router.put(
    "/{complaint_id}/status",
    response_model=ComplaintResponse,
    summary="Update complaint status",
)
async def update_complaint_status(complaint_id: str, request: StatusUpdateRequest):
    """Update the status of an existing complaint (e.g. submitted → in_progress → resolved)."""
    logger.info("Updating status for complaint=%s to %s", complaint_id, request.status)

    valid_statuses = {"submitted", "in_progress", "under_review", "resolved", "rejected", "escalated"}
    if request.status not in valid_statuses:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid status. Must be one of: {', '.join(sorted(valid_statuses))}",
        )

    try:
        db = await get_database()

        update_fields = {
            "status": request.status,
            "updated_at": datetime.now(timezone.utc),
        }
        if request.remarks:
            update_fields["remarks"] = request.remarks

        result = await db.complaints.find_one_and_update(
            {"_id": ObjectId(complaint_id)},
            {"$set": update_fields},
            return_document=True,
        )

        if not result:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Complaint {complaint_id} not found.",
            )

        logger.info("Complaint %s status updated to %s", complaint_id, request.status)

        return ComplaintResponse(
            id=str(result["_id"]),
            user_id=result["user_id"],
            description=result["description"],
            category=result["category"],
            status=result["status"],
            ticket_number=result["ticket_number"],
            department=result.get("department"),
            created_at=result["created_at"],
            updated_at=result["updated_at"],
        )
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Error updating complaint %s", complaint_id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update complaint status: {str(exc)}",
        )


@router.get(
    "/track/{ticket_number}",
    response_model=ComplaintResponse,
    summary="Track complaint by ticket number",
)
async def track_complaint(ticket_number: str):
    """Look up a complaint using its human-readable ticket number."""
    logger.info("Tracking complaint by ticket_number=%s", ticket_number)

    try:
        # Check in-memory store first
        local = store.get_complaint_by_ticket(ticket_number)
        if local:
            return ComplaintResponse(
                id=local["id"],
                user_id=local.get("user_id", "guest"),
                description=local["description"],
                category=local["category"],
                status=local["status"],
                ticket_number=local["ticket_number"],
                department=local.get("department"),
                created_at=local["created_at"],
                updated_at=local["updated_at"],
            )

        db = get_database()
        complaint = await db.complaints.find_one({"ticket_number": ticket_number}) if db is not None else None

        if not complaint:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"No complaint found for ticket number {ticket_number}.",
            )

        return ComplaintResponse(
            id=str(complaint["_id"]),
            user_id=complaint["user_id"],
            description=complaint["description"],
            category=complaint["category"],
            status=complaint["status"],
            ticket_number=complaint["ticket_number"],
            department=complaint.get("department"),
            created_at=complaint["created_at"],
            updated_at=complaint["updated_at"],
        )
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Error tracking ticket %s", ticket_number)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to track complaint: {str(exc)}",
        )


@router.get(
    "/{ticket_or_id}/pdf",
    summary="Download pre-filled PDF complaint form",
)
async def download_complaint_pdf(ticket_or_id: str):
    """Generate and return a downloadable official PDF form for the complaint."""
    complaint = store.get_complaint_by_ticket(ticket_or_id) or store.get_complaint_by_id(ticket_or_id)
    if not complaint:
        complaint = {
            "ticket_number": ticket_or_id,
            "category": "public_grievance",
            "department": "Public Grievance Cell",
            "description": "Civic grievance registered via Voice Assistant",
            "status": "submitted",
            "priority": "medium",
            "extracted_fields": {},
        }
    pdf_dir = os.path.join(settings.UPLOAD_DIR, "forms")
    filepath = generate_complaint_pdf(complaint, pdf_dir)
    return FileResponse(
        filepath,
        media_type="application/pdf",
        filename=os.path.basename(filepath),
    )


@router.post(
    "/{complaint_id}/form",
    status_code=status.HTTP_200_OK,
    summary="Generate auto-filled form for a complaint",
)
async def generate_complaint_form(complaint_id: str, request: FormGenerationRequest):
    """Generate an auto-filled government form for the given complaint."""
    logger.info("Generating form for complaint=%s, language=%s", complaint_id, request.language)

    try:
        db = await get_database()
        complaint = await db.complaints.find_one({"_id": ObjectId(complaint_id)})

        if not complaint:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Complaint {complaint_id} not found.",
            )

        # Fetch the user for form population
        user = await db.users.find_one({"_id": ObjectId(complaint["user_id"])})

        form_data = await generate_form(
            complaint=complaint,
            user=user,
            language=request.language,
        )

        logger.info("Form generated for complaint %s", complaint_id)

        return {
            "complaint_id": complaint_id,
            "ticket_number": complaint["ticket_number"],
            "form": form_data,
        }
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Error generating form for complaint %s", complaint_id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate form: {str(exc)}",
        )
