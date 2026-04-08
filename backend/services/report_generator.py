"""
report_generator.py  –  backend/services/report_generator.py

Reads the structured report dict (built by json_report_builder.py)
and produces a professional Google Meet / Zoom-style PDF using ReportLab.

PUBLIC API:
    generate_meeting_report(report: dict, output_dir="reports") -> str
        Returns the path to the saved PDF.
"""



from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
import os

REPORTS_DIR = "reports"
os.makedirs(REPORTS_DIR, exist_ok=True)


def create_pdf_report(meeting_json: dict, file_name: str):
    file_path = os.path.join(REPORTS_DIR, f"{file_name}.pdf")

    doc = SimpleDocTemplate(file_path)
    styles = getSampleStyleSheet()
    elements = []

    header = meeting_json.get("header", {})
    agenda = meeting_json.get("agenda", {})
    discussion = meeting_json.get("discussion", {})
    challenges = meeting_json.get("challenges", {})
    next_steps = meeting_json.get("next_steps", {})

    # ---------------- TITLE ----------------
    elements.append(Paragraph(
        f"<b>Summary Report: {header.get('meeting_title', '')}</b>",
        styles["Title"]
    ))
    elements.append(Spacer(1, 20))

    # ---------------- 1. HEADER ----------------
    elements.append(Paragraph("<b>1. Header Information</b>", styles["Heading2"]))
    elements.append(Paragraph(f"Title: {header.get('meeting_title')}", styles["Normal"]))
    elements.append(Paragraph(f"Date & Time: {header.get('date_time')}", styles["Normal"]))
    elements.append(Paragraph(f"Location: {header.get('location')}", styles["Normal"]))
    elements.append(Paragraph(f"Attendees: {', '.join(header.get('attendees', []))}", styles["Normal"]))
    elements.append(Spacer(1, 12))

    # ---------------- 2. AGENDA ----------------
    elements.append(Paragraph("<b>2. Objectives & Agenda</b>", styles["Heading2"]))
    elements.append(Paragraph(f"Purpose: {agenda.get('purpose')}", styles["Normal"]))
    elements.append(Paragraph("<b>Agenda Items:</b>", styles["Normal"]))

    for item in agenda.get("items", []):
        elements.append(Paragraph(f"• {item}", styles["Normal"]))
    elements.append(Spacer(1, 12))

    # ---------------- 3. DISCUSSION ----------------
    elements.append(Paragraph("<b>3. Discussion Summary</b>", styles["Heading2"]))

    for point in discussion.get("key_points", []):
        elements.append(Paragraph(f"• {point}", styles["Normal"]))
    elements.append(Spacer(1, 12))

    # ---------------- 4. HIGHLIGHTED ----------------
    elements.append(Paragraph("<b>4. Highlighted Points (Key Takeaways)</b>", styles["Heading2"]))

    for point in discussion.get("highlighted_points", []):
        elements.append(Paragraph(f"• {point}", styles["Normal"]))
    elements.append(Spacer(1, 12))

    # ---------------- 5. CHALLENGES ----------------
    elements.append(Paragraph("<b>5. Deadlocks & Challenges</b>", styles["Heading2"]))

    for d in challenges.get("deadlocks", []):
        elements.append(Paragraph(f"• {d}", styles["Normal"]))

    for r in challenges.get("roadblocks", []):
        elements.append(Paragraph(f"• {r}", styles["Normal"]))
    elements.append(Spacer(1, 12))

    # ---------------- 6. ACTION ITEMS (TABLE) ----------------
    elements.append(Paragraph("<b>6. Action Items</b>", styles["Heading2"]))

    table_data = [["Task", "Owner", "Deadline", "Status"]]

    for item in meeting_json.get("action_items", []):
        table_data.append([
            item.get("task", ""),
            item.get("owner", ""),
            item.get("deadline", ""),
            item.get("status", "")
        ])

    table = Table(table_data)

    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.grey),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 1, colors.black),
    ]))

    elements.append(table)
    elements.append(Spacer(1, 12))

    # ---------------- 7. DECISIONS ----------------
    elements.append(Paragraph("<b>7. Decisions Made</b>", styles["Heading2"]))

    decisions = meeting_json.get("decisions", [])
    if decisions:
        for d in decisions:
            elements.append(Paragraph(f"• {d}", styles["Normal"]))
    else:
        elements.append(Paragraph("[No official decisions recorded]", styles["Normal"]))

    elements.append(Spacer(1, 12))

    # ---------------- 8. NEXT STEPS ----------------
    elements.append(Paragraph("<b>8. Next Steps</b>", styles["Heading2"]))
    elements.append(Paragraph(f"Next Meeting: {next_steps.get('next_meeting')}", styles["Normal"]))
    elements.append(Paragraph(f"Adjournment: {next_steps.get('adjournment_time')}", styles["Normal"]))

    elements.append(Spacer(1, 12))

    # ---------------- TRANSCRIPT ----------------
    elements.append(Paragraph("<b>Transcript</b>", styles["Heading2"]))
    elements.append(Paragraph(meeting_json.get("transcript", ""), styles["Normal"]))

    doc.build(elements)

    return file_path













