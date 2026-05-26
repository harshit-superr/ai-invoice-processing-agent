from agent.state import AgentState
from agent.events import emit
from utils.gemini_client import (
    extract_invoice_fields,
    GeminiQuotaError,
    GeminiAuthError,
)

# Fields that MUST be present for a confident extraction
CRITICAL_FIELDS = ["total_amount", "vendor_name"]

# Fields that reduce confidence if missing
IMPORTANT_FIELDS = ["invoice_number", "invoice_date", "po_reference"]


def node_extract(state: AgentState) -> AgentState:
    """
    Node 2: Extract structured invoice fields from raw text using Gemini Flash.
    Sets extraction_confidence based on parse confidence + field completeness.
    """
    run_id = state["run_id"]
    events = state.get("events") or []
    raw_text = state.get("raw_text") or ""
    parse_confidence = state.get("parse_confidence") or 0.0

    def log(event):
        events.append(event)
        emit(run_id, event)

    if not raw_text or parse_confidence == 0.0:
        log({"node": "extract", "status": "skipped", "message": "No text to extract from."})
        return {
            **state,
            "extracted_fields": None,
            "extraction_confidence": 0.0,
            "extraction_error": "Parse step produced no text.",
            "events": events,
        }

    log({
        "node": "extract",
        "status": "running",
        "message": "Sending to Gemini for field extraction...",
    })

    try:
        fields = extract_invoice_fields(raw_text)

        gemini_confidence = float(fields.get("confidence_score") or 0.7)
        critical_missing = [f for f in CRITICAL_FIELDS if not fields.get(f)]
        important_missing = [f for f in IMPORTANT_FIELDS if not fields.get(f)]

        confidence = gemini_confidence
        confidence -= len(critical_missing) * 0.25
        confidence -= len(important_missing) * 0.08
        confidence = min(confidence, parse_confidence)
        confidence = max(0.0, round(confidence, 3))

        log({
            "node": "extract",
            "status": "complete",
            "confidence": confidence,
            "cached": bool(fields.get("_cached")),
            "fields": {
                "invoice_number": fields.get("invoice_number"),
                "vendor_name": fields.get("vendor_name"),
                "total_amount": fields.get("total_amount"),
                "po_reference": fields.get("po_reference"),
                "invoice_date": fields.get("invoice_date"),
            },
            "missing_critical": critical_missing,
            "missing_important": important_missing,
        })

        return {
            **state,
            "extracted_fields": fields,
            "extraction_confidence": confidence,
            "extraction_error": None,
            "events": events,
        }

    except (GeminiQuotaError, GeminiAuthError) as e:
        # Friendly errors — surface them in the live view.
        log({
            "node": "extract",
            "status": "error",
            "error_type": type(e).__name__,
            "message": str(e),
        })
        return {
            **state,
            "extracted_fields": None,
            "extraction_confidence": 0.0,
            "extraction_error": str(e),
            "events": events,
        }

    except Exception as e:
        log({"node": "extract", "status": "error", "message": str(e)[:300]})
        return {
            **state,
            "extracted_fields": None,
            "extraction_confidence": 0.0,
            "extraction_error": str(e),
            "events": events,
        }
