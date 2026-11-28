from rag.pdf_loader import ExtractedPage, LoadedPaper, PaperMetadata
from rag.retriever import Retriever
from rag.text_chunker import chunk_pages
from rag.vector_store import VectorStore


class FixedEmbeddings:
    def embed_query(self, text: str) -> list[float]:
        return [1.0, 0.0, 0.0]


def test_index_and_retrieve_original_page_passage(tmp_path):
    store = VectorStore(tmp_path / "chroma")
    text = "The paper reports a measured improvement in retrieval precision."
    page = ExtractedPage("P_SAMPLE", 7, text)
    paper = LoadedPaper(PaperMetadata("P_SAMPLE", "sample.pdf", "Sample Study", ("A. Researcher",),
                                      2023, None, 7), (page,))
    chunks = chunk_pages((page,), chunk_words=100, overlap_words=0)
    store.index_paper("demo", paper, chunks, [[1.0, 0.0, 0.0]])
    retriever = Retriever(store, FixedEmbeddings())
    evidence = retriever.search("demo", "retrieval precision", top_k=3)
    assert len(evidence) == 1
    assert evidence[0].text == text
    assert evidence[0].paper_id == "P_SAMPLE"
    assert evidence[0].page_number == 7
    assert evidence[0].passage_id == chunks[0].passage_id

