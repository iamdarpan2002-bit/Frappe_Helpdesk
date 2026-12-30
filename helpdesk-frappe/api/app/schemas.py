"""Pydantic schemas: what the React UI sends and receives.

The API deliberately exposes only the fields the UI needs — internal Frappe
fields (SLA dates, assignments, etc.) never leave this service.
"""

from enum import Enum
from typing import Optional

from pydantic import BaseModel, EmailStr, Field


class Category(str, Enum):
    """Campus helpdesk categories.

    Each maps to an HD Ticket Type document in Frappe. The seed script creates
    these types; keep CATEGORY_MAP in tickets.py in sync.
    """

    SOFTWARE = "software"
    HARDWARE = "hardware"
    NETWORK = "network"
    ACCOUNT = "account"
    OTHER = "other"

    @property
    def label(self) -> str:
        return self.value.replace("_", " ").title()

    @property
    def frappe_ticket_type(self) -> str:
        return {
            Category.SOFTWARE: "Software",
            Category.HARDWARE: "Hardware",
            Category.NETWORK: "Network",
            Category.ACCOUNT: "Account / Access",
            Category.OTHER: "General",
        }[self]


class CreateTicketRequest(BaseModel):
    title: str = Field(min_length=3, max_length=140)
    description: str = Field(min_length=10, max_length=5000)
    category: Category
    requester_email: EmailStr


class TransitionRequest(BaseModel):
    """Action-based transition request from the UI.

    action: "start"  -> Open -> In Progress
           "resolve" -> In Progress -> Resolved (requires resolution_note)
    """

    action: str = Field(pattern="^(start|resolve)$")
    resolution_note: Optional[str] = Field(default=None, max_length=2000)


class TicketSummary(BaseModel):
    id: str
    title: str
    status: str
    category: Optional[str] = None
    requester_email: str
    created_at: Optional[str] = None


class TicketDetail(TicketSummary):
    description: Optional[str] = None
    resolution_note: Optional[str] = None


class HistoryEntry(BaseModel):
    id: str
    timestamp: str
    summary: str
