# Testing

Two suites, one per service.

| Suite | Tool | Count | Command |
| --- | --- | --- | --- |
| Backend | pytest + pytest-django | 60 | `npm run backend:test` |
| Frontend | Vitest + Testing Library | 27 | `npm test` |

## The backend suite

The backend tests need PostgreSQL. pytest-django creates a separate test
database, `library_test`, so the suite never touches development data. The
role in `POSTGRES_USER` needs `CREATEDB` for that.

```bash
npm run backend:test
# or, from the backend folder
cd backend && ../.venv/bin/pytest
```

The files live in `backend/library/tests/`:

| File | What it covers |
| --- | --- |
| `conftest.py` | The fixtures: users, categories, items, loans and signed in clients |
| `test_auth.py` | Registration, login, the session endpoint, logout and token revocation |
| `test_borrow.py` | The borrow rules: the loan cap, the fine block, the duplicate check, the stock check |
| `test_borrow_concurrency.py` | Two members racing for the last copy, and stock never going below zero |
| `test_return.py` | The fine maths, the double return, and the fine payment |
| `test_reservations.py` | The FIFO queue, the notification, and cancelling a place |
| `test_items.py` | The catalogue filters, the pagination, the restock and the delete guard |
| `test_permissions.py` | The role checks on every protected endpoint |

### What the concurrency tests actually do

They are not mocks. `test_borrow_concurrency.py` opens two real connections and
fires the two borrows at the same time with a `ThreadPoolExecutor`, each in its
own thread and its own database connection:

```python
results = [None, None]
with ThreadPoolExecutor(max_workers=2) as pool:
    futures = [
        pool.submit(_borrow_in_thread, title.id, member.id, results, 0),
        pool.submit(_borrow_in_thread, title.id, member2.id, results, 1),
    ]
```

The title has exactly one copy. The test asserts that one request got a 201,
the other a 400, that the copy count ended at zero and that only one loan
exists. That is the row lock doing its job, not a test that would pass anyway.

### The fine tests

A loan with a due date in the past is returned and the fine is checked against
`ceil(days) * 0.50`. A partial day counts as a whole day, an on time return
costs nothing, and a second return is refused without adding a copy.

## The frontend suite

```bash
npm test
```

The files live next to the code they cover:

| File | What it covers |
| --- | --- |
| `src/lib/fines.test.ts` | The fine maths and the formatting |
| `src/lib/mappers.test.ts` | The API to UI mapping |
| `src/lib/validations.test.ts` | The form schemas and the item payload |
| `src/lib/client.test.ts` | The browser client: headers, the CSRF token and the error envelope |
| `src/components/features/EmptyState.test.tsx` | The empty and error states |

## The other checks

```bash
npm run lint           # ESLint, zero errors
npx tsc --noEmit       # TypeScript, strict
npm run build          # The production build
```

`npm run build` is also part of the check list in `.ideavo/config`, which is
what the preview pipeline runs.

## The end to end smoke test

The automated suites cover the rules. The smoke test covers the wiring that
sits between the two services, which no unit test can reach:

1. Start Django on 8000 and Next.js on 4000.
2. Register a member through `/api/auth/register/` and check that the
   `access_token` and `refresh_token` cookies arrive and that `csrftoken` is
   set.
3. Borrow a title, then check that the copy count fell.
4. Return it as a librarian, check the fine, and return it a second time to
   confirm the copy is not added twice.
5. Join a reservation queue with two members and check the positions are 1 and
   2.
6. Try a write without the `X-CSRFToken` header and confirm it is refused.
7. Try the dashboard as a member and confirm it is refused.
8. Log out and confirm the session is over.
