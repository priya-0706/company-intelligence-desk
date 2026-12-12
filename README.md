# Autonomous Company Research & Qualification Agent

A beginner-friendly Python and Streamlit application for researching and qualifying companies with citation-aware claims.

## Features

- Tavily web search and BeautifulSoup retrieval
- Gemini LLM analysis behind a provider interface
- Citation validation for every fact
- SQLite history with SQLAlchemy
- PDF, CSV, and JSON exports
- Streamlit dashboard and batch research
- WhatsApp Cloud API sender with a clearly labelled simulator
- FastAPI WhatsApp webhook

## Setup

1. Install Python 3.11 or newer.
2. Create a virtual environment:

   ```powershell
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. Copy the environment template:

   ```powershell
   copy .env.example .env
   ```

4. Add API keys to `.env` when available.

## Run

```powershell
streamlit run app.py
```

Open `http://localhost:8501`.

Optional WhatsApp webhook:

```powershell
uvicorn app.api.whatsapp_webhook:app --port 8000
```

Tests:

```powershell
pytest
```

## External API status

The project does not include API keys. Gemini and Tavily integrations are implemented but require keys and are not tested live. Without keys, unavailable facts are returned as `Not found`.

WhatsApp uses the simulator unless both the access token and phone number ID are configured. Simulator messages are never reported as sent.

## Requirements checklist

| Requirement | Implementation | Tests |
|---|---|---|
| Claim schema | `app/models/schemas.py` | `tests/test_models_and_validation.py` |
| SQLite repository | `app/db/database.py` | `tests/test_batch_and_database.py` |
| Search, scraping, LLM | `app/services/` | Mocked where external |
| Citation validation | `app/services/citation_validator.py` | `tests/test_models_and_validation.py` |
| Research orchestration | `app/agents/` | Batch test |
| PDF/CSV/JSON exports | `app/exports/report_exports.py` | Add live export test when needed |
| Streamlit UI | `app.py` | Manual run |
| Batch limit | `app/agents/batch_agent.py` | `tests/test_batch_and_database.py` |
| WhatsApp | `app/services/whatsapp.py`, `app/api/whatsapp_webhook.py` | `tests/test_whatsapp.py` |
