"""Validate claims against retrieved page content."""

from urllib.parse import urlparse

from backend.app.models.schemas import Claim


class CitationValidator:
    def validate(self, claim: Claim, retrieved_pages: dict[str, str]) -> Claim:
        if not claim.value or claim.value.lower() in {"unknown", "not available"}:
            return Claim(field=claim.field, value="Not found", confidence="Not found")

        url = claim.source_url
        if not url:
            return Claim(field=claim.field, value="Not found", confidence="Not found")

        parsed = urlparse(url)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            return Claim(field=claim.field, value="Not found", confidence="Not found")

        page_text = retrieved_pages.get(url, "")
        evidence = claim.evidence.strip()
        if not evidence or evidence not in page_text:
            return Claim(field=claim.field, value="Not found", confidence="Not found")

        if evidence == claim.value:
            confidence = "Verified"
        else:
            confidence = "Inferred"
        return Claim(
            field=claim.field,
            value=claim.value,
            source_url=url,
            evidence=evidence,
            confidence=confidence,
        )
