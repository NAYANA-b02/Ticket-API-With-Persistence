# Ticket API with Persistence

A small FastAPI service for managing users, support tickets, and ticket comments. It demonstrates a documented API contract, request validation, SQLAlchemy persistence, Alembic migrations, and integration testing against isolated SQLite databases.

## Objectives and features

- Create, list, and retrieve users.
- Create, list, retrieve, update, and delete tickets.
- Create and list comments associated with tickets.
- Paginate list endpoints; filter tickets by status and priority.
- Validate request bodies and return RFC 9457 Problem Details for API errors.
- Persist data through SQLAlchemy and manage schema changes with Alembic.
- Run integration tests against a temporary SQLite database per test, not the development database.
- Load repeatable synthetic seed data.
- Keep an OpenAPI YAML contract and export the FastAPI-generated OpenAPI document as JSON.

## Technology

The project requires Python 3.12 or newer (`.python-version` selects 3.12) and uses `uv` for its environment and lockfile.

Direct project dependencies are FastAPI, SQLAlchemy, and Alembic. Pydantic v2 is used through FastAPI. SQLite is provided by Python. The locked development dependencies include pytest and httpx.

Versions resolved in `uv.lock` include FastAPI 0.165.2, SQLAlchemy 2.1.10, Alembic 1.20.1, Pydantic 2.14.4, pytest 9.2.0, and httpx 0.29.0.

## Project structure

```text
.
├── alembic.ini
├── migrations/
│   ├── env.py
│   ├── README
│   ├── script.py.mako
│   └── versions/
│       └── a8322328f030_create_users_tickets_and_comments.py
├── scripts/
│   ├── export_openapi.py
│   └── seed.py
├── specs/
│   ├── openapi.json
│   └── openapi.yaml
├── src/
│   └── ticket_api/
│       ├── __init__.py
│       ├── database.py
│       ├── db_models.py
│       ├── enums.py
│       ├── main.py
│       ├── repositories.py
│       ├── routes.py
│       ├── schemas.py
│       └── services.py
├── tests/
│   ├── conftest.py
│   └── test_api.py
├── .gitignore
├── .python-version
├── pyproject.toml
└── uv.lock
```

## Prerequisites and installation

