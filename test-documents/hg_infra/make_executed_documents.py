"""DEMO executed documents for the H.G. Infra Engineering walk-through (UAT): ₹200 Cr fund-based working capital
(cash credit / WCDL), 12 months, as recommended in the bank's CAM (demo/bank_cam), secured by hypothecation of
current assets. See ../executed_documents.py.

    python test-documents/hg_infra/make_executed_documents.py
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from executed_documents import write_all  # noqa: E402

AMOUNT = "Rs 200.00 crore (Rupees Two Hundred Crore)"
SPEC = {
    "name": "H.G. Infra Engineering Limited", "cin": "L45201RJ2003PLC018049",
    "case_id": "UAT", "reference": "SL/UAT-HGIEL", "amount": AMOUNT,
    "facility_words": "a fund-based working capital facility (cash credit / working capital demand loan) for 12 months",
    "facility_title": "Working Capital Facility",
    "terms": [("Facility", "Fund-based working capital: cash credit / working capital demand loan"), ("Amount", AMOUNT),
              ("Tenor", "12 months, renewable on review"), ("Pricing", "MCLR + 1.00% p.a."),
              ("Purpose", "Working capital for road EPC, hybrid annuity (HAM) and solar EPC execution"),
              ("Security", "Hypothecation of current assets (stock, receivables and contract work in progress), first "
                           "pari passu with the working capital consortium"),
              ("Covenants", "Current ratio >= 1.25x; Debt/EBITDA <= 3.0x; receivables older than 90 days excluded "
                            "from drawing power"),
              ("Conditions", "Monthly stock and book-debt statements; quarterly order-book and HAM monetisation update")],
    "repayment": "Cash credit repayable on demand and renewed annually; each WCDL tranche repaid on its due date from "
                 "contract receipts.",
    "stamp_state": "Rajasthan",
    "security_title": "Security Documents — Deed of Hypothecation",
    "security_items": ["Deed of hypothecation: first pari passu charge, with the working capital consortium, on the "
                       "current assets of the Borrower (stock, receivables and contract work in progress).",
                       "Pari passu letters from the consortium lenders (demo).",
                       "Drawing power from monthly stock and book-debt statements with a 90-day receivable cut-off."],
    "vetted": "the board resolution, the facility agreement, the deed of hypothecation and the pari passu letters",
    "insured": "Policy: Contractor's All Risks and Industrial All Risks (fire and allied perils), covering plant, "
               "machinery and stock at the project sites, sum insured Rs 600.00 crore.",
    "charge_words": "the hypothecation of current assets (first pari passu charge)",
}

if __name__ == "__main__":
    for p in write_all(SPEC, HERE / "executed_documents"):
        print(p)
