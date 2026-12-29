"""Ticket operations: create, list, detail, status transitions, history.

Status flow enforced here (the only place the UI can change status):

    Open -> In Progress -> Resolved

History is stored in Frappe as Comment documents attached to the HD Ticket.
Each entry is tagged with a machine-readable marker so it can be parsed back:

    [HD-STATUS] {"from": "...", "to": "...", "note": "...", "actor": "..."}

Consistency rule: the ticket status is only updated *after* validation, and
the history comment is written immediately after. If the history write fails,
the status update is rolled back so Frappe never shows a status with no
matching history entry (and vice versa).
"""

import json
import logging
import re
from datetime import datetime, timezone

from .frappe_client import FrappeClient, FrappeError
from .schemas import (
    Category,
    CreateTicketRequest,
    HistoryEntry,
    TicketDetail,
    TicketSummary,
    TransitionRequest,
)

logger = logging.getLogger("helpdesk-api.tickets")

STATUS_OPEN = "Open"
STATUS_IN_PROGRESS = "In Progress"
STATUS_RESOLVED = "Resolved"

# action -> (required current status, target status)
TRANSITIONS = {
    "start": (STATUS_OPEN, STATUS_IN_PROGRESS),
    "resolve": (STATUS_IN_PROGRESS, STATUS_RESOLVED),
}

HISTORY_MARKER = "[HD-STATUS]"
HISTORY_RE = re.compile(r"^\[HD-STATUS\]\s*(\{.*\})\s*$", re.MULTILINE)

TICKET_FIELDS_LIST = ["name", "subject", "status", "ticket_type", "raised_by", "creation"]
TICKET_FIELDS_DETAIL = TICKET_FIELDS_LIST + ["description"]

# Reverse lookup: Frappe HD Ticket Type name -> campus category key
TYPE_TO_CATEGORY = {c.frappe_ticket_type: c.value for c in Category}
CATEGORY_TO_TYPE = {c.value: c.frappe_ticket_type for c in Category}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _ticket_id(doc: dict) -> str:
    return str(doc.get("name"))


def _category_from_ticket(doc: dict) -> str | None:
    ticket_type = doc.get("ticket_type")
    if not ticket_type:
        return None
    return TYPE_TO_CATEGORY.get(ticket_type, Category.OTHER.value)


def _to_summary(doc: dict) -> TicketSummary:
    return TicketSummary(
        id=_ticket_id(doc),
        title=doc.get("subject") or "",
        status=doc.get("status") or STATUS_OPEN,
        category=_category_from_ticket(doc),
        requester_email=doc.get("raised_by") or "",
        created_at=doc.get("creation"),
    )


async def _add_history_comment(
    frappe: FrappeClient, ticket_id: str, payload: dict
) -> dict:
    content = f"{HISTORY_MARKER} {json.dumps(payload)}"
    return await frappe.create_doc(
        frappe.settings.COMMENT_DOCTYPE,
        {
            "comment_type": "Comment",
            "reference_doctype": frappe.settings.TICKET_DOCTYPE,
            "reference_name": ticket_id,
            "content": content,
        },
    )


def _parse_history(comments: list[dict]) -> list[HistoryEntry]:
    entries: list[HistoryEntry] = []
    for c in comments:
        content = c.get("content") or ""
        m = HISTORY_RE.search(content)
        if not m:
            continue
        try:
            data = json.loads(m.group(1))
        except json.JSONDecodeError:
            continue
        note = data.get("note")
        frm, to = data.get("from"), data.get("to")
        if frm and to:
            summary = f"Status changed: {frm} → {to}"
        else:
            summary = data.get("summary", "Ticket event")
        if note:
            summary += f" — {note}"
        entries.append(
            HistoryEntry(
                id=str(c.get("name")),
                timestamp=c.get("creation") or "",
                summary=summary,
            )
        )
    entries.sort(key=lambda e: e.timestamp)
    return entries


async def _latest_resolution_note(frappe: FrappeClient, ticket_id: str) -> str | None:
    comments = await frappe.list_docs(
        frappe.settings.COMMENT_DOCTYPE,
        fields=["name", "content", "creation"],
        filters={
            "reference_doctype": frappe.settings.TICKET_DOCTYPE,
            "reference_name": ticket_id,
        },
        order_by="creation desc",
        limit=100,
    )
    for c in comments:
        m = HISTORY_RE.search(c.get("content") or "")
        if m:
            try:
                data = json.loads(m.group(1))
            except json.JSONDecodeError:
                continue
            if data.get("to") == STATUS_RESOLVED and data.get("note"):
                return data["note"]
    return None


# ---------------------------------------------------------------- create


