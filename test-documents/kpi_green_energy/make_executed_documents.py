"""DEMO executed documents for the KPI Green Energy walk-through (UAT): ₹300 Cr term loan, 120 months, for a
solar-wind hybrid project, secured by a mortgage of the project assets. See ../executed_documents.py.

    python test-documents/kpi_green_energy/make_executed_documents.py
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from executed_documents import write_all  # noqa: E402

AMOUNT = "Rs 300.00 crore (Rupees Three Hundred Crore)"
SPEC = {
    "name": "KPI Green Energy Limited", "cin": "L40102GJ2008PLC083302",
    "case_id": "UAT", "reference": "SL/UAT-KPIGEL", "amount": AMOUNT,
    "facility_words": "a term loan for 120 months", "facility_title": "Term Loan Facility",
    "terms": [("Facility", "Term loan"), ("Amount", AMOUNT), ("Tenor", "120 months including a 12-month moratorium"),
              ("Pricing", "MCLR + 1.25% p.a."),
              ("Purpose", "Part-finance of a 150 MW solar-wind hybrid captive power project in Gujarat"),
              ("Security", "First charge by way of mortgage on the project land and hypothecation of the project's "
                           "movable assets (modules, turbines, inverters); assignment of the power purchase agreements"),
              ("Covenants", "DSCR >= 1.20x; Debt/Equity <= 3.0x; debt service reserve of two quarters")],
    "repayment": "The Borrower shall repay the loan in 36 quarterly instalments after the moratorium, keep the debt "
                 "service reserve and submit quarterly generation and financial statements.",
    "stamp_state": "Gujarat",
    "security_title": "Security Documents — Memorandum of Entry and Deed of Hypothecation",
    "security_items": ["1. Memorandum of entry recording the deposit of title deeds: first charge by way of equitable "
                       "mortgage on the project land in Bharuch district, Gujarat.",
                       "2. Deed of hypothecation: first charge on the project's movable assets (modules, wind "
                       "turbines, inverters, transmission line).",
                       "3. Assignment of the power purchase agreements and the trust and retention account."],
    "vetted": "the board resolution, the facility agreement, the memorandum of entry, the deed of hypothecation and "
              "the title documents of the project land; the title is clear and marketable",
    "insured": "Policy: Industrial All Risks and Business Interruption, covering the 150 MW hybrid project's modules, "
               "turbines and inverters, sum insured Rs 450.00 crore.",
    "charge_words": "the mortgage of the project land and the hypothecation of the project's movable assets",
}

if __name__ == "__main__":
    for p in write_all(SPEC, HERE / "executed_documents"):
        print(p)
