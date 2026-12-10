"""DEMO executed documents for the Infosys walk-through (UAT): ₹500 Cr non-fund-based working capital (bank
guarantees and letters of credit), 12 months, secured by a lien on fixed deposits. Insurance does not apply to a
deposit-secured sanction, and charge registration is a later condition, so five documents are needed at CAD.
See ../executed_documents.py.

    python test-documents/infosys/make_executed_documents.py
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from executed_documents import write_all  # noqa: E402

AMOUNT = "Rs 500.00 crore (Rupees Five Hundred Crore)"
SPEC = {
    "name": "Infosys Limited", "cin": "L85110KA1981PLC013115",
    "case_id": "UAT", "reference": "SL/UAT-INFY", "amount": AMOUNT,
    "facility_words": "a non-fund based working capital facility (bank guarantees and letters of credit) for 12 months",
    "facility_title": "Non-fund Based Working Capital Facility",
    "terms": [("Facility", "Non-fund based working capital: bank guarantees and letters of credit"), ("Amount", AMOUNT),
              ("Tenor", "12 months, renewable on review"), ("Commission", "0.75% p.a. on the guarantees issued"),
              ("Purpose", "Performance guarantees for client contracts"),
              ("Security", "Lien on fixed deposits of the Borrower with the Bank, with 100% margin"),
              ("Conditions", "Each guarantee is issued against a contract; the lien is released only after the "
                             "guarantees expire")],
    "repayment": "Guarantees are issued for the contract period; any amount invoked is payable by the Borrower on demand.",
    "stamp_state": "Karnataka",
    "security_title": "Security Documents — Deed of Lien on Fixed Deposits",
    "security_items": ["Deed of lien: first lien on the fixed deposits of the Borrower with the Bank, with 100% margin.",
                       "Deposit receipts duly discharged and held by the Bank.",
                       "Security cover: 1.00x of the facility."],
    "vetted": "the board resolution, the facility agreement and the deed of lien on the fixed deposits",
    "insured": "Not applicable: the facility is secured by a lien on fixed deposits; no insured asset is charged.",
    "charge_words": "the lien on the fixed deposits",
}

if __name__ == "__main__":
    for p in write_all(SPEC, HERE / "executed_documents"):
        print(p)