async def create_ticket(frappe: FrappeClient, payload: CreateTicketRequest) -> TicketSummary:
    ticket_type = payload.category.frappe_ticket_type
    # Verify the ticket type exists; gives a clear error if seed hasn't run.
    if not await frappe.find_ticket_type(ticket_type):
        raise FrappeError(
            f"HD Ticket Type '{ticket_type}' does not exist in Frappe. "
            "Run the seed/setup script first (see README)."
        )

    doc = await frappe.create_doc(
        frappe.settings.TICKET_DOCTYPE,
        {
            "subject": payload.title.strip(),
            "description": payload.description.strip(),
            "ticket_type": ticket_type,
            "raised_by": str(payload.requester_email),
            "status": STATUS_OPEN,
        },
    )
    ticket_id = _ticket_id(doc)

    # Record creation in history. If this fails, remove the ticket so we never
    # have a ticket without its creation entry.
    try:
        await _add_history_comment(
            frappe,
            ticket_id,
            {
                "from": None,
                "to": STATUS_OPEN,
                "summary": "Ticket created",
                "actor": "campus-api",
                "note": f"Category: {payload.category.label}",
            },
        )
    except FrappeError:
        logger.exception("history write failed for new ticket %s; rolling back", ticket_id)
        try:
            await frappe.delete_doc(frappe.settings.TICKET_DOCTYPE, ticket_id)
        except FrappeError:
            logger.error("rollback delete also failed for ticket %s", ticket_id)
        raise

    return _to_summary(doc)


# ------------------------------------------------------------------ list


async def list_tickets(
    frappe: FrappeClient,
    status: str | None = None,
    category: str | None = None,
) -> list[TicketSummary]:
    filters = []
    if status:
        filters.append(["status", "=", status])
    if category and category in CATEGORY_TO_TYPE:
        filters.append(["ticket_type", "=", CATEGORY_TO_TYPE[category]])

    docs = await frappe.list_docs(
        frappe.settings.TICKET_DOCTYPE,
        fields=TICKET_FIELDS_LIST,
        filters=filters or None,
        order_by="creation desc",
        limit=200,
    )
    return [_to_summary(d) for d in docs]


# ----------------------------------------------------------------- detail


async def get_ticket(frappe: FrappeClient, ticket_id: str) -> TicketDetail:
    doc = await frappe.get_doc(frappe.settings.TICKET_DOCTYPE, ticket_id)
    summary = _to_summary(doc)
    note = await _latest_resolution_note(frappe, ticket_id)
    return TicketDetail(
        **summary.model_dump(),
        description=doc.get("description"),
        resolution_note=note,
    )


async def ticket_history(frappe: FrappeClient, ticket_id: str) -> list[HistoryEntry]:
    # Confirm the ticket exists first so we return 404 rather than [] for
    # a bogus id.
    await frappe.get_doc(frappe.settings.TICKET_DOCTYPE, ticket_id)
    comments = await frappe.list_docs(
        frappe.settings.COMMENT_DOCTYPE,
        fields=["name", "content", "creation"],
        filters={
            "reference_doctype": frappe.settings.TICKET_DOCTYPE,
            "reference_name": ticket_id,
        },
        order_by="creation asc",
        limit=200,
    )
    return _parse_history(comments)


# ------------------------------------------------------------ transitions


async def transition_ticket(
    frappe: FrappeClient, ticket_id: str, payload: TransitionRequest
) -> TicketDetail:
    expected_from, target = TRANSITIONS[payload.action]

    doc = await frappe.get_doc(frappe.settings.TICKET_DOCTYPE, ticket_id)
    current = doc.get("status") or STATUS_OPEN

    if current != expected_from:
        raise ValueError(
            f"Cannot '{payload.action}' ticket {ticket_id}: "
            f"current status is '{current}', expected '{expected_from}'."
        )

    note = (payload.resolution_note or "").strip()
    if payload.action == "resolve" and not note:
        raise ValueError("A non-blank resolution note is required to resolve a ticket.")

    # 1) Update status in Frappe.
    await frappe.update_doc(
        frappe.settings.TICKET_DOCTYPE,
        ticket_id,
        {"status": target},
    )

    # 2) Record history. On failure, roll the status back so the ticket and
    #    its history never disagree.
    try:
        await _add_history_comment(
            frappe,
            ticket_id,
            {
                "from": current,
                "to": target,
                "actor": "campus-api",
                "note": note or None,
            },
        )
    except FrappeError:
        logger.exception("history write failed for ticket %s; reverting status", ticket_id)
        await frappe.update_doc(
            frappe.settings.TICKET_DOCTYPE,
            ticket_id,
            {"status": current},
        )
        raise

    return await get_ticket(frappe, ticket_id)
