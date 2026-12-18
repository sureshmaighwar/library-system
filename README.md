# Library Management System

A desk for a small library. Members browse the catalogue, borrow and reserve books.
Librarians manage stock, returns, overdue loans, and fines.

The app is split into two services:

- **Backend** — Django REST Framework owns the data, business rules, and JWT auth
- **Frontend** — Next.js (App Router) is an API consumer only

Both share one PostgreSQL database. The session is a JWT pair stored in
**httpOnly cookies** (not `localStorage`), with double-submit CSRF on writes.

## Stack

| Layer | Technology |
| --- | --- |
| Frontend | Next.js 16 (App Router), React 19, TypeScript, Tailwind CSS 4 |
| Backend | Python 3.11+, Django 5.1, Django REST Framework, SimpleJWT |
| Database | PostgreSQL 15+ |
| Auth | JWT access + refresh in httpOnly cookies, CSRF-safe |
| Tests | pytest + pytest-django (backend), Vitest + Testing Library (frontend) |

## Documentation

Full write-ups live under [`docs/`](docs/):

| Document | What it covers |
| --- | --- |
| [Overview](docs/overview.md) | Screens, roles, demo accounts |
| [Architecture](docs/architecture.md) | How the two services fit together |
| [Data model](docs/data-model.md) | Tables, relations, seed data |
| [Business rules](docs/business-rules.md) | Loans, fines, stock, concurrency |
| [API reference](docs/api-reference.md) | Endpoints, access, payloads |
| [Authentication](docs/authentication.md) | Cookies, CSRF, roles |
| [Setup](docs/setup.md) | Local setup, Docker, env vars |
| [Testing](docs/testing.md) | What the automated suites cover |

## Prerequisites

| Tool | Version | Notes |
| --- | --- | --- |
| Node.js | 20 or 22 LTS | Frontend |
| Python | 3.11 or 3.12 | Backend |
| PostgreSQL | 15 or 16 | Local install or Docker |

## Quick start

### 1. Clone and install frontend deps

```bash
git clone https://github.com/sureshmaighwar/library-system.git
cd library-system
npm install
```

### 2. Environment file

```bash
cp .env.example .env
```

Edit `.env` if needed. **One file** is shared by both services (repo root).

Default frontend origin in `.env.example` is **`http://localhost:4000`**.
If you run Next on port 3000 instead, add that origin to both
`CORS_ALLOWED_ORIGINS` and `DJANGO_CSRF_TRUSTED_ORIGINS`.

Generate a secret key:

```bash
python -c "import secrets; print(secrets.token_urlsafe(64))"
```

### 3. PostgreSQL

Create the role and database (names must match `.env`):

```sql
CREATE ROLE appuser LOGIN PASSWORD 'apppass' SUPERUSER;
CREATE DATABASE library_django OWNER appuser;
```

**Linux (example):**

```bash
sudo service postgresql start
sudo -u postgres psql -c "CREATE ROLE appuser LOGIN PASSWORD 'apppass' SUPERUSER;"
sudo -u postgres psql -c "CREATE DATABASE library_django OWNER appuser;"
```

