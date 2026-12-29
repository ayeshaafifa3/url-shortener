# URL Shortener

A URL shortener built in phases with FastAPI, PostgreSQL, Redis, and React.

## Current phase

**Phases 1–9 are complete. Phase 10 adds Docker Compose, production containers,
and Alembic migrations.**

## Backend setup

Requirements: Python 3.10 or newer and PostgreSQL 13 or newer.

From the project root, create and activate a virtual environment in PowerShell,
then install the backend dependencies:

```powershell
py -m venv backend\.venv
.\backend\.venv\Scripts\Activate.ps1
py -m pip install -r backend\requirements.txt
```

Create a PostgreSQL database named `url_shortener` and a user with permission to
access it. Copy `backend\.env.example` to `backend\.env` and update
`DATABASE_URL` with your database username, password, host, and database name.
Set `PUBLIC_BASE_URL` to the public origin used in generated short URLs. Keep
`REDIS_URL` for your Redis-compatible server and optionally adjust
`URL_CACHE_TTL_SECONDS` (default `300`). Keep `backend\.env` private; it is
excluded from Git.
URL creation is limited to 10 requests per client IP per 60-second window by
default. Configure `URL_CREATE_RATE_LIMIT_PER_MINUTE` and
`RATE_LIMIT_WINDOW_SECONDS` to change this. `MAX_URL_EXPIRATION_DAYS` defaults
to 365. URL creation fails with `503` if Redis is unavailable because the
creation rate limit cannot be enforced.

If your local database was created with the earlier `init_db` command, mark the
baseline migration as applied once:

```powershell
Set-Location backend
py -m alembic stamp head
```

For a new local database, run `py -m alembic upgrade head` instead. Apply future
schema changes with Alembic migrations.

Start the API from the backend directory:

```powershell
py -m uvicorn app.main:app --reload
```

The service is available at `http://127.0.0.1:8000`. Interactive API
documentation is at `http://127.0.0.1:8000/docs`, and the health check is
`GET http://127.0.0.1:8000/health`.

Run all backend tests from the project root:

```powershell
py -m pytest
```

The automated tests use a temporary SQLite database, so they do not require a
running PostgreSQL server. The URL API was also smoke-tested against the
configured PostgreSQL database.

## Testing

Run the backend suite from the project root with `py -m pytest`. It includes
Base62 unit tests, SQLAlchemy persistence/constraint tests, and FastAPI endpoint
tests using a temporary SQLite database and an in-memory Redis fake. Coverage
includes URL validation, creation and duplicate handling, redirects, click
tracking and analytics, expiration, cache behavior, and rate limiting.

Check the frontend from `frontend\` with `npm run lint` and `npm run build`.
PostgreSQL and Redis end-to-end checks are performed separately against the
configured local services, so the normal test suite stays isolated and safe to
run repeatedly.

## Redis cache

Redirect lookups check Redis first and cache PostgreSQL misses for the configured
TTL. Each redirect also atomically increments its URL's click count and records
the click timestamp in PostgreSQL. Deleting a URL invalidates its cache entry
before deleting the database record; if Redis is unavailable, deletion returns
`503` rather than risking a stale redirect. Redirects still resolve through
PostgreSQL when Redis is down, and the cache failure is logged. Run a
Redis-compatible server on the configured `REDIS_URL` to use caching and
deletion normally. On Windows without Docker, install a Redis-compatible server
such as Memurai or run Redis under WSL. Automated cache tests use an in-memory
fake and do not require a Redis server.

## Frontend setup

Keep the backend running in one terminal. In a second PowerShell terminal:

```powershell
Set-Location frontend
npm install
npm run dev
```

Open the local address printed by Vite (usually `http://localhost:5173`). The
development server proxies `/api` requests to the backend at
`http://127.0.0.1:8000`. The frontend provides the URL form and link-management
table, click charts, and per-link analytics.

## Docker Compose deployment

Requirements: Docker Desktop with Docker Compose v2, running with Linux
containers. From the project root, create local Compose settings:

```powershell
Copy-Item .env.example .env
notepad .env
```

Replace `POSTGRES_PASSWORD` with a strong local password, then build and start
the full stack:

```powershell
docker compose up --build -d
docker compose ps
```

Compose starts PostgreSQL and Redis, waits for their health checks, applies
Alembic migrations, then starts FastAPI and the Nginx-served React frontend.
Open `http://localhost:8080`; API documentation is at `http://localhost:8080/docs`.
PostgreSQL and Redis are available only inside the Compose network. Persistent
database/cache data is stored in named Docker volumes.

