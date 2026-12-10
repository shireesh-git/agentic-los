"""Any document an officer uploads, as a PDF: every reader in the LOS reads PDFs, so other formats are converted
once, at upload, and the original is kept beside the PDF.

    PDF                      as it is
    Word  .docx .docm .odt   paragraphs and tables (tables stay ruled tables, so statements in Word read as tables)
    Excel .xlsx .xlsm .ods   each sheet as a ruled table; numbers with two decimals, dates as dd/mm/yyyy
          .csv .tsv
    PowerPoint .pptx .odp    the text of each slide
    Images .jpg .png .tif …  one page per image (and per frame of a multi-page TIFF); read by OCR where installed
    Text  .txt .rtf .html .htm .xml .md .json .eml
    Old binary Office  .doc .xls .ppt   through LibreOffice when it is installed on the server, else the officer
                                        is asked to save it as .docx / .xlsx / PDF

No new dependency: Office Open XML and OpenDocument are zipped XML, read with the standard library; Excel with
openpyxl; images with PyMuPDF; the PDF is written with reportlab (all already in requirements.txt).
"""

from __future__ import annotations

import csv
import io
import re
import shutil
import subprocess
import tempfile
import zipfile
from datetime import date, datetime
from pathlib import Path
from typing import Optional
from xml.etree import ElementTree as ET

IMAGES = {"jpg", "jpeg", "png", "tif", "tiff", "bmp", "gif", "webp", "jfif"}
WORD = {"docx", "docm", "dotx", "odt"}
SHEETS = {"xlsx", "xlsm", "xltx", "ods", "csv", "tsv"}
SLIDES = {"pptx", "ppsx", "odp"}
TEXT = {"txt", "text", "rtf", "html", "htm", "xml", "md", "json", "eml", "log"}
LEGACY = {"doc", "xls", "ppt", "rtf", "wpd", "pages", "numbers", "key"}       # LibreOffice converts these
ACCEPTED = sorted({"pdf"} | IMAGES | WORD | SHEETS | SLIDES | TEXT | {"doc", "xls", "ppt"})
# the file chooser's accept= list (the server is the real check)
ACCEPT_ATTR = ",".join("." + e for e in ACCEPTED)


class UnsupportedDocument(ValueError):
    """A file this server cannot turn into a readable document; the message says what to upload instead."""


def _kind(name: str, content: bytes) -> str:
    """The file's real type: by its first bytes where they say, else by its extension."""
    ext = Path(name or "").suffix.lower().lstrip(".")
    if content[:5] == b"%PDF-" or content[:1024].find(b"%PDF-") >= 0 and ext == "pdf":
        return "pdf"
    if content[:4] == b"PK\x03\x04":
        try:
            names = set(zipfile.ZipFile(io.BytesIO(content)).namelist())
        except zipfile.BadZipFile:
            names = set()
        if "word/document.xml" in names:
            return "docx"
        if "xl/workbook.xml" in names:
            return "xlsx"
        if "ppt/presentation.xml" in names:
            return "pptx"
        if "content.xml" in names:
            return {"odt": "odt", "ods": "ods", "odp": "odp"}.get(ext, "odt")
    if content[:8] == b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1":            # old binary Office (doc / xls / ppt)
        return ext if ext in ("doc", "xls", "ppt") else "doc"
    if content[:5] == b"{\\rtf":
        return "rtf"
    for sig, k in ((b"\xff\xd8\xff", "jpg"), (b"\x89PNG", "png"), (b"II*\x00", "tif"), (b"MM\x00*", "tif"),
                   (b"GIF8", "gif"), (b"BM", "bmp")):
        if content.startswith(sig):
            return k
    if content[:4] == b"RIFF" and content[8:12] == b"WEBP":
        return "webp"
    return ext


# ── reading each format into blocks: ("h", text) | ("p", text) | ("table", rows) ─────────────────────────────────

