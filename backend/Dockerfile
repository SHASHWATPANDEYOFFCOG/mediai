# MediAI API — CPU image. Trade-off: we install the `parsing` extra (Docling + pypdf)
# so uploads Just Work in the container; the image is larger but the dev experience is
# turnkey. For a slim API-only image, drop `[parsing]`.
FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# System deps some parsers/OCR need (kept minimal for CPU dev).
RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential \
        libgl1 \
        libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

# Install deps first for layer caching.
COPY pyproject.toml ./
RUN pip install --upgrade pip && pip install ".[parsing]"

COPY . .

EXPOSE 8000
# Non-root user for a smaller blast radius.
RUN useradd -m appuser && chown -R appuser /app
USER appuser

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
