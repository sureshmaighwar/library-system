# Setup

> On Windows? Follow [local-setup-windows.md](./local-setup-windows.md) instead.
> It has the PowerShell commands, the PostgreSQL service steps and the
> Windows-specific pitfalls.

## What you need

| Tool | Version | Why |
| --- | --- | --- |
| Node.js | 20 or newer | The Next.js frontend |
| Python | 3.11 or newer | The Django backend |
| PostgreSQL | 15 or newer | The database |

## The frontend

```bash
npm install
```

That installs the Next.js app and its tooling.

## The backend

```bash
bash scripts/setup-backend.sh
```

The script creates a virtualenv in `.venv` and installs
`backend/requirements.txt` into it. It is safe to run again: an existing
environment is reused and only the requirements are refreshed.

On Windows use the PowerShell helper instead:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\setup-backend.ps1
```

`npm run backend:setup` picks the right one for your platform.

If your distribution ships Python without `ensurepip`, the script falls back to
`--without-pip` and bootstraps `pip` with the official `get-pip.py`.

To do it by hand instead:

```bash
python3 -m venv .venv
.venv/bin/pip install -r backend/requirements.txt
```

## The database

Start PostgreSQL and create the role and the database.

```bash
service postgresql start

su postgres -c "psql -c \"CREATE ROLE appuser LOGIN PASSWORD 'apppass' SUPERUSER\""
su postgres -c "psql -c \"CREATE DATABASE library_django OWNER appuser\""
```

The role needs `SUPERUSER` only so it can create the test database during the
pytest run. On a managed database, create the user with `CREATEDB` instead and
point `POSTGRES_HOST` at it.

Then apply the schema and load the demo data:

```bash
npm run backend:migrate
npm run backend:seed
```

`seed_data` is idempotent, so running it again will not double anything.

## The environment file

```bash
cp .env.example .env
```

On Windows: `copy .env.example .env`.

Both services read this one file. The frontend reads it through Next.js, and
the backend loads it with a small helper in `backend/core/settings.py`. Real
environment variables always win, so Docker and CI can override anything.

| Variable | Default | Purpose |
| --- | --- | --- |
| `DJANGO_API_URL` | `http://127.0.0.1:8000` | Where the frontend finds the API |
| `DJANGO_SECRET_KEY` | insecure dev value | Signs the JWT. **Set this.** |
| `DJANGO_DEBUG` | `1` | Turn off in production |
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1,0.0.0.0` | Hosts the API answers on |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | `http://localhost:3000,http://localhost:4000` | Origins allowed to send writes |
| `CORS_ALLOWED_ORIGINS` | `http://localhost:3000,http://localhost:4000` | Origins allowed to call the API directly |
| `POSTGRES_DB` | `library_django` | Database name |
| `POSTGRES_USER` | `appuser` | Database user |
| `POSTGRES_PASSWORD` | `apppass` | Database password |
| `POSTGRES_HOST` | `127.0.0.1` | Database host |
| `POSTGRES_PORT` | `5432` | Database port |
| `JWT_COOKIE_SECURE` | `0` | Set to `1` in production |
| `JWT_COOKIE_SAMESITE` | `Lax` | Cookie policy |

To make a secret key:

```bash
python -c "import secrets; print(secrets.token_urlsafe(64))"
```

## Running it

Two terminals, or two background processes:

```bash
npm run backend:dev    # Django on http://localhost:8000
npm run dev            # Next.js on http://localhost:3000
```

`npm run dev -- --port 4000` puts the frontend on 4000 instead. When you do
that, add `http://localhost:4000` to `DJANGO_CSRF_TRUSTED_ORIGINS` and
`CORS_ALLOWED_ORIGINS`.

The Django admin is at <http://localhost:8000/admin/>. Create a superuser with:

```bash
cd backend && ../.venv/bin/python manage.py createsuperuser
```

## The npm scripts

| Script | What it does |
| --- | --- |
| `npm run dev` | The Next.js dev server |
| `npm run build` | The production build |
| `npm run start` | The production server |
| `npm run lint` | ESLint over the frontend |
| `npm test` | The Vitest suite |
| `npm run backend:dev` | The Django dev server on port 8000 |
| `npm run backend:setup` | Create the virtualenv and install the requirements |
| `npm run backend:migrate` | Apply the migrations |
| `npm run backend:seed` | Load the demo data |
| `npm run backend:test` | The pytest suite |
| `npm run backend:shell` | The Django shell |
| `npm run backend:superuser` | Create a Django admin user |

These all go through `scripts/backend.mjs`, which finds the virtualenv
interpreter for your platform (`.venv\Scripts\python.exe` on Windows,
`.venv/bin/python` elsewhere) and runs it inside `backend/`.

## Docker

```bash
docker compose up --build
```

Compose starts three services:

- `db`, PostgreSQL 16, on port 5433 so it does not clash with a local
  PostgreSQL;
- `backend`, the Django app under gunicorn on port 8000, which applies the
  migrations and seeds the database before it starts;
- `app`, the Next.js app on port 3000, talking to `backend:8000`.

## Production notes

- Set `DJANGO_SECRET_KEY` to a long random string.
- Set `DJANGO_DEBUG=0` and `JWT_COOKIE_SECURE=1`.
- Set `DJANGO_ALLOWED_HOSTS` to the real hostname.
- Set `CORS_ALLOWED_ORIGINS` and `DJANGO_CSRF_TRUSTED_ORIGINS` to the real
  frontend origin.
- Serve the frontend over HTTPS, or the secure cookies will not be stored.
