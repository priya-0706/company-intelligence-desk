# Company Intelligence Desk

A local-first company research and qualification app. The React frontend lives in
`frontend/`; the FastAPI service, LangGraph workflow, Python dependencies, and
tests live in `backend/`. SQLite is the local database default, with PostgreSQL
available for deployment.

## What it does

- Researches one company or a CSV batch of up to five companies.
- Uses Tavily to find web sources, then retrieves those pages before analysis.
- Uses Gemini for the profile, qualification, and meeting-preparation analysis.
- Runs profile, qualification, and meeting-preparation specialists in parallel
  with LangGraph; a citation guard checks factual claims against retrieved text.
- Shows B2B/B2C/Both only when supported by cited evidence; otherwise the result
  is `Unknown`.
- Produces three discovery questions and two likely objections with suggested
  responses.
- Saves private reports and exports them as PDF, CSV, or JSON.
- Provides a WhatsApp simulator and optional Meta WhatsApp Cloud API integration.

## Requirements

- Python 3.11 or newer
- Node.js 20 or newer and npm
- A Tavily API key for live company search
- A Gemini API key for research analysis
- PostgreSQL is optional; local development uses SQLite

## Setup on Windows

Run these commands from the repository root in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend\requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
```

Edit `.env` and set both `TAVILY_API_KEY` and `GEMINI_API_KEY`. Tavily searches
the web for company sources; Gemini (`gemini-3.5-flash-lite` by default)
analyzes the retrieved evidence. Each provider has separate usage limits and
pricing.

SQLite needs no database server or password. Set a random
`JWT_SECRET_KEY` of at least 32 characters for account authentication:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Keep `.env` private. Do not commit API keys, passwords, or JWT secrets.

## Run the app

Open two PowerShell terminals at the repository root.

**Terminal 1 — backend:**

```powershell
.\.venv\Scripts\Activate.ps1
python -m uvicorn backend.app.api.main:app --reload --host 127.0.0.1 --port 8000
```

**Terminal 2 — frontend:**

```powershell
cd frontend
npm install
npm run dev
```

Open <http://127.0.0.1:5173>. Create an account on the sign-up screen. The
backend health check is at <http://127.0.0.1:8000/api/health>.

## WhatsApp setup

WhatsApp is optional. Leave `WHATSAPP_ACCESS_TOKEN` and
`WHATSAPP_PHONE_NUMBER_ID` blank to use the clearly labelled simulator; it
does not send messages.

To send real messages, create a Meta developer app, add the WhatsApp product,
and set:

- `WHATSAPP_ACCESS_TOKEN`: token issued by Meta for the WhatsApp Cloud API.
- `WHATSAPP_PHONE_NUMBER_ID`: the sender phone-number ID shown in the Meta
  WhatsApp setup (not the displayed phone number).
- `WHATSAPP_VERIFY_TOKEN`: a private string you choose and also enter in the
  webhook configuration.
- `WHATSAPP_APP_SECRET`: the app secret from Meta App Settings; used to verify
  webhook signatures.

Never paste these values into chat or commit them. To receive real webhooks,
Meta needs a publicly reachable HTTPS callback URL; a local-only address such
as `127.0.0.1` is not reachable by Meta.

## Tests and production build

Run backend tests from the repository root:

```powershell
.\.venv\Scripts\Activate.ps1
python -m pytest backend\tests -q
```

Build the frontend:

```powershell
cd frontend
npm run build
```

The test suite mocks external providers; it does not spend API quota. To run
live research, configure both API keys in `.env` and use the app's research
flow.

## Project layout

```text
backend/
  app/
    agents/       LangGraph workflow and specialist agents
    api/          FastAPI routes
    db/           SQLAlchemy models and repository
    exports/      PDF, CSV, and JSON exports
    models/       Research schemas
    services/     Gemini, Google Search, scraping, citations, WhatsApp
  tests/
  config.py
  requirements.txt
frontend/
  src/
data/             Local SQLite database (ignored by Git)
.env              Local configuration and secrets (ignored by Git)
```
