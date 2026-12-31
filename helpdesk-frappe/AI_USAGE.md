# AI Usage Log

Two examples of AI assistance used while building this project, as required
by the assignment brief. The project author reviewed and manually verified
the AI-assisted changes before accepting them.

---

## Example 1 — Programming task: Frappe Helpdesk integration design

**Context:** The brief requires Frappe Helpdesk to be the system of record,
with requests flowing from React through a Python API to Frappe. It also
requires ticket history to be stored in Frappe and kept aligned with status
changes when possible.

**Representative prompt:**

> "Frappe Helpdesk's HD Ticket has a status field whose valid values differ
> between Helpdesk versions (fixed select vs. link to HD Ticket Status). How
> should a Python API enforce Open → In Progress → Resolved, record per-change
> history inside Frappe using only built-in doctypes, and keep status and
> history consistent if one of the two writes fails?"

**What was accepted:**

- Use Frappe's built-in `Comment` doctype, attached to an `HD Ticket`, for
  history instead of adding a custom DocType. Each history entry uses a
  `[HD-STATUS]` marker followed by JSON so the API can parse it for the
  timeline.
- Enforce allowed transitions in the Python API before writing to Frappe.
  If a history write fails after a status update, attempt to restore the
  previous status; if creation history fails, attempt to delete the new
  ticket.
- Map campus categories to Frappe `HD Ticket Type` documents rather than
  adding custom fields.

**What was changed or rejected:**

- Rejected storing history in a custom child table because it would require a
  Frappe extension and additional permissions for limited benefit.
- Changed the suggested "write the comment first, then update status" order
  to "update status first, then write the comment." This avoids writing a
  history entry before the status update succeeds. If the comment write then
  fails, the API attempts a compensating status update. This is best-effort,
  not an atomic transaction; the compensation itself can fail.

**Verification:**

- The relevant implementation is in
  [api/app/tickets.py](./api/app/tickets.py) (`TRANSITIONS`,
  `_add_history_comment`, and `transition_ticket`) and
  [api/app/frappe_client.py](./api/app/frappe_client.py).
- The project author reports manually following the checklist in
  [README.md](./README.md#manual-verification): UI transitions produced
  matching `[HD-STATUS]` comments in Frappe Desk, and an invalid transition
  was rejected with HTTP 422.

---

## Example 2 — Non-programming task: configuring the In Progress status

**Context:** The brief requires an `In Progress` status to be configured and
documented. Helpdesk versions differ in how ticket statuses are represented:
some use `HD Ticket Status` documents, while older versions may use a fixed
select field on `HD Ticket`.

**Representative prompt:**

> "In current Frappe Helpdesk, how do I add a custom 'In Progress' ticket
> status, what SLA category should it have, and how does this differ on
> older versions where status was a fixed select on HD Ticket?"

**What was accepted:**

- For Helpdesk versions using `HD Ticket Status`, the seed script attempts to
  create an `In Progress` status with category `Open`, so the SLA clock
  continues while work is in progress. This is implemented in
  [api/seed.py](./api/seed.py).
- Document the manual fallback for older versions that use a fixed status
  field: configure `In Progress` through Customize Form, as described in
  [README.md](./README.md#setup).

**What was changed or rejected:**

- Rejected using the `Paused` SLA category because work in progress is still
  open work for this helpdesk.
- Rejected relying only on a hard-coded status string for Helpdesk versions
  that require a corresponding `HD Ticket Status` document. For those
  versions, the status document must exist and be usable by tickets.

**Verification:**

- In [api/seed.py](./api/seed.py), `ensure_doc` checks for the status document
  and creates it if it is missing. The seed script logs a warning if status
  creation fails, so confirm the status exists in Frappe Desk before testing
  ticket transitions.
- The README documents both the seed-script path and the manual fallback for
  versions with a fixed status field.
