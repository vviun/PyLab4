# Laboratory Work 4. GeoTrace Workspace

GeoTrace is a protected IP geolocation workspace built with FastAPI, Jinja2, MongoDB, and `uv`. It combines a JSON API, cookie-backed authentication, server-rendered pages, and persisted lookup history in one compact project.

## Work Passport

| Field | Value |
| --- | --- |
| Author | Валерія В'юн |
| Type | FastAPI laboratory work |
| Topic | Protected IP geolocation service with history |
| Stack | Python 3.12, FastAPI, Jinja2, MongoDB, HTTPX, PyJWT, bcrypt |

## Goal

Build a protected web workspace where an authenticated user can validate an IP address, request geolocation data from an upstream provider, store lookup history in MongoDB, and revisit saved results through both API and server-rendered pages.

## Implemented Scope

- cookie-backed registration and login flow;
- protected dashboard for authenticated users;
- IP lookup form with IPv4 and IPv6 validation;
- upstream geolocation request through an async HTTP client;
- MongoDB-backed lookup history;
- saved-record detail pages;
- API routers for auth, health checks, and lookups;
- tests for presenter and session helpers.

## Stack

| Layer | Technology |
| --- | --- |
| Web framework | FastAPI |
| Templates | Jinja2 |
| Persistence | MongoDB with Motor |
| HTTP client | HTTPX |
| Security | PyJWT and bcrypt |
| Tooling | uv, pytest, Ruff |

## Quick Start

1. Create the virtual environment:

```powershell
uv venv .venv
```

2. Activate it on Windows:

```powershell
.venv\Scripts\Activate.ps1
```

3. Install dependencies:

```powershell
uv sync --all-groups
```

4. Create a local environment file:

```powershell
Copy-Item .env.example .env
```

5. Update `.env` with a real MongoDB connection string and a JWT secret that is at least 32 characters long.

6. Start the application:

```powershell
uv run uvicorn app.main:app --reload
```

7. Open the app:

- Web UI: `http://127.0.0.1:8000/`
- Swagger UI: `http://127.0.0.1:8000/docs`

## Useful Commands

| Command | Purpose |
| --- | --- |
| `uv run pytest` | Run the test suite |
| `uv run ruff check .` | Run static linting |
| `uv run uvicorn app.main:app --reload` | Start the development server |

## Project Structure

```text
lab4/
├─ app/
│  ├─ api/
│  ├─ core/
│  ├─ models/
│  ├─ repositories/
│  ├─ schemas/
│  ├─ services/
│  ├─ static/
│  │  ├─ css/
│  │  └─ js/
│  ├─ templates/
│  │  ├─ components/
│  │  ├─ layouts/
│  │  └─ pages/
│  └─ web/
├─ tests/
├─ .env.example
├─ pyproject.toml
├─ README.md
└─ uv.lock
```

## Environment Variables

| Variable | Description |
| --- | --- |
| `JWT_SECRET_KEY` | Secret key used to sign JWT access tokens. Must be at least 32 characters. |
| `MONGODB_URI` | MongoDB connection string. |
| `MONGODB_DB_NAME` | MongoDB database name. |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Cookie/JWT lifetime in minutes. |
| `GEOLOCATION_BASE_URL` | Upstream geolocation provider base URL. |
| `REQUEST_TIMEOUT_SECONDS` | Timeout used for outbound HTTP requests. |
| `LOG_LEVEL` | Application log level. |

## Verification Scenarios

1. Register a new user and sign in.
2. Run a lookup for a valid IPv4 address, for example `8.8.8.8`.
3. Run a lookup for a valid IPv6 address, for example `2001:4860:4860::8888`.
4. Open the latest result page and inspect the normalized fields.
5. Open a persisted record from the history table.
6. Submit an invalid IP address and verify the validation message.
7. Run `uv run pytest` to verify presenter/session helpers.

## Notes

- The latest successful lookup is stored in the session for quick navigation back to the result page.
- Every successful lookup is also persisted in MongoDB and can be opened directly by record ID.
- The frontend remains server-rendered, while UI state is prepared through typed presentation models.
