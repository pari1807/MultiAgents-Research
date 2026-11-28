from __future__ import annotations

import json
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import Response

from api.security import require_api_token
from services.report_generator import to_markdown, to_pdf

router = APIRouter(prefix="/api/v1/research", tags=["reports"],
                   dependencies=[Depends(require_api_token)])


@router.get("/{research_id}/report")
def get_report(research_id: str, request: Request, _user: str = Depends(require_api_token)):
    row = request.app.state.repository.get_report(research_id)
    if row is None:
        record = request.app.state.repository.get_research(research_id)
        if record is None:
            raise HTTPException(status_code=404, detail="Research session not found")
        raise HTTPException(status_code=409, detail=f"Report is not ready (status: {record.workflow_status})")
    return {"research_id": research_id, "report": row.report_json,
            "markdown": row.report_content, "created_at": row.created_at.isoformat()}


@router.get("/{research_id}/export/{format_name}")
def export_report(research_id: str, format_name: str, request: Request,
                  _user: str = Depends(require_api_token)):
    row = request.app.state.repository.get_report(research_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Report not found")
    name = f"literature-review-{research_id}"
    if format_name == "json":
        data = json.dumps(row.report_json, ensure_ascii=False, indent=2).encode("utf-8")
        return Response(data, media_type="application/json",
                        headers={"Content-Disposition": f'attachment; filename="{name}.json"'})
    markdown = to_markdown(row.report_json)
    if format_name == "markdown":
        return Response(markdown, media_type="text/markdown; charset=utf-8",
                        headers={"Content-Disposition": f'attachment; filename="{name}.md"'})
    if format_name == "pdf":
        try:
            data = to_pdf(markdown)
        except RuntimeError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        return Response(data, media_type="application/pdf",
                        headers={"Content-Disposition": f'attachment; filename="{name}.pdf"'})
    raise HTTPException(status_code=422, detail="format_name must be json, markdown, or pdf")

