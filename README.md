# AI AP Agent

> Autonomous invoice processing — from PDF to decision. Built for the Zamp AI Solutions Associate case study (PS-1).

**Live demo:** https://ai-invoice-processing-agent.vercel.app
**API:** https://ap-agent.onrender.com

The agent ingests a vendor invoice PDF (clean or scanned), extracts structured fields, matches it to a purchase order, runs business validation rules, and produces an APPROVED / FLAGGED / REJECTED decision with full reasoning. Every step is streamed to the UI so the decision is auditable in real time.

---

## What it does

```
PDF upload  →  FastAPI  →  LangGraph state machine
                            ├─ parse     (PyMuPDF; Tesseract OCR fallback for scans)
                            ├─ extract   (Gemini 2.5 Flash Lite → structured JSON)
                            ├─ match     (SQLite POs: exact PO# → fuzzy vendor)
                            ├─ validate  (6 business rules, early-exit on fail)
                            └─ decide    (APPROVED / FLAGGED / REJECTED + persist)
            →  SSE stream  →  React live run view
            →  SQLite      →  Dashboard with run history, PO master, validation checklist
```

**Stack:** LangGraph · Gemini 2.5 Flash Lite · FastAPI · SQLite · React + Vite · Tailwind · LangSmith tracing · SSE

**Hosting:** Render (backend) · Vercel (frontend) — both free tier.

---

## Try it in the browser

The deployed app has 5 test PDFs baked in. Click any of the buttons under "Try a demo invoice" in the upload panel to download one, then drop it into the upload zone:

| Invoice | Expected | Why |
|---|---|---|
| `clean_invoice.pdf` | APPROVED | Exact PO match, all rules pass |
| `scanned_invoice.pdf` | FLAGGED | Image-only PDF → Tesseract OCR path, sub-floor confidence |
| `duplicate_invoice.pdf` | REJECTED | Same invoice number as `clean` (already approved) |
| `missing_po_invoice.pdf` | FLAGGED | No PO ref on invoice → fuzzy vendor match; fuzzy matches always flag |
| `partial_po_invoice.pdf` | REJECTED | ₹40k against PO with only ₹25k remaining → overage |

Note: the Render free tier sleeps after 15 min of inactivity. First request after sleep may take 30-60s to wake the container.

---

## Design decisions worth calling out

**Extraction is LLM, decisions are deterministic.** Gemini turns messy invoice text into structured JSON (the right job for an LLM). Validation rules and the final decision are pure Python (the right job for code). Auditors care about determinism and explainability. An LLM saying "this looks suspicious" doesn't compare to "PO-3055 has ₹25,000 remaining, invoice is ₹40,000, exceeds by ₹15,000."

**Two-stage parsing.** PyMuPDF first (free, 10ms, deterministic) for text PDFs. Tesseract OCR fallback only when the text layer is empty/missing. Keeps cost down — we don't send every scan to an expensive vision API.

**Content-hash extraction cache.** Re-uploading the same PDF skips Gemini entirely. Demo runs against the same fixtures don't burn free-tier quota. See `backend/utils/cache.py`.

**Fuzzy vendor matching uses hybrid similarity.** Jaccard tokens + difflib char ratio (taking the max). Handles "Tech Parts Co" vs "TechParts Co" (different tokens, same compact form). See `backend/agent/nodes/match.py:_vendor_similarity`.

