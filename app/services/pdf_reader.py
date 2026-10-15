"""
PDF reading service — extracts text and tables from financial reports.
Uses pdfplumber (MIT license) for page-level accuracy.
"""
import pdfplumber
from pathlib import Path
from typing import Dict, List, Any


class PDFReader:
    """Reads a PDF and extracts its text page by page."""

    def __init__(self, file_path: str):
        self.file_path = Path(file_path)
        if not self.file_path.exists():
            raise FileNotFoundError(f"PDF not found: {file_path}")

    def get_metadata(self) -> Dict[str, Any]:
        with pdfplumber.open(self.file_path) as pdf:
            return {
                "file_name": self.file_path.name,
                "file_path": str(self.file_path),
                "page_count": len(pdf.pages),
                "file_size_bytes": self.file_path.stat().st_size,
            }

    def extract_page_text(self, page_number: int) -> str:
        with pdfplumber.open(self.file_path) as pdf:
            if page_number < 1 or page_number > len(pdf.pages):
                raise ValueError(f"Page {page_number} out of range (1-{len(pdf.pages)})")
            page = pdf.pages[page_number - 1]
            return page.extract_text() or ""

    def extract_all_text(self) -> List[Dict[str, Any]]:
        pages = []
        with pdfplumber.open(self.file_path) as pdf:
            for i, page in enumerate(pdf.pages, start=1):
                text = page.extract_text() or ""
                pages.append({"page": i, "text": text, "char_count": len(text)})
        return pages

    def search_keyword(self, keyword: str) -> List[Dict[str, Any]]:
        matches = []
        keyword_lower = keyword.lower()
        with pdfplumber.open(self.file_path) as pdf:
            for i, page in enumerate(pdf.pages, start=1):
                text = page.extract_text() or ""
                if keyword_lower in text.lower():
                    idx = text.lower().find(keyword_lower)
                    snippet_start = max(0, idx - 100)
                    snippet_end = min(len(text), idx + 200)
                    matches.append({
                        "page": i,
                        "snippet": text[snippet_start:snippet_end].strip(),
                    })
        return matches