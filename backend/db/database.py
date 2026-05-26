import sqlite3
import json
import os
from typing import Optional
from contextlib import contextmanager

DATABASE_URL = os.getenv("DATABASE_URL", "./ap_agent.db")
SCHEMA_PATH = os.path.join(os.path.dirname(__file__), "schema.sql")


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DATABASE_URL)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


@contextmanager
def db_context():
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    """Create tables from schema.sql, plus small in-place migrations for added columns."""
    with open(SCHEMA_PATH, "r") as f:
        schema = f.read()
    with db_context() as conn:
        conn.executescript(schema)

        # Idempotent column adds — SQLite ignores ADD COLUMN if it already exists
        # only via try/except; there's no IF NOT EXISTS for ADD COLUMN.
        existing_cols = {row["name"] for row in conn.execute("PRAGMA table_info(invoice_runs)").fetchall()}
        for col, ddl in [
            ("po_match_method", "ALTER TABLE invoice_runs ADD COLUMN po_match_method TEXT"),
            ("validation_checks", "ALTER TABLE invoice_runs ADD COLUMN validation_checks TEXT"),
        ]:
            if col not in existing_cols:
                conn.execute(ddl)


# ─── Purchase Orders ────────────────────────────────────────────────────────

def get_all_pos() -> list[dict]:
    with db_context() as conn:
        rows = conn.execute(
            "SELECT * FROM purchase_orders ORDER BY created_at DESC"
        ).fetchall()
    return [dict(r) for r in rows]


def get_po_by_number(po_number: str) -> Optional[dict]:
    with db_context() as conn:
        row = conn.execute(
            "SELECT * FROM purchase_orders WHERE po_number = ?",
            (po_number.strip().upper(),)
        ).fetchone()
    return dict(row) if row else None


def get_po_by_vendor_and_amount(
    vendor_name: str,
    invoice_amount: float,
    tolerance_pct: float = 5.0
) -> list[dict]:
    """Fuzzy match: find open POs by vendor name and approximate amount."""
    lower = invoice_amount * (1 - tolerance_pct / 100)
    upper = invoice_amount * (1 + tolerance_pct / 100)
    with db_context() as conn:
        rows = conn.execute(
            """
            SELECT * FROM purchase_orders
            WHERE LOWER(vendor_name) LIKE LOWER(?)
              AND total_amount BETWEEN ? AND ?
              AND status != 'CLOSED'
            ORDER BY ABS(total_amount - ?) ASC
            LIMIT 3
            """,
            (f"%{vendor_name.strip()}%", lower, upper, invoice_amount)
        ).fetchall()
    return [dict(r) for r in rows]


def get_all_open_pos() -> list[dict]:
    """All POs that can still accept invoices (OPEN or PARTIALLY_PAID)."""
    with db_context() as conn:
        rows = conn.execute(
            "SELECT * FROM purchase_orders WHERE status != 'CLOSED' ORDER BY po_number"
        ).fetchall()
    return [dict(r) for r in rows]


def update_po_paid_amount(po_number: str, additional_amount: float):
    with db_context() as conn:
        conn.execute(
            """
            UPDATE purchase_orders
            SET paid_amount = paid_amount + ?,
                status = CASE
                    WHEN paid_amount + ? >= total_amount THEN 'CLOSED'
                    WHEN paid_amount + ? > 0 THEN 'PARTIALLY_PAID'
                    ELSE status
                END
            WHERE po_number = ?
            """,
            (additional_amount, additional_amount, additional_amount, po_number)
        )


# ─── Invoice Runs ────────────────────────────────────────────────────────────

def save_run(run: dict):
    """Insert a completed run into invoice_runs."""
    validation_checks = run.get("validation_checks")
    with db_context() as conn:
        conn.execute(
            """
            INSERT INTO invoice_runs (
                run_id, invoice_filename, extracted_fields,
                parse_method, confidence_score, matched_po, po_match_method,
                validation_checks, decision, reason, processing_ms, langsmith_run_id
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                run["run_id"],
                run.get("invoice_filename"),
                json.dumps(run.get("extracted_fields")),
                run.get("parse_method"),
                run.get("confidence_score"),
                run.get("matched_po"),
                run.get("po_match_method"),
                json.dumps(validation_checks) if validation_checks else None,
                run.get("decision"),
                run.get("reason"),
                run.get("processing_ms"),
                run.get("langsmith_run_id"),
            )
        )


def update_run_langsmith_id(run_id: str, langsmith_run_id: str):
    """Patch a previously-saved run with its LangSmith trace ID."""
    with db_context() as conn:
        conn.execute(
            "UPDATE invoice_runs SET langsmith_run_id = ? WHERE run_id = ?",
            (langsmith_run_id, run_id),
        )


def _hydrate(d: dict) -> dict:
    """Deserialise JSON-encoded columns on a run row."""
    for key in ("extracted_fields", "validation_checks"):
        if d.get(key):
            try:
                d[key] = json.loads(d[key])
            except Exception:
                pass
    return d


def get_all_runs() -> list[dict]:
    with db_context() as conn:
        rows = conn.execute(
            "SELECT * FROM invoice_runs ORDER BY timestamp DESC"
        ).fetchall()
    return [_hydrate(dict(r)) for r in rows]


def get_run_by_id(run_id: str) -> Optional[dict]:
    with db_context() as conn:
        row = conn.execute(
            "SELECT * FROM invoice_runs WHERE run_id = ?", (run_id,)
        ).fetchone()
    if not row:
        return None
    return _hydrate(dict(row))


def find_duplicate_invoice(invoice_number: str, current_run_id: str) -> Optional[dict]:
    """Check if this invoice_number was already APPROVED in a previous run.

    Only APPROVED counts as duplicate. FLAGGED runs are awaiting human review —
    a corrected resubmission of a flagged invoice should not get blocked as a
    duplicate of itself. REJECTED runs were already turned away.
    """
    if not invoice_number:
        return None
    with db_context() as conn:
        row = conn.execute(
            """
            SELECT run_id, timestamp, decision
            FROM invoice_runs
            WHERE json_extract(extracted_fields, '$.invoice_number') = ?
              AND decision = 'APPROVED'
              AND run_id != ?
            ORDER BY timestamp DESC
            LIMIT 1
            """,
            (invoice_number, current_run_id)
        ).fetchone()
    return dict(row) if row else None


def get_run_stats() -> dict:
    with db_context() as conn:
        row = conn.execute(
            """
            SELECT
                COUNT(*) as total,
                SUM(CASE WHEN decision = 'APPROVED' THEN 1 ELSE 0 END) as approved,
                SUM(CASE WHEN decision = 'FLAGGED'  THEN 1 ELSE 0 END) as flagged,
                SUM(CASE WHEN decision = 'REJECTED' THEN 1 ELSE 0 END) as rejected,
                AVG(processing_ms) as avg_processing_ms,
                AVG(confidence_score) as avg_confidence
            FROM invoice_runs
            """
        ).fetchone()
    return dict(row) if row else {}