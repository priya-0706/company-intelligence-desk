FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY backend/requirements.txt backend/requirements.txt
RUN python -m pip install --no-cache-dir -r backend/requirements.txt

COPY backend/config.py backend/config.py
COPY backend/app backend/app

EXPOSE 8000

CMD ["sh", "-c", "python -m uvicorn backend.app.api.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
