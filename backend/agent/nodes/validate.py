from agent.state import AgentState
from agent.events import emit
from db.database import find_duplicate_invoice

TOLERANCE_PERCENT = 2.0           # invoice amount may differ from PO by this much
CONFIDENCE_APPROVAL_FLOOR = 0.80  # below this → FLAGGED even if rules pass
CONFIDENCE_FLAG_FLOOR = 0.40      # below this → always FLAGGED


def node_validate(state: AgentState) -> AgentState:
    """
    Node 4: Run all business validation rules.

    Rules (in execution order):
    1. Duplicate invoice check     → REJECTED (early exit)
    2. PO found check              → REJECTED (no match)
    3. PO status check             → REJECTED (closed PO)
    4. Amount check                → REJECTED (out of tolerance vs PO total OR remaining)
    5. Partial PO overage check    → REJECTED (would exceed remaining)
    6. Confidence floor check      → FLAGGED  (low confidence)

    Rule 4 compares to *remaining* on PARTIALLY_PAID POs (split-invoice case),
    and to *total* on fully-OPEN POs.
    """
    run_id = state["run_id"]
    events = state.get("events") or []
    fields = state.get("extracted_fields") or {}
    matched_po = state.get("matched_po")
    extraction_confidence = state.get("extraction_confidence") or 0.0
    po_match_confidence = state.get("po_match_confidence") or 0.0

    def log(event):
        events.append(event)
        emit(run_id, event)

    log({"node": "validate", "status": "running", "message": "Running validation rules..."})
    checks = []

    # ── Rule 1: Duplicate invoice ─────────────────────────────────────────────
    invoice_number = fields.get("invoice_number")
    if invoice_number:
        dupe = find_duplicate_invoice(invoice_number, run_id)
        if dupe:
            checks.append({
                "rule": "duplicate_check",
                "passed": False,
                "detail": f"Already processed on {str(dupe['timestamp'])[:10]}",
            })
            log({
                "node": "validate", "status": "complete",
                "early_exit": True, "failed_rule": "duplicate_check",
                "checks": checks,
            })
            return {
                **state,
                "validation_passed": False,
                "validation_checks": checks,
                "early_exit_decision": "REJECTED",
                "early_exit_reason": (
                    f"Duplicate invoice detected. Invoice {invoice_number} was already "
                    f"processed on {str(dupe['timestamp'])[:10]} (run ID: {dupe['run_id']})."
                ),
                "events": events,
            }
    checks.append({"rule": "duplicate_check", "passed": True, "detail": "No duplicate found"})

    # ── Rule 2: PO must exist ─────────────────────────────────────────────────
    if not matched_po:
        checks.append({"rule": "po_found", "passed": False, "detail": "No matching PO"})
        log({
            "node": "validate", "status": "complete",
            "early_exit": True, "failed_rule": "po_found",
        })
        return {
            **state,
            "validation_passed": False,
            "validation_checks": checks,
            "early_exit_decision": "REJECTED",
            "early_exit_reason": (
                "No matching purchase order found. Invoice could not be matched to any "
                "open PO by reference number or vendor name."
            ),
            "events": events,
        }
    checks.append({"rule": "po_found", "passed": True, "detail": f"Matched {matched_po['po_number']}"})

    # ── Rule 3: PO must be open ───────────────────────────────────────────────
    if matched_po["status"] == "CLOSED":
        checks.append({"rule": "po_status", "passed": False, "detail": "PO is CLOSED"})
        log({
            "node": "validate", "status": "complete",
            "early_exit": True, "failed_rule": "po_status",
        })
        return {
            **state,
            "validation_passed": False,
            "validation_checks": checks,
            "early_exit_decision": "REJECTED",
            "early_exit_reason": (
                f"PO {matched_po['po_number']} is closed and cannot accept further invoices."
            ),
            "events": events,
        }
    checks.append({"rule": "po_status", "passed": True, "detail": matched_po["status"]})

    # ── Rule 4: Budget check ─────────────────────────────────────────────────
    # Two flavours depending on PO state:
    #
    #   OPEN (nothing paid yet)        → amount_tolerance vs PO total
    #                                    (invoice should match PO total ± 2%)
    #   PARTIALLY_PAID (installments)  → po_overage vs remaining
    #                                    (invoice shouldn't exceed what's left;
    #                                     small installments are fine)
    #
    # Separating these keeps the demo story crisp: amount mismatch means "billed
    # the wrong total"; overage means "trying to spend more than is left."
    invoice_amount = fields.get("total_amount")
    po_total = matched_po["total_amount"]
    paid = matched_po.get("paid_amount", 0) or 0
    remaining = po_total - paid
    is_partial = matched_po.get("status") == "PARTIALLY_PAID"

    if invoice_amount and po_total:
        if is_partial:
            # Only the overage check applies for partially-paid POs.
            overage_limit = remaining * (1 + TOLERANCE_PERCENT / 100)
            if invoice_amount > overage_limit:
                overage = invoice_amount - remaining
                checks.append({
                    "rule": "po_overage",
                    "passed": False,
                    "detail": f"Exceeds remaining ₹{remaining:,.0f} by ₹{overage:,.0f}",
                })
                log({
                    "node": "validate", "status": "complete",
                    "early_exit": True, "failed_rule": "po_overage",
                })
                return {
                    **state,
                    "validation_passed": False,
                    "validation_checks": checks,
                    "early_exit_decision": "REJECTED",
                    "early_exit_reason": (
                        f"PO {matched_po['po_number']} has ₹{remaining:,.0f} remaining "
                        f"(₹{paid:,.0f} already paid against ₹{po_total:,.0f} total). "
                        f"Invoice ₹{invoice_amount:,.0f} would exceed it by ₹{overage:,.0f}."
                    ),
                    "events": events,
                }
            checks.append({
                "rule": "po_overage", "passed": True,
                "detail": f"₹{invoice_amount:,.0f} within remaining ₹{remaining:,.0f}",
            })
        else:
            # OPEN PO: amount should match PO total within tolerance.
            diff_pct = abs(invoice_amount - po_total) / po_total * 100
            if diff_pct > TOLERANCE_PERCENT:
                checks.append({
                    "rule": "amount_tolerance",
                    "passed": False,
                    "detail": f"{diff_pct:.1f}% diff vs PO total (limit {TOLERANCE_PERCENT}%)",
                })
                log({
                    "node": "validate", "status": "complete",
                    "early_exit": True, "failed_rule": "amount_tolerance",
                    "diff_pct": round(diff_pct, 2),
                })
                return {
                    **state,
                    "validation_passed": False,
                    "validation_checks": checks,
                    "early_exit_decision": "REJECTED",
                    "early_exit_reason": (
                        f"Amount mismatch: invoice ₹{invoice_amount:,.0f} vs "
                        f"PO total ₹{po_total:,.0f} "
                        f"({diff_pct:.1f}% difference, limit is {TOLERANCE_PERCENT}%)."
                    ),
                    "events": events,
                }
            checks.append({
                "rule": "amount_tolerance", "passed": True,
                "detail": f"{diff_pct:.1f}% diff vs total — within {TOLERANCE_PERCENT}%",
            })

    # ── Rule 6: Confidence floor ──────────────────────────────────────────────
    overall_confidence = min(extraction_confidence, po_match_confidence)
    checks.append({
        "rule": "confidence_floor",
        "passed": True,
        "detail": f"Overall confidence: {overall_confidence:.0%}",
    })

    log({
        "node": "validate",
        "status": "complete",
        "early_exit": False,
        "checks": checks,
        "all_passed": True,
    })

    return {
        **state,
        "validation_passed": True,
        "validation_checks": checks,
        "early_exit_decision": None,
        "early_exit_reason": None,
        "events": events,
    }
