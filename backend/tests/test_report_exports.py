import csv
import io

from backend.app.exports.report_exports import to_csv, to_pdf


def test_csv_export_includes_meeting_prep_and_suggested_responses() -> None:
    report = {
        "company_name": "Example Corp",
        "claims": [
            {
                "field": "industry",
                "value": "Software",
                "source_url": "https://example.com",
                "evidence": "software",
                "confidence": "Verified",
            }
        ],
        "meeting_questions": ["How do you measure success?"],
        "objections": ["We already have a process."],
        "objection_responses": ["Ask which outcomes the process achieves."],
    }

    rows = list(csv.DictReader(io.StringIO(to_csv(report).decode("utf-8"))))

    assert rows[0]["field"] == "industry"
    assert rows[1]["field"] == "meeting_question"
    assert rows[1]["value"] == "How do you measure success?"
    assert rows[2]["field"] == "objection"
    assert rows[2]["suggested_response"] == "Ask which outcomes the process achieves."


def test_pdf_export_returns_a_pdf_document() -> None:
    content = to_pdf(
        {
            "company_name": "Example Corp",
            "claims": [],
            "meeting_questions": ["What matters most?"],
            "objections": ["We have a solution."],
            "objection_responses": ["Explore current results."],
        }
    )

    assert content.startswith(b"%PDF")