**Windows:** install PostgreSQL from [postgresql.org](https://www.postgresql.org/download/windows/),
open **SQL Shell (psql)** as `postgres`, then run the same `CREATE ROLE` / `CREATE DATABASE` statements.

### 4. Backend (Python venv)

**Linux / macOS:**

```bash
bash scripts/setup-backend.sh
# or manually:
python3 -m venv .venv
.venv/bin/pip install -r backend/requirements.txt
cd backend
../.venv/bin/python manage.py migrate
../.venv/bin/python manage.py seed_data
../.venv/bin/python manage.py runserver 0.0.0.0:8000
```

**Windows (PowerShell)** — do **not** rely on `scripts/setup-backend.sh` or
`npm run backend:*` (those hardcode Unix paths like `.venv/bin/python`):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
# If activation is blocked:
# Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass

pip install --upgrade pip
pip install -r backend\requirements.txt

cd backend
python manage.py migrate
python manage.py seed_data
python manage.py runserver 0.0.0.0:8000
```

API base: <http://127.0.0.1:8000/api/>  
Django admin: <http://127.0.0.1:8000/admin/>

### 5. Frontend (second terminal)

```bash
# From repo root
npm run dev -- -p 4000
```

Open <http://localhost:4000>.

| Role | Email | Password |
| --- | --- | --- |
| Librarian | `librarian@lib.com` | `librarian123` |
| Member | `member1@lib.com` | `member123` |
| Member | `member2@lib.com` | `member123` |

> `member1` already has open / overdue loans so new borrows may be blocked;
> use `member2` for a clean borrow flow. `Dune` is fully lent out so the
> reservation queue can be exercised.

## Environment variables

| Variable | Used by | Purpose |
| --- | --- | --- |
| `DJANGO_API_URL` | Next.js | Django base URL, e.g. `http://127.0.0.1:8000` |
| `DJANGO_SECRET_KEY` | Django | Signs JWT and session — use a long random string |
| `DJANGO_DEBUG` | Django | `1` in development, `0` in production |
| `DJANGO_ALLOWED_HOSTS` | Django | Comma-separated hosts the API answers on |
| `CORS_ALLOWED_ORIGINS` | Django | Allowed browser origins |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | Django | Origins allowed to send cookie-authenticated writes |
| `POSTGRES_DB` | Django | Database name (`library_django`) |
| `POSTGRES_USER` | Django | Database user |
| `POSTGRES_PASSWORD` | Django | Database password |
| `POSTGRES_HOST` | Django | Host (`127.0.0.1` locally) |
| `POSTGRES_PORT` | Django | Port (`5432`) |
| `JWT_COOKIE_SECURE` | Django | `1` in production (HTTPS only) |
| `JWT_COOKIE_SAMESITE` | Django | Default `Lax` |

See [`.env.example`](.env.example).

## Database

Django owns a single database. The frontend never connects to PostgreSQL.

```
library_django
├── library_user
├── library_category
├── library_item
├── library_loan
├── library_reservation
├── library_stocklog
├── library_notification
├── library_finepayment
└── token_blacklist_*
```

Schema: `python manage.py migrate`  
Demo data: `python manage.py seed_data` (idempotent)

## Business rules (summary)

- Loan period: **14 days**
- Max open loans per member: **3** (`ACTIVE` + `OVERDUE`)
- No second borrow of the same title while an open loan exists
- Fine: **$0.50 / day** overdue (partial day counts as one day), stored on the loan at return
- Unpaid fines **≥ $10** block new borrows
- Renew: once per loan, only while `ACTIVE`
- Stock mutations use `SELECT … FOR UPDATE` inside a transaction
- Available copies never go below 0; return is idempotent
- Reservation queue is **FIFO** by `created_at`

Details: [docs/business-rules.md](docs/business-rules.md).

## Tests

```bash
# Frontend (repo root)
npm test
npm run lint
npx tsc --noEmit

# Backend — Linux/macOS (venv path as in package.json)
npm run backend:test

# Backend — Windows (venv activated, from backend/)
python -m pytest
```

Backend tests create a separate `library_test` database and need PostgreSQL.

## Docker

```bash
docker compose up --build
```

This starts PostgreSQL, migrates, seeds, runs Gunicorn for Django, and the
Next.js app. Compose maps the app to **port 3000** by default; align
`CORS_ALLOWED_ORIGINS` / `DJANGO_CSRF_TRUSTED_ORIGINS` with that if you use Docker.

## Project layout

```
.
├── backend/                 Django project
│   ├── core/                settings, urls, wsgi, CSRF helpers
│   └── library/             models, serializers, services, views, tests
├── docs/                    Architecture and API docs
├── scripts/                 Unix helper for the Python venv
├── src/                     Next.js app
│   ├── app/                 Routes + /api/[...path] proxy to Django
│   ├── components/          UI and feature components
│   └── lib/                 Typed API client, session, mappers
├── docker-compose.yml
├── .env.example
└── README.md
```

## npm scripts

| Script | Purpose |
| --- | --- |
| `npm run dev` | Next.js dev server (default port 3000; use `-- -p 4000` to match `.env.example`) |
| `npm run build` / `npm start` | Production build and server |
| `npm test` | Frontend Vitest suite |
| `npm run lint` | ESLint |
| `npm run backend:dev` | Django via `.venv/bin/python` (**Unix only**) |
| `npm run backend:migrate` | Migrations (**Unix only**) |
| `npm run backend:seed` | Seed data (**Unix only**) |
| `npm run backend:test` | pytest (**Unix only**) |

On Windows, prefer activated-venv `python manage.py …` and `python -m pytest`
instead of the `backend:*` npm scripts.

## Author

Suresh Kumar
