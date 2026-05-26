import time
from agent.state import AgentState
from agent.events import emit
from db.database import save_run, update_po_paid_amount

CONFIDENCE_APPROVAL_FLOOR = 0.80


def node_decide(state: AgentState) -> AgentState:
    """
    Node 5: Make the final decision, consume PO budget on approval, and persist to SQLite.
    """
    run_id = state["run_id"]
    events = state.get("events") or []

    def log(event):
        events.append(event)
        emit(run_id, event)

    log({"node": "decide", "status": "running", "message": "Computing final decision..."})

    fields = state.get("extracted_fields") or {}
    matched_po = state.get("matched_po")
    extraction_confidence = state.get("extraction_confidence") or 0.0
    po_match_confidence = state.get("po_match_confidence") or 1.0
    po_match_method = state.get("po_match_method") or "none"

    # ── Determine decision ────────────────────────────────────────────────────
    if state.get("early_exit_decision"):
        decision = state["early_exit_decision"]
        reason = state["early_exit_reason"]
        overall_confidence = extraction_confidence

    elif not state.get("validation_passed"):
        decision = "REJECTED"
        reason = state.get("extraction_error") or "Validation failed. See validation checks for details."
        overall_confidence = extraction_confidence

    else:
        overall_confidence = min(extraction_confidence, po_match_confidence)

        # Fuzzy matches never auto-approve: the PO ref was missing/wrong on the
        # invoice, so a human should eyeball the match before payment goes out.
        # Same for OCR'd invoices — accuracy isn't trustworthy enough.
        must_flag = po_match_method == "fuzzy" or state.get("parse_method") == "tesseract"

        if overall_confidence >= CONFIDENCE_APPROVAL_FLOOR and not must_flag:
            decision = "APPROVED"
            reason = _build_approval_reason(fields, matched_po, overall_confidence)
        else:
            decision = "FLAGGED"
            reason = _build_flagged_reason(
                fields, matched_po, overall_confidence,
                po_match_method, state.get("parse_method"),
            )

    # ── Consume PO budget on approval (lets partial-PO demo be dynamic) ──────
    if decision == "APPROVED" and matched_po and fields.get("total_amount"):
        try:
            update_po_paid_amount(matched_po["po_number"], float(fields["total_amount"]))
        except Exception as e:
            # Don't fail the run if PO update hiccups — log it but keep the decision.
            log({"node": "decide", "status": "warning", "message": f"PO update failed: {e}"})

    # ── Timing ────────────────────────────────────────────────────────────────
    start_time = state.get("start_time_ms") or time.time() * 1000
    processing_ms = int(time.time() * 1000 - start_time)

    log({
        "node": "decide",
        "status": "complete",
        "decision": decision,
        "reason": reason,
        "confidence": round(overall_confidence, 3),
        "processing_ms": processing_ms,
    })

    # ── Persist to SQLite ─────────────────────────────────────────────────────
    save_run({
        "run_id": state["run_id"],
        "invoice_filename": state.get("invoice_filename"),
        "extracted_fields": fields,
        "parse_method": state.get("parse_method"),
        "confidence_score": round(overall_confidence, 3),
        "matched_po": matched_po["po_number"] if matched_po else None,
        "po_match_method": po_match_method,
        "validation_checks": state.get("validation_checks"),
        "decision": decision,
        "reason": reason,
        "processing_ms": processing_ms,
        "langsmith_run_id": None,  # patched in by main.py after collect_runs
    })

    return {
        **state,
        "decision": decision,
        "reason": reason,
        "confidence_score": round(overall_confidence, 3),
        "processing_ms": processing_ms,
        "events": events,
    }


def _build_approval_reason(fields: dict, po: dict, confidence: float) -> str:
    inv_num = fields.get("invoice_number") or "N/A"
    vendor = fields.get("vendor_name") or (po.get("vendor_name") if po else "Unknown vendor")
    amount = fields.get("total_amount")
    po_num = po["po_number"] if po else "N/A"
    po_total = po["total_amount"] if po else 0
    diff_pct = 0.0
    if amount and po_total:
        diff_pct = abs(amount - po_total) / po_total * 100

    return (
        f"Invoice {inv_num} approved. Matched {po_num} ({vendor}). "
        f"Amount ₹{(amount or 0):,.0f} is within {diff_pct:.1f}% tolerance of PO ₹{po_total:,.0f}. "
        f"No duplicate found. PO status: {po.get('status', 'OPEN')}. "
        f"Confidence: {confidence:.0%}."
    )


def _build_flagged_reason(
    fields: dict, po: dict, confidence: float,
    po_match_method: str, parse_method: str,
) -> str:
    parts = []

    if parse_method == "tesseract":
        parts.append("Invoice text was extracted via OCR; accuracy may be reduced")

    if po_match_method == "fuzzy":
        po_num = po["po_number"] if po else "unknown"
        parts.append(
            f"No PO reference on invoice. Best fuzzy match: {po_num} "
            f"({po.get('vendor_name', '')} ₹{po.get('total_amount', 0):,.0f}) "
            f"at {confidence:.0%} confidence"
        )

    if confidence < CONFIDENCE_APPROVAL_FLOOR:
        parts.append(
            f"Overall confidence {confidence:.0%} is below the {CONFIDENCE_APPROVAL_FLOOR:.0%} auto-approval threshold"
        )

    base = " | ".join(parts) if parts else "Rules passed but confidence is insufficient for auto-approval"
    return f"FLAGGED for human review. {base}. Please verify before approving."
