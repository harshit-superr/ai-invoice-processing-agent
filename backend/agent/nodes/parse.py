import os
import tempfile
import fitz  # PyMuPDF
from agent.state import AgentState
from agent.events import emit

# If raw text from PyMuPDF is shorter than this, assume scanned image
TEXT_LENGTH_THRESHOLD = 80


def node_parse(state: AgentState) -> AgentState:
    """
    Node 1: Parse the invoice PDF.
    Tries PyMuPDF first. Falls back to Tesseract OCR for scanned/image PDFs.
    """
    file_path = state["invoice_file_path"]
    run_id = state["run_id"]
    events = state.get("events") or []

    def log(event):
        events.append(event)
        emit(run_id, event)

    log({"node": "parse", "status": "running", "message": "Opening PDF..."})

    try:
        doc = fitz.open(file_path)
        raw_text = ""
        for page in doc:
            raw_text += page.get_text()
        doc.close()

        clean_text = raw_text.strip()

        if len(clean_text) >= TEXT_LENGTH_THRESHOLD:
            log({
                "node": "parse",
                "status": "complete",
                "method": "pymupdf",
                "confidence": 1.0,
                "preview": clean_text[:120] + "...",
            })
            return {
                **state,
                "raw_text": clean_text,
                "parse_method": "pymupdf",
                "parse_confidence": 1.0,
                "parse_error": None,
                "events": events,
            }

        # Text too short — likely a scanned image. Try OCR.
        log({
            "node": "parse",
            "status": "running",
            "message": "No text layer found. Running OCR...",
        })
        ocr_text, ocr_confidence = _run_tesseract(file_path)

        log({
            "node": "parse",
            "status": "complete",
            "method": "tesseract",
            "confidence": ocr_confidence,
            "preview": (ocr_text[:120] + "...") if ocr_text else "(empty)",
        })
        return {
            **state,
            "raw_text": ocr_text,
            "parse_method": "tesseract",
            "parse_confidence": ocr_confidence,
            "parse_error": None,
            "events": events,
        }

    except Exception as e:
        log({"node": "parse", "status": "error", "message": str(e)})
        return {
            **state,
            "raw_text": None,
            "parse_method": None,
            "parse_confidence": 0.0,
            "parse_error": str(e),
            "events": events,
        }


def _run_tesseract(pdf_path: str) -> tuple[str, float]:
    """Render PDF pages as images and run Tesseract OCR."""
    try:
        import pytesseract
        from PIL import Image

        doc = fitz.open(pdf_path)
        all_text = []

        for page_num in range(len(doc)):
            page = doc[page_num]
            mat = fitz.Matrix(2.0, 2.0)
            pix = page.get_pixmap(matrix=mat)

            with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
                tmp_path = tmp.name
                pix.save(tmp_path)

            img = Image.open(tmp_path)
            page_text = pytesseract.image_to_string(img, lang="eng")
            all_text.append(page_text)
            os.unlink(tmp_path)

        doc.close()
        combined = "\n".join(all_text).strip()

        if len(combined) > 200:
            confidence = 0.60
        elif len(combined) > 80:
            confidence = 0.45
        else:
            confidence = 0.25

        return combined, confidence

    except ImportError:
        return "", 0.0
    except Exception:
        return "", 0.0
