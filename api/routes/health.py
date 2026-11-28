from fastapi import APIRouter, Request

router = APIRouter()


@router.get("/api/v1/health")
def health(request: Request):
    return {"status": "ok", "database": "ready" if hasattr(request.app.state, "repository") else "starting"}