"""
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
import json
import os

REPORTS_DIR = "reports"
os.makedirs(REPORTS_DIR, exist_ok=True)

def create_pdf_report(meeting_json: dict, file_name: str):
    file_path = os.path.join(REPORTS_DIR, f"{file_name}.pdf")

    doc = SimpleDocTemplate(file_path)
    styles = getSampleStyleSheet()
    elements = []

    header = meeting_json.get("header", {})
    agenda = meeting_json.get("agenda", {})
    discussion = meeting_json.get("discussion", {})
    challenges = meeting_json.get("challenges", {})
    next_steps = meeting_json.get("next_steps", {})

    # ---------------- Title ----------------
    elements.append(Paragraph(f"<b>{header.get('meeting_title')}</b>", styles["Title"]))
    elements.append(Spacer(1, 12))

    # ---------------- Header Info ----------------
    elements.append(Paragraph("<b>Header Information</b>", styles["Heading2"]))
    elements.append(Paragraph(f"Date & Time: {header.get('date_time')}", styles["Normal"]))
    elements.append(Paragraph(f"Location: {header.get('location')}", styles["Normal"]))
    elements.append(Paragraph(f"Attendees: {', '.join(header.get('attendees', []))}", styles["Normal"]))
    elements.append(Spacer(1, 12))

    # ---------------- Agenda ----------------
    elements.append(Paragraph("<b>Objectives & Agenda</b>", styles["Heading2"]))
    elements.append(Paragraph(f"Purpose: {agenda.get('purpose')}", styles["Normal"]))
    for item in agenda.get("items", []):
        elements.append(Paragraph(f"• {item}", styles["Normal"]))
    elements.append(Spacer(1, 12))

    # ---------------- Discussion ----------------
    elements.append(Paragraph("<b>Discussion Summary</b>", styles["Heading2"]))
    for point in discussion.get("key_points", []):
        elements.append(Paragraph(f"• {point}", styles["Normal"]))

    elements.append(Paragraph("<b>Highlighted Points</b>", styles["Heading3"]))
    for point in discussion.get("highlighted_points", []):
        elements.append(Paragraph(f"• {point}", styles["Normal"]))
    elements.append(Spacer(1, 12))

    # ---------------- Challenges ----------------
    elements.append(Paragraph("<b>Deadlocks & Challenges</b>", styles["Heading2"]))
    for d in challenges.get("deadlocks", []):
        elements.append(Paragraph(f"Deadlock: {d}", styles["Normal"]))
    for r in challenges.get("roadblocks", []):
        elements.append(Paragraph(f"Roadblock: {r}", styles["Normal"]))
    elements.append(Spacer(1, 12))

    # ---------------- Action Items ----------------
    elements.append(Paragraph("<b>Action Items</b>", styles["Heading2"]))
    for item in meeting_json.get("action_items", []):
        text = f"Task: {item.get('task')} | Owner: {item.get('owner')} | Deadline: {item.get('deadline')} | Status: {item.get('status')}"
        elements.append(Paragraph(text, styles["Normal"]))
    elements.append(Spacer(1, 12))

    # ---------------- Decisions ----------------
    elements.append(Paragraph("<b>Decisions Made</b>", styles["Heading2"]))
    for d in meeting_json.get("decisions", []):
        elements.append(Paragraph(f"• {d}", styles["Normal"]))
    elements.append(Spacer(1, 12))

    # ---------------- Next Steps ----------------
    elements.append(Paragraph("<b>Next Steps</b>", styles["Heading2"]))
    elements.append(Paragraph(f"Next Meeting: {next_steps.get('next_meeting')}", styles["Normal"]))
    elements.append(Paragraph(f"Adjournment: {next_steps.get('adjournment_time')}", styles["Normal"]))
    elements.append(Spacer(1, 12))

    # ---------------- Transcript ----------------
    elements.append(Paragraph("<b>Transcript</b>", styles["Heading2"]))
    elements.append(Paragraph(meeting_json.get("transcript", ""), styles["Normal"]))

    doc.build(elements)

    return file_path"""

