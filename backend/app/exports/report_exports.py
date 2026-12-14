"""CSV, JSON, and PDF export helpers."""

import csv
import io
import json

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas


def to_json(report: dict) -> bytes:
    return json.dumps(report, ensure_ascii=False, indent=2).encode("utf-8")


def to_csv(report: dict) -> bytes:
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "field",
        "value",
        "source_url",
        "evidence",
        "confidence",
        "suggested_response",
    ])
    for claim in report.get("claims", []):
        writer.writerow([
            claim.get("field", ""),
            claim.get("value", ""),
            claim.get("source_url", "") or "",
            claim.get("evidence", ""),
            claim.get("confidence", ""),
            "",
        ])

    for question in report.get("meeting_questions", []):
        writer.writerow(["meeting_question", question, "", "", "", ""])

    responses = report.get("objection_responses", [])
    for index, objection in enumerate(report.get("objections", [])):
        response = responses[index] if index < len(responses) else ""
        writer.writerow(["objection", objection, "", "", "", response])
    return output.getvalue().encode("utf-8")


def to_pdf(report: dict) -> bytes:
    output = io.BytesIO()
    pdf = canvas.Canvas(output, pagesize=A4)
    _, height = A4
    y = height - 50
    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawString(50, y, f"Company Research: {report.get('company_name', '')}")
    y -= 30
    pdf.setFont("Helvetica", 10)

    def draw_line(value: str, font: str = "Helvetica") -> None:
        nonlocal y
        if y < 50:
            pdf.showPage()
            y = height - 50
        pdf.setFont(font, 10)
        pdf.drawString(50, y, value[:110])
        y -= 16

    for claim in report.get("claims", []):
        line = f"{claim.get('field')}: {claim.get('value')} [{claim.get('confidence')}]"
        draw_line(line)

    if report.get("meeting_questions") or report.get("objections"):
        draw_line("Meeting preparation", "Helvetica-Bold")
    for index, question in enumerate(report.get("meeting_questions", []), 1):
        draw_line(f"Question {index}: {question}")

    responses = report.get("objection_responses", [])
    for index, objection in enumerate(report.get("objections", [])):
        draw_line(f"Objection {index + 1}: {objection}")
        if index < len(responses) and responses[index]:
            draw_line(f"Suggested response: {responses[index]}")
    pdf.save()
    return output.getvalue()