- Python 3.12 or newer
- [uv](https://docs.astral.sh/uv/)
- PowerShell for the examples below (other shells can set `DATABASE_URL` using their normal environment-variable syntax)

From the project root, sync the locked runtime and development dependencies:

```powershell
uv sync --locked --all-groups
```

## Database configuration and migrations

The application reads `DATABASE_URL` from the process environment. If it is unset, it uses:

```text
sqlite:///./ticket_api.db
```

This SQLite file path is relative to the working directory. To override it for the current PowerShell session:

```powershell
$env:DATABASE_URL = "sqlite:///./ticket_api-local.db"
```

Remove the override to return to the default:

```powershell
Remove-Item Env:DATABASE_URL
```

`migrations/env.py` uses the application's database configuration and engine; `alembic.ini` points to `migrations/` and does not contain a competing database URL.

Apply migrations to the configured database:

```powershell
uv run --locked alembic upgrade head
```

Check the current revision:

```powershell
uv run --locked alembic current
```

To create a migration after changing models, generate it, review the generated file, and then apply it:

```powershell
uv run --locked alembic revision --autogenerate -m "describe the schema change"
uv run --locked alembic upgrade head
```

## Seed data

From the project root, run:

```powershell
uv run --locked python scripts/seed.py
```

The script uses the configured database and is safe to rerun. It creates fictional users, tickets, and comments only when the corresponding seed records are not already present. It does not run automatically when the API starts.

## Start the API

Uvicorn is not currently a declared project dependency. For a one-off local server, `uv` can provide it transiently:

```powershell
uv run --locked --with uvicorn uvicorn ticket_api.main:app --reload
```

This may need network access the first time Uvicorn is not cached; `--with` does not add it to `pyproject.toml` or `uv.lock`. Run the migration command before making database-backed requests.

FastAPI's interactive documentation is available at:

- Swagger UI: <http://127.0.0.1:8000/docs>
- ReDoc: <http://127.0.0.1:8000/redoc>
- Generated OpenAPI JSON: <http://127.0.0.1:8000/openapi.json>

## API endpoints

The complete contract is in [`specs/openapi.yaml`](specs/openapi.yaml). The API provides:

| Method | Path | Purpose | Responses |
|---|---|---|---|
| `POST` | `/users` | Create a user | `201`, `400`, `422` |
| `GET` | `/users` | List users (`page`, `page_size`) | `200`, `400`, `422` |
| `GET` | `/users/{user_id}` | Retrieve a user | `200`, `404`, `422` |
| `POST` | `/tickets` | Create a ticket for an existing user | `201`, `400`, `422` |
| `GET` | `/tickets` | List tickets (`page`, `page_size`, optional `status`, `priority`) | `200`, `400`, `422` |
| `GET` | `/tickets/{ticket_id}` | Retrieve a ticket | `200`, `404`, `422` |
| `PATCH` | `/tickets/{ticket_id}` | Partially update title, description, status, or priority | `200`, `400`, `404`, `422` |
| `DELETE` | `/tickets/{ticket_id}` | Delete a ticket | `204`, `404`, `422` |
| `POST` | `/tickets/{ticket_id}/comments` | Add a comment by an existing user | `201`, `400`, `404`, `422` |
| `GET` | `/tickets/{ticket_id}/comments` | List comments (`page`, `page_size`) | `200`, `400`, `404`, `422` |

Pagination is one-based; `page_size` is 1–100 and defaults to 20. Ticket statuses are `open`, `in_progress`, `resolved`, and `closed`; priorities are `low`, `medium`, `high`, and `urgent`. Create-ticket status and priority default to `open` and `medium`. Errors use the `application/problem+json` media type.

## PowerShell request examples

With the API running, these examples create a fictional user and ticket, list filtered tickets, add and list a comment, update the ticket, and delete it:

```powershell
$baseUrl = "http://127.0.0.1:8000"

$user = Invoke-RestMethod `
  -Method Post `
  -Uri "$baseUrl/users" `
  -ContentType "application/json" `
  -Body (@{
    name = "Avery Example"
    email = "avery@example.test"
  } | ConvertTo-Json)

$ticket = Invoke-RestMethod `
  -Method Post `
  -Uri "$baseUrl/tickets" `
  -ContentType "application/json" `
  -Body (@{
    title = "Sample account access issue"
    description = "A fictional user cannot open the sample workspace."
    status = "open"
    priority = "medium"
    user_id = $user.id
  } | ConvertTo-Json)

Invoke-RestMethod -Method Get `
  -Uri "$baseUrl/tickets?page=1&page_size=20&status=open&priority=medium"

Invoke-RestMethod `
  -Method Post `
  -Uri "$baseUrl/tickets/$($ticket.id)/comments" `
  -ContentType "application/json" `
  -Body (@{
    content = "A fictional troubleshooting step was completed."
    user_id = $user.id
  } | ConvertTo-Json)

Invoke-RestMethod -Method Get `
  -Uri "$baseUrl/tickets/$($ticket.id)/comments?page=1&page_size=20"

Invoke-RestMethod `
  -Method Patch `
  -Uri "$baseUrl/tickets/$($ticket.id)" `
  -ContentType "application/json" `
  -Body (@{ status = "in_progress" } | ConvertTo-Json)

Invoke-WebRequest -Method Delete -Uri "$baseUrl/tickets/$($ticket.id)"
```

## Integration tests

Run the suite with:

```powershell
uv run --locked pytest
```

The `tests/conftest.py` fixture overrides `get_db` and creates a separate temporary SQLite file for each test. It creates and drops the test schema and enables SQLite foreign-key enforcement. The tests do not use the development database.

## OpenAPI JSON export

The YAML contract is maintained at `specs/openapi.yaml`. The JSON document is generated directly from `app.openapi()` by `scripts/export_openapi.py`:

```powershell
uv run --locked python scripts/export_openapi.py
```

The command writes the formatted document to `specs/openapi.json`.

## Local data and secrets

Seed data is synthetic and uses reserved example email domains. The current `.gitignore` excludes Python build/cache files and `.venv`, but does not exclude SQLite database files or environment files. Do not commit local database files, credentials, or secrets. `DATABASE_URL` is read from the process environment; the application does not load a `.env` file automatically.