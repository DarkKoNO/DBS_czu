FROM python:3.12-slim

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    SQLTRAINER_MODE=web SQLTRAINER_SERVER_HOST=0.0.0.0 SQLTRAINER_SERVER_PORT=8080 \
    SQLTRAINER_SERVER_OPEN_BROWSER=false

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY content ./content
COPY i18n ./i18n
COPY config.toml ./

# data/ (SQLite file, sandboxes) lives in a volume
VOLUME ["/app/data"]
EXPOSE 8080
CMD ["python", "-m", "app.main"]
