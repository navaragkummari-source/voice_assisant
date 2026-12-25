"""Emergency detection and alert routes for the AI-Powered Multilingual Voice Civic Assistant."""

import logging
from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException, status, Query
from pydantic import BaseModel
from typing import Optional, List

from app.models.database import get_database
from app.models.schemas import EmergencyAlert
from app.services import detect_emergency

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/emergency", tags=["Emergency"])


class EmergencyDetectRequest(BaseModel):
    text: str
    language: Optional[str] = "en"


class EmergencyDetectResponse(BaseModel):
    is_emergency: bool
    severity: Optional[str] = None
    category: Optional[str] = None
    recommended_action: Optional[str] = None
    helpline: Optional[str] = None


class CreateAlertRequest(BaseModel):
    user_id: str
    description: str
    category: str
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    address: Optional[str] = None
    language: Optional[str] = "en"


class AlertResponse(BaseModel):
    id: str
    user_id: str
    description: str
    category: str
    severity: str
    status: str
    location: Optional[dict] = None
    created_at: datetime

    class Config:
        from_attributes = True


class HelplineInfo(BaseModel):
    name: str
    number: str
    category: str
    description: Optional[str] = None


@router.post(
    "/detect",
    response_model=EmergencyDetectResponse,
    status_code=status.HTTP_200_OK,
    summary="Detect emergency in text",
)
async def detect_emergency_situation(request: EmergencyDetectRequest):
    """Analyse a piece of text (typically a transcription) and determine whether
    it describes an emergency situation."""
    logger.info("Emergency detection requested: language=%s, text_length=%d", request.language, len(request.text))

    if not request.text.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Text must not be empty.",
        )

    try:
        result = await detect_emergency(request.text, request.language)

        logger.info(
            "Emergency detection result: is_emergency=%s, severity=%s",
            result.get("is_emergency"),
            result.get("severity"),
        )

        return EmergencyDetectResponse(
            is_emergency=result.get("is_emergency", False),
            severity=result.get("severity"),
            category=result.get("category"),
            recommended_action=result.get("recommended_action"),
            helpline=result.get("helpline"),
        )
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Error during emergency detection")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to analyse text for emergencies: {str(exc)}",
        )


@router.post(
    "/alert",
    response_model=AlertResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create emergency alert",
)
async def create_emergency_alert(request: CreateAlertRequest):
    """Create an emergency alert with optional geolocation data.  The alert is
    persisted and can be forwarded to the relevant emergency services."""
    logger.info(
        "Creating emergency alert: user_id=%s, category=%s",
        request.user_id,
        request.category,
    )

    try:
        db = await get_database()

        # Run detection to assess severity
        detection = await detect_emergency(request.description, request.language)

        location = None
        if request.latitude is not None and request.longitude is not None:
            location = {
                "type": "Point",
                "coordinates": [request.longitude, request.latitude],
                "address": request.address,
            }

        alert_doc = {
            "user_id": request.user_id,
            "description": request.description,
            "category": request.category,
            "severity": detection.get("severity", "medium"),
            "status": "active",
            "location": location,
            "language": request.language,
            "created_at": datetime.now(timezone.utc),
        }

        result = await db.emergency_alerts.insert_one(alert_doc)
        alert_doc["id"] = str(result.inserted_id)

        logger.info("Emergency alert created: id=%s, severity=%s", alert_doc["id"], alert_doc["severity"])

        return AlertResponse(
            id=alert_doc["id"],
            user_id=alert_doc["user_id"],
            description=alert_doc["description"],
            category=alert_doc["category"],
            severity=alert_doc["severity"],
            status=alert_doc["status"],
            location=alert_doc.get("location"),
            created_at=alert_doc["created_at"],
        )
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Error creating emergency alert")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create emergency alert: {str(exc)}",
        )


@router.get(
    "/helplines",
    response_model=List[HelplineInfo],
    status_code=status.HTTP_200_OK,
    summary="Get emergency helpline numbers",
)
async def get_helplines(
    state: Optional[str] = Query(None, description="State name to filter helplines"),
    region: Optional[str] = Query(None, description="Region or district to filter helplines"),
):
    """Return emergency helpline numbers, optionally filtered by state or region."""
    logger.info("Fetching helplines: state=%s, region=%s", state, region)

    try:
        db = await get_database()

        query: dict = {}
        if state:
            query["state"] = {"$regex": state, "$options": "i"}
        if region:
            query["region"] = {"$regex": region, "$options": "i"}

        cursor = db.helplines.find(query)
        helplines = await cursor.to_list(length=200)

        # Fall back to national-level helplines if no region-specific ones found
        if not helplines and (state or region):
            logger.info("No region-specific helplines found; returning national helplines")
            cursor = db.helplines.find({"scope": "national"})
            helplines = await cursor.to_list(length=200)

        return [
            HelplineInfo(
                name=h["name"],
                number=h["number"],
                category=h["category"],
                description=h.get("description"),
            )
            for h in helplines
        ]
    except Exception as exc:
        logger.exception("Error fetching helplines")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch helplines: {str(exc)}",
        )
