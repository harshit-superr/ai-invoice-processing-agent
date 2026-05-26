# AI AP Agent

Autonomous invoice processing agent — built for the Zamp AI Solutions Associate case study.

**Stack:** LangGraph · Gemini Flash · FastAPI · SQLite · React · Tailwind · LangSmith

---

## Quick start

### 1. Clone and set up backend

```bash
cd backend
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Install system dependencies (OCR)

```bash
# macOS
brew install tesseract

# Ubuntu / Debian
sudo apt-get install tesseract-ocr

# Windows
# Download installer from https://github.com/UB-Mannheim/tesseract/wiki
```

### 3. Configure environment

```bash
cp .env.example .env
# Edit .env and add:
#   GEMINI_API_KEY   → https://aistudio.google.com/app/apikey  (free)
#   LANGCHAIN_API_KEY → https://smith.langchain.com            (free)
```

### 4. Seed the database

```bash
cd backend
python db/seed.py
```

### 5. Start the backend

```bash
cd backend
uvicorn main:app --reload --port 8000
```

### 6. Start the frontend

```bash
cd frontend
npm install
npm run dev
# Opens at http://localhost:3000
```

---

## Test invoices

Create these PDFs in `test-data/invoices/`:

| File | Vendor | Amount | PO Ref | Expected |
|---|---|---|---|---|
| `clean_invoice.pdf` | Acme Supplies Ltd | ₹84,500 | PO-1042 | ✓ APPROVED |
| `scanned_invoice.pdf` | Office Depot India | ₹32,000 | PO-2031 | ⚠ FLAGGED (OCR) |
| `duplicate_invoice.pdf` | Acme Supplies Ltd | ₹84,500 | PO-1042 | ✕ REJECTED (dupe) |
| `missing_po_invoice.pdf` | TechParts Co | ₹1,18,500 | (none) | ⚠ FLAGGED (fuzzy) |
| `partial_po_invoice.pdf` | BuildMart Pvt Ltd | ₹40,000 | PO-3055 | ✕ REJECTED (overage) |

---

## API reference

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/run-invoice` | Upload PDF, start agent |
| GET | `/api/stream/{run_id}` | SSE stream of node events |
| GET | `/api/runs` | All run history |
| GET | `/api/runs/{run_id}` | Single run detail |
| GET | `/api/stats` | Aggregate stats |
| GET | `/api/pos` | All purchase orders |
| GET | `/api/health` | Health check |

---

## Architecture

```
React UI → FastAPI → LangGraph (5 nodes) → SQLite
                                        → Gemini Flash
                                        → LangSmith (tracing)
```

Nodes: Parse → Extract → Match → Validate → Decide

---

## Deploy to Railway

```bash
# Backend
railway init
railway up --service backend

# Frontend — set VITE_API_URL env var to your Railway backend URL
cd frontend && npm run build
```
