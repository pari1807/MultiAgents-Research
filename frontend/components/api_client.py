from __future__ import annotations

import requests

from config import get_settings


class APIError(RuntimeError):
    pass


class APIClient:
    def __init__(self):
        settings = get_settings()
        self.base_url = settings.api_base_url.rstrip("/")
        self.token = settings.app_api_token
        self.session = requests.Session()
        if self.token:
            self.session.headers.update({"Authorization": f"Bearer {self.token}"})

    def request(self, method: str, path: str, **kwargs):
        if not self.token and path != "/api/v1/health":
            raise APIError("Set APP_API_TOKEN in .env and restart the API and dashboard.")
        timeout = kwargs.pop("timeout", 40)
        try:
            response = self.session.request(method, f"{self.base_url}{path}", timeout=timeout, **kwargs)
        except requests.RequestException as exc:
            raise APIError("Cannot reach the backend. Start it with: uvicorn api.main:app --reload") from exc
        if response.status_code >= 400:
            try:
                detail = response.json().get("detail", response.text)
            except ValueError:
                detail = response.text
            raise APIError(f"API returned {response.status_code}: {detail}")
        return response

    def get_json(self, path: str):
        return self.request("GET", path).json()

