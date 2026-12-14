# Documentation

The Library Management System in detail. Start with the
[README](../README.md) for the setup, then come back here for the detail.

| Document | What it covers |
| --- | --- |
| [Overview](overview.md) | The screens, the roles, and the demo accounts |
| [Architecture](architecture.md) | The two services, the pass-through, and the request flow |
| [Data model](data-model.md) | Every table, its columns, and the relations |
| [Business rules](business-rules.md) | Loans, fines, stock, reservations, and concurrency |
| [API reference](api-reference.md) | Every endpoint, who may call it, and its payload |
| [Authentication](authentication.md) | The cookies, the CSRF protection, and the revocation |
| [Setup](setup.md) | Local setup, Docker, and every environment variable |
| [Windows setup](local-setup-windows.md) | The same, natively on Windows, without Docker |
| [Testing](testing.md) | What the two suites cover and how to run them |

## How the pieces fit

The system was one Next.js app that talked to the database itself. It is now
two services:

- **Django REST Framework** owns the data and every business rule. It is the
  only thing that writes to PostgreSQL.
- **Next.js** is an API consumer. It renders pages and calls the Django API.

The rules therefore live in one place, and the same rule applies no matter
which client makes the call. See [Architecture](architecture.md) for how the
browser, the frontend and the backend talk to each other.

## Where the rules are written

| Concern | File |
| --- | --- |
| The numbers of the domain | `backend/library/constants.py` |
| The rules themselves | `backend/library/services.py` |
| The HTTP layer | `backend/library/views/` |
| The shapes on the wire | `backend/library/serializers.py` |
| Who may do what | `backend/library/permissions.py` |
| The session | `backend/library/authentication.py`, `backend/core/csrf.py` |
| The frontend's view of the API | `src/lib/api.ts`, `src/lib/client.ts` |

## A short tour of the domain

A member signs in, searches the catalogue and borrows a title. The book is due
in 14 days and the member may hold three books at a time. If every copy is out,
the member joins a queue and is told when a copy comes back. A late return
costs $0.50 a day, and $10.00 of unpaid fines stops the next borrow. A librarian
runs the desk: returns the books, settles the fines, and manages the stock.

The full list is in [Business rules](business-rules.md).

## Source of the specification

[architecture-notes.md](architecture-notes.md) is the exported chat history the
migration was planned from. It is kept for reference: the business rules, the
decisions taken along the way, and the reasons behind them.
