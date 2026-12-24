FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app
COPY pyproject.toml README.md ./
COPY regin ./regin
COPY main.py ./main.py
RUN pip install --no-cache-dir . \
    && addgroup --system regin \
    && adduser --system --ingroup regin --home /app regin \
    && chown -R regin:regin /app

USER regin
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/v1/health', timeout=3)" || exit 1

CMD ["uvicorn", "regin.api:app", "--host", "0.0.0.0", "--port", "8000"]