_W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def _docx_blocks(content: bytes) -> list:
    root = ET.fromstring(zipfile.ZipFile(io.BytesIO(content)).read("word/document.xml"))
    body = root.find(f"{_W}body")
    out = []

    def text_of(el) -> str:
        parts = []
        for node in el.iter():
            if node.tag == f"{_W}t" and node.text:
                parts.append(node.text)
            elif node.tag in (f"{_W}tab",):
                parts.append("\t")
            elif node.tag in (f"{_W}br", f"{_W}cr"):
                parts.append("\n")
        return "".join(parts).strip()

    for el in list(body) if body is not None else []:
        if el.tag == f"{_W}p":
            t = text_of(el)
            if t:
                style = el.find(f"{_W}pPr/{_W}pStyle")
                head = style is not None and "heading" in (style.get(f"{_W}val") or "").lower()
                out.append(("h" if head else "p", t))
        elif el.tag == f"{_W}tbl":
            rows = [[text_of(tc) for tc in tr.findall(f"{_W}tc")] for tr in el.findall(f"{_W}tr")]
            if rows:
                out.append(("table", rows))
    return out


_ODF_TEXT = "{urn:oasis:names:tc:opendocument:xmlns:text:1.0}"
_ODF_TABLE = "{urn:oasis:names:tc:opendocument:xmlns:table:1.0}"


def _odf_blocks(content: bytes) -> list:
    root = ET.fromstring(zipfile.ZipFile(io.BytesIO(content)).read("content.xml"))
    out = []

    def text_of(el) -> str:
        return " ".join("".join(el.itertext()).split())

    def walk(el):
        for ch in el:
            if ch.tag == f"{_ODF_TABLE}table":
                rows = []
                for tr in ch.iter(f"{_ODF_TABLE}table-row"):
                    cells = []
                    for tc in tr.findall(f"{_ODF_TABLE}table-cell"):
                        rep = int(tc.get(f"{_ODF_TABLE}number-columns-repeated") or 1)
                        cells += [text_of(tc)] * min(rep, 50)
                    while cells and not cells[-1]:
                        cells.pop()
                    if cells:
                        rows.append(cells)
                if rows:
                    out.append(("table", rows))
            elif ch.tag in (f"{_ODF_TEXT}p", f"{_ODF_TEXT}h"):
                t = text_of(ch)
                if t:
                    out.append(("h" if ch.tag == f"{_ODF_TEXT}h" else "p", t))
            else:
                walk(ch)
    walk(root)
    return out


def _cell(v) -> str:
    if v is None:
        return ""
    if isinstance(v, (datetime, date)):
        return v.strftime("%d/%m/%Y")
    if isinstance(v, bool):
        return str(v)
    if isinstance(v, float) or isinstance(v, int):
        return f"{v:,.2f}" if isinstance(v, float) or abs(v) >= 1000 else str(v)
    return str(v).strip()


def _xlsx_blocks(content: bytes) -> list:
    import openpyxl
    wb = openpyxl.load_workbook(io.BytesIO(content), data_only=True, read_only=True)
    out = []
    for ws in wb.worksheets:
        rows = []
        for r in ws.iter_rows(values_only=True):
            cells = [_cell(v) for v in r]
            while cells and not cells[-1]:
                cells.pop()
            if any(cells):
                rows.append(cells)
        if rows:
            out += [("h", ws.title), *_split_table(rows)]
    return out


def _split_table(rows: list) -> list:
    """A sheet's rows: label: value lines above the table stay text (a statement's header), the rest a table."""
    width = max(len(r) for r in rows)
    out, i = [], 0
    while i < len(rows) and sum(1 for c in rows[i] if c) <= 2 and width > 3:
        out.append(("p", "  ".join(c for c in rows[i] if c)))
        i += 1
    if rows[i:]:
        out.append(("table", rows[i:]))
    return out


def _csv_blocks(content: bytes, delim: Optional[str]) -> list:
    text = _decode(content)
    try:
        dialect = csv.Sniffer().sniff(text[:4000], delimiters=delim or ",;\t|")
    except csv.Error:
        dialect = csv.excel_tab if delim == "\t" else csv.excel
    rows = [[c.strip() for c in r] for r in csv.reader(io.StringIO(text), dialect) if any(c.strip() for c in r)]
    return _split_table(rows) if rows else []


_A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"


def _pptx_blocks(content: bytes) -> list:
    z = zipfile.ZipFile(io.BytesIO(content))
    slides = sorted((n for n in z.namelist() if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)),
                    key=lambda n: int(re.search(r"(\d+)", n).group(1)))
    out = []
    for k, n in enumerate(slides, 1):
        root = ET.fromstring(z.read(n))
        out.append(("h", f"Slide {k}"))
        for p in root.iter(f"{_A}p"):
            t = "".join(x.text or "" for x in p.iter(f"{_A}t")).strip()
            if t:
                out.append(("p", t))
    return out


