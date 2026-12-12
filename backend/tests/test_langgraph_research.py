from backend.app.agents.research_agent import ResearchOrchestrator


SOURCE_URL = "https://example.com/about"
PAGE_TEXT = (
    "Example Corp provides operations software to enterprise business teams. "
    "Acme Systems is listed as a market alternative. The company sells annual plans."
)


class FakeSearch:
    def search(self, query: str, max_results: int = 5) -> list[dict]:
        assert "customers" in query
        assert max_results == 8
        return [
            {
                "title": "About Example Corp",
                "url": SOURCE_URL,
                "content": "Company profile",
            }
        ]


class FakeScraper:
    def fetch(self, url: str) -> dict:
        assert url == SOURCE_URL
        return {"url": url, "title": "About Example Corp", "text": PAGE_TEXT}


class FakeAgent:
    def __init__(self, result: dict) -> None:
        self.result = result
        self.calls: list[tuple[str, list[dict]]] = []

    def analyze(self, company_name: str, evidence_items: list[dict]) -> dict:
        self.calls.append((company_name, evidence_items))
        return self.result


def _claim(value: str, evidence: str) -> dict:
    return {"value": value, "source_url": SOURCE_URL, "evidence": evidence}


def test_langgraph_runs_specialists_and_validates_their_report() -> None:
    profile_agent = FakeAgent(
        {
            "summary": _claim(
                "Operations software for enterprise teams.",
                "Example Corp provides operations software to enterprise business teams.",
            ),
            "industry": _claim(
                "Enterprise software",
                "Example Corp provides operations software to enterprise business teams.",
            ),
        }
    )
    qualification_agent = FakeAgent(
        {
            "customer_type": _claim(
                "B2B", "Example Corp provides operations software to enterprise business teams."
            ),
            "competitors": [
                _claim("Acme Systems", "Acme Systems is listed as a market alternative.")
            ],
            "decision_makers": [],
        }
    )
    meeting_agent = FakeAgent(
        {
            "meeting_questions": ["Question one", "Question two", "Question three"],
            "objections": [
                {
                    "objection": "We already have a process.",
                    "suggested_response": "Explore what outcomes the process delivers.",
                },
                {
                    "objection": "The timing is not right.",
                    "suggested_response": "Ask what would make a future review useful.",
                },
            ],
        }
    )
    researcher = ResearchOrchestrator(
        search=FakeSearch(),
        scraper=FakeScraper(),
        profile_agent=profile_agent,
        qualification_agent=qualification_agent,
        meeting_prep_agent=meeting_agent,
    )

    report = researcher.research(" Example Corp ")

    assert report.company_name == "Example Corp"
    assert report.customer_type == "B2B"
    customer_claim = next(
        claim for claim in report.claims if claim.field == "customer_type"
    )
    assert customer_claim.confidence == "Inferred"
    assert report.competitors[0].confidence == "Inferred"
    assert len(report.meeting_questions) == 3
    assert len(report.objections) == 2
    assert report.objection_responses == [
        "Explore what outcomes the process delivers.",
        "Ask what would make a future review useful.",
    ]
    assert all(
        agent.calls[0][1][0]["text"] == PAGE_TEXT
        for agent in (profile_agent, qualification_agent, meeting_agent)
    )


def test_langgraph_downgrades_unverified_customer_classification() -> None:
    qualification_agent = FakeAgent(
        {
            "customer_type": {
                "value": "B2B",
                "source_url": "https://unretrieved.example/",
                "evidence": "We sell to businesses.",
            }
        }
    )
    researcher = ResearchOrchestrator(
        search=FakeSearch(),
        scraper=FakeScraper(),
        qualification_agent=qualification_agent,
        profile_agent=FakeAgent({}),
        meeting_prep_agent=FakeAgent({}),
    )

    report = researcher.research("Example Corp")

    assert report.customer_type == "Unknown"
    customer_claim = next(
        claim for claim in report.claims if claim.field == "customer_type"
    )
    assert customer_claim.value == "Not found"
    assert customer_claim.confidence == "Not found"
    assert len(report.meeting_questions) == 3
    assert len(report.objections) == len(report.objection_responses) == 2
