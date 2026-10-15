"""API endpoints for reading uploaded PDF reports."""
from fastapi import APIRouter, HTTPException, Query
from pathlib import Path

from app.services.pdf_reader import PDFReader
from app.config import settings

router = APIRouter(prefix="/reports", tags=["reports"])


def resolve_pdf_path(filename: str) -> Path:
    uploads = Path(settings.uploads_dir).resolve()
    pdf_path = uploads / filename
    if not pdf_path.exists():
        raise HTTPException(
            status_code=404,
            detail=f"PDF not found: {filename}. Uploads dir: {uploads}",
        )
    return pdf_path


@router.get("/uploads")
def list_uploaded_pdfs():
    uploads = Path(settings.uploads_dir).resolve()
    if not uploads.exists():
        return {"uploads_dir": str(uploads), "files": []}
    files = [
        {"name": f.name, "size_bytes": f.stat().st_size}
        for f in uploads.iterdir()
        if f.is_file()
    ]
    return {"uploads_dir": str(uploads), "files": files}


@router.get("/metadata")
def get_pdf_metadata(filename: str = Query(...)):
    try:
        path = resolve_pdf_path(filename)
        reader = PDFReader(str(path))
        return reader.get_metadata()
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/page")
def get_page_text(filename: str = Query(...), page: int = Query(..., ge=1)):
    try:
        path = resolve_pdf_path(filename)
        reader = PDFReader(str(path))
        text = reader.extract_page_text(page)
        return {"page": page, "text": text, "char_count": len(text)}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/search")
def search_pdf(filename: str = Query(...), keyword: str = Query(..., min_length=1)):
    path = resolve_pdf_path(filename)
    reader = PDFReader(str(path))
    matches = reader.search_keyword(keyword)
    return {"keyword": keyword, "match_count": len(matches), "matches": matches}