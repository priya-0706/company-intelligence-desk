"""Orchestrate web search, retrieval, analysis, and citation validation."""

from typing import Protocol, TypedDict

from langgraph.graph import END, START, StateGraph

from backend.app.agents.analysis_agent import AnalysisAgent
from backend.app.models.schemas import Claim, CompanyResearch
from backend.app.services.citation_validator import CitationValidator
from backend.app.services.llm import GeminiProvider, LLMProvider
from backend.app.services.scraper import WebScraper
from backend.app.services.search import GeminiGoogleSearchProvider


class SearchClient(Protocol):
    def search(self, query: str, max_results: int = 5) -> list[dict[str, str]]:
        ...


class PageRetriever(Protocol):
    def fetch(self, url: str) -> dict[str, str]:
        ...


class Specialist(Protocol):
    def analyze(
        self, company_name: str, evidence_items: list[dict[str, str]]
    ) -> dict[str, object]:
        ...


class ResearchState(TypedDict, total=False):
    company_name: str
    search_results: list[dict[str, str]]
    evidence_items: list[dict[str, str]]
    retrieved_pages: dict[str, str]
    profile_analysis: dict[str, object]
    qualification_analysis: dict[str, object]
    meeting_analysis: dict[str, object]
    report: CompanyResearch


class ResearchOrchestrator:
    def __init__(
        self,
        search: SearchClient | None = None,
        scraper: PageRetriever | None = None,
        llm: LLMProvider | None = None,
        validator: CitationValidator | None = None,
        profile_agent: Specialist | None = None,
        qualification_agent: Specialist | None = None,
        meeting_prep_agent: Specialist | None = None,
    ) -> None:
        self.search = search or GeminiGoogleSearchProvider()
        self.scraper = scraper or WebScraper()
        self.llm = llm or GeminiProvider()
        self.validator = validator or CitationValidator()
        self.profile_agent = profile_agent or AnalysisAgent(self.llm, "profile")
        self.qualification_agent = qualification_agent or AnalysisAgent(
            self.llm, "qualification"
        )
        self.meeting_prep_agent = meeting_prep_agent or AnalysisAgent(
            self.llm, "meeting_prep"
        )
        self.graph = self._build_graph()

    def research(self, company_name: str) -> CompanyResearch:
        name = company_name.strip()
        if not name:
            raise ValueError("Company name is required")

        result = self.graph.invoke({"company_name": name})
        report = result.get("report")
        if not isinstance(report, CompanyResearch):
            raise RuntimeError(
                "The LangGraph research workflow did not produce a report."
            )
        return report

    def _build_graph(self):
        graph = StateGraph(ResearchState)
        graph.add_node("web_search", self._search)
        graph.add_node("evidence_retrieval", self._retrieve)
        graph.add_node("profile_agent", self._analyze_profile)
        graph.add_node("qualification_agent", self._analyze_qualification)
        graph.add_node("meeting_prep_agent", self._analyze_meeting_prep)
        graph.add_node("citation_guard", self._validate_and_assemble)
        graph.add_edge(START, "web_search")
        graph.add_edge("web_search", "evidence_retrieval")
        graph.add_edge("evidence_retrieval", "profile_agent")
        graph.add_edge("evidence_retrieval", "qualification_agent")
        graph.add_edge("evidence_retrieval", "meeting_prep_agent")
        graph.add_edge(
            ["profile_agent", "qualification_agent", "meeting_prep_agent"],
            "citation_guard",
        )
        graph.add_edge("citation_guard", END)
        return graph.compile()

    def _search(self, state: ResearchState) -> dict[str, object]:
        name = state["company_name"]
        results = self.search.search(
            f"{name} official website products customers industry pricing "
            "leadership competitors",
            max_results=8,
        )
        return {"search_results": results}

    def _retrieve(self, state: ResearchState) -> dict[str, object]:
        retrieved: dict[str, str] = {}
        evidence_items: list[dict[str, str]] = []
        for result in state.get("search_results", []):
            url = result.get("url", "")
            if not url:
                continue
            page = self.scraper.fetch(url)
            text = page.get("text", "")
            retrieved[url] = text
            evidence_items.append(
                {
                    "url": url,
                    "title": page.get("title") or result.get("title", ""),
                    "text": text,
                    "snippet": result.get("content", ""),
                }
            )
        return {"retrieved_pages": retrieved, "evidence_items": evidence_items}

    def _analyze_profile(self, state: ResearchState) -> dict[str, object]:
        return {
            "profile_analysis": self.profile_agent.analyze(
                state["company_name"], state.get("evidence_items", [])
            )
        }

    def _analyze_qualification(self, state: ResearchState) -> dict[str, object]:
        return {
            "qualification_analysis": self.qualification_agent.analyze(
                state["company_name"], state.get("evidence_items", [])
            )
        }

    def _analyze_meeting_prep(self, state: ResearchState) -> dict[str, object]:
        return {
            "meeting_analysis": self.meeting_prep_agent.analyze(
                state["company_name"], state.get("evidence_items", [])
            )
        }

    def _make_claim(self, field: str, item: object) -> Claim:
        data: dict[str, object] = item if isinstance(item, dict) else {}
        source_url = data.get("source_url")
        return Claim(
            field=field,
            value=str(data.get("value") or "Not found"),
            source_url=source_url if isinstance(source_url, str) else None,
            evidence=str(data.get("evidence") or ""),
        )

    def _validated_claims(
        self, field: str, items: object, retrieved_pages: dict[str, str]
    ) -> list[Claim]:
        if not isinstance(items, list):
            return []
        claims: list[Claim] = []
        for item in items:
            if isinstance(item, dict):
                claims.append(
                    self.validator.validate(
                        self._make_claim(field, item), retrieved_pages
                    )
                )
        return claims

    def _validate_and_assemble(self, state: ResearchState) -> dict[str, object]:
        name = state["company_name"]
        retrieved = state.get("retrieved_pages", {})
        profile = state.get("profile_analysis", {})
        qualification = state.get("qualification_analysis", {})
        meeting = state.get("meeting_analysis", {})

        profile_claims = [
            self.validator.validate(
                self._make_claim(field, profile.get(field)), retrieved
            )
            for field in ("summary", "industry", "headquarters", "founded", "website")
        ]
        customer_type_claim = self.validator.validate(
            self._make_claim("customer_type", qualification.get("customer_type")),
            retrieved,
        )
        claims = [*profile_claims, customer_type_claim]

        customer_type = (
            customer_type_claim.value
            if customer_type_claim.confidence != "Not found"
            and customer_type_claim.value in {"B2B", "B2C", "Both"}
            else "Unknown"
        )
        competitors = self._validated_claims(
            "competitor", qualification.get("competitors"), retrieved
        )
        decision_makers = self._validated_claims(
            "decision_maker", qualification.get("decision_makers"), retrieved
        )

        raw_questions = meeting.get("meeting_questions", [])
        questions = (
            [
                question.strip()
                for question in raw_questions
                if isinstance(question, str) and question.strip()
            ][:3]
            if isinstance(raw_questions, list)
            else []
        )
        while len(questions) < 3:
            questions.append(f"What priorities are driving {name}'s current plans?")

        raw_objections = meeting.get("objections", [])
        objections: list[str] = []
        objection_responses: list[str] = []
        if isinstance(raw_objections, list):
            for item in raw_objections:
                if len(objections) == 2:
                    break
                if isinstance(item, dict):
                    objection = str(item.get("objection") or "").strip()
                    response = str(item.get("suggested_response") or "").strip()
                elif isinstance(item, str):
                    objection = item.strip()
                    response = ""
                else:
                    continue
                if objection:
                    objections.append(objection)
                    objection_responses.append(response)

        while len(objections) < 2:
            objections.append("The current process may already be working well.")
            objection_responses.append(
                "Ask which outcomes matter most and suggest a small, measurable next step."
            )
        objection_responses = [
            response
            or "Ask which outcomes matter most and suggest a small, measurable next step."
            for response in objection_responses
        ]

        report = CompanyResearch(
            company_name=name,
            summary=profile_claims[0],
            industry=profile_claims[1],
            headquarters=profile_claims[2],
            founded=profile_claims[3],
            website=profile_claims[4],
            customer_type=customer_type,
            competitors=competitors,
            decision_makers=decision_makers,
            meeting_questions=[str(item) for item in questions],
            objections=[str(item) for item in objections],
            objection_responses=objection_responses,
            claims=claims,
        )
        return {"report": report}
