from io import BytesIO

import pymupdf
import pytest

from rag.pdf_loader import PDFValidationError, load_pdf
from rag.text_chunker import chunk_pages


def make_pdf() -> bytes:
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_textbox(pymupdf.Rect(48, 48, 540, 740), "Evidence grounded research " * 70)
    data = doc.tobytes()
    doc.close()
    return data


def test_pdf_loader_preserves_pages_and_stable_id():
    pdf = load_pdf(make_pdf(), "study.pdf")
    assert pdf.metadata.filename == "study.pdf"
    assert pdf.metadata.page_count == 1
    assert pdf.pages[0].page_number == 1
    assert "Evidence grounded research" in pdf.pages[0].text
    assert pdf.metadata.paper_id.startswith("P_")


@pytest.mark.parametrize("raw,name", [(b"not pdf", "fake.pdf"), (make_pdf(), "fake.txt")])
def test_rejects_bad_signature_or_extension(raw, name):
    with pytest.raises(PDFValidationError):
        load_pdf(BytesIO(raw), name)


def test_chunks_overlap_but_remain_within_page():
    pdf = load_pdf(make_pdf(), "study.pdf")
    chunks = chunk_pages(pdf.pages, chunk_words=20, overlap_words=5)
    assert len(chunks) > 1
    assert all(chunk.page_number == 1 for chunk in chunks)
    assert all(chunk.text for chunk in chunks)
    assert chunks[0].paper_id == pdf.metadata.paper_id

