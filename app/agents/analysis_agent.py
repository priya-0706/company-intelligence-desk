"""Turn retrieved evidence into a structured company profile."""

import json


class AnalysisAgent:
    def __init__(self, llm) -> None:
        self.llm = llm

    def analyze(self, company_name: str, evidence_items: list[dict]) -> dict:
        if not evidence_items:
            return self._not_found()

        prompt = (
            "Analyze only this retrieved evidence for the company named "
            f"{company_name}. Return valid JSON. Do not invent facts, names, "
            "or contacts. Every fact needs value, source_url, and evidence copied "
            "verbatim from the evidence. Fields: summary, industry, headquarters, "
            "founded, website, customer_type (B2B/B2C/Both/Unknown), competitors "
            "(array), decision_makers (array), meeting_questions (exactly 3), "
            "objections (exactly 2). Evidence:\n"
            + json.dumps(evidence_items, ensure_ascii=False)
        )
        try:
            result = self.llm.analyze(prompt)
            return result if isinstance(result, dict) else self._not_found()
        except RuntimeError:
            return self._not_found()

    @staticmethod
    def _not_found() -> dict:
        return {
            "summary": {"value": "Not found", "source_url": None, "evidence": ""},
            "industry": {"value": "Not found", "source_url": None, "evidence": ""},
            "headquarters": {"value": "Not found", "source_url": None, "evidence": ""},
            "founded": {"value": "Not found", "source_url": None, "evidence": ""},
            "website": {"value": "Not found", "source_url": None, "evidence": ""},
            "customer_type": "Unknown",
            "competitors": [],
            "decision_makers": [],
            "meeting_questions": [],
            "objections": [],
        }
