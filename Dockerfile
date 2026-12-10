FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    CAMPUS_BOT_DB=/data/campusbot.db CAMPUS_BOT_BIND=0.0.0.0:8000

WORKDIR /app
COPY requirements.txt requirements-prod.txt ./
RUN pip install --no-cache-dir -r requirements-prod.txt

COPY main.py wsgi.py gunicorn.conf.py ./
COPY src ./src
COPY web ./web
COPY data ./data

# Run as an unprivileged user; /data is the persistent SQLite volume.
RUN useradd --system --uid 10001 --home /app campusbot && mkdir /data && chown campusbot /data
USER campusbot
VOLUME ["/data"]
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/healthz', timeout=4).status == 200 else 1)"

CMD ["gunicorn", "-c", "gunicorn.conf.py", "wsgi:app"]
