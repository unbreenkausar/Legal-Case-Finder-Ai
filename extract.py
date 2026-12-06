"""Step 1: PDF -> plain text (text layer first, OCR for scanned PDFs)."""
from pathlib import Path

from config import MIN_TEXT_CHARS, OCR_LANG, PDF_DIR, TEXT_DIR

try:
    from pypdf import PdfReader
except ImportError:  # fall back to the library used in the original notebook
    from PyPDF2 import PdfReader


def _read_text_layer(pdf_path: Path) -> str:
    reader = PdfReader(str(pdf_path))
    return "\n".join((page.extract_text() or "") for page in reader.pages)


def _ocr(pdf_path: Path) -> str:
    from pdf2image import convert_from_path   # needs poppler
    import pytesseract                        # needs tesseract

    pages = convert_from_path(str(pdf_path))
    return "\n".join(pytesseract.image_to_string(p, lang=OCR_LANG) for p in pages)


def pdf_to_text(pdf_path: Path) -> tuple[str, str]:
    """Return (text, method) where method is 'text' or 'ocr'."""
    try:
        text = _read_text_layer(pdf_path)
    except Exception:
        text = ""
    if len(text.strip()) >= MIN_TEXT_CHARS:
        return text, "text"
    return _ocr(pdf_path), "ocr"


def extract_all(pdf_dir: Path = PDF_DIR, txt_dir: Path = TEXT_DIR) -> int:
    txt_dir.mkdir(parents=True, exist_ok=True)
    count = 0
    for pdf in sorted(pdf_dir.glob("*.pdf")):
        text, method = pdf_to_text(pdf)
        (txt_dir / f"{pdf.stem}.txt").write_text(text, encoding="utf-8")
        print(f"[{method:>4}] {pdf.name}")
        count += 1
    return count
