# Rules for the building agent

- Make practical decisions yourself and avoid unnecessary questions.
- Create real files, install dependencies, run the app, and run tests.
- Never fabricate research data, citations, URLs, or test results.
- Never claim an integration works unless it was run; missing keys must be reported as "implemented but not tested live".
- Never hardcode API keys. Read them from `.env` and never log or print them.
- Use Python 3.11+, type hints, docstrings, logging, Pydantic models, and Windows-compatible paths.
- Keep code beginner-friendly.
- Do not move to a stage while its tests are failing.
