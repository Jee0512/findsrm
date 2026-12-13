FROM python:3.11-slim

ARG REQ_FILE=requirements-ci.txt
WORKDIR /app

RUN useradd --create-home --uid 1000 appuser

COPY requirements.txt requirements-ci.txt ./
RUN pip install --no-cache-dir -r "${REQ_FILE}"

COPY app ./app
COPY src ./src
COPY static ./static
COPY results ./results
COPY data/docs ./data/docs
COPY data/docs_manifest.csv ./data/docs_manifest.csv

RUN chown -R appuser:appuser /app
USER appuser

ENV RAG_OFFLINE=1
ENV PORT=8001
ENV PYTHONUNBUFFERED=1

EXPOSE 8001 7860

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
  CMD python -c "import os, urllib.request; urllib.request.urlopen(f'http://127.0.0.1:{os.getenv(\"PORT\", \"8001\")}/health', timeout=3)" || exit 1

CMD ["sh", "-c", "uvicorn app.api:app --host 0.0.0.0 --port ${PORT:-8001}"]
