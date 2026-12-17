"""Extract raw text from PDF, DOCX and TXT resumes."""
from io import BytesIO
from pathlib import Path

import pdfplumber
from docx import Document


def extract_text(filename: str, data: bytes) -> str:
    ext = Path(filename).suffix.lower()
    if ext == ".pdf":
        with pdfplumber.open(BytesIO(data)) as pdf:
            text = "\n".join(page.extract_text() or "" for page in pdf.pages)
    elif ext == ".docx":
        doc = Document(BytesIO(data))
        parts = [p.text for p in doc.paragraphs]
        for table in doc.tables:
            for row in table.rows:
                parts += [cell.text for cell in row.cells]
        text = "\n".join(parts)
    elif ext == ".txt":
        text = data.decode("utf-8", errors="replace")
    else:
        raise ValueError(f"Unsupported file type: {ext or 'none'}")
    if not text.strip():
        raise ValueError("No readable text found (scanned PDFs need OCR first)")
    return text
