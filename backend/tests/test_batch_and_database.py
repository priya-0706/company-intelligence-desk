from datetime import datetime

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from backend.app.agents.batch_agent import BatchResearchAgent
from backend.app.db.database import Base, ResearchRepository, User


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


def test_repository_saves_batch_report_dict() -> None:
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    record = {
        "id": "batch-report",
        "company_name": "Example Co",
        "created_at": datetime(2026, 1, 1).isoformat(),
    }

    with Session(engine) as session:
        repository = ResearchRepository(session)
        assert repository.save(record) == "batch-report"
        assert repository.get("batch-report") == record
        assert repository.stats() == {"total": 1, "unique_companies": 1}


def test_repository_scopes_records_to_their_owner() -> None:
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        session.add_all(
            [
                User(id="user-one", full_name="User One", email="one@example.com", password_hash="hash"),
                User(id="user-two", full_name="User Two", email="two@example.com", password_hash="hash"),
            ]
        )
        session.commit()
        repository = ResearchRepository(session)
        record = {
            "id": "owned-report",
            "company_name": "Private Example",
            "created_at": datetime(2026, 1, 1).isoformat(),
        }
        repository.save(record, owner_id="user-one")

        assert repository.get("owned-report", owner_id="user-two") is None
        assert repository.search(owner_id="user-two") == []
        assert repository.stats(owner_id="user-two") == {
            "total": 0,
            "unique_companies": 0,
        }
