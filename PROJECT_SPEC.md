# Autonomous Company Research & Qualification Agent

Build a beginner-friendly Python application that researches and qualifies companies.

## Required features
- Research companies by name using Tavily web search, BeautifulSoup page retrieval, and Gemini.
- Represent every fact as a Claim with `source_url`, evidence, confidence (`Verified`, `Inferred`, or `Not found`), and optional metadata.
- Use SQLite and SQLAlchemy for persistent research history.
- Validate citations against retrieved pages; reject invented URLs and facts.
- Identify company profile, B2B/B2C/Both classification, competitors, and likely decision-makers.
- Produce exactly 3 meeting-preparation questions and 2 objections.
- Export reports to PDF, CSV, and JSON.
- Provide a Streamlit dashboard, company research, batch research, history, and WhatsApp pages.
- Accept at most 5 unique companies in a CSV batch; continue after individual failures.
- Provide a WhatsApp Cloud API sender and FastAPI webhook.
- Verify WhatsApp webhooks with verify token and `X-Hub-Signature-256`.
- Clearly label simulator messages; never report simulated messages as sent.
- Mock external APIs in tests and test unavailable information behavior.

