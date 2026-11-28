import pytest

from rag.pdf_loader import ExtractedPage, LoadedPaper, PaperMetadata
from rag.text_chunker import chunk_pages
from rag.vector_store import VectorStore


def test_chroma_round_trip_and_delete(tmp_path):
    store = VectorStore(tmp_path / "chroma")
    page = ExtractedPage("P_TEST", 2, "A research result with preserved provenance.")
    paper = LoadedPaper(PaperMetadata("P_TEST", "study.pdf", "Test Study", ("A. Author",), 2024,
                                      "10.1234/example", 2), (page,))
    chunks = chunk_pages(paper.pages, chunk_words=100, overlap_words=0)
    count = store.index_paper("test corpus", paper, chunks, [[1.0, 0.0, 0.0]])
    assert count == 1
    rows = store.query("test corpus", [1.0, 0.0, 0.0], top_k=2)
    assert rows[0]["text"] == page.text
    assert rows[0]["metadata"]["page_number"] == 2
    assert store.list_papers("test corpus")[0]["paper_id"] == "P_TEST"
    store.delete_paper("test corpus", "P_TEST")
    assert store.query("test corpus", [1.0, 0.0, 0.0]) == []

