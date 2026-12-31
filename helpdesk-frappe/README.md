# Campus Helpdesk

A campus helpdesk for reporting software and other support issues. The React
frontend sends ticket requests to a FastAPI service, which validates them and
uses Frappe Helpdesk as the ticket system of record.

```text
React (browser)  ->  FastAPI (Python)  ->  Frappe Helpdesk (HD Ticket)
   port 5173             port 8001              port 8000
```

The browser does not call Frappe directly. Ticket creation, listing, status
changes, and history requests go through the API.

## Requirements

| Component | Version / notes |
|---|---|
| Node.js | `^20.19.0` or `>=22.12.0` (required by the Vite version in this project) |
| Python | Python 3.12 was used for the API and the Frappe v15 setup described below |
| Frappe framework | v15; see the example revisions below |
| Frappe Helpdesk | v15; see the example revisions below |
| MariaDB and Redis | Required by the Frappe bench site |

Frappe requires Linux. On Windows, run Frappe inside WSL2, Docker, or a Linux
VM. The frontend and API can run on Windows or in WSL2.

## Repository layout

```text
src/                 React + Vite frontend
  App.jsx
  api.js              frontend API client
api/                 FastAPI service
  app/main.py         HTTP endpoints
  app/tickets.py      ticket operations, validation, transitions, history
  app/frappe_client.py  Frappe REST client
  app/schemas.py      request/response models and category mapping
  seed.py             creates ticket types, status, and sample tickets
  .env.example        API configuration template
vite.config.js        Vite dev server and /api proxy
```

## Example Frappe versions

The following revisions are from the development environment this README is
based on. The repository does not install or pin Frappe itself; using a branch
name alone may give you a different revision.

| Component | Example revision |
|---|---|
| Frappe framework | v15.132.1 — `bbf0eab21ae92782fca79434a4aea45627759115` |
| Frappe Helpdesk | v15.3.1 — `4d85375e4ef6835b54c064d2e5ecef2ab6aa644b` |
| Frappe Telephony | `ce3eed5283b4145c4d9fd9e79f3fc24aff0a5896` |

Telephony is included here as a dependency of the Helpdesk setup described
above. To check out those exact revisions after fetching the apps:

```bash
bench init frappe-bench --frappe-branch version-15
cd frappe-bench
git -C apps/frappe checkout bbf0eab21ae92782fca79434a4aea45627759115
bench get-app helpdesk --branch version-15
git -C apps/helpdesk checkout 4d85375e4ef6835b54c064d2e5ecef2ab6aa644b
bench get-app telephony
git -C apps/telephony checkout ce3eed5283b4145c4d9fd9e79f3fc24aff0a5896
```

These are example revisions, not a guarantee that every later environment or
dependency combination will behave identically.

## Setup

### 1. Prepare Frappe in WSL2/Linux

On Windows, install WSL2 with an Ubuntu distribution (from an elevated
PowerShell):

```powershell
wsl --install -d Ubuntu
```

In Ubuntu, install the system dependencies required by your Frappe/Bench
version, including a compiler toolchain, MariaDB, Redis, and Node.js. Install
Python 3.12 and Bench; for example, with `uv`:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
uv python install 3.12
uv tool install frappe-bench --python 3.12
```

If Bench needs a MariaDB user/password, create a database user and use those
credentials in the site setup below. Do not use the example credentials from
this README for a real or publicly accessible environment.

### 2. Create a Frappe site and install Helpdesk

After initializing Bench and fetching the Frappe, Helpdesk, and Telephony
apps (see the example revision commands above), create the site and install
the apps:

```bash
cd ~/frappe-bench
bench new-site helpdesk.localhost --admin-password admin \
  --db-root-username <db-user> --db-root-password <db-password>
