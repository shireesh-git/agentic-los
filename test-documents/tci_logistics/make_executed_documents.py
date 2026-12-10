"""DEMO executed documents for the Transport Corporation of India walk-through (UAT): ₹100 Cr term loan, 84 months,
for fleet and warehouse expansion, secured by hypothecation of the vehicles and a mortgage of the warehouse land.
See ../executed_documents.py.

    python test-documents/tci_logistics/make_executed_documents.py
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from executed_documents import write_all  # noqa: E402

AMOUNT = "Rs 100.00 crore (Rupees One Hundred Crore)"
SPEC = {
    "name": "Transport Corporation Of India Limited", "cin": "L70109TG1995PLC019116",
    "case_id": "UAT", "reference": "SL/UAT-TCI", "amount": AMOUNT,
    "facility_words": "a term loan for 84 months", "facility_title": "Term Loan Facility",
    "terms": [("Facility", "Term loan"), ("Amount", AMOUNT), ("Tenor", "84 months including a 6-month moratorium"),
              ("Pricing", "MCLR + 1.00% p.a."),
              ("Purpose", "Fleet renewal and expansion of multimodal warehousing"),
              ("Security", "First charge by hypothecation of the vehicles financed and by mortgage of the warehouse "
                           "land and building"),
              ("Covenants", "DSCR >= 1.20x; Debt/Equity <= 1.5x; quarterly submission of financial statements")],
    "repayment": "The Borrower shall repay the loan in 26 quarterly instalments after the moratorium, maintain the "
                 "covenants above and submit quarterly financial statements.",
    "stamp_state": "Telangana",
    "security_title": "Security Documents — Memorandum of Entry and Deed of Hypothecation",
    "security_items": ["1. Memorandum of entry recording the deposit of title deeds: first charge by way of equitable "
                       "mortgage on the warehouse land and building financed.",
                       "2. Deed of hypothecation: first charge on the vehicles financed under the facility.",
                       "Security cover: 1.40x of the facility."],
    "vetted": "the board resolution, the facility agreement, the memorandum of entry, the deed of hypothecation and "
              "the title documents of the warehouse land; the title is clear and marketable",
    "insured": "Policy: Marine Cargo, Motor Fleet and Industrial All Risks, covering the vehicles and the warehouse "
               "building financed, sum insured Rs 140.00 crore.",
    "charge_words": "the mortgage of the warehouse land and building and the hypothecation of the vehicles financed",
}

if __name__ == "__main__":
    for p in write_all(SPEC, HERE / "executed_documents"):
        print(p)
