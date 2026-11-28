import secrets

from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from config import get_settings

bearer = HTTPBearer(auto_error=False)


async def require_api_token(request: Request,
                           credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> str:
    expected = get_settings().app_api_token
    if not expected:
        raise HTTPException(status_code=503, detail="APP_API_TOKEN is not configured")
    supplied = credentials.credentials if credentials and credentials.scheme.lower() == "bearer" else ""
    if not secrets.compare_digest(supplied, expected):
        raise HTTPException(status_code=401, detail="Invalid or missing API token")
    return "local-user"

