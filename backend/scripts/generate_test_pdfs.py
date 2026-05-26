"""
Regenerate the 5 demo invoice PDFs.

  python scripts/generate_test_pdfs.py

Outputs go to backend/test-data/invoices/. Each PDF exercises a specific
edge case the agent is designed to handle:

  clean_invoice.pdf       → APPROVED   (text PDF, exact PO match)
  scanned_invoice.pdf     → FLAGGED    (image-only PDF, forces OCR)
  duplicate_invoice.pdf   → REJECTED   (same INV# as clean, second time)
  missing_po_invoice.pdf  → FLAGGED    (no PO ref, fuzzy match path)
  partial_po_invoice.pdf  → REJECTED   (would exceed remaining budget on PO-3055)
"""
import io
import os
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from PIL import Image, ImageDraw, ImageFont

BACKEND_OUT = Path(__file__).parent.parent / "test-data" / "invoices"
# Also write to the frontend public dir so the deployed site can serve them as
# downloadable demo files. Reviewers don't have to clone the repo to test.
FRONTEND_OUT = Path(__file__).parent.parent.parent / "frontend" / "public" / "test-invoices"

BACKEND_OUT.mkdir(parents=True, exist_ok=True)
FRONTEND_OUT.mkdir(parents=True, exist_ok=True)

OUT_DIRS = [BACKEND_OUT, FRONTEND_OUT]


# ── Invoice definitions ──────────────────────────────────────────────────────

INVOICES = {
    "clean_invoice.pdf": {
        "header": "INVOICE",
        "lines": [
            "Invoice Number: INV-2024-001",
            "Invoice Date: 2024-03-15",
            "Vendor Name: Acme Supplies Ltd",
            "GSTIN: 27AAPCA1234A1Z5",
            "PO Reference: PO-1042",
            "Payment Terms: Net 30",
            "",
            "ITEMS:",
            "Office Supplies - Bulk Pack    Qty: 1   Rate: 75,000   Total: 75,000",
            "Packaging Materials            Qty: 1   Rate:  9,500   Total:  9,500",
            "",
            "Subtotal:      84,500",
            "Tax (GST):          0",
            "Total Amount:  84,500",
            "",
            "Bank: HDFC Bank | A/C: 1234567890 | IFSC: HDFC0001234",
        ],
        "render": "text",
    },

    "scanned_invoice.pdf": {
        "header": "INVOICE",
        "lines": [
            "Invoice Number: INV-2024-014",
            "Invoice Date: 2024-04-02",
            "Vendor Name: Office Depot India",
            "GSTIN: 29AAACO5678B1Z9",
            "PO Reference: PO-2031",
            "Payment Terms: Net 45",
            "",
            "ITEMS:",
            "Stationery Bundle              Qty: 1   Rate: 22,500   Total: 22,500",
            "Printer Cartridges (Pack)      Qty: 2   Rate:  5,000   Total: 10,000",
            "",
            "Subtotal:      32,500",
            "Tax (GST):          0",
            "Total Amount:  32,500",
            "",
            "Notes: Scanned copy. Original mailed separately.",
        ],
        # render as raster image so PyMuPDF text extraction yields nothing
        # and Tesseract OCR has to do the work.
        "render": "scanned",
    },

    "duplicate_invoice.pdf": {
        "header": "INVOICE",
        "lines": [
            "Invoice Number: INV-2024-001",   # SAME as clean — that's the test
            "Invoice Date: 2024-03-15",
            "Vendor Name: Acme Supplies Ltd",
            "GSTIN: 27AAPCA1234A1Z5",
            "PO Reference: PO-1042",
            "Payment Terms: Net 30",
            "",
            "ITEMS:",
            "Office Supplies - Bulk Pack    Qty: 1   Rate: 75,000   Total: 75,000",
            "Packaging Materials            Qty: 1   Rate:  9,500   Total:  9,500",
            "",
            "Subtotal:      84,500",
            "Tax (GST):          0",
            "Total Amount:  84,500",
            "",
            "** Resubmitted copy **",
        ],
        "render": "text",
    },

    "missing_po_invoice.pdf": {
        "header": "INVOICE",
        "lines": [
            "Invoice Number: INV-2024-027",
            "Invoice Date: 2024-04-18",
            "Vendor Name: Tech Parts Co",       # note: spaced — tests fuzzy on PO-2087 "TechParts Co"
            "GSTIN: 27AABCT9876C1Z2",
            # NO PO reference line — that's the test
            "Payment Terms: Net 30",
            "",
            "ITEMS:",
            "Industrial Sensors             Qty: 5   Rate: 18,000   Total:  90,000",
            "Mounting Brackets              Qty: 6   Rate:  4,750   Total:  28,500",
            "",
            "Subtotal:     118,500",
            "Tax (GST):          0",
            "Total Amount: 118,500",
        ],
        "render": "text",
    },

    "partial_po_invoice.pdf": {
        "header": "INVOICE",
        "lines": [
            "Invoice Number: INV-2024-033",
            "Invoice Date: 2024-04-22",
            "Vendor Name: BuildMart Pvt Ltd",
            "GSTIN: 27AABCB5544D1Z7",
            "PO Reference: PO-3055",
            "Payment Terms: Net 30",
            "",
            "ITEMS:",
            "Cement Bags (50kg)             Qty: 50  Rate:    600   Total: 30,000",
            "Steel Rods (Bundle)            Qty: 10  Rate:  1,000   Total: 10,000",
            "",
            "Subtotal:      40,000",
            "Tax (GST):          0",
            "Total Amount:  40,000",
            "",
            "Note: Final invoice against PO-3055.",
            # PO-3055 has total ₹85,000 with ₹60,000 already paid → ₹25,000 remaining.
            # Invoice ₹40,000 would exceed remaining by ₹15,000 → REJECTED via po_overage.
        ],
        "render": "text",
    },
}


