from app.agents.batch_agent import BatchResearchAgent
from app.db.database import ResearchRepository


def test_batch_rejects_more_than_five_unique_companies() -> None:
    csv_text = "company_name\nA\nB\nC\nD\nE\nF\n"
    try:
        BatchResearchAgent().validate_csv(csv_text)
        assert False, "Expected validation error"
    except ValueError as exc:
        assert "5" in str(exc)


def test_batch_failure_does_not_stop_successful_research() -> None:
    class Researcher:
        def research(self, name: str):
            if name == "Bad":
                raise RuntimeError("failed")
            class Report:
                company_name = name
                def as_dict(self):
                    return {"company_name": name}
            return Report()

    successful, failed = BatchResearchAgent().run(
        "company_name\nGood\nBad\n", Researcher()
    )
    assert [item["company_name"] for item in successful] == ["Good"]
    assert failed[0]["company_name"] == "Bad"
