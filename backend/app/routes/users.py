"""User management routes for the AI-Powered Multilingual Voice Civic Assistant."""

import logging
from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel
from typing import Optional
from bson import ObjectId

from app.models.database import get_database
from app.models.schemas import User

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/users", tags=["Users"])


class RegisterUserRequest(BaseModel):
    name: str
    phone: str
    language: Optional[str] = "en"


class LanguageUpdateRequest(BaseModel):
    language: str


class UserResponse(BaseModel):
    id: str
    name: str
    phone: str
    language: str
    created_at: datetime

    class Config:
        from_attributes = True


SUPPORTED_LANGUAGES = {
    "en", "hi", "bn", "te", "ta", "mr", "gu", "kn", "ml", "pa", "or", "ur",
}


@router.post(
    "/",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user",
)
async def register_user(request: RegisterUserRequest):
    """Register a new user with minimal information: name, phone, and preferred
    language."""
    logger.info("Registering user: name=%s, phone=%s, language=%s", request.name, request.phone, request.language)

    if not request.name.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Name must not be empty.",
        )

    if not request.phone.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Phone number must not be empty.",
        )

    try:
        db = await get_database()

        # Check for duplicate phone
        existing = await db.users.find_one({"phone": request.phone})
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A user with this phone number already exists.",
            )

        user_doc = {
            "name": request.name.strip(),
            "phone": request.phone.strip(),
            "language": request.language,
            "created_at": datetime.now(timezone.utc),
        }

        result = await db.users.insert_one(user_doc)
        user_doc["id"] = str(result.inserted_id)

        logger.info("User registered: id=%s", user_doc["id"])

        return UserResponse(
            id=user_doc["id"],
            name=user_doc["name"],
            phone=user_doc["phone"],
            language=user_doc["language"],
            created_at=user_doc["created_at"],
        )
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Error registering user")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to register user: {str(exc)}",
        )


@router.get(
    "/{user_id}",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
    summary="Get user profile",
)
async def get_user(user_id: str):
    """Retrieve a user's profile by their ID."""
    logger.info("Fetching user: id=%s", user_id)

    try:
        db = await get_database()
        user = await db.users.find_one({"_id": ObjectId(user_id)})

        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"User {user_id} not found.",
            )

        return UserResponse(
            id=str(user["_id"]),
            name=user["name"],
            phone=user["phone"],
            language=user.get("language", "en"),
            created_at=user["created_at"],
        )
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Error fetching user %s", user_id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch user: {str(exc)}",
        )


@router.put(
    "/{user_id}/language",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
    summary="Update preferred language",
)
async def update_user_language(user_id: str, request: LanguageUpdateRequest):
    """Update the preferred language for a user."""
    logger.info("Updating language for user=%s to %s", user_id, request.language)

    if request.language not in SUPPORTED_LANGUAGES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported language '{request.language}'. Supported: {', '.join(sorted(SUPPORTED_LANGUAGES))}",
        )

    try:
        db = await get_database()

        result = await db.users.find_one_and_update(
            {"_id": ObjectId(user_id)},
            {"$set": {"language": request.language}},
            return_document=True,
        )

        if not result:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"User {user_id} not found.",
            )

        logger.info("Language updated for user %s to %s", user_id, request.language)

        return UserResponse(
            id=str(result["_id"]),
            name=result["name"],
            phone=result["phone"],
            language=result["language"],
            created_at=result["created_at"],
        )
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Error updating language for user %s", user_id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update language: {str(exc)}",
        )
