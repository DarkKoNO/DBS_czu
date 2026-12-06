FROM python:3.12-slim

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    SQLTRAINER_MODE=web SQLTRAINER_SERVER_HOST=0.0.0.0 SQLTRAINER_SERVER_PORT=8080 \
    SQLTRAINER_SERVER_OPEN_BROWSER=false SQLTRAINER_UPDATE_CHECK=false \
    SQLTRAINER_DATABASE_ENGINE=sqlite \
    NICEGUI_STORAGE_PATH=/app/data/.nicegui \
    PUID=1000 PGID=1000

# tzdata: times (last login, progress) in the local time zone given by TZ
RUN apt-get update && apt-get install -y --no-install-recommends tzdata \
    && rm -rf /var/lib/apt/lists/*

# runtime packages only (pytest is for development)
COPY requirements.txt .
RUN grep -v '^pytest' requirements.txt > /tmp/req.txt \
    && pip install --no-cache-dir -r /tmp/req.txt \
    && rm /tmp/req.txt

COPY app ./app
COPY content ./content
COPY i18n ./i18n
COPY config.toml CHANGELOG.md CHANGELOG.en.md ./
COPY docker-entrypoint.sh /usr/local/bin/docker-entrypoint.sh
RUN chmod 755 /usr/local/bin/docker-entrypoint.sh \
    && python -m compileall -q app

# data/ (accounts app.db, teaching database, user databases, login sessions) lives in a volume
VOLUME ["/app/data"]
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=5s --start-period=40s --retries=3 \
    CMD python -c "import os,urllib.request; urllib.request.urlopen('http://127.0.0.1:%s/healthz' % os.environ.get('SQLTRAINER_SERVER_PORT', '8080'), timeout=4)" || exit 1

# the entrypoint makes data/ writable for PUID:PGID and drops root before starting the app
ENTRYPOINT ["docker-entrypoint.sh"]
CMD ["python", "-m", "app.main"]
