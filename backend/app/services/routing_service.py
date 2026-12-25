"""
Department Routing & Ticket Generation service.
Maps complaint categories to appropriate government departments.
"""

import random
import string
import logging
from datetime import datetime, timezone
from typing import Optional

logger = logging.getLogger(__name__)

CATEGORY_DEPARTMENT_MAP = {
    "pension": {
        "department": "Pension Department",
        "code": "PEN",
        "email": "pension.dept@gov.in",
        "phone": "1800-111-555",
        "sla_days": 15,
    },
    "ration_card": {
        "department": "Food & Civil Supplies Department",
        "code": "FCS",
        "email": "food.supply@gov.in",
        "phone": "1800-111-666",
        "sla_days": 10,
    },
    "healthcare": {
        "department": "Health & Family Welfare Department",
        "code": "HFW",
        "email": "health.dept@gov.in",
        "phone": "104",
        "sla_days": 7,
    },
    "water_electricity": {
        "department": "Water & Electricity Board",
        "code": "WEB",
        "email": "water.electricity@gov.in",
        "phone": "1800-111-777",
        "sla_days": 5,
    },
    "property_tax": {
        "department": "Municipal Revenue Department",
        "code": "MRD",
        "email": "revenue.dept@gov.in",
        "phone": "1800-111-888",
        "sla_days": 20,
    },
    "govt_schemes": {
        "department": "Social Welfare Department",
        "code": "SWD",
        "email": "social.welfare@gov.in",
        "phone": "1800-111-999",
        "sla_days": 15,
    },
    "public_grievance": {
        "department": "Public Grievance Cell",
        "code": "PGC",
        "email": "grievance.cell@gov.in",
        "phone": "181",
        "sla_days": 30,
    },
}


def generate_ticket_number() -> str:
    """Generate a unique ticket number: CIV-YYYYMMDD-XXXXX."""
    date_str = datetime.now(timezone.utc).strftime("%Y%m%d")
    random_suffix = "".join(random.choices(string.ascii_uppercase + string.digits, k=5))
    return f"CIV-{date_str}-{random_suffix}"


async def route_to_department(
    category: str, priority: str, location: Optional[str] = None
) -> dict:
    """
    Map complaint category to the appropriate government department.
    Returns department info, ticket number, and estimated resolution time.
    """
    dept_info = CATEGORY_DEPARTMENT_MAP.get(
        category, CATEGORY_DEPARTMENT_MAP["public_grievance"]
    )

    ticket_number = generate_ticket_number()

    # Adjust SLA based on priority
    sla_multiplier = {"urgent": 0.5, "high": 0.75, "medium": 1.0, "low": 1.5}
    estimated_days = int(dept_info["sla_days"] * sla_multiplier.get(priority, 1.0))

    result = {
        "ticket_number": ticket_number,
        "department": dept_info["department"],
        "department_code": dept_info["code"],
        "contact_email": dept_info["email"],
        "contact_phone": dept_info["phone"],
        "estimated_resolution_days": estimated_days,
        "priority": priority,
        "status": "submitted",
        "routed_at": datetime.now(timezone.utc).isoformat(),
    }

    if location:
        result["location"] = location

    logger.info(
        f"Routed complaint to {dept_info['department']} | Ticket: {ticket_number} | Priority: {priority}"
    )
    return result


async def update_ticket_status(
    ticket_number: str, status: str, notes: Optional[str] = None
) -> dict:
    """Update ticket status."""
    valid_statuses = ["submitted", "in_progress", "under_review", "resolved", "rejected"]
    if status not in valid_statuses:
        raise ValueError(f"Invalid status. Must be one of: {valid_statuses}")

    result = {
        "ticket_number": ticket_number,
        "status": status,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    if notes:
        result["notes"] = notes

    logger.info(f"Updated ticket {ticket_number} → {status}")
    return result


def get_department_info(category: str) -> dict:
    """Get department information for a category."""
    return CATEGORY_DEPARTMENT_MAP.get(
        category, CATEGORY_DEPARTMENT_MAP["public_grievance"]
    )