"""
def create_pdf_report(meeting_json: dict, file_name: str):
    file_path = os.path.join(REPORTS_DIR, f"{file_name}.pdf")

    doc = SimpleDocTemplate(file_path)
    styles = getSampleStyleSheet()

    elements = []

    # Title
    elements.append(Paragraph(f"<b>{meeting_json.get('meeting_title')}</b>", styles["Title"]))
    elements.append(Spacer(1, 12))

    # Date
    elements.append(Paragraph(f"Date: {meeting_json.get('date')}", styles["Normal"]))
    elements.append(Spacer(1, 12))

    # Summary
    elements.append(Paragraph("<b>Summary</b>", styles["Heading2"]))
    elements.append(Paragraph(meeting_json.get("summary", ""), styles["Normal"]))
    elements.append(Spacer(1, 12))

    # Key Points
    elements.append(Paragraph("<b>Key Points</b>", styles["Heading2"]))
    for point in meeting_json.get("key_points", []):
        elements.append(Paragraph(f"• {point}", styles["Normal"]))
    elements.append(Spacer(1, 12))

    # Action Items
    elements.append(Paragraph("<b>Action Items</b>", styles["Heading2"]))
    for item in meeting_json.get("action_items", []):
        text = f"Task: {item.get('task')} | Owner: {item.get('owner')} | Deadline: {item.get('deadline')}"
        elements.append(Paragraph(text, styles["Normal"]))
    elements.append(Spacer(1, 12))

    # Transcript
    elements.append(Paragraph("<b>Transcript</b>", styles["Heading2"]))
    elements.append(Paragraph(meeting_json.get("transcript", ""), styles["Normal"]))

    doc.build(elements)

    return file_path

"""

"""from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, ListFlowable
from reportlab.lib.styles import getSampleStyleSheet
import os
import uuid

REPORTS_DIR = "reports"
os.makedirs(REPORTS_DIR, exist_ok=True)

def create_meeting_report(data: dict) -> str:
    file_id = str(uuid.uuid4())
    file_path = os.path.join(REPORTS_DIR, f"{file_id}.pdf")

    doc = SimpleDocTemplate(file_path)
    styles = getSampleStyleSheet()
    elements = []

    # Title
    elements.append(Paragraph(f"<b>{data.get('meeting_title', 'Meeting Report')}</b>", styles["Title"]))
    elements.append(Spacer(1, 12))

    # Summary
    elements.append(Paragraph("<b>Summary</b>", styles["Heading2"]))
    elements.append(Paragraph(data.get("summary", ""), styles["Normal"]))
    elements.append(Spacer(1, 12))

    # Key Points
    elements.append(Paragraph("<b>Key Points</b>", styles["Heading2"]))
    elements.append(ListFlowable([
        Paragraph(point, styles["Normal"])
        for point in data.get("key_points", [])
    ]))
    elements.append(Spacer(1, 12))

    # Action Items
    elements.append(Paragraph("<b>Action Items</b>", styles["Heading2"]))
    action_items = data.get("action_items", [])

    elements.append(ListFlowable([
        Paragraph(f"{item['task']} (Owner: {item['owner']}, Deadline: {item['deadline']})", styles["Normal"])
        for item in action_items
    ]))
    elements.append(Spacer(1, 12))

    # Decisions
    elements.append(Paragraph("<b>Decisions</b>", styles["Heading2"]))
    elements.append(ListFlowable([
        Paragraph(d, styles["Normal"])
        for d in data.get("decisions", [])
    ]))
    elements.append(Spacer(1, 12))

    # Transcript
    elements.append(Paragraph("<b>Transcript</b>", styles["Heading2"]))
    elements.append(Paragraph(data.get("transcript", "")[:3000], styles["Normal"]))

    doc.build(elements)

    print(f"📄 PDF Generated: {file_path}")
    return file_path"""