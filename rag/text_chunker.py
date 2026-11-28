"""Page-bounded text chunking with character offsets."""

from __future__ import annotations

import re
from dataclasses import dataclass

from rag.pdf_loader import ExtractedPage


@dataclass(frozen=True, slots=True)
class TextChunk:
    passage_id: str
    paper_id: str
    page_number: int
    chunk_index: int
    start_offset: int
    end_offset: int
    text: str


def chunk_pages(pages: list[ExtractedPage] | tuple[ExtractedPage, ...],
                chunk_words: int = 500, overlap_words: int = 80) -> list[TextChunk]:
    """Split each page independently into overlapping word windows.

    Character offsets refer to the cleaned extracted page text. Keeping pages separate
    makes every chunk citation unambiguous and avoids synthetic cross-page excerpts.
    """
    if chunk_words < 1 or overlap_words < 0 or overlap_words >= chunk_words:
        raise ValueError("Require chunk_words >= 1 and 0 <= overlap_words < chunk_words")
    chunks: list[TextChunk] = []
    for page in pages:
        matches = list(re.finditer(r"\S+", page.text))
        if not matches:
            continue
        step = chunk_words - overlap_words
        for local_index, first in enumerate(range(0, len(matches), step)):
            window = matches[first:first + chunk_words]
            start, end = window[0].start(), window[-1].end()
            text = page.text[start:end]
            idx = len(chunks) + 1
            chunks.append(TextChunk(f"{page.paper_id}_C{idx:04d}", page.paper_id,
                                    page.page_number, idx, start, end, text))
            if first + chunk_words >= len(matches):
                break
    return chunks

