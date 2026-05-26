# ── Build stage ────────────────────────────────────────────────────────────
FROM python:3.11-slim AS base

# Tesseract for OCR fallback on scanned PDFs.
RUN apt-get update && apt-get install -y --no-install-recommends \
        tesseract-ocr \
        libtesseract-dev \
        poppler-utils \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install deps first so the layer is cached across code changes.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Then copy the rest of the code.
COPY . .

# Render injects PORT; default to 8000 for local docker runs.
ENV PORT=8000
ENV PYTHONUNBUFFERED=1

EXPOSE 8000

# uvicorn binds to 0.0.0.0 so the container is reachable externally.
CMD ["sh", "-c", "uvicorn main:app --host 0.0.0.0 --port ${PORT}"]