View service logs with `docker compose logs -f api frontend`. Stop the stack
while keeping data with `docker compose down`. To remove the stack and its
persistent database/cache data, run `docker compose down --volumes`; this
permanently deletes those Docker volumes.

The default credentials and `.env.example` values are for local development
only. For deployment, use strong secrets, set `PUBLIC_BASE_URL` to your public
HTTPS origin, terminate TLS at a trusted reverse proxy, and restrict network
access. Never commit `.env`.

## Base62 short codes

The utility in `backend\app\utils\base62.py` uses the alphabet
`0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz`. It encodes a
database ID as a six-character code by default, padding shorter values with
leading zeroes. Once an ID needs more than six characters, the output grows
rather than truncating the ID. `decode_base62` converts the code back to its
integer ID. Since database IDs are unique, their Base62 representations are
unique as well.

## URL API

| Method | Path | Purpose |
| --- | --- | --- |
| `POST` | `/api/urls` | Create a short URL; exact duplicate destinations reuse the existing code. |
| `GET` | `/api/urls` | List URLs (100 per page by default; use `limit` and `offset`). |
| `GET` | `/api/urls/{code}` | Get details for one short code. |
| `DELETE` | `/api/urls/{code}` | Delete a URL. |
| `GET` | `/{code}` | Redirect to its destination (302 by default; `redirect_status=301` selects 301). |
| `GET` | `/api/analytics` | Get total URLs/clicks, daily clicks, and the five most-visited links. |
| `GET` | `/api/analytics/{code}` | Get click history and metadata for one link. |

Example create request:

```json
{
  "original_url": "https://example.com/article",
  "expires_in_days": 30
}
```

`expires_in_days` is optional; omitting it creates a link with no expiration.
An optional `custom_code` may contain 1–16 ASCII letters or digits. URL inputs
must use HTTP or HTTPS. New URLs return `201`; reused duplicate URLs return
`200`; a code collision returns `409`; invalid input returns `422`.

Analytics endpoints accept `days` from 1 to 90 (default 7). Expiration
may be selected as `expires_in_days` from 1 through the configured maximum;
omitting it means the link does not expire. Expired redirects return `410 Gone`.
Exact duplicate destinations reuse the original link, including its original
expiration setting. URL creation is limited per client IP and returns `429 Too
Many Requests` with a `Retry-After` header when the limit is exceeded. The
application uses the direct connection IP and does not trust forwarded headers
unless a trusted proxy is configured separately.

## Project structure

```text
backend/
  app/
    core/config.py      # Loads database settings from environment or .env
    cache.py            # Redis client and URL cache key helper
    database.py         # SQLAlchemy engine, session factory, and dependency
    init_db.py          # Development-only table initialization
    main.py             # Creates the FastAPI application and registers routes
    models.py           # URL and click-event SQLAlchemy tables
    schemas.py          # API request and response validation
    routes/
      analytics.py      # Overall and per-link analytics endpoints
      health.py         # Typed health-check endpoint
      redirects.py      # Short-code redirects
      urls.py           # URL create, list, detail, and delete endpoints
    services/
      url_service.py    # URL persistence and short-code assignment
    utils/
      base62.py         # Base62 encode/decode utility
  migrations/
    versions/           # Alembic database revisions
  Dockerfile            # Non-root FastAPI image
docker-compose.yml      # API, frontend, PostgreSQL, and Redis services
frontend/
  Dockerfile            # Vite build served by Nginx
  nginx.conf            # SPA and API/short-link reverse proxy
  src/
    components/         # Dashboard, forms, charts, link table, and toast UI
    pages/
      DashboardPage.jsx # URL management dashboard
    services/
      urls.js           # Axios requests to the FastAPI backend
  package.json          # Frontend dependencies and build scripts
backend/tests/          # Health, model, Base62, and URL/analytics API tests
backend/.env.example    # Example database and Redis settings
backend/requirements.txt
```

## Development phases

1. FastAPI backend setup — complete.
2. PostgreSQL integration and SQLAlchemy models — complete; local table verified.
3. Base62 encoding and unique short-code generation — complete.
4. URL creation, retrieval, validation, and redirection APIs — complete.
5. React URL-shortening interface — complete.
6. Redis caching — integrated and verified with a live Redis-compatible server.
7. Analytics and click tracking — complete.
8. Expiration, rate limiting, and security hardening — complete.
9. Unit and integration testing — complete.
10. Dockerization, Alembic migrations, and deployment documentation — complete.
