"""Seed Frappe Helpdesk and load sample campus tickets.

Run from the api/ directory:

    python seed.py

What it does:
  1. Ensures the HD Ticket Type documents our categories map to exist.
  2. Ensures an "In Progress" HD Ticket Status exists (category "Open" so the
     SLA clock keeps running while an agent works the ticket).
  3. Creates sample tickets through the same code path the API uses, so their
     history comments are written too.

Requires the same env vars as the API (.env in api/). Frappe must be running.
"""

import asyncio
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from app.config import get_settings  # noqa: E402
from app.frappe_client import FrappeClient  # noqa: E402
from app.schemas import Category, CreateTicketRequest  # noqa: E402
from app.tickets import STATUS_IN_PROGRESS, create_ticket  # noqa: E402

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("seed")

# Campus category -> HD Ticket Type name (must match schemas.Category)
TICKET_TYPES = [
    {"doctype": "HD Ticket Type", "name": "Software"},
    {"doctype": "HD Ticket Type", "name": "Hardware"},
    {"doctype": "HD Ticket Type", "name": "Network"},
    {"doctype": "HD Ticket Type", "name": "Account / Access"},
    {"doctype": "HD Ticket Type", "name": "General"},
]

SAMPLE_TICKETS = [
    CreateTicketRequest(
        title="Moodle quiz won't submit answers",
        description="When I click Submit on the weekly quiz in Moodle, the page "
        "spins and then shows a generic error. Happens in Chrome and Firefox.",
        category=Category.SOFTWARE,
        requester_email="priya.nair@campus.edu",
    ),
    CreateTicketRequest(
        title="Library laptop won't charge",
        description="Borrowed a laptop from the library kiosk; the charging "
        "cable gives no sign of life and the battery icon shows not charging.",
        category=Category.HARDWARE,
        requester_email="omar.farouk@campus.edu",
    ),
    CreateTicketRequest(
        title="Cannot connect to campus Wi-Fi in Block C",
        description="eduroam network drops every few minutes in the Block C "
        "study hall. Other buildings are fine.",
        category=Category.NETWORK,
        requester_email="lena.schmidt@campus.edu",
    ),
    CreateTicketRequest(
        title="Locked out of student portal after password reset",
        description="I reset my portal password this morning but now the login "
        "page rejects the new password and the reset link emails never arrive.",
        category=Category.ACCOUNT,
        requester_email="diego.ramirez@campus.edu",
    ),
    CreateTicketRequest(
        title="Request for MATLAB install help",
        description="Need help installing MATLAB for my computational physics "
        "course; the campus license portal asks for a license file I don't have.",
        category=Category.OTHER,
        requester_email="aisha.khan@campus.edu",
    ),
]


async def ensure_doc(frappe: FrappeClient, doctype: str, name: str, fields: dict | None = None):
    try:
        await frappe.get_doc(doctype, name)
        logger.info("exists: %s %s", doctype, name)
        return
    except LookupError:
        pass
    await frappe.create_doc(doctype, {"name": name, **(fields or {})})
    logger.info("created: %s %s", doctype, name)


async def main():
    settings = get_settings()
    frappe = FrappeClient(settings)
    try:
        await frappe.ping()
        logger.info("Frappe reachable at %s", settings.FRAPPE_URL)
    except Exception as exc:
        logger.error("Cannot reach Frappe: %s", exc)
        sys.exit(1)

    # 1. Ticket types
    for t in TICKET_TYPES:
        await ensure_doc(frappe, t["doctype"], t["name"])

    # 2. "In Progress" status. Category "Open" keeps SLA timers running while
    #    the ticket is being worked on. (Newer Helpdesk versions use the
    #    HD Ticket Status doctype; on older versions the status is a fixed
    #    select and this step is replaced by a Property Setter — see README.)
    try:
        await ensure_doc(
            frappe,
            "HD Ticket Status",
            STATUS_IN_PROGRESS,
            {"label_agent": STATUS_IN_PROGRESS, "category": "Open", "order": 15},
        )
    except Exception as exc:
        logger.warning(
            "Could not create HD Ticket Status '%s' (%s). "
            "If your Helpdesk version stores status as a fixed select, "
            "configure 'In Progress' via Customize Form instead — see README.",
            STATUS_IN_PROGRESS,
            exc,
        )

    # 3. Sample tickets (skip ones already seeded, matched on subject)
    existing = await frappe.list_docs(
        settings.TICKET_DOCTYPE,
        fields=["name", "subject"],
        limit=500,
    )
    existing_subjects = {d.get("subject") for d in existing}
    for sample in SAMPLE_TICKETS:
        if sample.title in existing_subjects:
            logger.info("skip existing ticket: %s", sample.title)
            continue
        ticket = await create_ticket(frappe, sample)
        logger.info("created ticket %s: %s", ticket.id, ticket.title)

    logger.info("Seed complete.")


if __name__ == "__main__":
    asyncio.run(main())
