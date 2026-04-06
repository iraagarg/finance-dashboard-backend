# Finance Dashboard Backend

REST API for a finance dashboard: **users and roles**, **financial records (CRUD + filters)**, **aggregated dashboard endpoints**, **JWT authentication**, and **role-based access control**. Built with **FastAPI**, **SQLAlchemy 2**, and **SQLite** (file `finance_dashboard.db`).

Interactive API docs: **`/docs`** (Swagger UI) and **`/redoc`** when the server is running.

## Roles and permissions

| Role | Records CRUD | List / get records | Dashboard summaries & trends |
|------|----------------|---------------------|------------------------------|
| **viewer** | No | No | Yes |
| **analyst** | No | Yes (read-only) | Yes |
| **admin** | Yes | Yes | Yes |

User management (`/users/*`) is **admin-only**. Inactive users cannot log in and receive `403` on protected routes after deactivation.

## Assumptions

- **Authentication**: JWT bearer tokens issued on login; `sub` claim is the user email. For local/demo use, change `SECRET_KEY` in environment or `app/config.py`.
- **Persistence**: SQLite is the default; any SQLAlchemy URL can be set via `DATABASE_URL` if you switch to PostgreSQL or another driver-supported database.
- **Financial amounts**: Stored as floats; amounts must be **strictly positive**; `type` is `income` or `expense`.
- **Soft delete**: `DELETE /records/{id}` sets `deleted_at`; list/summary queries exclude soft-deleted rows.
- **Viewers**: Per spec, viewers only consume **dashboard** data, not the full records collection API.

## Setup

Python 3.9+ recommended.

```bash
cd finance-dashboard-backend
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Optional environment variables (see `app/config.py`):

- `SECRET_KEY` — JWT signing secret
- `DATABASE_URL` — default `sqlite:///./finance_dashboard.db`
- `ACCESS_TOKEN_EXPIRE_MINUTES` — default 1440 (24h)

## Database and seed data

Tables are created automatically on application startup (`lifespan` in `app/main.py`).

Seed demo users and sample transactions:

```bash
PYTHONPATH=. python seed.py
```

Demo accounts (passwords are intentionally simple for local use):

- `admin@example.com` / `adminpass12`
- `analyst@example.com` / `analystpass12`
- `viewer@example.com` / `viewerpass12`

Re-running `seed.py` skips if `admin@example.com` already exists.

## Run the API

```bash
PYTHONPATH=. uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Health check: `GET /health`

## Main endpoints

| Method | Path | Who |
|--------|------|-----|
| POST | `/auth/login` | Public |
| GET | `/auth/me` | Authenticated |
| POST/GET/PATCH/DELETE | `/users` | Admin |
| POST/GET/PATCH/DELETE | `/records` | Create/update/delete: **admin**; GET: **analyst, admin** |
| GET | `/dashboard/summary` | All roles |
| GET | `/dashboard/category-totals` | All roles |
| GET | `/dashboard/trends?granularity=weekly\|monthly` | All roles |
| GET | `/dashboard/recent` | All roles |

**Filtering records** (`GET /records`): query params `date_from`, `date_to`, `category`, `type` (income/expense), `search` (category/notes), `skip`, `limit`.

Dashboard endpoints support optional `date_from` / `date_to` for the same filtering window.

## Tests

```bash
PYTHONPATH=. pytest tests/ -v
```

## Project layout

- `app/main.py` — FastAPI app, routes, validation error handler
- `app/models.py` — SQLAlchemy models
- `app/schemas.py` — Pydantic request/response models
- `app/deps.py` — JWT user loader and role guards
- `app/routers/` — `auth`, `users`, `records`, `dashboard`
- `seed.py` — optional demo data

## Tradeoffs

- **SQLite + file DB** keeps setup minimal; production would typically use a managed PostgreSQL instance and migrations (e.g. Alembic).
- **Floats for money** are acceptable for an assessment; production systems often use `Decimal` and minor units.
