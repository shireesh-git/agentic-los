"""DEMO executed documents for the Titan Company walk-through (UAT): ₹300 Cr fund-based working capital
(cash credit / WCDL), 12 months, secured by hypothecation of current assets. See ../executed_documents.py.

    python test-documents/titan_company/make_executed_documents.py
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from executed_documents import write_all  # noqa: E402

AMOUNT = "Rs 300.00 crore (Rupees Three Hundred Crore)"
SPEC = {
    "name": "Titan Company Limited", "cin": "L74999TZ1984PLC001456",
    "case_id": "UAT", "reference": "SL/UAT-TITAN", "amount": AMOUNT,
    "facility_words": "a fund-based working capital facility (cash credit / working capital demand loan) for 12 months",
    "facility_title": "Working Capital Facility",
    "terms": [("Facility", "Fund-based working capital: cash credit / working capital demand loan"), ("Amount", AMOUNT),
              ("Tenor", "12 months, renewable on review"), ("Pricing", "MCLR + 0.50% p.a."),
              ("Purpose", "Working capital for jewellery, watches and eyewear: inventory and receivables"),
              ("Security", "Hypothecation of current assets (inventory and receivables), first pari passu with the "
                           "working capital consortium"),
              ("Covenants", "Current ratio >= 1.33x; TOL/TNW <= 2.0x; receivables older than 90 days excluded "
                            "from drawing power"),
              ("Conditions", "Monthly stock and book-debt statements; gold inventory valued at the lower of cost and "
                             "market")],
    "repayment": "Cash credit repayable on demand and renewed annually; each WCDL tranche repaid on its due date.",
    "stamp_state": "Tamil Nadu",
    "security_title": "Security Documents — Deed of Hypothecation",
    "security_items": ["Deed of hypothecation: first pari passu charge, with the working capital consortium, on the "
                       "current assets of the Borrower (inventory and receivables).",
                       "Pari passu letters from the consortium lenders (demo).",
                       "Drawing power from monthly stock and book-debt statements with a 90-day receivable cut-off."],
    "vetted": "the board resolution, the facility agreement, the deed of hypothecation and the pari passu letters",
    "insured": "Policy: Jewellers' Block and Industrial All Risks (fire and allied perils), covering stock in "
               "stores, factories and transit, sum insured Rs 900.00 crore.",
    "charge_words": "the hypothecation of current assets (first pari passu charge)",
}

if __name__ == "__main__":
    for p in write_all(SPEC, HERE / "executed_documents"):
        print(p)
