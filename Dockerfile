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
ENV ADMIN_PASSWORD=changeme
ENV LLM_PROVIDER=lmstudio
ENV LLM_BASE_URL=http://host.containers.internal:1234/v1
ENV LLM_MODEL=gemma-4-26b-a4b-it-heretic@q4_k_m
ENV LLM_API_KEY=

EXPOSE 8000

CMD ["uvicorn", "arxiv_morning_brew.main:app", "--host", "0.0.0.0", "--port", "8000"]
