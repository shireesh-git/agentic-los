"""Uploads in any format: Word, Excel, CSV, PowerPoint, images, text are turned into a PDF at upload, so every
reader works on them unchanged — an Excel bank statement is read as a statement, a Word GST summary as GST."""

import io
import zipfile
from datetime import date, timedelta
from pathlib import Path

import pymupdf
import pytest

from src.flow import to_pdf
from src.flow.acquire import readers as r


def _text(pdf: bytes) -> str:
    with pymupdf.open(stream=pdf, filetype="pdf") as d:
        return "\n".join(p.get_text() for p in d)


def _docx(paras: list[str], table: list[list[str]] | None = None) -> bytes:
    w = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
    body = "".join(f"<w:p><w:r><w:t>{p}</w:t></w:r></w:p>" for p in paras)
    if table:
        body += "<w:tbl>" + "".join("<w:tr>" + "".join(f"<w:tc><w:p><w:r><w:t>{c}</w:t></w:r></w:p></w:tc>" for c in row)
                                    + "</w:tr>" for row in table) + "</w:tbl>"
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("[Content_Types].xml", "<Types/>")
        z.writestr("word/document.xml", f'<?xml version="1.0"?><w:document {w}><w:body>{body}</w:body></w:document>')
    return buf.getvalue()


def _xlsx_statement() -> tuple[bytes, float]:
    import openpyxl
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["HDFC BANK LTD"])
    ws.append(["Account Name : ACME POLYMERS PRIVATE LIMITED"])
    ws.append(["Account No : 50200012345678"])
    ws.append(["Statement From : 01/04/2025 To : 30/09/2025"])
    ws.append(["Date", "Narration", "Withdrawal Amt.", "Deposit Amt.", "Closing Balance"])
    bal, sales, d = 1_000_000.0, 0.0, date(2025, 4, 1)
    ws.append([d, "Opening Balance", None, None, bal])
    while d <= date(2025, 9, 30):
        bal += 1_250_000.0
        sales += 1_250_000.0
        ws.append([d, "NEFT CR CUSTOMER LTD", None, 1_250_000.0, bal])
        bal -= 900_000.0
        ws.append([d + timedelta(days=1), "RTGS DR SUPPLIER", 900_000.0, None, bal])
        d += timedelta(days=5)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue(), sales


def test_an_excel_bank_statement_is_read_as_a_statement(tmp_path):
    content, sales = _xlsx_statement()
    name, pdf = to_pdf.convert("statement.xlsx", content)
    assert name == "statement.pdf" and pdf.startswith(b"%PDF")
    path = tmp_path / name
    path.write_bytes(pdf)
    p = r.read_bank_statement(path)["payload"]
    assert len(p["months"]) == 6 and p["account_no"] == "50200012345678"
    assert p["total_credits_cr"] == pytest.approx(sales / 1e7, abs=0.01)


def test_a_csv_statement_is_read_too(tmp_path):
    rows = ["Date,Narration,Debit,Credit,Balance", "01/04/2025,Opening Balance,,,100000.00"]
    bal = 100000.0
    for i in range(0, 180, 3):
        d = date(2025, 4, 1) + timedelta(days=i)
        bal += 50000
        rows.append(f"{d:%d/%m/%Y},NEFT CR CUSTOMER,,50000.00,{bal:.2f}")
    _, pdf = to_pdf.convert("stmt.csv", "\n".join(rows).encode())
    (tmp_path / "s.pdf").write_bytes(pdf)
    assert len(r.read_bank_statement(tmp_path / "s.pdf")["payload"]["months"]) == 6


def test_a_word_document_keeps_its_paragraphs_and_tables(tmp_path):
    doc = _docx(["GST Returns Summary", "GSTIN : 24AAACA1234A1Z5", "Legal Name : ACME POLYMERS PRIVATE LIMITED",
                 "Aggregate turnover FY 2024-25 (PAN level, Rs Cr) : 174.00"],
                [["Return period", "Taxable value (Rs Cr)", "Tax paid (Rs Cr)", "Filed on", "Status"],
                 ["Apr-2024", "14.50", "1.44", "18/05/2024", "Filed on time"]])
    name, pdf = to_pdf.convert("gst summary.docx", doc)
    (tmp_path / name).write_bytes(pdf)
    g = r.read_gst(tmp_path / name)["payload"]
    assert g["aggregate_turnover_fy2025_cr"] == 174.0 and g["gstin"] == "24AAACA1234A1Z5"
    assert len(g["returns"]) == 1                                     # the Word table is read as a table


