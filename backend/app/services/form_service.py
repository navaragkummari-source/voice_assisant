"""
Auto Form Generation service.
Generates pre-filled government forms from extracted complaint data.
"""

import logging
from datetime import datetime, timezone
from typing import Optional

logger = logging.getLogger(__name__)

FORM_TEMPLATES = {
    "pension": {
        "form_title": "Pension Grievance Application Form",
        "form_number": "PEN/GRV/2024",
        "department": "Pension Department",
        "fields": [
            {"name": "full_name", "label": "Full Name (as per records)", "type": "text", "required": True},
            {"name": "age", "label": "Age", "type": "number", "required": True},
            {"name": "pension_number", "label": "Pension Number / PPO Number", "type": "text", "required": True},
            {"name": "pension_type", "label": "Pension Type", "type": "select", "options": ["Old Age Pension", "Widow Pension", "Disability Pension", "Family Pension", "Government Retirement Pension"], "required": True},
            {"name": "bank_name", "label": "Bank Name", "type": "text", "required": True},
            {"name": "bank_account_number", "label": "Bank Account Number", "type": "text", "required": True},
            {"name": "ifsc_code", "label": "IFSC Code", "type": "text", "required": True},
            {"name": "aadhar_number", "label": "Aadhar Number", "type": "text", "required": True},
            {"name": "phone_number", "label": "Phone Number", "type": "tel", "required": True},
            {"name": "address", "label": "Residential Address", "type": "textarea", "required": True},
            {"name": "issue_description", "label": "Description of Issue", "type": "textarea", "required": True},
            {"name": "last_received_date", "label": "Last Pension Received Date", "type": "date", "required": False},
            {"name": "amount_pending", "label": "Amount Pending (₹)", "type": "number", "required": False},
        ],
    },
    "ration_card": {
        "form_title": "Ration Card Service Request Form",
        "form_number": "FCS/SRV/2024",
        "department": "Food & Civil Supplies Department",
        "fields": [
            {"name": "family_head_name", "label": "Family Head Name", "type": "text", "required": True},
            {"name": "ration_card_number", "label": "Ration Card Number", "type": "text", "required": True},
            {"name": "card_type", "label": "Card Type", "type": "select", "options": ["AAY (Antyodaya)", "PHH (Priority Household)", "NPHH (Non-Priority)", "BPL", "APL"], "required": True},
            {"name": "ration_shop_number", "label": "Fair Price Shop Number", "type": "text", "required": True},
            {"name": "num_family_members", "label": "Number of Family Members", "type": "number", "required": True},
            {"name": "aadhar_number", "label": "Aadhar Number", "type": "text", "required": True},
            {"name": "phone_number", "label": "Phone Number", "type": "tel", "required": True},
            {"name": "address", "label": "Address", "type": "textarea", "required": True},
            {"name": "issue_description", "label": "Issue Description", "type": "textarea", "required": True},
            {"name": "service_type", "label": "Service Required", "type": "select", "options": ["New Card", "Correction", "Addition of Member", "Deletion of Member", "Duplicate Card", "Complaint"], "required": True},
        ],
    },
    "healthcare": {
        "form_title": "Healthcare Assistance Request Form",
        "form_number": "HFW/AST/2024",
        "department": "Health & Family Welfare Department",
        "fields": [
            {"name": "patient_name", "label": "Patient Name", "type": "text", "required": True},
            {"name": "age", "label": "Age", "type": "number", "required": True},
            {"name": "gender", "label": "Gender", "type": "select", "options": ["Male", "Female", "Other"], "required": True},
            {"name": "health_card_number", "label": "Health Card / Ayushman Card Number", "type": "text", "required": False},
            {"name": "hospital_name", "label": "Hospital Name", "type": "text", "required": False},
            {"name": "condition_description", "label": "Medical Condition", "type": "textarea", "required": True},
            {"name": "treatment_required", "label": "Treatment Required", "type": "textarea", "required": True},
            {"name": "urgency_level", "label": "Urgency", "type": "select", "options": ["Routine", "Urgent", "Emergency"], "required": True},
            {"name": "phone_number", "label": "Contact Number", "type": "tel", "required": True},
            {"name": "address", "label": "Address", "type": "textarea", "required": True},
        ],
    },
    "water_electricity": {
        "form_title": "Water & Electricity Complaint Form",
        "form_number": "WEB/CMP/2024",
        "department": "Water & Electricity Board",
        "fields": [
            {"name": "consumer_number", "label": "Consumer Number", "type": "text", "required": True},
            {"name": "connection_type", "label": "Connection Type", "type": "select", "options": ["Water Supply", "Electricity - Domestic", "Electricity - Commercial", "Sewerage"], "required": True},
            {"name": "account_holder_name", "label": "Account Holder Name", "type": "text", "required": True},
            {"name": "address", "label": "Service Address", "type": "textarea", "required": True},
            {"name": "locality", "label": "Locality / Ward", "type": "text", "required": True},
            {"name": "issue_type", "label": "Issue Type", "type": "select", "options": ["No Supply", "Low Pressure", "Leakage", "Billing Issue", "Meter Fault", "New Connection", "Power Outage", "Voltage Fluctuation"], "required": True},
            {"name": "issue_description", "label": "Issue Description", "type": "textarea", "required": True},
            {"name": "duration_of_problem", "label": "Problem Duration", "type": "text", "required": False},
            {"name": "phone_number", "label": "Contact Number", "type": "tel", "required": True},
        ],
    },
    "property_tax": {
        "form_title": "Property Tax Grievance Form",
        "form_number": "MRD/TAX/2024",
        "department": "Municipal Revenue Department",
        "fields": [
            {"name": "property_id", "label": "Property Tax ID / Assessment Number", "type": "text", "required": True},
            {"name": "owner_name", "label": "Property Owner Name", "type": "text", "required": True},
            {"name": "property_address", "label": "Property Address", "type": "textarea", "required": True},
            {"name": "property_type", "label": "Property Type", "type": "select", "options": ["Residential", "Commercial", "Industrial", "Agricultural", "Vacant Land"], "required": True},
            {"name": "issue_description", "label": "Grievance Description", "type": "textarea", "required": True},
            {"name": "last_payment_date", "label": "Last Tax Payment Date", "type": "date", "required": False},
            {"name": "last_payment_amount", "label": "Last Payment Amount (₹)", "type": "number", "required": False},
            {"name": "phone_number", "label": "Contact Number", "type": "tel", "required": True},
            {"name": "aadhar_number", "label": "Aadhar Number", "type": "text", "required": True},
        ],
    },
    "govt_schemes": {
        "form_title": "Government Scheme Query / Application Form",
        "form_number": "SWD/SCH/2024",
        "department": "Social Welfare Department",
        "fields": [
            {"name": "applicant_name", "label": "Applicant Name", "type": "text", "required": True},
            {"name": "age", "label": "Age", "type": "number", "required": True},
            {"name": "aadhar_number", "label": "Aadhar Number", "type": "text", "required": True},
            {"name": "scheme_name", "label": "Scheme Name", "type": "select", "options": ["PM Kisan", "PM Awas Yojana", "Ayushman Bharat", "MGNREGA", "PM Ujjwala Yojana", "Sukanya Samriddhi", "Atal Pension Yojana", "Jan Dhan Yojana", "Other"], "required": True},
            {"name": "current_status", "label": "Current Application Status", "type": "select", "options": ["Not Applied", "Applied - Pending", "Applied - Rejected", "Receiving Benefits - Issue", "Need Information"], "required": True},
            {"name": "application_number", "label": "Application Number (if any)", "type": "text", "required": False},
            {"name": "query_description", "label": "Query / Issue Description", "type": "textarea", "required": True},
            {"name": "income_category", "label": "Income Category", "type": "select", "options": ["BPL", "APL", "EWS", "Other"], "required": False},
            {"name": "phone_number", "label": "Contact Number", "type": "tel", "required": True},
            {"name": "address", "label": "Address", "type": "textarea", "required": True},
        ],
    },
    "public_grievance": {
        "form_title": "Public Grievance Registration Form",
        "form_number": "PGC/GRV/2024",
        "department": "Public Grievance Cell",
        "fields": [
            {"name": "complainant_name", "label": "Complainant Name", "type": "text", "required": True},
            {"name": "phone_number", "label": "Phone Number", "type": "tel", "required": True},
            {"name": "email", "label": "Email (optional)", "type": "email", "required": False},
            {"name": "address", "label": "Address", "type": "textarea", "required": True},
            {"name": "grievance_type", "label": "Grievance Type", "type": "select", "options": ["Corruption", "Service Delay", "Misconduct", "Negligence", "Infrastructure", "Public Safety", "Other"], "required": True},
            {"name": "grievance_description", "label": "Detailed Description", "type": "textarea", "required": True},
            {"name": "department_concerned", "label": "Department Concerned", "type": "text", "required": False},
            {"name": "previous_complaint_ref", "label": "Previous Complaint Reference (if any)", "type": "text", "required": False},
            {"name": "supporting_documents", "label": "Supporting Documents Description", "type": "textarea", "required": False},
        ],
    },
}


