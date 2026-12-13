FROM python:3.12-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .

RUN groupadd --system app \
    && useradd --system --gid app --home-dir /app --shell /usr/sbin/nologin app \
    && mkdir -p /app/data \
    && chown -R app:app /app

ENV HOST=0.0.0.0
ENV PORT=8000
ENV TAMIL_MP3_DATA_DIR=/app/data
ENV PYTHONUNBUFFERED=1
EXPOSE 8000

USER app

CMD ["python", "run_server.py"]
