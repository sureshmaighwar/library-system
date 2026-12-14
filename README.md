# Library Management System

A desk for a small library. Members find a book and take it home. Librarians watch
the shelf, manage titles, and close loans.

The app is split into two services: a **Django REST Framework** backend that owns
the data and the business rules, and a **Next.js** frontend that is an API
consumer only. Both talk to the same PostgreSQL database, and the session is a
JWT held in an httpOnly cookie.

## Stack

| Layer | Technology |
| --- | --- |
| Frontend | Next.js 16 (App Router), React 19, TypeScript, Tailwind CSS 4 |
| Backend | Python 3.11, Django 5.1, Django REST Framework, SimpleJWT |
| Database | PostgreSQL 15 |
| Auth | JWT access + refresh tokens in httpOnly cookies, double submit CSRF |
| Tests | pytest + pytest-django (backend), Vitest + Testing Library (frontend) |

## Documentation

Every topic has its own page in [`docs/`](docs/):

| Document | What it covers |
| --- | --- |
| [Overview](docs/overview.md) | The screens, the roles, and the demo accounts |
| [Architecture](docs/architecture.md) | How the two services fit together and the request flow |
| [Data model](docs/data-model.md) | Tables, relations, and the seed data |
| [Business rules](docs/business-rules.md) | Loans, fines, stock, and concurrency |
| [API reference](docs/api-reference.md) | Every endpoint, who may call it, and its payload |
| [Authentication](docs/authentication.md) | Cookies, CSRF, roles, and revocation |
| [Setup](docs/setup.md) | Local setup, Docker, and the environment variables |
| [Windows setup](docs/local-setup-windows.md) | The same, natively on Windows, without Docker |
| [Testing](docs/testing.md) | What the automated suites cover |

## Quick start

```bash
# 1. Install the frontend and the backend dependencies
npm install
bash scripts/setup-backend.sh

# 2. Start PostgreSQL and create the database
service postgresql start
su postgres -c "psql -c \"CREATE ROLE appuser LOGIN PASSWORD 'apppass' SUPERUSER\""
su postgres -c "psql -c \"CREATE DATABASE library_django OWNER appuser\""

# 3. Apply the schema and load the demo data
npm run backend:migrate
npm run backend:seed

# 4. Run both services (two terminals)
npm run backend:dev      # Django on http://localhost:8000
npm run dev              # Next.js on http://localhost:3000
```

Open <http://localhost:3000> and sign in with one of the demo accounts.

| Role | Email | Password |
| --- | --- | --- |
| Librarian | `librarian@lib.com` | `librarian123` |
| Member | `member1@lib.com` | `member123` |
| Member | `member2@lib.com` | `member123` |

> `member1` holds two overdue loans and `member2` holds two active ones, so the
> overdue list, the fine calculation and the dashboards all have something to
> show. `Dune` is lent out completely, so a member can join its queue.

### On Windows

The quick start above is for macOS and Linux. On Windows, without Docker, use
[docs/local-setup-windows.md](docs/local-setup-windows.md): it has the
PowerShell commands, the PostgreSQL service steps and the `setup-backend.ps1`
and `setup-db.ps1` helpers. The npm scripts are the same on every platform.

## Environment variables

Copy `.env.example` to `.env` and fill it in. The frontend and the backend read
the same file, so the values only have to be written once.

| Variable | Used by | Purpose |
| --- | --- | --- |
| `DJANGO_API_URL` | Next.js | Where the Django API lives, e.g. `http://127.0.0.1:8000` |
| `DJANGO_SECRET_KEY` | Django | Signs the JWT and the session. Use a long random string |
| `DJANGO_DEBUG` | Django | `1` for development, `0` for production |
| `DJANGO_ALLOWED_HOSTS` | Django | Comma separated hostnames the API answers on |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | Django | Comma separated origins allowed to send writes |
| `CORS_ALLOWED_ORIGINS` | Django | Comma separated origins allowed to call the API directly |
| `POSTGRES_DB` | Django | Database name, `library_django` by default |
| `POSTGRES_USER` | Django | Database user, `appuser` by default |
| `POSTGRES_PASSWORD` | Django | Database password |
| `POSTGRES_HOST` | Django | Database host, `127.0.0.1` by default |
| `POSTGRES_PORT` | Django | Database port, `5432` by default |
| `JWT_COOKIE_SECURE` | Django | `1` to send the auth cookies over HTTPS only |
| `JWT_COOKIE_SAMESITE` | Django | `Lax` by default |

See [`.env.example`](.env.example) for a ready to copy file.

## Database

The backend owns a single PostgreSQL database, `library_django`, created by the
Django migrations. It holds the users, catalogue, loans, reservations, stock log
and notifications. The frontend keeps no database of its own and never talks to
PostgreSQL directly.

```
library_django
├── library_user            accounts and their role
├── library_category        the shelves
├── library_item            titles and their stock
├── library_loan            who has what, until when, and the fine
├── library_reservation     the FIFO queue for a title
├── library_stocklog        every change to the stock
├── library_notification    in-app messages for members
├── library_finepayment     a settled fine
└── token_blacklist_*       revoked JWTs
```

The schema is applied with `python manage.py migrate` from the `backend/`
folder. `python manage.py seed_data` loads the demo accounts, 16 titles and four
loans.

## Running the tests

```bash
npm test               # 27 frontend tests (Vitest)
npm run backend:test   # 60 backend tests (pytest)
npm run lint           # ESLint
npx tsc --noEmit       # TypeScript
npm run build          # production build
```

The backend suite needs PostgreSQL. It creates a separate test database
(`library_test`) so it never touches your development data.

## Docker

```bash
docker compose up --build
```

This starts PostgreSQL, applies the migrations, seeds the database, runs the
Django API under gunicorn and the Next.js app behind it.

## Project layout

```
.
├── backend/            Django project (core) and the library app
│   ├── core/           settings, urls, wsgi, the CSRF middleware
│   └── library/        models, serializers, services, views, tests
├── docs/               the documentation listed above
├── scripts/            setup helper for the Python environment
├── src/                the Next.js app
│   ├── app/            routes, including the API pass-through
│   ├── components/     feature components, layout and UI primitives
│   └── lib/            the Django data layer for the frontend
├── docker-compose.yml
└── .env.example
```

## Author

Suresh Kumar
