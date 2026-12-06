FROM python:3.12-slim

WORKDIR /app
# SQLTRAINER_DOCKER: PostgreSQL only (no SQLite fallback), files only in data/ (app/config.py in_docker)
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    SQLTRAINER_DOCKER=1 \
    SQLTRAINER_SERVER_HOST=0.0.0.0 SQLTRAINER_SERVER_PORT=8080 \
    SQLTRAINER_SERVER_OPEN_BROWSER=false SQLTRAINER_UPDATE_CHECK=false \
    SQLTRAINER_DATABASE_ENGINE=bundled \
    NICEGUI_STORAGE_PATH=/app/data/.nicegui \
    PUID=1000 PGID=1000

# tzdata: times (last login, progress) in the local time zone given by TZ
# tini: PID 1 that forwards signals and reaps processes (the PostgreSQL server is a child of the app)
# postgresql-client-19 (PGDG): pg_dump / pg_restore for backups (python -m app.backup); the server itself
#   is the same bundled PostgreSQL as on Windows (app/db/bundled.py), so data/ moves between them
RUN apt-get update \
    && apt-get install -y --no-install-recommends tzdata tini ca-certificates postgresql-common \
    && /usr/share/postgresql-common/pgdg/apt.postgresql.org.sh -y \
    && apt-get install -y --no-install-recommends postgresql-client-19 \
    && apt-get purge -y --auto-remove postgresql-common \
    && rm -rf /var/lib/apt/lists/*

# runtime packages only (pytest is for development)
COPY requirements.txt .
RUN grep -v '^pytest' requirements.txt > /tmp/req.txt \
    && pip install --no-cache-dir -r /tmp/req.txt \
    && rm /tmp/req.txt

COPY app ./app
COPY content ./content
COPY i18n ./i18n
COPY CHANGELOG.md CHANGELOG.en.md ./
COPY docker-entrypoint.sh /usr/local/bin/docker-entrypoint.sh
RUN chmod 755 /usr/local/bin/docker-entrypoint.sh \
    && python -m compileall -q app \
    && python -c "from pathlib import Path; from app.db.bundled import BundledServer, default_runtime_dir; \
BundledServer(default_runtime_dir(Path('/app')), Path('/tmp/pg')).ensure_runtime()" \
    && rm -rf /tmp/pg && chmod -R a+rX /app/runtime \
    && chmod 1777 /app/runtime
# runtime/ writable (sticky, like /tmp): a move to a new major PostgreSQL version downloads the old programs

# data/ (accounts app.db, PostgreSQL cluster data/postgres, settings, login sessions) lives in a volume
VOLUME ["/app/data"]
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=5s --start-period=60s --retries=3 \
    CMD python -c "import os,urllib.request; urllib.request.urlopen('http://127.0.0.1:%s/healthz' % os.environ.get('SQLTRAINER_SERVER_PORT', '8080'), timeout=4)" || exit 1

# the entrypoint makes data/ writable for PUID:PGID and drops root before starting the app
# (PostgreSQL refuses to run as root)
ENTRYPOINT ["tini", "--", "docker-entrypoint.sh"]
CMD ["python", "-m", "app.main"]
