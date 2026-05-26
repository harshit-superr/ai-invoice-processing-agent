from typing import TypedDict, Optional, List, Any


class ValidationCheck(TypedDict):
    rule: str
    passed: bool
    detail: Optional[str]


class AgentState(TypedDict):
    # ── Input ────────────────────────────────────────────────────────────────
    run_id: str
    invoice_file_path: str
    invoice_filename: str
    start_time_ms: float

    # ── Node 1: Parse ────────────────────────────────────────────────────────
    raw_text: Optional[str]
    parse_method: Optional[str]          # 'pymupdf' | 'tesseract'
    parse_confidence: Optional[float]    # 1.0 = clean PDF, 0.6 = OCR, 0.3 = poor OCR
    parse_error: Optional[str]

    # ── Node 2: Extract ──────────────────────────────────────────────────────
    extracted_fields: Optional[dict]     # full Gemini JSON output
    extraction_confidence: Optional[float]
    extraction_error: Optional[str]

    # ── Node 3: PO Match ─────────────────────────────────────────────────────
    matched_po: Optional[dict]           # PO row from SQLite
    po_match_method: Optional[str]       # 'exact' | 'fuzzy' | 'none'
    po_match_confidence: Optional[float]
    po_candidates: Optional[List[dict]]  # fuzzy match candidates

    # ── Node 4: Validate ─────────────────────────────────────────────────────
    validation_passed: Optional[bool]
    validation_checks: Optional[List[ValidationCheck]]
    early_exit_decision: Optional[str]   # set on early exit (duplicate/closed PO)
    early_exit_reason: Optional[str]

    # ── Node 5: Decide ───────────────────────────────────────────────────────
    decision: Optional[str]             # APPROVED | FLAGGED | REJECTED
    reason: Optional[str]
    confidence_score: Optional[float]   # final overall confidence
    processing_ms: Optional[int]

    # ── SSE events list (appended by each node for streaming) ────────────────
    events: Optional[List[dict]]