# Running the project locally on Windows (no Docker)

This is the Windows counterpart of [setup.md](./setup.md). Everything runs
natively on your machine: PostgreSQL, the Django backend and the Next.js
frontend. Docker is not needed.

The project works with **PowerShell** and with **Git Bash**. The commands below
are PowerShell friendly.

## 1. Install the tools

| Tool | Version | Where to get it |
| --- | --- | --- |
| Node.js | 20 or newer | <https://nodejs.org> (the LTS installer) |
| Python | 3.11 or newer | <https://www.python.org/downloads/windows/> — tick **"Add python.exe to PATH"** |
| PostgreSQL | 15 or newer | <https://www.postgresql.org/download/windows/> |

During the PostgreSQL installer:

- keep the default install folder (`C:\Program Files\PostgreSQL\16`);
- keep the superuser password you choose — you will need it in step 4;
- keep port `5432`;
- uncheck "Launch StackBuilder" if you do not want it, it is not needed.

## 2. Get the code

```powershell
cd C:\Users\sures\Documents\Project\New-library-system\library-system
```

If you cloned it from GitHub:

```powershell
git clone <your-repo-url> library-system
cd library-system
```

## 3. The frontend dependencies

```powershell
npm install
```

## 4. The database

Start PostgreSQL. Either press **Win + R**, run `services.msc` and start
`postgresql-x64-16` (the number depends on your version), or from an
**elevated** PowerShell:

```powershell
net start postgresql-x64-16
```

Now create the role and the database. The script asks for your PostgreSQL
superuser password and is safe to run again:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\setup-db.ps1
```

You can also do it by hand in `psql`:

```sql
CREATE ROLE appuser LOGIN PASSWORD 'apppass' SUPERUSER;
CREATE DATABASE library_django OWNER appuser;
```

The role needs `SUPERUSER` only so it can create the test database during the
pytest run.

## 5. The backend environment

```powershell
powershell -ExecutionPolicy Bypass -File scripts\setup-backend.ps1
```

That creates `.venv` and installs `backend\requirements.txt`. To do it by hand:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
```

If PowerShell refuses to run the script, use the commands above instead, or
allow it once for your user:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

## 6. The environment file

```powershell
copy .env.example .env
```

Open `.env` and set a real secret key. To generate one:

```powershell
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(64))"
```

Paste the result into `DJANGO_SECRET_KEY`. The rest of the defaults are already
right for a local run:

```
DJANGO_API_URL="http://127.0.0.1:8000"
POSTGRES_DB="library_django"
POSTGRES_USER="appuser"
POSTGRES_PASSWORD="apppass"
POSTGRES_HOST="127.0.0.1"
POSTGRES_PORT="5432"
CORS_ALLOWED_ORIGINS="http://localhost:3000,http://localhost:4000"
DJANGO_CSRF_TRUSTED_ORIGINS="http://localhost:3000,http://localhost:4000"
```

## 7. Apply the schema and load the demo data

```powershell
npm run backend:migrate
npm run backend:seed
```

`seed_data` is idempotent, so running it again will not double anything. It
creates 16 books, the `librarian` / `member1` / `member2` accounts and four
loans.

The seeded accounts are:

| Username | Password | Role |
| --- | --- | --- |
| `librarian` | `librarian123` | LIBRARIAN |
| `member1` | `member123` | MEMBER |
| `member2` | `member123` | MEMBER |

## 8. Run it — two terminals

Terminal 1, the API:

```powershell
npm run backend:dev
```

Terminal 2, the frontend:

```powershell
npm run dev
```

Then open <http://localhost:3000>.

The Django admin is at <http://localhost:8000/admin/>. Create a superuser with:

```powershell
npm run backend:superuser
```

## The npm scripts

All of these work the same on Windows, macOS and Linux. They go through
`scripts/backend.mjs`, which finds the virtualenv interpreter for your platform
(`.venv\Scripts\python.exe` on Windows, `.venv/bin/python` elsewhere) and runs
it inside `backend/`.

| Script | What it does |
| --- | --- |
| `npm run dev` | The Next.js dev server on <http://localhost:3000> |
| `npm run build` | The production build |
| `npm run start` | The production server |
| `npm run lint` | ESLint over the frontend |
| `npm test` | The Vitest suite |
| `npm run backend:dev` | The Django dev server on <http://localhost:8000> |
| `npm run backend:migrate` | Apply the migrations |
| `npm run backend:seed` | Load the demo data |
| `npm run backend:test` | The pytest suite |
| `npm run backend:superuser` | Create a Django admin user |

If you prefer the raw commands, they are:

```powershell
.\.venv\Scripts\python.exe backend\manage.py migrate
.\.venv\Scripts\python.exe backend\manage.py seed_data
.\.venv\Scripts\python.exe backend\manage.py runserver 8000
.\.venv\Scripts\python.exe -m pytest backend
```

## Troubleshooting

**`psql: could not connect to server`** — PostgreSQL is not running. Start the
`postgresql-x64-*` service, see step 4.

**`django.db.utils.OperationalError: FATAL: role "appuser" does not exist`** —
run `scripts\setup-db.ps1` again.

**`Port 8000 is already in use`** — something else is on the port. Find it with
`netstat -ano | findstr :8000` and stop that PID, or run the backend on another
port and update `DJANGO_API_URL` in `.env` to match.

**`Port 3000 is already in use`** — Next.js will offer the next free port.
Whatever it picks, add that origin to `CORS_ALLOWED_ORIGINS` and
`DJANGO_CSRF_TRUSTED_ORIGINS` in `.env`, then restart both servers.

**`CSRF token missing or incorrect` (400)** — the origins in `.env` do not match
the port the frontend actually runs on. Set both variables to the exact origin
you open in the browser, for example `http://localhost:3000`.

**`Cannot find module 'next'`** — `npm install` has not been run in this folder.

**`No module named pytest`** — run the backend setup script again; the test
dependencies live in `backend\requirements.txt`.

**Antivirus or OneDrive** — a `.venv` inside a OneDrive-synced folder can be
slow and can break. Keep the project outside OneDrive if the virtualenv
creation fails.

## Git Bash

Everything above works in Git Bash too. Two differences:

- the setup script is the bash one: `bash scripts/setup-backend.sh`;
- the virtualenv lives in `.venv/bin/`, so the raw command is
  `.venv/bin/python backend/manage.py migrate`.

The npm scripts behave identically in both shells.
