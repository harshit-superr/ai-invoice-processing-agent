import os
import json
import time
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage

from utils.cache import get_cached_extraction, set_cached_extraction

load_dotenv()

# gemini-2.5-flash-lite: ~1000 RPD on free tier (vs 200 for 2.0-flash), faster, cheaper.
MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-2.5-flash-lite")

# Cap input to control TPM. Real invoices rarely exceed a couple thousand chars
# of useful text; the rest is boilerplate / bank details / footers.
MAX_INPUT_CHARS = 4000

_llm = ChatGoogleGenerativeAI(
    model=MODEL_NAME,
    google_api_key=os.getenv("GEMINI_API_KEY"),
    temperature=0,
)

EXTRACTION_PROMPT = """
You are an invoice data extraction engine. Extract structured data from the invoice text below.

Return ONLY valid JSON. No explanation. No markdown. No preamble. No ```json fences.

Required JSON schema:
{{
  "invoice_number": "string or null",
  "invoice_date": "YYYY-MM-DD or null",
  "vendor_name": "string or null",
  "vendor_gstin": "string or null",
  "line_items": [
    {{
      "description": "string",
      "quantity": "number",
      "unit_price": "number",
      "total": "number"
    }}
  ],
  "subtotal": "number or null",
  "tax_amount": "number or null",
  "total_amount": "number or null",
  "currency": "INR",
  "po_reference": "string or null",
  "payment_terms": "string or null",
  "confidence_score": "float 0.0 to 1.0"
}}

Rules:
- If a field is not found, return null. Never guess.
- confidence_score: 1.0 = perfectly clear PDF text, 0.6 = OCR text, 0.3 = very noisy
- Normalize vendor_name to Title Case
- po_reference: extract any string matching PO-, P.O., Purchase Order, or similar prefix
- total_amount must be a plain number only, no currency symbols, no commas
- For Indian invoices, amounts may be in lakhs notation e.g. 1,20,000 = 120000

Invoice text:
{raw_text}
"""


class GeminiQuotaError(RuntimeError):
    """Raised when Gemini free-tier quota is exhausted."""


class GeminiAuthError(RuntimeError):
    """Raised when API key is missing or invalid."""


def _classify_error(err: Exception) -> Exception:
    """Convert opaque protobuf-style errors into something human-readable."""
    msg = str(err)
    lower = msg.lower()
    if "resource_exhausted" in lower or "429" in msg or "quota" in lower:
        return GeminiQuotaError(
            "Gemini free-tier quota hit. Wait for the per-minute window (~60s) "
            "or for the daily reset at midnight Pacific. Cached extractions still work."
        )
    if "permission_denied" in lower or "api key" in lower or "401" in msg:
        return GeminiAuthError("Gemini API key is missing or invalid. Check backend/.env.")
    if "timed out" in lower or "deadline" in lower:
        return RuntimeError("Gemini request timed out.")
    return err


def _strip_fences(text: str) -> str:
    text = text.strip()
    if text.startswith("```"):
        parts = text.split("```")
        text = parts[1] if len(parts) > 1 else text
        if text.startswith("json"):
            text = text[4:]
        text = text.strip()
    # Sometimes Gemini adds a preamble; grab the first {...} block as a safety net.
    if not text.startswith("{"):
        first = text.find("{")
        last = text.rfind("}")
        if first != -1 and last > first:
            text = text[first : last + 1]
    return text


def extract_invoice_fields(raw_text: str, max_retries: int = 3) -> dict:
    """
    Extract structured invoice fields. Checks cache first, falls back to Gemini.
    Sets fields['_cached'] = True if served from cache.
    """
    truncated = raw_text[:MAX_INPUT_CHARS]

    # ── Cache hit short-circuit ─────────────────────────────────────────────
    cached = get_cached_extraction(truncated)
    if cached:
        cached["_cached"] = True
        return cached

    prompt = EXTRACTION_PROMPT.format(raw_text=truncated)

    last_err: Exception | None = None
    for attempt in range(max_retries):
        try:
            response = _llm.invoke([HumanMessage(content=prompt)])
            text = _strip_fences(response.content)
            fields = json.loads(text)
            set_cached_extraction(truncated, fields, MODEL_NAME)
            fields["_cached"] = False
            return fields
        except json.JSONDecodeError as e:
            last_err = ValueError(f"Gemini returned invalid JSON: {e}")
            if attempt == max_retries - 1:
                raise last_err
            time.sleep(1.5 ** attempt)
        except Exception as e:
            classified = _classify_error(e)
            last_err = classified
            # Quota errors: no point retrying inside the same per-minute window.
            if isinstance(classified, GeminiQuotaError):
                raise classified from e
            if isinstance(classified, GeminiAuthError):
                raise classified from e
            if attempt == max_retries - 1:
                raise classified from e
            time.sleep(1.5 ** attempt)

    # Should not reach here, but if it does, raise the last classified error.
    raise last_err or RuntimeError("Gemini extraction failed for unknown reasons.")
