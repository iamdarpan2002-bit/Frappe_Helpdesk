"""Thin async wrapper around the Frappe REST API.

Auth: prefer token auth (FRAPPE_API_KEY/FRAPPE_API_SECRET), fall back to
HTTP basic auth with FRAPPE_USER/FRAPPE_PASSWORD.
"""

import httpx

from .config import Settings


class FrappeError(Exception):
    pass


class FrappeNotFound(FrappeError, LookupError):
    """Raised when Frappe returns 404 for a document."""


class FrappeClient:
    def __init__(self, settings: Settings):
        self.settings = settings
        headers = {}
        if settings.FRAPPE_API_KEY and settings.FRAPPE_API_SECRET:
            token = f"{settings.FRAPPE_API_KEY}:{settings.FRAPPE_API_SECRET}"
            headers["Authorization"] = f"token {token}"
        self._client = httpx.AsyncClient(
            base_url=settings.FRAPPE_URL.rstrip("/"),
            headers=headers,
            auth=(settings.FRAPPE_USER, settings.FRAPPE_PASSWORD)
            if settings.FRAPPE_USER
            else None,
            timeout=30.0,
        )

    async def aclose(self):
        await self._client.aclose()

    async def _request(self, method: str, path: str, **kwargs):
        try:
            resp = await self._client.request(method, path, **kwargs)
        except httpx.HTTPError as exc:
            raise FrappeError(f"cannot reach Frappe at {self.settings.FRAPPE_URL}: {exc}")
        if resp.status_code == 404:
            raise FrappeNotFound(f"{method} {path} -> 404: {resp.text[:300]}")
        if resp.status_code >= 400:
            detail = resp.text[:500]
            raise FrappeError(f"{method} {path} -> {resp.status_code}: {detail}")
        return resp.json().get("data") if resp.content else None

    async def ping(self):
        return await self._request("GET", "/api/method/ping")

    # ---- generic document helpers ----

    async def get_doc(self, doctype: str, name: str) -> dict:
        data = await self._request("GET", f"/api/resource/{doctype}/{name}")
        if not data:
            raise LookupError(f"{doctype} {name} not found")
        return data

    async def create_doc(self, doctype: str, fields: dict) -> dict:
        return await self._request("POST", f"/api/resource/{doctype}", json={"data": fields})

    async def update_doc(self, doctype: str, name: str, fields: dict) -> dict:
        return await self._request("PUT", f"/api/resource/{doctype}/{name}", json={"data": fields})

    async def delete_doc(self, doctype: str, name: str):
        return await self._request("DELETE", f"/api/resource/{doctype}/{name}")

    async def list_docs(
        self,
        doctype: str,
        fields: list[str],
        filters: dict | list | None = None,
        order_by: str | None = None,
        limit: int = 100,
    ) -> list[dict]:
        params = {
            "fields": str(fields).replace("'", '"'),
            "limit_page_length": limit,
        }
        if filters:
            params["filters"] = str(filters).replace("'", '"')
        if order_by:
            params["order_by"] = order_by
        data = await self._request("GET", f"/api/resource/{doctype}", params=params)
        return data or []

    # ---- Helpdesk-specific helpers ----

    async def find_ticket_type(self, name: str) -> bool:
        try:
            await self.get_doc("HD Ticket Type", name)
            return True
        except FrappeNotFound:
            return False

    async def find_ticket_status(self, name: str) -> bool:
        try:
            await self.get_doc("HD Ticket Status", name)
            return True
        except FrappeNotFound:
            return False
