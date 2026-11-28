from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from starlette.concurrency import run_in_threadpool

from api.security import require_api_token
from core.schemas import DocumentInfo
from rag.pdf_loader import PDFValidationError

router = APIRouter(prefix="/api/v1/documents", tags=["documents"],
                   dependencies=[Depends(require_api_token)])


def _document_info(document) -> DocumentInfo:
    return DocumentInfo(document_id=document.document_id, corpus_id=document.corpus_id,
        paper_id=document.paper_id, filename=document.filename, title=document.title,
        authors=document.authors, publication_year=document.publication_year,
        doi=document.doi, page_count=document.page_count,
        indexing_status=document.indexing_status, upload_date=document.upload_date.isoformat())


@router.post("/upload", response_model=list[DocumentInfo], status_code=201)
async def upload_documents(request: Request, corpus_id: str = Form(min_length=1, max_length=120),
                           files: list[UploadFile] = File(min_length=1, max_length=20),
                           _user: str = Depends(require_api_token)):
    manager = request.app.state.document_manager
    max_bytes = request.app.state.settings.max_upload_size_mb * 1024 * 1024
    output = []
    for upload in files:
        if not upload.filename or not upload.filename.lower().endswith(".pdf"):
            raise HTTPException(status_code=422, detail="Only .pdf files are accepted")
        data = await upload.read(max_bytes + 1)
        if len(data) > max_bytes:
            raise HTTPException(status_code=413, detail=f"PDF exceeds {max_bytes // (1024 * 1024)} MB limit")
        try:
            record = await run_in_threadpool(manager.index_pdf, corpus_id, upload.filename, data)
        except (PDFValidationError, ValueError) as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(status_code=503, detail=f"Indexing failed ({type(exc).__name__})") from exc
        output.append(_document_info(record))
    return output


@router.post("/index", response_model=list[DocumentInfo])
async def reindex_documents(request: Request, corpus_id: str = Form(min_length=1),
                            document_id: str | None = Form(default=None),
                            _user: str = Depends(require_api_token)):
    records = request.app.state.repository.list_documents(corpus_id)
    if document_id:
        records = [row for row in records if row.document_id == document_id]
    if not records:
        raise HTTPException(status_code=404, detail="No matching documents in this corpus")
    output = []
    for row in records:
        try:
            updated = await run_in_threadpool(request.app.state.document_manager.reindex,
                                              row.document_id, corpus_id)
            output.append(_document_info(updated))
        except Exception as exc:
            raise HTTPException(status_code=503, detail=f"Re-indexing failed ({type(exc).__name__})") from exc
    return output


@router.get("", response_model=list[DocumentInfo])
def list_documents(request: Request, corpus_id: str | None = None, _user: str = Depends(require_api_token)):
    return [_document_info(row) for row in request.app.state.repository.list_documents(corpus_id)]


@router.get("/{document_id}", response_model=DocumentInfo)
def get_document(document_id: str, request: Request, corpus_id: str,
                 _user: str = Depends(require_api_token)):
    row = request.app.state.repository.get_document(document_id, corpus_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Document not found in this corpus")
    return _document_info(row)


@router.delete("/{document_id}", status_code=204)
async def delete_document(document_id: str, request: Request, corpus_id: str,
                          _user: str = Depends(require_api_token)):
    deleted = await run_in_threadpool(request.app.state.document_manager.delete,
                                       document_id, corpus_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Document not found in this corpus")

