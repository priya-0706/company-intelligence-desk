"""Orchestrate web search, retrieval, analysis, and citation validation."""

from app.agents.analysis_agent import AnalysisAgent
from app.models.schemas import Claim, CompanyResearch
from app.services.citation_validator import CitationValidator
from app.services.llm import GeminiProvider
from app.services.scraper import WebScraper
from app.services.search import TavilySearchProvider


class ResearchOrchestrator:
    def __init__(
        self,
        search=None,
        scraper=None,
        llm=None,
        validator=None,
        analysis=None,
    ) -> None:
        self.search = search or TavilySearchProvider()
        self.scraper = scraper or WebScraper()
        self.llm = llm or GeminiProvider()
        self.validator = validator or CitationValidator()
        self.analysis = analysis or AnalysisAgent(self.llm)

    def research(self, company_name: str) -> CompanyResearch:
        name = company_name.strip()
        if not name:
            raise ValueError("Company name is required")

        try:
            results = self.search.search(
                f"{name} company official website about industry headquarters founded",
                max_results=5,
            )
        except RuntimeError:
            results = []

        retrieved: dict[str, str] = {}
        evidence_items: list[dict] = []
        for result in results:
            url = result.get("url", "")
            if not url:
                continue
            page = self.scraper.fetch(url)
            text = page.get("text", "")
            retrieved[url] = text
            evidence_items.append({
                "url": url,
                "title": page.get("title") or result.get("title", ""),
                "text": text,
                "snippet": result.get("content", ""),
            })

        analysis = self.analysis.analyze(name, evidence_items)
        claims: list[Claim] = []
        for field in ("summary", "industry", "headquarters", "founded", "website"):
            item = analysis.get(field, {})
            claim = Claim(
                field=field,
                value=str(item.get("value") or "Not found"),
                source_url=item.get("source_url"),
                evidence=str(item.get("evidence") or ""),
                confidence="Not found",
            )
            claims.append(self.validator.validate(claim, retrieved))

        def field_claim(field: str) -> Claim:
            return next((claim for claim in claims if claim.field == field), Claim(field=field, value="Not found"))

        competitors = []
        for item in analysis.get("competitors", []):
            if isinstance(item, dict):
                claim = Claim(
                    field="competitor",
                    value=str(item.get("value") or "Not found"),
                    source_url=item.get("source_url"),
                    evidence=str(item.get("evidence") or ""),
                )
                competitors.append(self.validator.validate(claim, retrieved))

        decision_makers = []
        for item in analysis.get("decision_makers", []):
            if isinstance(item, dict):
                claim = Claim(
                    field="decision_maker",
                    value=str(item.get("value") or "Not found"),
                    source_url=item.get("source_url"),
                    evidence=str(item.get("evidence") or ""),
                )
                decision_makers.append(self.validator.validate(claim, retrieved))

        customer_type = analysis.get("customer_type", "Unknown")
        if customer_type not in {"B2B", "B2C", "Both"}:
            customer_type = "Unknown"

        questions = list(analysis.get("meeting_questions", []))[:3]
        while len(questions) < 3:
            questions.append(f"What priorities are driving {name}'s current plans?")
        objections = list(analysis.get("objections", []))[:2]
        while len(objections) < 2:
            objections.append("Our solution may not appear to fit the current process.")

        report = CompanyResearch(
            company_name=name,
            summary=field_claim("summary"),
            industry=field_claim("industry"),
            headquarters=field_claim("headquarters"),
            founded=field_claim("founded"),
            website=field_claim("website"),
            customer_type=customer_type,
            competitors=competitors,
            decision_makers=decision_makers,
            meeting_questions=[str(item) for item in questions],
            objections=[str(item) for item in objections],
            claims=claims,
        )
        return report
