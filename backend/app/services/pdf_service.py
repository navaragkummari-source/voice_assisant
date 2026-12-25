"""
PDF Form Generation service using ReportLab.
Creates official-looking pre-filled civic application/complaint PDFs.
"""

import os
from datetime import datetime, timezone
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle


def generate_complaint_pdf(complaint: dict, output_dir: str) -> str:
    """Generate a pre-filled government complaint/application PDF and return its file path."""
    os.makedirs(output_dir, exist_ok=True)
    ticket = complaint.get("ticket_number", f"CIV-{datetime.now().strftime('%Y%m%d')}")
    filename = f"form_{ticket}.pdf"
    filepath = os.path.join(output_dir, filename)

    doc = SimpleDocTemplate(filepath, pagesize=A4, rightMargin=40, leftMargin=40, topMargin=40, bottomMargin=40)
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "CivicTitle", parent=styles["Heading1"], fontSize=18, textColor=colors.HexColor("#1e3a8a"), spaceAfter=6
    )
    sub_style = ParagraphStyle(
        "CivicSub", parent=styles["Normal"], fontSize=10, textColor=colors.HexColor("#475569"), spaceAfter=14
    )
    section_style = ParagraphStyle(
        "CivicSec", parent=styles["Heading2"], fontSize=13, textColor=colors.HexColor("#c2410c"), spaceBefore=12, spaceAfter=6
    )

    elements = []
    elements.append(Paragraph("GOVERNMENT CIVIC VOICE ASSISTANT", title_style))
    elements.append(Paragraph("Official Citizen Grievance / Service Application Form (Voice-Extracted)", sub_style))

    # Summary Table
    summary_data = [
        ["Ticket / Reference No.", ticket],
        ["Department", str(complaint.get("department", "Public Grievance Cell"))],
        ["Category", str(complaint.get("category", "public_grievance")).replace("_", " ").title()],
        ["Current Status", str(complaint.get("status", "submitted")).replace("_", " ").upper()],
        ["Priority", str(complaint.get("priority", "medium")).upper()],
        ["Submitted At", str(complaint.get("created_at", datetime.now(timezone.utc).isoformat()))[:19].replace("T", " ")],
    ]
    t1 = Table(summary_data, colWidths=[170, 340])
    t1.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#eff6ff")),
        ("TEXTCOLOR", (0, 0), (0, -1), colors.HexColor("#1e3a8a")),
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("GRID", (0, 0), (-1, -1), 0.75, colors.HexColor("#cbd5e1")),
        ("PADDING", (0, 0), (-1, -1), 8),
    ]))
    elements.append(t1)

    elements.append(Paragraph("Citizen Statement", section_style))
    desc = str(complaint.get("description") or complaint.get("transcription") or "Registered via Voice Civic Assistant")
    elements.append(Paragraph(desc, styles["Normal"]))

    # Extracted Form Fields
    extracted = complaint.get("extracted_fields") or {}
    if extracted:
        elements.append(Paragraph("Auto-Filled Application Details", section_style))
        field_rows = [["Field", "Value"]]
        for k, v in extracted.items():
            field_rows.append([str(k).replace("_", " ").title(), str(v) if v else "—"])
        t2 = Table(field_rows, colWidths=[170, 340])
        t2.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e3a8a")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
            ("PADDING", (0, 0), (-1, -1), 7),
        ]))
        elements.append(t2)

    elements.append(Spacer(1, 24))
    elements.append(Paragraph("Generated automatically by AI-Powered Multilingual Voice Civic Assistant.", sub_style))

    doc.build(elements)
    return filepath
