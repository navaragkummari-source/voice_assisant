"""Department management and routing routes for the AI-Powered Multilingual Voice Civic Assistant."""

import logging
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel
from typing import Optional, List
from bson import ObjectId

from app.models.database import get_database
from app.models.schemas import Department
from app.services import route_to_department

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/departments", tags=["Departments"])


class DepartmentResponse(BaseModel):
    id: str
    name: str
    description: Optional[str] = None
    categories: List[str] = []
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None
    head_office: Optional[str] = None

    class Config:
        from_attributes = True


class RouteRequest(BaseModel):
    category: str
    description: Optional[str] = None
    location: Optional[str] = None


class RouteResponse(BaseModel):
    department_id: str
    department_name: str
    confidence: Optional[float] = None
    reason: Optional[str] = None


@router.get(
    "/",
    response_model=List[DepartmentResponse],
    status_code=status.HTTP_200_OK,
    summary="List all departments",
)
async def list_departments():
    """Return every registered government department."""
    logger.info("Listing all departments")

    try:
        db = await get_database()
        cursor = db.departments.find().sort("name", 1)
        departments = await cursor.to_list(length=500)

        return [
            DepartmentResponse(
                id=str(d["_id"]),
                name=d["name"],
                description=d.get("description"),
                categories=d.get("categories", []),
                contact_email=d.get("contact_email"),
                contact_phone=d.get("contact_phone"),
                head_office=d.get("head_office"),
            )
            for d in departments
        ]
    except Exception as exc:
        logger.exception("Error listing departments")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list departments: {str(exc)}",
        )


@router.get(
    "/{dept_id}",
    response_model=DepartmentResponse,
    status_code=status.HTTP_200_OK,
    summary="Get department details",
)
async def get_department(dept_id: str):
    """Get full details of a single department by its ID."""
    logger.info("Fetching department: id=%s", dept_id)

    try:
        db = await get_database()
        department = await db.departments.find_one({"_id": ObjectId(dept_id)})

        if not department:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Department {dept_id} not found.",
            )

        return DepartmentResponse(
            id=str(department["_id"]),
            name=department["name"],
            description=department.get("description"),
            categories=department.get("categories", []),
            contact_email=department.get("contact_email"),
            contact_phone=department.get("contact_phone"),
            head_office=department.get("head_office"),
        )
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Error fetching department %s", dept_id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch department: {str(exc)}",
        )


@router.post(
    "/route",
    response_model=RouteResponse,
    status_code=status.HTTP_200_OK,
    summary="Auto-route complaint to department",
)
async def route_complaint(request: RouteRequest):
    """Given a complaint category (and optional description / location), determine
    the most appropriate government department to handle it."""
    logger.info("Routing complaint: category=%s", request.category)

    if not request.category.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Category must not be empty.",
        )

    try:
        result = await route_to_department(
            request.category,
            description=request.description,
            location=request.location,
        )

        logger.info(
            "Routed to department: id=%s, name=%s, confidence=%s",
            result.get("department_id"),
            result.get("department_name"),
            result.get("confidence"),
        )

        return RouteResponse(
            department_id=result["department_id"],
            department_name=result["department_name"],
            confidence=result.get("confidence"),
            reason=result.get("reason"),
        )
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Error routing complaint")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to route complaint: {str(exc)}",
        )
