FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends gcc && rm -rf /var/lib/apt/lists/*

# Copy project files BEFORE pip install so the editable build has the package source.
COPY pyproject.toml ./
COPY src/ ./src/
RUN pip install --no-cache-dir -e "."

ENV PYTHONPATH=/app/src
ENV DATABASE_URL=sqlite+aiosqlite:////data/arxiv_morning_brew.db
ENV ADMIN_USERNAME=admin
ENV LLM_PROVIDER=lmstudio
ENV LLM_BASE_URL=http://localhost:1234/v1
ENV LLM_MODEL=your-model-id
ENV LLM_API_KEY=

# ADMIN_PASSWORD and ADMIN_SESSION_SECRET are intentionally left unset:
# the app refuses to start with default credentials (set them in .env),
# unless DEMO_MODE=1 is used.

EXPOSE 8000

CMD ["uvicorn", "arxiv_morning_brew.main:app", "--host", "0.0.0.0", "--port", "8000"]
