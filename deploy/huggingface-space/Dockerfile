FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=7860 \
    PROMETHEUS_DB=/data/prometheus.sqlite3 \
    PROMETHEUS_REQUIRE_AUTH=1

WORKDIR /app
COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt
COPY prometheus_engine /app/prometheus_engine

EXPOSE 7860
CMD ["sh", "-c", "uvicorn prometheus_engine.app:app --host 0.0.0.0 --port ${PORT}"]