def test_images_text_and_other_formats_become_pdfs():
    from PIL import Image
    png = io.BytesIO()
    Image.new("RGB", (400, 200), "white").save(png, "PNG")
    tiff = io.BytesIO()
    frames = [Image.new("RGB", (300, 300), c) for c in ("white", "grey")]
    frames[0].save(tiff, "TIFF", save_all=True, append_images=frames[1:])
    for name, content, want in [
        ("scan.png", png.getvalue(), None),
        ("pages.tiff", tiff.getvalue(), None),
        ("note.txt", b"Board resolution dated 1 April 2025\nResolved that the borrowing is approved", "Resolved"),
        ("letter.rtf", rb"{\rtf1\ansi{\fonttbl{\f0 Arial;}}\f0 Sanction letter\par Facility: term loan}", "Sanction"),
        ("page.html", b"<html><body><h1>KYC</h1><table><tr><td>PAN</td><td>AAACA1234A</td></tr></table></body></html>",
         "AAACA1234A"),
    ]:
        out, pdf = to_pdf.convert(name, content)
        assert out.endswith(".pdf") and pdf.startswith(b"%PDF"), name
        if want:
            assert want in _text(pdf), name
    with pymupdf.open(stream=to_pdf.convert("pages.tiff", tiff.getvalue())[1], filetype="pdf") as d:
        assert len(d) == 2                                            # one page per frame


def test_powerpoint_and_opendocument_text_is_kept():
    a = 'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"'
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("ppt/presentation.xml", "<p/>")
        z.writestr("ppt/slides/slide1.xml", f"<s {a}><a:p><a:r><a:t>Company profile</a:t></a:r></a:p></s>")
    assert "Company profile" in _text(to_pdf.convert("deck.pptx", buf.getvalue())[1])
    t = 'xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0"'
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("content.xml", f"<doc {t}><text:p>Charge created in favour of the bank</text:p></doc>")
    assert "Charge created" in _text(to_pdf.convert("charge.odt", buf.getvalue())[1])


def test_the_type_is_told_by_the_content_not_only_the_name():
    doc = _docx(["Certificate of incorporation"])
    assert to_pdf.convert("upload", doc)[1].startswith(b"%PDF")                       # no extension at all
    _, pdf = to_pdf.convert("report.PDF", b"%PDF-1.4 minimal")
    assert pdf == b"%PDF-1.4 minimal"                                                  # a PDF is kept as it is


def test_a_file_that_cannot_be_read_says_what_to_upload_instead(monkeypatch):
    monkeypatch.setattr(to_pdf, "_soffice", lambda: None)
    ole = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\0" * 512
    with pytest.raises(to_pdf.UnsupportedDocument, match=r"save it as \.xlsx or PDF"):
        to_pdf.convert("old.xls", ole)
    with pytest.raises(to_pdf.UnsupportedDocument, match="cannot be read"):
        to_pdf.convert("setup.exe", b"MZ\x90\x00")
    with pytest.raises(to_pdf.UnsupportedDocument, match="damaged or password-protected"):
        to_pdf.convert("broken.docx", b"PK\x03\x04 not really a zip")
    with pytest.raises(to_pdf.UnsupportedDocument, match="empty"):
        to_pdf.convert("empty.pdf", b"")


def test_the_original_is_kept_beside_the_pdf(tmp_path):
    to_pdf.keep_original(tmp_path, "statement.xlsx", b"xlsx bytes")
    assert (tmp_path / "_originals" / "statement.xlsx").read_bytes() == b"xlsx bytes"
    to_pdf.keep_original(tmp_path, "already.pdf", b"%PDF")
    assert not (tmp_path / "_originals" / "already.pdf").exists()


def test_the_upload_handlers_turn_an_unreadable_file_into_a_clear_message():
    from src.application.errors import InvalidRequestError
    from src.flow.service import FlowService
    name, pdf = FlowService._as_pdf("statement.xlsx", _xlsx_statement()[0])
    assert name == "statement.pdf" and pdf.startswith(b"%PDF")
    with pytest.raises(InvalidRequestError, match="cannot be read"):
        FlowService._as_pdf("setup.exe", b"MZ\x90\x00")