async def generate_form(complaint_data: dict, category: str) -> dict:
    """
    Generate a pre-filled government form from extracted complaint data.
    Returns the form template with filled values.
    """
    template = FORM_TEMPLATES.get(category, FORM_TEMPLATES["public_grievance"])

    filled_fields = []
    for field in template["fields"]:
        field_copy = field.copy()
        # Try to match extracted data to form fields
        value = complaint_data.get(field["name"], "")
        field_copy["value"] = value
        field_copy["auto_filled"] = bool(value)
        filled_fields.append(field_copy)

    return {
        "form_title": template["form_title"],
        "form_number": template["form_number"],
        "department": template["department"],
        "fields": filled_fields,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "auto_fill_percentage": _calc_fill_percentage(filled_fields),
    }


def get_form_template(category: str) -> dict:
    """Return the blank form template for a category."""
    template = FORM_TEMPLATES.get(category, FORM_TEMPLATES["public_grievance"])
    return {
        "form_title": template["form_title"],
        "form_number": template["form_number"],
        "department": template["department"],
        "fields": template["fields"],
    }


def _calc_fill_percentage(fields: list) -> float:
    """Calculate what percentage of required fields are filled."""
    required = [f for f in fields if f.get("required")]
    if not required:
        return 100.0
    filled = [f for f in required if f.get("value")]
    return round((len(filled) / len(required)) * 100, 1)

