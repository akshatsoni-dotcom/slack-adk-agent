# One container runs the ADK agent and the Slack bridge together.
FROM python:3.12-slim

WORKDIR /app
ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY tech_scout/ tech_scout/
COPY slack_bridge/ slack_bridge/
COPY slack_bot.py .

# Run as a non-root user.
RUN useradd --create-home scout
USER scout

# Cloud Run sets PORT (default 8080); the bridge serves health checks on it.
ENV PORT=8080
CMD ["python", "slack_bot.py"]
