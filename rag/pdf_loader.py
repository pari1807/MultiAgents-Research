"""Safe, provenance-preserving PDF text extraction."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO

import pymupdf


@dataclass(frozen=True, slots=True)
class PaperMetadata:
    paper_id: str
    filename: str
    title: str
    authors: tuple[str, ...]
    publication_year: int | None
    doi: str | None
    page_count: int


@dataclass(frozen=True, slots=True)
class ExtractedPage:
    paper_id: str
    page_number: int
    text: str


@dataclass(frozen=True, slots=True)
class LoadedPaper:
    metadata: PaperMetadata
    pages: tuple[ExtractedPage, ...]


class PDFValidationError(ValueError):
    """Raised for uploads that are not safe or readable PDFs."""


def _clean_page(text: str) -> str:
    text = text.replace("\x00", " ").replace("\u00ad", "")
    text = re.sub(r"(?<=\w)-\s*\n\s*(?=\w)", "", text)
    text = re.sub(r"[\t\r ]+", " ", text)
    text = re.sub(r" *\n *", "\n", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def load_pdf(source: bytes | bytearray | BinaryIO | str | Path, filename: str | None = None,
             max_size_mb: int = 25, max_pages: int = 2000) -> LoadedPaper:
    """Validate a PDF and extract cleaned text per page with stable source IDs.

    Args:
        source: PDF bytes/file-like object or a local path.
        filename: Display filename for byte/file-like sources.
        max_size_mb: Maximum accepted file size.
        max_pages: Defensive page-count ceiling.
    Returns:
        Metadata and page texts. Empty-text pages are retained as page gaps are meaningful.
    """
    try:
        if isinstance(source, (str, Path)):
            path = Path(source)
            if path.suffix.lower() != ".pdf":
                raise PDFValidationError("File extension must be .pdf")
            size = path.stat().st_size
            if size > max_size_mb * 1024 * 1024:
                raise PDFValidationError(f"PDF exceeds {max_size_mb} MB limit")
            raw = path.read_bytes()
            shown_name = filename or path.name
        else:
            raw = source if isinstance(source, bytes) else bytes(source) if isinstance(source, bytearray) else source.read()
            shown_name = filename or "upload.pdf"
            if Path(shown_name).suffix.lower() != ".pdf":
                raise PDFValidationError("File extension must be .pdf")
            if len(raw) > max_size_mb * 1024 * 1024:
                raise PDFValidationError(f"PDF exceeds {max_size_mb} MB limit")
        if not raw.startswith(b"%PDF-"):
            raise PDFValidationError("File signature is not a PDF")
        digest = hashlib.sha256(raw).hexdigest()[:16]
        document = pymupdf.open(stream=raw, filetype="pdf")
        try:
            if document.is_encrypted:
                raise PDFValidationError("Encrypted PDFs are not supported")
            if document.page_count == 0 or document.page_count > max_pages:
                raise PDFValidationError(f"PDF page count must be between 1 and {max_pages}")
            meta = document.metadata or {}
            title = (meta.get("title") or "").strip() or Path(shown_name).stem
            authors_raw = (meta.get("author") or "").strip()
            authors = tuple(a.strip() for a in re.split(r"[,;]", authors_raw) if a.strip())
            year_match = re.search(r"\b(?:19|20)\d{2}\b", meta.get("creationDate") or "")
            doi_match = re.search(r"\b10\.\d{4,9}/[^\s<>\"{}|\\^`]+", " ".join(
                page.get_text()[:12000] for page in document[:2]))
            pages = tuple(ExtractedPage(f"P_{digest}", i + 1, _clean_page(page.get_text("text")))
                          for i, page in enumerate(document))
            return LoadedPaper(
                PaperMetadata(f"P_{digest}", Path(shown_name).name, title, authors,
                              int(year_match.group(0)) if year_match else None,
                              doi_match.group(0).rstrip(".,;)") if doi_match else None,
                              document.page_count), pages)
        finally:
            document.close()
    except PDFValidationError:
        raise
    except Exception as exc:
        raise PDFValidationError(f"Could not read PDF: {exc}") from exc

