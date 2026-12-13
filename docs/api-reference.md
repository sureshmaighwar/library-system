# API reference

The API lives under `/api/` on the Django service. Every response is JSON.

## Conventions

**Errors.** Every failure returns the same envelope, so the client never has to
guess:

```json
{ "error": "This loan was already returned.", "code": "already_returned" }
```

`error` is written for a person to read. `code` is optional and stable, for
programs that want to branch on the reason.

**Authentication.** The session is a JWT in an httpOnly cookie. The browser
sends it automatically. A client that is not a browser can send the same token
as `Authorization: Bearer <token>`.

**CSRF.** Every write needs the `csrftoken` cookie echoed back in the
`X-CSRFToken` header. A request without it is refused with 403 and
`{"error": "CSRF token missing."}`.

**Pagination.** List endpoints that are paginated return:

```json
{ "count": 14, "page": 1, "pages": 2, "page_size": 8, "results": [] }
```

**Dates** are ISO 8601. **Money** is a decimal string, so no float rounding
ever reaches the user.

## Roles

| Short name | Meaning |
| --- | --- |
| Anyone | No session needed |
| Member | A signed in member, `MEMBER` role |
| Librarian | A signed in librarian, `LIBRARIAN` role |

## Authentication

| Method | Path | Who | Body | Answer |
| --- | --- | --- | --- | --- |
| POST | `/api/auth/register/` | Anyone | `email`, `password`, `name`, optional `username` | 201 `{user, access, refresh}`, sets the cookies |
| POST | `/api/auth/login/` | Anyone | `email`, `password` | 200 `{user, access, refresh}`, sets the cookies |
| POST | `/api/auth/logout/` | Anyone | none | 200 `{ok: true}`, clears the cookies, revokes the tokens |
| GET | `/api/auth/session/` | Anyone | none | 200 `{user}` or 401 |
| POST | `/api/auth/refresh/` | Anyone | none | 200 `{user, access, refresh}`, rotates the cookies |

Registration always creates a member. A `role` in the request body is ignored.

## Catalogue

| Method | Path | Who | Notes |
| --- | --- | --- | --- |
| GET | `/api/items/` | Anyone | The public shelf. Query: `search`, `category` (id), `available`, `page`, `page_size` |
| GET | `/api/items/<id>/` | Anyone | One title |
| POST | `/api/items/` | Librarian | Create a title |
| PUT | `/api/items/<id>/` | Librarian | Replace a title |
| PATCH | `/api/items/<id>/` | Librarian | Update part of a title |
| DELETE | `/api/items/<id>/` | Librarian | Delete, refused while the title has open loans |
| POST | `/api/items/<id>/restock/` | Librarian | Add copies |
| POST | `/api/items/<id>/stock/` | Librarian | Log added, lost or damaged copies |
| GET | `/api/stock-logs/` | Librarian | The stock audit trail |
| GET | `/api/categories/` | Member | The shelves |

Creating a title:

```json
{
  "title": "Dune",
  "author": "Frank Herbert",
  "isbn": "9780441013593",
  "category": "Fiction",
  "description": "A desert planet and a spice.",
  "cover_image": "",
  "total_copies": 4,
  "low_stock_threshold": 2
}
```

`available_copies` is set by the server from `total_copies`.

Restocking:

```json
{ "quantity": 3, "reason": "New print run" }
```

Adjusting the stock:

```json
{ "quantity": 1, "action": "DAMAGED", "reason": "Spilled tea" }
```

`action` is one of `ADDED`, `LOST` or `DAMAGED`.

## Borrowing and returning

| Method | Path | Who | Body | Answer |
| --- | --- | --- | --- | --- |
| POST | `/api/borrow/` | Member | `item_id` | 201 the loan |
| POST | `/api/return/` | Librarian | `loan_id` | 200 the loan, with the fine |
| POST | `/api/renew/` | Member | `loan_id` | 200 the loan, with the new due date |
| POST | `/api/fines/pay/` | Librarian | `loan_id` | 200 the loan |
| GET | `/api/loans/my/` | Member | none | 200 `{open: [], returned: []}` |
| GET | `/api/loans/all/` | Librarian | `status`, `search` | 200 an array of loans |
| GET | `/api/loans/overdue/` | Librarian | none | 200 an array with `days_overdue` and `current_fine` |

`status` on the loan list is `open`, `returned` or `overdue`.

The failure messages a member can meet:

| Message | Code | Status |
| --- | --- | --- |
| You already have 3 books out. Return one before borrowing another. | `loan_limit_reached` | 400 |
| You have $12.00 in unpaid fines. Please settle them before borrowing. | `fine_block` | 400 |
| You already have this book on loan. | `duplicate_loan` | 400 |
| No copies of this title are available right now. | `no_copies` | 400 |
| This loan was already returned. | `already_returned` | 400 |
| This loan has already been renewed once. | `renewal_limit` | 400 |

## Reservations

| Method | Path | Who | Body | Answer |
| --- | --- | --- | --- | --- |
| POST | `/api/reservations/` | Member | `item_id` | 201 the reservation, with its `position` |
| GET | `/api/reservations/my/` | Member | none | 200 an array of the member's places |
| POST | `/api/reservations/<id>/cancel/` | Member | none | 200 the cancelled reservation |
| GET | `/api/items/<id>/reservations/` | Librarian | none | 200 the queue for a title |

## Members and notifications

| Method | Path | Who | Answer |
| --- | --- | --- | --- |
| GET | `/api/members/` | Librarian | 200 the member directory, paginated |
| GET | `/api/members/<id>/` | Librarian | 200 the member, their open loans and their loan history |
| GET | `/api/notifications/` | Member | 200 `{results: [], unread_count}` |
| POST | `/api/notifications/<id>/read/` | Member | 200 the notification |

## Dashboards

| Method | Path | Who | Answer |
| --- | --- | --- | --- |
| GET | `/api/dashboard/` | Librarian | 200 the librarian counters and activity feed |

The librarian dashboard answers with `total_items`, `total_copies`,
`copies_on_loan`, `overdue_loans_count`, `low_stock_items_count`,
`total_unpaid_fines`, `total_loans`, `open_reservations`, `low_stock_items`
and `recent_activity`.

The member dashboard is built in the frontend from the member's own loans,
reservations and notifications, so there is no separate endpoint for it.