bench --site helpdesk.localhost install-app telephony
bench --site helpdesk.localhost install-app helpdesk
bench setup redis
bench start
```

Replace the database placeholders with the MariaDB credentials configured for
your machine. `bench start` serves Frappe on port 8000. For a small VM, you can
reduce the worker count in `sites/common_site_config.json`.

If `helpdesk.localhost` does not resolve inside WSL, add
`127.0.0.1 helpdesk.localhost` to `/etc/hosts`. The API's `FRAPPE_URL` must use
a hostname that resolves from wherever the API is running; the hostname should
also route to the intended Frappe site.

**In Progress status:** The API expects an `In Progress` status. On Helpdesk
versions that use `HD Ticket Status` documents, `api/seed.py` attempts to
create it with category `Open` so the SLA clock continues to run. On older
versions that use a fixed status select, configure `In Progress` through
Customize Form instead.

**Ticket types:** The seed script creates the `HD Ticket Type` documents used
by the app's categories: Software, Hardware, Network, Account / Access, and
General.

### 3. Configure API credentials

Generate an API key and secret for the Frappe user the API will use (a
dedicated user is preferable to `Administrator`). In Frappe Desk, use the
user's API Access settings to generate keys. Alternatively, the API supports
basic authentication with `FRAPPE_USER` and `FRAPPE_PASSWORD`.

Create `api/.env` and configure the Frappe connection:

```dotenv
FRAPPE_URL=http://helpdesk.localhost:8000
FRAPPE_API_KEY=<api-key>
FRAPPE_API_SECRET=<api-secret>
```

Keep real credentials in your local `.env`; do not commit them. If the API
runs on Windows, `http://localhost:8000` may work, but use a hostname that
selects the correct Frappe site.

### 4. Run the Python API

From the repository's `api/` directory, create an environment, install the
dependencies, and start the service.

On WSL2/Linux with `uv`:

```bash
cd api
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r requirements.txt
.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8001
```

On Windows with Python 3.12:

```powershell
cd api
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8001
```

### 5. Seed sample data

With the API dependencies installed and `api/.env` configured, run from the
`api/` directory:

```bash
.venv/bin/python seed.py
```

On Windows, use:

```powershell
.\.venv\Scripts\python.exe seed.py
```

The seed script creates the ticket types, attempts to create the `In Progress`
status, and adds **five** fictional tickets with creation history. Re-running
it skips sample tickets whose subjects already exist.

### 6. Run the React frontend

From the repository root:

```bash
npm install
npm run dev
```

Open <http://localhost:5173>. Vite proxies `/api` requests to
`http://127.0.0.1:8001`, so the browser does not call Frappe directly. The
proxy uses IPv4 because WSL2 port forwarding may not listen on `::1`.

## Status and history behavior

- **API-mediated requests:** The React app uses `src/api.js` to call the
  FastAPI service. Within this app, `api/app/tickets.py` handles ticket writes
  and status transitions.
- **Workflow:** `Open → In Progress → Resolved` is enforced by the API.
  Starting is allowed only from Open; resolving is allowed only from In
  Progress and requires a non-blank resolution note. Invalid transitions
  return HTTP 422.
- **Validation:** The API validates ticket title and description lengths,
  requester email format, and resolution-note length and content.
- **History:** Ticket creation and status changes are recorded as Frappe
  `Comment` documents attached to the ticket. Their content includes a
  `[HD-STATUS]` marker and JSON data that the API parses for the history view.
- **Consistency:** If writing a history comment fails after a status update,
  the API attempts to restore the previous status. If history writing fails
  during ticket creation, it attempts to delete the new ticket. These are
  best-effort compensating actions, not an atomic database transaction; a
  failed rollback can still leave ticket and history data inconsistent.
- **Category mapping:** The UI category keys map to Frappe ticket types in
  `api/app/schemas.py`: `software` → Software, `hardware` → Hardware,
  `network` → Network, `account` → Account / Access, and `other` → General.

## Manual verification

- `http://localhost:8001/api/health` reports `status: "ok"` when Frappe is
  reachable.
- Open <http://localhost:5173>, submit a valid issue, and confirm it appears
  in the ticket list with status Open.
- Filter tickets by status and category.
- Open a ticket and select **Start Progress**; confirm the status becomes
  In Progress.
- Try to resolve with an empty note; the UI should prevent submission. Add a
  note and confirm the ticket becomes Resolved and the note appears in the
  ticket details and history.
- Inspect the same `HD Ticket` in Frappe Desk and confirm its status and
  `[HD-STATUS]` comments.
- Try an invalid transition through the API; it should return HTTP 422.

## AI usage

See [AI_USAGE.md](./AI_USAGE.md) for two examples of AI assistance used during
development and how the suggestions were reviewed and verified.

## Out of scope

Login, email notifications, SLA configuration, public deployment, and a
separate PostgreSQL database are not included in this project.
