# Architecture

## The shape

```
Browser
  │
  │  Next.js (the frontend)          http://localhost:3000
  │   ├─ server components  ──────────────► Django API
  │   └─ /api/[...path]  ─────────────────► Django API
  │
Django REST Framework                  http://localhost:8000
  │
PostgreSQL                            library_django
```

The browser only ever talks to the Next.js app. The Django API is never exposed
to the browser directly, which is what keeps the session cookie first party.

## Why a pass-through

The frontend talks to Django in two different ways.

**Server components** read data while rendering a page. They call Django
directly through `src/lib/api.ts`, because there is no browser to make a request
for them. The function forwards the cookies of the incoming request, so Django
sees the same session the browser has.

**Browser writes** go through `src/app/api/[...path]/route.ts`. The browser
posts to `/api/borrow/`, that route forwards the request to Django along with
the cookies, and it relays the response and the `Set-Cookie` headers back
untouched.

The reason for the pass-through is the cookie. An httpOnly JWT cookie is only
sent by the browser to the origin that set it. If the browser called Django
directly, the cookie would have to be a third party cookie, which browsers block
and which CORS would have to allow with credentials. Keeping every call
same origin means the cookie stays first party and the CSRF story stays simple.

The pass-through translates nothing. The browser speaks the same contract as any
other Django client, so there is only one API to learn.

### One detail worth knowing

Django's routes end in a slash and Next.js strips trailing slashes by default.
Without care, every write would take a redirect first, and a redirect can drop
the request body. Two things prevent that:

- `skipTrailingSlashRedirect: true` in `next.config.ts` stops Next from
  redirecting at all.
- The pass-through appends the slash itself when it builds the target URL.

## The request flow of a write

1. The browser calls `post("/borrow/", { item_id })` from `src/lib/client.ts`.
2. The client makes sure a CSRF cookie exists, then copies it into the
   `X-CSRFToken` header.
3. Next.js forwards the request to Django, adding the cookie header and the
   `X-CSRFToken` header.
4. `core.csrf.CsrfProtectionMiddleware` compares the cookie with the header.
   A request without both, or with mismatched values, is refused with 403.
5. DRF authenticates the request from the `access_token` cookie and checks the
   permission class.
6. The view calls a service in `library/services.py`. The service owns the
   transaction, the row locks, and the business rules.
7. The response travels back the same way. A failure is a clean
   `{"error": "..."}` envelope, never a stack trace.

## Where the code lives

### Backend

```
backend/
├── manage.py
├── pytest.ini
├── requirements.txt
├── Dockerfile
├── core/                     the Django project
│   ├── settings.py           database, DRF, JWT cookies, CORS
│   ├── urls.py               mounts library at /api/
│   ├── csrf.py               the double submit CSRF middleware
│   └── wsgi.py, asgi.py
└── library/                  the one app that holds the domain
    ├── constants.py          the business constants
    ├── models.py             User, Category, Item, Loan, Reservation, StockLog
    ├── serializers.py        the request and response shapes
    ├── services.py           the business rules and the transactions
    ├── permissions.py        IsLibrarian and friends
    ├── authentication.py     the cookie JWT authenticator and revocation
    ├── exceptions.py         the error envelope
    ├── pagination.py         the page shape
    ├── views/                one module per area of the API
    ├── management/           the seed command
    └── tests/                the pytest suite
```

The split between `views/` and `services.py` matters. A view only translates
HTTP into a call and back. Every rule, every lock and every transaction lives
in a service, which is what makes the rules testable without HTTP and lets the
same service be called from a command or a future background worker.

### Frontend

```
src/
├── app/
│   ├── page.tsx              the public home page
│   ├── api/[...path]/        the pass-through to Django
│   ├── (public)/             the pages a visitor may see
│   ├── (auth)/               sign in and sign up
│   ├── (member)/             the member desk
│   └── (librarian)/          the librarian desk
├── components/
│   ├── features/             one component per action
│   ├── layout/               the shell, the header and the user menu
│   └── ui/                   the shadcn style primitives
└── lib/
    ├── api.ts                the server side Django client
    ├── client.ts             the browser side Django client
    ├── session.ts            the signed in user and the role guards
    ├── data.ts               the page level queries
    ├── mappers.ts            API shapes to UI shapes
    ├── fines.ts              fine maths on the client
    ├── validations.ts        the form schemas
    └── types/                the shared UI types
```

### The two clients

`src/lib/api.ts` and `src/lib/client.ts` both know the Django contract but
work differently.

| | `api.ts` (server) | `client.ts` (browser) |
| --- | --- | --- |
| Runs in | server components | event handlers |
| Target | Django directly | `/api/...` on this app |
| Cookies | forwarded from the request | sent by the browser |
| CSRF | copied from the cookie | copied from the cookie into a header |
| Errors | throws `ApiError` | throws a `ClientError` |

`src/lib/data.ts` sits on top and gives the pages named functions, so a page
never touches the API contract directly.

## Error handling

The backend has one error envelope: `{"error": "message"}`, with an optional
`code` for the machine readable case. `library/exceptions.py` converts every
DRF exception into that shape, so a validation error, a permission error and a
not found error all look the same to the browser.

On the frontend, `errorMessage()` in `src/lib/client.ts` pulls the message out
of that envelope. A failed action shows the message the backend produced, which
is written for a person to read.

## Design system

| | |
| --- | --- |
| Background | `#f8fafc` |
| Card | white, border `#e2e8f0`, rounded 2xl |
| Primary | `#6366f1` (indigo) |
| Success | `#10b981` |
| Warning | `#f59e0b` |
| Danger | `#ef4444` |
| Body font | Inter |
| Code font | JetBrains Mono, for ISBNs only |
| Icons | lucide-react |

The primitives live in `src/components/ui/` and follow the shadcn approach:
variants come from `class-variance-authority` and the class names are merged
with `cn()`.
