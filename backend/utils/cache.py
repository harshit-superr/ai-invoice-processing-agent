"""
Content-hash cache for Gemini extractions.

Keeps the demo bulletproof under free-tier rate limits: re-uploading the same
PDF (or a different PDF with identical text) skips the LLM entirely and
returns the cached JSON. Backed by the same SQLite DB the rest of the agent uses.
"""
import hashlib
import json
from typing import Optional

from db.database import db_context


def _hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def get_cached_extraction(raw_text: str) -> Optional[dict]:
    text_hash = _hash(raw_text)
    with db_context() as conn:
        row = conn.execute(
            "SELECT fields_json FROM extraction_cache WHERE text_hash = ?",
            (text_hash,),
        ).fetchone()
    if not row:
        return None
    try:
        return json.loads(row["fields_json"])
    except json.JSONDecodeError:
        return None


def set_cached_extraction(raw_text: str, fields: dict, model: str) -> None:
    text_hash = _hash(raw_text)
    with db_context() as conn:
        conn.execute(
            """
            INSERT OR REPLACE INTO extraction_cache (text_hash, fields_json, model)
            VALUES (?, ?, ?)
            """,
            (text_hash, json.dumps(fields), model),
        )
