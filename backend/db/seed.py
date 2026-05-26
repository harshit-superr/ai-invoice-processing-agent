"""
Run this once to seed the PO master table.
python seed.py
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

from db.database import init_db, db_context

POS = [
    # ── Happy path PO ──────────────────────────────────────────────────────
    ("PO-1042", "Acme Supplies Ltd",       85000,   0,      "INR", "OPEN"),

    # ── Edge case 1: scanned invoice matches this PO ───────────────────────
    ("PO-2031", "Office Depot India",      32500,   0,      "INR", "OPEN"),

    # ── Edge case 3: fuzzy match — no PO ref on invoice ───────────────────
    ("PO-2087", "TechParts Co",            120000,  0,      "INR", "OPEN"),

    # ── Edge case 4: partially paid — overage scenario ────────────────────
    ("PO-3055", "BuildMart Pvt Ltd",       85000,   60000,  "INR", "PARTIALLY_PAID"),

    # ── Closed PO — reject any invoice against this ───────────────────────
    ("PO-4022", "Global Freight Co",       75000,   75000,  "INR", "CLOSED"),

    # ── Filler rows for a realistic dashboard ─────────────────────────────
    ("PO-5001", "Sharma Logistics",        250000,  0,      "INR", "OPEN"),
    ("PO-5002", "Apex IT Solutions",       180000,  90000,  "INR", "PARTIALLY_PAID"),
    ("PO-5003", "Delta Packaging",         45000,   45000,  "INR", "CLOSED"),
    ("PO-5004", "Sunrise Electricals",     62000,   0,      "INR", "OPEN"),
    ("PO-5005", "Metro Office Supplies",   28000,   0,      "INR", "OPEN"),
    ("PO-5006", "Zenith Consulting",       500000,  200000, "INR", "PARTIALLY_PAID"),
    ("PO-5007", "BlueSky Couriers",        15000,   0,      "INR", "OPEN"),
    ("PO-5008", "Pioneer Tech Ltd",        340000,  340000, "INR", "CLOSED"),
    ("PO-5009", "National Printers",       22000,   0,      "INR", "OPEN"),
    ("PO-5010", "Reliable Hardware Co",    95000,   0,      "INR", "OPEN"),
]


def seed():
    print("Initialising database...")
    init_db()

    print("Seeding purchase orders...")
    with db_context() as conn:
        # Clear existing seed data (safe for dev)
        conn.execute("DELETE FROM purchase_orders")
        conn.executemany(
            """
            INSERT INTO purchase_orders
                (po_number, vendor_name, total_amount, paid_amount, currency, status)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            POS
        )

    print(f"✓ Seeded {len(POS)} purchase orders.")
    print("\nPO Summary:")
    print(f"  OPEN:            {sum(1 for p in POS if p[5] == 'OPEN')}")
    print(f"  PARTIALLY_PAID:  {sum(1 for p in POS if p[5] == 'PARTIALLY_PAID')}")
    print(f"  CLOSED:          {sum(1 for p in POS if p[5] == 'CLOSED')}")


if __name__ == "__main__":
    seed()