def _decode(content: bytes) -> str:
    for enc in ("utf-8-sig", "utf-16", "cp1252"):
        try:
            return content.decode(enc)
        except UnicodeDecodeError:
            continue
    return content.decode("latin-1", errors="replace")


def _rtf_text(content: bytes) -> str:
    """Plain text of an RTF file: control words and groups such as the font table dropped."""
    s = content.decode("latin-1", errors="replace")
    s = re.sub(r"\{\\\*[^{}]*\}|\{\\(?:fonttbl|colortbl|stylesheet|info)[^{}]*(?:\{[^{}]*\}[^{}]*)*\}", "", s)
    s = re.sub(r"\\'([0-9a-f]{2})", lambda m: bytes.fromhex(m.group(1)).decode("cp1252", errors="replace"), s)
    s = re.sub(r"\\(par|line|row)\b ?", "\n", s)
    s = re.sub(r"\\(tab|cell)\b ?", "\t", s)
    s = re.sub(r"\\[a-zA-Z]+-?\d* ?|\\[^a-zA-Z]|[{}]", "", s)
    return s


def _text_blocks(kind: str, content: bytes) -> list:
    if kind == "rtf":
        text = _rtf_text(content)
    elif kind == "eml":
        import email
        from email import policy
        msg = email.message_from_bytes(content, policy=policy.default)
        body = msg.get_body(preferencelist=("plain", "html"))
        text = "\n".join(f"{h}: {msg[h]}" for h in ("From", "To", "Date", "Subject") if msg[h]) + "\n\n" + (
            body.get_content() if body else "")
        if body is not None and body.get_content_type() == "text/html":
            text = _html_text(text)
    else:
        text = _decode(content)
        if kind in ("html", "htm", "xml"):
            text = _html_text(text)
    out = []
    for para in re.split(r"\n", text):
        cells = [c.strip() for c in para.split("\t")]
        out.append(("p", "    ".join(cells).rstrip()) if para.strip() else ("p", ""))
    return out


def _html_text(s: str) -> str:
    s = re.sub(r"(?is)<(script|style)\b.*?</\1>", "", s)
    s = re.sub(r"(?i)<\s*(br|/p|/div|/tr|/h\d|/li)\b[^>]*>", "\n", s)
    s = re.sub(r"(?i)<\s*/t[dh]\s*>", "\t", s)
    s = re.sub(r"<[^>]+>", "", s)
    import html
    return html.unescape(s)


# ── writing the PDF ─────────────────────────────────────────────────────────

def _esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("\n", "<br/>")


def _blocks_pdf(blocks: list, title: str) -> bytes:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.platypus import LongTable, Paragraph, SimpleDocTemplate, Spacer, TableStyle

    widest = max([len(r) for k, b in blocks if k == "table" for r in b] or [0])
    size = landscape(A4) if widest > 5 else A4
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=size, leftMargin=12 * mm, rightMargin=12 * mm, topMargin=12 * mm,
                            bottomMargin=12 * mm, title=title)
    ss = getSampleStyleSheet()
    body = ss["BodyText"].clone("b", fontSize=9, leading=11)
    head = ss["Heading3"]
    story = []
    for kind, b in blocks:
        if kind == "h":
            story.append(Paragraph(_esc(b), head))
        elif kind == "p":
            story.append(Paragraph(_esc(b), body) if b else Spacer(1, 4))
        else:
            ncol = max(len(r) for r in b)
            fs = 8 if ncol <= 8 else 7 if ncol <= 12 else 6
            cell = body.clone("c", fontSize=fs, leading=fs + 1.5)
            avail = doc.width
            # each column as wide as its longest text, within the page
            lens = [max(min(len(r[i]) if i < len(r) else 0, 60) for r in b) + 2 for i in range(ncol)]
            widths = [avail * n / sum(lens) for n in lens]
            data = [[Paragraph(_esc(r[i]) if i < len(r) else "", cell) for i in range(ncol)] for r in b]
            t = LongTable(data, colWidths=widths, repeatRows=1)
            t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.4, colors.grey), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                                   ("BACKGROUND", (0, 0), (-1, 0), colors.whitesmoke)]))
            story += [t, Spacer(1, 6)]
    if not story:
        raise UnsupportedDocument("The file has no text to read")
    doc.build(story)
    return buf.getvalue()


