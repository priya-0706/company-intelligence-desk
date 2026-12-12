from backend.app.models.schemas import Claim
from backend.app.services.citation_validator import CitationValidator


def test_unavailable_claim_is_not_found() -> None:
    claim = Claim(field="industry", value="Not found", confidence="Not found")
    validated = CitationValidator().validate(claim, {})
    assert validated.confidence == "Not found"


def test_claim_requires_retrieved_matching_evidence() -> None:
    claim = Claim(
        field="industry",
        value="Software",
        source_url="https://example.com/about",
        evidence="The company develops software",
        confidence="Inferred",
    )
    validated = CitationValidator().validate(claim, {"https://example.com/about": "Other text"})
    assert validated.confidence == "Not found"
