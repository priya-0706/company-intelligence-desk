"""Batch research with CSV validation and failure isolation."""

import csv
import io


class BatchResearchAgent:
    def validate_csv(self, csv_text: str) -> list[str]:
        reader = csv.DictReader(io.StringIO(csv_text))
        if not reader.fieldnames or "company_name" not in [name.strip() for name in reader.fieldnames]:
            raise ValueError("CSV must contain a company_name column")

        names: list[str] = []
        seen: set[str] = set()
        for row in reader:
            name = (row.get("company_name") or "").strip()
            if name and name.lower() not in seen:
                seen.add(name.lower())
                names.append(name)
        if len(names) > 5:
            raise ValueError("A maximum of 5 unique companies is allowed")
        if not names:
            raise ValueError("CSV contains no company names")
        return names

    def run(self, csv_text: str, researcher) -> tuple[list[dict], list[dict]]:
        names = self.validate_csv(csv_text)
        successful = []
        failed = []
        for name in names:
            try:
                report = researcher.research(name)
                successful.append(report.as_dict())
            except Exception as exc:
                failed.append({"company_name": name, "error": str(exc)})
        return successful, failed