def _image_pdf(content: bytes, kind: str) -> bytes:
    import pymupdf
    try:
        with pymupdf.open(stream=content, filetype=kind) as img:
            return img.convert_to_pdf()
    except Exception:
        from PIL import Image                                      # formats PyMuPDF does not open (e.g. WebP)
        im = Image.open(io.BytesIO(content))
        frames = []
        for i in range(getattr(im, "n_frames", 1)):
            im.seek(i)
            frames.append(im.convert("RGB"))
        buf = io.BytesIO()
        frames[0].save(buf, "PDF", save_all=True, append_images=frames[1:], resolution=200)
        return buf.getvalue()


def _soffice() -> Optional[str]:
    for c in ("soffice", "libreoffice", r"C:\Program Files\LibreOffice\program\soffice.exe",
              r"C:\Program Files (x86)\LibreOffice\program\soffice.exe"):
        if shutil.which(c) or Path(c).is_file():
            return shutil.which(c) or c
    return None


def _libreoffice_pdf(content: bytes, kind: str) -> Optional[bytes]:
    exe = _soffice()
    if not exe:
        return None
    with tempfile.TemporaryDirectory() as d:
        src = Path(d) / f"in.{kind}"
        src.write_bytes(content)
        try:
            subprocess.run([exe, "--headless", "--convert-to", "pdf", "--outdir", d, str(src)],
                           capture_output=True, timeout=120, check=False)
        except (OSError, subprocess.TimeoutExpired):
            return None
        out = Path(d) / "in.pdf"
        return out.read_bytes() if out.is_file() else None


def convert(file_name: str, content: bytes) -> tuple[str, bytes]:
    """(the PDF's file name, the PDF) for an uploaded file. Raises UnsupportedDocument, saying what to upload
    instead, for a file that cannot be read."""
    if not content:
        raise UnsupportedDocument("The file is empty")
    kind = _kind(file_name, content)
    stem = Path(file_name or "document").stem or "document"
    if kind == "pdf":
        return Path(file_name or "document.pdf").name if (file_name or "").lower().endswith(".pdf") \
            else f"{stem}.pdf", content
    try:
        if kind in IMAGES:
            pdf = _image_pdf(content, "jpg" if kind in ("jpeg", "jfif") else "tiff" if kind == "tif" else kind)
        elif kind in ("docx", "docm", "dotx"):
            pdf = _blocks_pdf(_docx_blocks(content), stem)
        elif kind in ("odt", "ods", "odp"):
            pdf = _blocks_pdf(_odf_blocks(content), stem)
        elif kind in ("xlsx", "xlsm", "xltx"):
            pdf = _blocks_pdf(_xlsx_blocks(content), stem)
        elif kind in ("csv", "tsv"):
            pdf = _blocks_pdf(_csv_blocks(content, "\t" if kind == "tsv" else None), stem)
        elif kind in ("pptx", "ppsx"):
            pdf = _blocks_pdf(_pptx_blocks(content), stem)
        elif kind in LEGACY - {"rtf"}:
            pdf = _libreoffice_pdf(content, kind)
            if not pdf:
                new = {"doc": ".docx", "xls": ".xlsx", "ppt": ".pptx"}.get(kind, ".docx")
                raise UnsupportedDocument(f"{file_name} is an older {kind.upper()} file, which this server cannot "
                                          f"open — save it as {new} or PDF and upload that")
        elif kind in TEXT:
            pdf = _blocks_pdf(_text_blocks(kind, content), stem)
        else:
            raise UnsupportedDocument(f"{file_name}: this file type cannot be read — upload a PDF, Word, Excel, "
                                      "PowerPoint, image or text file")
    except UnsupportedDocument:
        raise
    except Exception as e:
        raise UnsupportedDocument(f"{file_name} could not be opened ({type(e).__name__}) — it may be damaged or "
                                  "password-protected; upload it as a PDF") from e
    return f"{stem}.pdf", pdf


def keep_original(folder: Path, original_name: str, content: bytes) -> None:
    """The file as uploaded, beside the PDF made from it (readers only open PDFs, so it is not read twice)."""
    if Path(original_name or "").suffix.lower() == ".pdf":
        return
    keep = folder / "_originals"
    keep.mkdir(parents=True, exist_ok=True)
    (keep / re.sub(r"[^A-Za-z0-9._-]", "_", Path(original_name).name)[:120]).write_bytes(content)
