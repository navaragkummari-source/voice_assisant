"""
Seed data for government departments used by the
AI-Powered Multilingual Voice Civic Assistant.

Run this module directly to populate the departments collection:
    python -m backend.app.models.seed_data
"""

import asyncio
from backend.app.models.schemas import Department
from backend.app.models.database import (
    connect_to_mongo,
    close_mongo_connection,
    get_departments_collection,
)

# ═══════════════════════════════════════════════════════════════════════════
# Department seed records
# ═══════════════════════════════════════════════════════════════════════════

DEPARTMENTS: list[dict] = [
    {
        "_id": "dept-pension",
        "name": "Pension Department",
        "code": "PENSION",
        "services": [
            "Old Age Pension (IGNOAPS)",
            "Widow Pension (IGNWPS)",
            "Disability Pension (IGNDPS)",
            "Family Pension",
            "Pension Status Enquiry",
            "Pension Transfer Request",
            "Life Certificate Submission",
        ],
        "contact_email": "pension@gov.in",
        "contact_phone": "+911800110001",
        "description": (
            "Handles all pension-related services including old-age, widow, "
            "disability, and family pensions under central and state schemes. "
            "Processes new applications, renewals, and status enquiries."
        ),
    },
    {
        "_id": "dept-ration",
        "name": "Food & Civil Supplies Department",
        "code": "RATION",
        "services": [
            "New Ration Card Application",
            "Ration Card Renewal",
            "Name Addition / Deletion",
            "Fair Price Shop Complaint",
            "BPL / AAY Card Issuance",
            "Ration Card Address Update",
            "Duplicate Ration Card",
        ],
        "contact_email": "civilsupplies@gov.in",
        "contact_phone": "+911800110002",
        "description": (
            "Responsible for the Public Distribution System (PDS), issuance "
            "and management of ration cards, monitoring fair price shops, and "
            "ensuring food security under the National Food Security Act."
        ),
    },
    {
        "_id": "dept-health",
        "name": "Health & Family Welfare Department",
        "code": "HEALTH",
        "services": [
            "Ayushman Bharat – PM-JAY Card",
            "Hospital Complaint",
            "Ambulance Request (108 / 102)",
            "Vaccination Schedule",
            "Medical Certificate Request",
            "Public Health Complaint",
            "Telemedicine Consultation",
        ],
        "contact_email": "health@gov.in",
        "contact_phone": "+911800110003",
        "description": (
            "Oversees public healthcare delivery, government hospitals, "
            "primary health centres, Ayushman Bharat scheme, immunisation "
            "drives, and epidemic preparedness across the state."
        ),
    },
    {
        "_id": "dept-water-electricity",
        "name": "Water & Electricity Board",
        "code": "WATER_ELEC",
        "services": [
            "New Water Connection",
            "Water Supply Complaint",
            "New Electricity Connection",
            "Power Outage Report",
            "Bill Dispute / Correction",
            "Meter Replacement Request",
            "Street Light Complaint",
        ],
        "contact_email": "utilities@gov.in",
        "contact_phone": "+911800110004",
        "description": (
            "Manages municipal water supply, sewage, electricity distribution, "
            "street-lighting, and utility billing. Addresses outage reports, "
            "new connections, and billing disputes."
        ),
    },
    {
        "_id": "dept-revenue",
        "name": "Revenue Department – Property Tax Division",
        "code": "PROP_TAX",
        "services": [
            "Property Tax Assessment",
            "Property Tax Payment",
            "Mutation / Name Transfer",
            "Encumbrance Certificate",
            "Land Records / Pahani",
            "Property Tax Exemption Application",
            "Survey & Boundaries Dispute",
        ],
        "contact_email": "revenue@gov.in",
        "contact_phone": "+911800110005",
        "description": (
            "Handles property tax assessments, collections, land revenue "
            "records, mutation of property titles, issuance of encumbrance "
            "certificates, and resolution of land boundary disputes."
        ),
    },
    {
        "_id": "dept-social-welfare",
        "name": "Social Welfare Department – Government Schemes",
        "code": "SCHEMES",
        "services": [
            "PM Awas Yojana (Housing)",
            "PM Kisan Samman Nidhi",
            "Ujjwala Yojana (LPG)",
            "Scholarship Schemes",
            "Skill Development Programs",
            "SC / ST / OBC Welfare Schemes",
            "Scheme Eligibility Check",
        ],
        "contact_email": "socialwelfare@gov.in",
        "contact_phone": "+911800110006",
        "description": (
            "Administers central and state government welfare schemes "
            "covering housing, agriculture support, LPG subsidies, "
            "scholarships, skill development, and social-justice benefits "
            "for SC / ST / OBC communities."
        ),
    },
    {
        "_id": "dept-grievance",
        "name": "Public Grievance Redressal Cell",
        "code": "GRIEVANCE",
        "services": [
            "General Public Grievance",
            "Anti-Corruption Complaint",
            "RTI Filing Assistance",
            "Service Delivery Complaint",
            "Escalation of Pending Complaints",
            "Feedback & Suggestions",
            "Whistleblower Protection",
        ],
        "contact_email": "grievance@gov.in",
        "contact_phone": "+911800110007",
        "description": (
            "Central nodal cell for receiving, tracking, and resolving "
            "public grievances against government offices. Coordinates with "
            "CPGRAMS (Centralised Public Grievance Redress and Monitoring "
            "System) and ensures time-bound resolution."
        ),
    },
]


# ═══════════════════════════════════════════════════════════════════════════
# Seeder
# ═══════════════════════════════════════════════════════════════════════════

async def seed_departments() -> None:
    """Upsert seed departments into the database."""
    collection = get_departments_collection()

    for dept_data in DEPARTMENTS:
        # Validate through Pydantic
        dept = Department.model_validate(dept_data)
        await collection.update_one(
            {"_id": dept.id},
            {"$set": dept.model_dump(by_alias=True)},
            upsert=True,
        )
        print(f"  ✔  {dept.name} ({dept.code})")

    print(f"\n🌱  Seeded {len(DEPARTMENTS)} departments.")


async def main() -> None:
    await connect_to_mongo()
    try:
        await seed_departments()
    finally:
        await close_mongo_connection()


if __name__ == "__main__":
    asyncio.run(main())
