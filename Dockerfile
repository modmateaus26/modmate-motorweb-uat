FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8080

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && useradd --create-home --uid 10001 appuser

COPY --chown=appuser:appuser *.py builds.html builds.css builds.js marketplace.html marketplace.css marketplace.js build-db-ca.pem .

USER appuser

EXPOSE 8080

# One worker keeps the in-memory per-IP limit accurate on a single 512MB instance.
# Override WEB_CONCURRENCY when the instance is large enough for more processes.
CMD ["sh", "-c", "exec gunicorn --bind 0.0.0.0:${PORT:-8080} --workers ${WEB_CONCURRENCY:-1} --threads ${WEB_THREADS:-4} --timeout 30 --graceful-timeout 25 app:application"]
