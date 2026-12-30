"""Campus Helpdesk Python API.

All requests from the React frontend go through this service. It validates
input, talks to Frappe Helpdesk over its REST API, and returns only the fields
the UI needs.
"""

import logging
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware

from .config import get_settings
from .frappe_client import FrappeClient, FrappeError
from .schemas import (
    Category,
    CreateTicketRequest,
    HistoryEntry,
    TicketDetail,
    TicketSummary,
    TransitionRequest,
)
from .tickets import (
    STATUS_IN_PROGRESS,
    STATUS_OPEN,
    STATUS_RESOLVED,
    create_ticket,
    get_ticket,
    list_tickets,
    ticket_history,
    transition_ticket,
)

settings = get_settings()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("helpdesk-api")


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.frappe = FrappeClient(settings)
    yield
    await app.state.frappe.aclose()


app = FastAPI(title="Campus Helpdesk API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # demo only; restrict in production
    allow_methods=["*"],
    allow_headers=["*"],
)


def frappe(request: Request) -> FrappeClient:
    return request.app.state.frappe


def handle_frappe_error(exc: FrappeError) -> HTTPException:
    logger.error("Frappe error: %s", exc)
    return HTTPException(status_code=502, detail=f"Frappe backend error: {exc}")


@app.get("/api/health")
async def health(request: Request):
    try:
        await frappe(request).ping()
        return {"status": "ok", "frappe": "reachable"}
    except Exception as exc:  # noqa: BLE001
        return {"status": "degraded", "frappe": str(exc)}


@app.get("/api/meta")
async def meta():
    """Static metadata the UI needs (categories, statuses, allowed actions)."""
    return {
        "categories": [
            {"key": c.key, "label": c.label, "frappe_ticket_type": c.frappe_ticket_type}
            for c in Category
        ],
        "statuses": [STATUS_OPEN, STATUS_IN_PROGRESS, STATUS_RESOLVED],
        "allowed_transitions": {
            STATUS_OPEN: [STATUS_IN_PROGRESS],
            STATUS_IN_PROGRESS: [STATUS_RESOLVED],
            STATUS_RESOLVED: [],
        },
    }


@app.post("/api/tickets", response_model=TicketSummary, status_code=201)
async def create_ticket_endpoint(request: Request, payload: CreateTicketRequest):
    try:
        return await create_ticket(frappe(request), payload)
    except FrappeError as exc:
        raise handle_frappe_error(exc)


@app.get("/api/tickets", response_model=list[TicketSummary])
async def list_tickets_endpoint(
    request: Request,
    status: str | None = Query(default=None),
    category: str | None = Query(default=None),
):
    try:
        return await list_tickets(frappe(request), status=status, category=category)
    except FrappeError as exc:
        raise handle_frappe_error(exc)


@app.get("/api/tickets/{ticket_id}", response_model=TicketDetail)
async def get_ticket_endpoint(request: Request, ticket_id: str):
    try:
        return await get_ticket(frappe(request), ticket_id)
    except FrappeError as exc:
        raise handle_frappe_error(exc)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@app.get("/api/tickets/{ticket_id}/history", response_model=list[HistoryEntry])
async def history_endpoint(request: Request, ticket_id: str):
    try:
        return await ticket_history(frappe(request), ticket_id)
    except FrappeError as exc:
        raise handle_frappe_error(exc)


@app.post("/api/tickets/{ticket_id}/transition", response_model=TicketDetail)
async def transition_endpoint(request: Request, ticket_id: str, payload: TransitionRequest):
    try:
        return await transition_ticket(frappe(request), ticket_id, payload)
    except FrappeError as exc:
        raise handle_frappe_error(exc)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
