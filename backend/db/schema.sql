CREATE TABLE IF NOT EXISTS purchase_orders (
    po_number     TEXT PRIMARY KEY,
    vendor_name   TEXT NOT NULL,
    total_amount  REAL NOT NULL,
    paid_amount   REAL DEFAULT 0,
    currency      TEXT DEFAULT 'INR',
    status        TEXT DEFAULT 'OPEN',
    created_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS invoice_runs (
    run_id            TEXT PRIMARY KEY,
    timestamp         TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    invoice_filename  TEXT,
    extracted_fields  TEXT,
    parse_method      TEXT,
    confidence_score  REAL,
    matched_po        TEXT,
    po_match_method   TEXT,
    validation_checks TEXT,
    decision          TEXT,
    reason            TEXT,
    processing_ms     INTEGER,
    langsmith_run_id  TEXT
);

CREATE INDEX IF NOT EXISTS idx_invoice_number
    ON invoice_runs(json_extract(extracted_fields, '$.invoice_number'));

CREATE TABLE IF NOT EXISTS extraction_cache (
    text_hash    TEXT PRIMARY KEY,
    fields_json  TEXT NOT NULL,
    model        TEXT,
    created_at   TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