**Two budget checks, not one.** Fully-OPEN POs use `amount_tolerance` (invoice should match PO total ± 2%). PARTIALLY_PAID POs use `po_overage` (invoice can't exceed remaining + 2%). Splitting these gives the demo cleaner narratives — "amount mismatch" vs "exceeds remaining" are different problems.

**Fuzzy match and OCR never auto-approve.** Even when overall confidence is high, the `must_flag` rule in `decide.py` forces FLAGGED. Both signals indicate uncertainty that humans should review.

**Dashboard shows the full audit trail.** Expanded row displays the validation rule checklist (✓/✕ per rule), the extracted fields, and a link to the LangSmith trace. Reviewer can verify any decision in seconds.

---

## Local development

### 1. Backend

```bash
cd backend
python3.11 -m venv venv     # 3.9 works but warns; 3.11+ recommended
source venv/bin/activate
pip install -r requirements.txt
```

Install Tesseract for OCR:

```bash
brew install tesseract              # macOS
sudo apt-get install tesseract-ocr  # Linux
```

Copy `.env.example` to `.env` and fill in:

```bash
cp .env.example .env
# Then add your GEMINI_API_KEY (https://aistudio.google.com/app/apikey — free)
# Optional: LANGCHAIN_API_KEY (https://smith.langchain.com)
```

Generate the test invoice PDFs:

```bash
python scripts/generate_test_pdfs.py
```

Run the API:

```bash
uvicorn main:app --reload --port 8000
```

POs auto-seed on first startup. You don't need to run a separate seed script.

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

Vite proxies `/api` to `http://localhost:8000` in dev. Open http://localhost:3000.

---

## API reference

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/run-invoice` | Upload PDF, start agent (returns `run_id`) |
| `GET` | `/api/stream/{run_id}` | SSE stream of per-node events for live run view |
| `GET` | `/api/runs` | All run history with extracted fields + validation checks |
| `GET` | `/api/runs/{run_id}` | Single run detail |
| `GET` | `/api/stats` | Aggregate stats (total, approval rate, etc) |
| `GET` | `/api/pos` | PO master table |
| `GET` | `/api/config` | Frontend config (LangSmith project/workspace IDs) |
| `GET` | `/api/health` | Health check |

---

## Deployment

Backend deploys to Render via the `backend/Dockerfile` (multi-stage, apt-installs Tesseract). Auto-seeds POs on startup since Render's free-tier filesystem is ephemeral.

Frontend deploys to Vercel from `frontend/`. Set `VITE_API_URL` env var to your backend URL.

Lock CORS down in production via the `ALLOWED_ORIGINS` env var on the backend (comma-separated list of allowed origins).

---

## Edge cases the agent handles

1. **Duplicate invoice** — same invoice number processed twice; second is REJECTED with reference to the original run ID. Only APPROVED runs count as duplicates (FLAGGED runs are awaiting human review).
2. **Scanned/image-only PDFs** — PyMuPDF returns empty text → Tesseract OCR fallback. Lower confidence + `must_flag` for OCR.
3. **Missing PO reference** — fuzzy match on vendor name + amount window. Hybrid similarity (Jaccard ∪ char-ratio) handles spacing variants. Fuzzy matches always FLAG.
4. **Partial PO overage** — PARTIALLY_PAID PO has a remaining balance; invoice exceeding it gets REJECTED with the exact overage amount.
5. **Closed PO** — invoice referencing a CLOSED PO gets REJECTED.
6. **No PO match** — extraction succeeded but no PO can be matched (exact or fuzzy) → REJECTED.

---

## Repo layout

```
backend/
  agent/
    graph.py            LangGraph state machine wiring
    state.py            TypedDict for agent state
    events.py           Per-run emitter registry for live SSE
    nodes/
      parse.py          PyMuPDF + Tesseract fallback
      extract.py        Gemini extraction with cache
      match.py          Exact + fuzzy PO matching
      validate.py       6 business rules with early-exit
      decide.py         Final decision + PO budget update + DB persist
  db/
    schema.sql          purchase_orders + invoice_runs + extraction_cache
    database.py         All DB helpers
    seed.py             15 PO fixtures
  utils/
    gemini_client.py    Gemini wrapper with cache, error classification
    cache.py            Content-hash extraction cache
  scripts/
    generate_test_pdfs.py  ReportLab + Pillow PDF fixtures
  main.py               FastAPI app, SSE, lifecycle
  Dockerfile            Production image for Render

frontend/
  src/
    components/
      UploadPanel.jsx   Drop zone + demo PDF download buttons
      LiveRunView.jsx   SSE-driven 5-step view with per-node timing
      DecisionCard.jsx  Final decision card with LangSmith link
      Dashboard.jsx     Run history + stats + validation checklist
      PoViewer.jsx      PO master table with budget progress bars
    hooks/useSSE.js     EventSource hook
    api/client.js       Axios client (uses VITE_API_URL in prod)
    utils/langsmith.js  Builds LangSmith project URL from config
```