# ── Renderers ────────────────────────────────────────────────────────────────

def _render_text_pdf(path: Path, header: str, lines: list[str]):
    """Clean text PDF with selectable text. PyMuPDF will extract this cleanly."""
    c = canvas.Canvas(str(path), pagesize=A4)
    width, height = A4
    y = height - 60

    c.setFont("Helvetica-Bold", 16)
    c.drawString(60, y, header)
    y -= 30

    c.setFont("Helvetica", 11)
    for line in lines:
        c.drawString(60, y, line)
        y -= 18

    c.showPage()
    c.save()


def _render_scanned_pdf(path: Path, header: str, lines: list[str]):
    """Render the invoice to a raster image, then embed in a PDF with no text layer.
    This forces the agent's OCR fallback to kick in."""
    width, height = 1240, 1754  # ~A4 @ 150dpi

    img = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(img)

    # Try a real font, fall back to default if not installed.
    try:
        font_header = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 36)
        font_body = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 22)
    except (OSError, IOError):
        font_header = ImageFont.load_default()
        font_body = ImageFont.load_default()

    x, y = 80, 80
    draw.text((x, y), header, fill="black", font=font_header)
    y += 70

    for line in lines:
        draw.text((x, y), line, fill="black", font=font_body)
        y += 32

    # Add light noise so OCR confidence reflects "scanned" reality.
    pixels = img.load()
    import random
    random.seed(42)
    for _ in range(width * height // 200):
        px, py = random.randint(0, width - 1), random.randint(0, height - 1)
        shade = random.randint(180, 230)
        pixels[px, py] = (shade, shade, shade)

    # Save as image-only PDF.
    img.save(str(path), "PDF", resolution=150.0)


# ── Driver ───────────────────────────────────────────────────────────────────

def main():
    for out_dir in OUT_DIRS:
        print(f"Writing to: {out_dir}")
        for filename, spec in INVOICES.items():
            out = out_dir / filename
            if spec["render"] == "text":
                _render_text_pdf(out, spec["header"], spec["lines"])
            elif spec["render"] == "scanned":
                _render_scanned_pdf(out, spec["header"], spec["lines"])
            print(f"  ✓ {filename}")
    print(f"\nDone. {len(INVOICES)} PDFs written to {len(OUT_DIRS)} locations.")


if __name__ == "__main__":
    main()
