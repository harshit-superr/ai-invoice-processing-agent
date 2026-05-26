import re
from difflib import SequenceMatcher

from agent.state import AgentState
from agent.events import emit
from db.database import get_po_by_number, get_po_by_vendor_and_amount, get_all_open_pos


def node_match(state: AgentState) -> AgentState:
    """
    Node 3: Match extracted invoice fields against purchase_orders in SQLite.

    Strategy:
    1. Exact match on po_reference (from invoice)
    2. If no po_reference, fuzzy match on vendor name (Jaccard) + amount tolerance
    3. If no match found, set po_match_method = 'none'
    """
    run_id = state["run_id"]
    events = state.get("events") or []
    fields = state.get("extracted_fields") or {}

    def log(event):
        events.append(event)
        emit(run_id, event)

    if not fields:
        log({"node": "match", "status": "skipped", "message": "No extracted fields to match against."})
        return {
            **state,
            "matched_po": None,
            "po_match_method": "none",
            "po_match_confidence": 0.0,
            "po_candidates": [],
            "events": events,
        }

    log({"node": "match", "status": "running", "message": "Searching PO database..."})

    po_ref = fields.get("po_reference")
    vendor_name = fields.get("vendor_name")
    invoice_amount = fields.get("total_amount")

    # ── Attempt 1: Exact PO reference match ──────────────────────────────────
    if po_ref:
        normalised = po_ref.strip().upper().replace(" ", "-").replace("P.O.", "PO")
        po = get_po_by_number(normalised)

        if po:
            vendor_match_score = _vendor_similarity(vendor_name or "", po["vendor_name"])
            match_confidence = 1.0 if vendor_match_score > 0.7 else 0.75

            log({
                "node": "match",
                "status": "complete",
                "method": "exact",
                "po_number": po["po_number"],
                "po_vendor": po["vendor_name"],
                "po_total": po["total_amount"],
                "po_status": po["status"],
                "confidence": match_confidence,
            })
            return {
                **state,
                "matched_po": po,
                "po_match_method": "exact",
                "po_match_confidence": match_confidence,
                "po_candidates": [po],
                "events": events,
            }

    # ── Attempt 2: Fuzzy match on vendor + amount ────────────────────────────
    # Pull from a wider net (all OPEN/PARTIALLY_PAID POs) and score in Python
    # so we don't lose candidates to LIKE-pattern strictness.
    if vendor_name and invoice_amount:
        log({
            "node": "match",
            "status": "running",
            "message": f"No PO reference. Trying fuzzy match for '{vendor_name}'...",
        })

        # Cheap SQL prefilter by amount window; vendor is scored in Python.
        candidates = get_po_by_vendor_and_amount(vendor_name, invoice_amount, tolerance_pct=15.0)
        if not candidates:
            # Wider net: any open PO, scored in Python.
            candidates = get_all_open_pos()

        scored = []
        for po in candidates:
            v_sim = _vendor_similarity(vendor_name, po["vendor_name"])
            if po["total_amount"] > 0:
                amt_diff_pct = abs(invoice_amount - po["total_amount"]) / po["total_amount"] * 100
            else:
                amt_diff_pct = 100.0
            # Score blends vendor similarity (0–1) and amount proximity.
            amt_score = max(0.0, 1.0 - amt_diff_pct / 20.0)  # 0% diff → 1.0, 20%+ → 0
            score = round((v_sim * 0.6) + (amt_score * 0.4), 3)
            if v_sim >= 0.4 and amt_diff_pct <= 15.0:
                scored.append((score, v_sim, amt_diff_pct, po))

        scored.sort(key=lambda x: x[0], reverse=True)

        if scored:
            best_score, v_sim, amt_diff_pct, best = scored[0]
            fuzzy_confidence = max(0.30, min(0.85, best_score))

            log({
                "node": "match",
                "status": "complete",
                "method": "fuzzy",
                "po_number": best["po_number"],
                "po_vendor": best["vendor_name"],
                "po_total": best["total_amount"],
                "po_status": best["status"],
                "confidence": fuzzy_confidence,
                "vendor_similarity": round(v_sim, 2),
                "amount_diff_pct": round(amt_diff_pct, 2),
                "candidates_found": len(scored),
            })
            return {
                **state,
                "matched_po": best,
                "po_match_method": "fuzzy",
                "po_match_confidence": fuzzy_confidence,
                "po_candidates": [s[3] for s in scored[:3]],
                "events": events,
            }

    # ── No match ─────────────────────────────────────────────────────────────
    log({
        "node": "match",
        "status": "complete",
        "method": "none",
        "message": "No matching PO found.",
        "confidence": 0.0,
    })
    return {
        **state,
        "matched_po": None,
        "po_match_method": "none",
        "po_match_confidence": 0.0,
        "po_candidates": [],
        "events": events,
    }


STOPWORDS = {"ltd", "limited", "pvt", "private", "co", "inc", "llp", "the", "and", "&"}


def _normalise(name: str) -> tuple[set[str], str]:
    """Return (token set without stopwords, compact lowercase string)."""
    cleaned = re.sub(r"[^a-zA-Z0-9 ]+", " ", name.lower())
    tokens = {t for t in cleaned.split() if t and t not in STOPWORDS}
    compact = re.sub(r"\s+", "", cleaned)
    # Strip stopwords from the compact form too, so "techpartsco" still matches "techparts".
    for sw in STOPWORDS:
        compact = compact.replace(sw, "")
    return tokens, compact


def _vendor_similarity(a: str, b: str) -> float:
    """Hybrid similarity: Jaccard on tokens, plus char-level ratio on compact form.

    Handles "Tech Parts Co" vs "TechParts Co" (tokens disagree but compact form
    is nearly identical) and "Acme Supplies" vs "Acme Supplies Pvt Ltd" (tokens
    align after stopword stripping).
    """
    if not a or not b:
        return 0.0

    tokens_a, compact_a = _normalise(a)
    tokens_b, compact_b = _normalise(b)

    # Jaccard
    if tokens_a and tokens_b:
        jaccard = len(tokens_a & tokens_b) / len(tokens_a | tokens_b)
    else:
        jaccard = 0.0

    # Char-level fuzzy on the space-stripped form
    char_ratio = SequenceMatcher(None, compact_a, compact_b).ratio() if compact_a and compact_b else 0.0

    return round(max(jaccard, char_ratio), 3)
